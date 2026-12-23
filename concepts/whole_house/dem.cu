// Rigid blocks with dry joints, explicit in time, on the graphics card. Each contact point carries a share of a joint face: a spring that only pushes, and
// friction. Moves are small against the block size: a point stays on its two faces (no loss of area as stones slide), so it tells when stones start to go, not where they land.
#include <cuda_runtime.h>
#include <cstdio>
#include <cstdlib>
#include <cmath>
typedef float R;
struct V { R x, y, z; };
#define HD __host__ __device__ inline
HD V v3(R x, R y, R z) { V a = {x, y, z}; return a; }
HD V operator+(V a, V b) { return v3(a.x+b.x, a.y+b.y, a.z+b.z); }
HD V operator-(V a, V b) { return v3(a.x-b.x, a.y-b.y, a.z-b.z); }
HD V operator*(R s, V a) { return v3(s*a.x, s*a.y, s*a.z); }
HD R dot(V a, V b) { return a.x*b.x + a.y*b.y + a.z*b.z; }
HD V crs(V a, V b) { return v3(a.y*b.z-a.z*b.y, a.z*b.x-a.x*b.z, a.x*b.y-a.y*b.x); }
struct Q { R w, x, y, z; };
HD V turn(Q q, V a) { V u = v3(q.x, q.y, q.z), t = 2 * crs(u, a); return q.w * t + crs(u, t); }        // R a - a, exact for small turns in single precision
struct Body { V u, v, w; Q q; V fg; };                   // fg: standing load (weight and what it carries), N
#define CHK(e) do { cudaError_t r_ = (e); if (r_ != cudaSuccess) { fprintf(stderr, "cuda %s line %d\n", cudaGetErrorString(r_), __LINE__); return -9; } } while (0)

__global__ void force(int n, const Body *__restrict__ B, const int *__restrict__ I, const int *__restrict__ J, const V *__restrict__ ri, const V *__restrict__ rj, const V *__restrict__ N, const R *__restrict__ A, const R *__restrict__ G,
                      const R *__restrict__ kn, const R *__restrict__ mu, V *__restrict__ s, V *__restrict__ F, V *__restrict__ arm, R *__restrict__ pk, R kt, R beta, R dt, int track) {
  int c = blockIdx.x * blockDim.x + threadIdx.x; if (c >= n) return; int i = I[c], j = J[c]; Body a = B[i]; V ti = turn(a.q, ri[c]), pi = ri[c] + ti, ui = a.u + ti, uj = v3(0,0,0), vj = uj;
  if (j >= 0) { Body b = B[j]; V tj = turn(b.q, rj[c]); uj = b.u + tj; vj = b.v + crs(b.w, rj[c] + tj); }
  V nn = N[c] + turn(a.q, N[c]), d = uj - ui, w; R g = G[c] + dot(nn, d); if (g > 0 || kn[c] == 0 || dot(d, d) > (R).09) {      // open, or the two faces have slid a foot apart: no longer touching
    F[c] = v3(0,0,0); s[c] = v3(0,0,0); return; }
  arm[c] = pi + d; w = vj - (a.v + crs(a.w, arm[c]));      // both stones feel the force at one place, j's point: no spin from nowhere once they have slid apart
  R k = kn[c] * A[c], vn = dot(nn, w), f = -k * g - beta * k * vn; if (f < 0) f = 0; V sh = s[c] + dt * (w - vn * nn); sh = sh - dot(nn, sh) * nn; V T = (-kt * k) * sh; R t = sqrtf(dot(T, T)), m = mu[c] * f;
  if (t > m) { R q = t > 0 ? m / t : 0; T = q * T; sh = q * sh; } else { V wt = w - vn * nn; V D = (-beta * kt * k) * wt; V T2 = T + D; R t2 = sqrtf(dot(T2, T2)); if (t2 > m) T2 = (m / t2) * T2; T = T2; }
  s[c] = sh; F[c] = f * nn + T; if (track) { R p = f / A[c]; if (p > pk[c]) pk[c] = p; } }
__global__ void move(int n, Body *__restrict__ B, const int *__restrict__ S, const int *__restrict__ L, const V *__restrict__ ri, const V *__restrict__ rj, const V *__restrict__ F, const V *__restrict__ arm, const R *__restrict__ M, const R *__restrict__ Iv,
                     V acc, R dt, R damp, V *__restrict__ u0, R *__restrict__ mx, int track, const unsigned char *__restrict__ off, int *__restrict__ bad) {
  int b = blockIdx.x * blockDim.x + threadIdx.x; if (b >= n || off[b]) return; Body a = B[b]; V f = a.fg, t = v3(0,0,0);
  for (int k = S[b]; k < S[b+1]; k++) { int c = L[k]; if (c >= 0) { f = f - F[c]; t = t - crs(arm[c], F[c]); } else { c = -c - 1; V r = rj[c] + turn(a.q, rj[c]); f = f + F[c]; t = t + crs(r, F[c]); } }
  f = f - M[b] * acc; const R *q = Iv + 9 * b; V al = v3(q[0]*t.x+q[1]*t.y+q[2]*t.z, q[3]*t.x+q[4]*t.y+q[5]*t.z, q[6]*t.x+q[7]*t.y+q[8]*t.z); R e = 1 - damp * dt;
  a.v = e * a.v + (dt / M[b]) * f; a.w = e * a.w + dt * al; a.u = a.u + dt * a.v; V h = (R).5 * dt * a.w; Q p = a.q; Q z = {p.w - h.x*p.x - h.y*p.y - h.z*p.z, p.x + h.x*p.w + h.y*p.z - h.z*p.y, p.y + h.y*p.w + h.z*p.x - h.x*p.z, p.z + h.z*p.w + h.x*p.y - h.y*p.x};
  R l = 1 / sqrtf(z.w*z.w + z.x*z.x + z.y*z.y + z.z*z.z); a.q.w = l*z.w; a.q.x = l*z.x; a.q.y = l*z.y; a.q.z = l*z.z; B[b] = a; if (track) { V d = a.u - u0[b]; R m = sqrtf(dot(d, d)); if (!(m >= 0)) *bad = 1 << 20; if (m > (R).3 && mx[b] <= (R).3) atomicAdd(bad, 1); if (m > mx[b]) mx[b] = m; } }   // stones that have moved a foot: counted once each

// One run. rec: na x 3 ground acceleration (m/s2) at step dr, after `settle` seconds under the standing loads with damping. watch: bodies whose path is kept every `ev` steps.
extern "C" int run(int nb, int nc, const float *M, const float *Iinv, const float *fg, const unsigned char *off, const int *I, const int *J, const float *ri, const float *rj, const float *N, const float *A, const float *G, const float *kn, const float *mu,
                   float kt, float beta, float dt, float settle, float adamp, const float *rec, int na, float dr, float tail, int nw, const int *watch, int ev, float *path, float *u, float *q, float *mx, float *pk, float *F0, float *speed, int stop, const float *s0, float *s1, int nd, const int *drop) {      // s0, s1: state in and out (nb Body without its load, 13 floats, then nc shears); drop: stones that vanish as the shaking starts
  Body *hb = (Body*)calloc(nb, sizeof(Body)); for (int b = 0; b < nb; b++) { hb[b].q.w = 1; hb[b].fg = v3(fg[3*b], fg[3*b+1], fg[3*b+2]); }
  int *S = (int*)calloc(nb + 1, 4), *L = (int*)malloc(8 * (size_t)nc); for (int c = 0; c < nc; c++) { S[I[c]+1]++; if (J[c] >= 0) S[J[c]+1]++; } for (int b = 0; b < nb; b++) S[b+1] += S[b];
  int *w = (int*)malloc(4 * nb); for (int b = 0; b < nb; b++) w[b] = S[b]; for (int c = 0; c < nc; c++) { L[w[I[c]]++] = c; if (J[c] >= 0) L[w[J[c]]++] = -c - 1; } free(w);
  if (s0) for (int b = 0; b < nb; b++) { const float *z = s0 + 13*b; hb[b].u = v3(z[0],z[1],z[2]); hb[b].v = v3(z[3],z[4],z[5]); hb[b].w = v3(z[6],z[7],z[8]); hb[b].q.w = z[9]; hb[b].q.x = z[10]; hb[b].q.y = z[11]; hb[b].q.z = z[12]; }
  Body *B; int *dI, *dJ, *dS, *dL, *bad; V *dri, *drj, *dN, *s, *F, *arm, *u0; R *dA, *dG, *dk, *dm, *dM, *dIv, *dmx, *dpk; unsigned char *dof;
  #define UP(d, h, bytes) CHK(cudaMalloc((void**)&d, bytes)); CHK(cudaMemcpy(d, h, bytes, cudaMemcpyHostToDevice))
  #define ZE(d, bytes) CHK(cudaMalloc((void**)&d, bytes)); CHK(cudaMemset(d, 0, bytes))
  UP(B, hb, nb * sizeof(Body)); UP(dI, I, 4*nc); UP(dJ, J, 4*nc); UP(dS, S, 4*(nb+1)); UP(dL, L, 4*(size_t)S[nb]); UP(dri, ri, 12*nc); UP(drj, rj, 12*nc); UP(dN, N, 12*nc); UP(dA, A, 4*nc); UP(dG, G, 4*nc); UP(dk, kn, 4*nc); UP(dm, mu, 4*nc);
  UP(dM, M, 4*nb); UP(dIv, Iinv, 36*nb); UP(dof, off, nb); ZE(s, 12*nc); ZE(F, 12*nc); ZE(arm, 12*nc); ZE(u0, 12*nb); ZE(dmx, 4*nb); ZE(dpk, 4*nc); ZE(bad, 4); if (s0) CHK(cudaMemcpy(s, s0 + 13*(size_t)nb, 12*(size_t)nc, cudaMemcpyHostToDevice));
  int gc = (nc + 255) / 256, gb = (nb + 255) / 256, ns = (int)(settle / dt), nr = na ? (int)((na * dr + tail) / dt) : 0, done = 0, np = 0;
  for (int k = 0; k < ns + nr; k++) { int tr = k >= ns; V acc = v3(0,0,0); R dmp = tr ? 0 : adamp;
    if (tr) { float t = (k - ns) * dt / dr; int a = (int)t; float f = t - a; if (a + 1 < na) acc = v3(rec[3*a]*(1-f)+rec[3*a+3]*f, rec[3*a+1]*(1-f)+rec[3*a+4]*f, rec[3*a+2]*(1-f)+rec[3*a+5]*f); }
    if (k == ns) { CHK(cudaMemcpy(hb, B, nb*sizeof(Body), cudaMemcpyDeviceToHost)); double e = 0; for (int b = 0; b < nb; b++) { V d = hb[b].u; float z[3] = {d.x, d.y, d.z}; CHK(cudaMemcpy((char*)u0 + 12*b, z, 12, cudaMemcpyHostToDevice)); if (!off[b]) e = fmax(e, sqrt(dot(hb[b].v, hb[b].v))); } *speed = e; if (F0) CHK(cudaMemcpy(F0, F, 12*nc, cudaMemcpyDeviceToHost));
      for (int a = 0; a < nd; a++) { int b = drop[a]; unsigned char one = 1; float zero = 0; CHK(cudaMemcpy(dof + b, &one, 1, cudaMemcpyHostToDevice)); for (int c = S[b]; c < S[b+1]; c++) CHK(cudaMemcpy(dk + (L[c] >= 0 ? L[c] : -L[c]-1), &zero, 4, cudaMemcpyHostToDevice)); } }
    force<<<gc, 256>>>(nc, B, dI, dJ, dri, drj, dN, dA, dG, dk, dm, s, F, arm, dpk, kt, beta, dt, tr || k > ns - 200);
    move<<<gb, 256>>>(nb, B, dS, dL, dri, drj, F, arm, dM, dIv, acc, dt, dmp, u0, dmx, tr, dof, bad);
    if (tr && nw && (k - ns) % ev == 0) { CHK(cudaMemcpy(hb, B, nb*sizeof(Body), cudaMemcpyDeviceToHost)); for (int b = 0; b < nw; b++) { V d = hb[watch[b]].u; path[3*(np*nw+b)] = d.x; path[3*(np*nw+b)+1] = d.y; path[3*(np*nw+b)+2] = d.z; } np++; }
    if (tr && stop && k % 2000 == 0) { int x; CHK(cudaMemcpy(&x, bad, 4, cudaMemcpyDeviceToHost)); if (x > stop) { done = 1; break; } } }
  CHK(cudaMemcpy(hb, B, nb*sizeof(Body), cudaMemcpyDeviceToHost)); if (s1) { for (int b = 0; b < nb; b++) { float *z = s1 + 13*b; Body a = hb[b]; float y[13] = {a.u.x,a.u.y,a.u.z,a.v.x,a.v.y,a.v.z,a.w.x,a.w.y,a.w.z,a.q.w,a.q.x,a.q.y,a.q.z}; for (int m = 0; m < 13; m++) z[m] = y[m]; } CHK(cudaMemcpy(s1 + 13*(size_t)nb, s, 12*(size_t)nc, cudaMemcpyDeviceToHost)); }
  if (!nr) { double e = 0; for (int b = 0; b < nb; b++) if (!off[b]) e = fmax(e, sqrt(dot(hb[b].v, hb[b].v))); *speed = e; if (F0) CHK(cudaMemcpy(F0, F, 12*nc, cudaMemcpyDeviceToHost)); }
  for (int b = 0; b < nb; b++) { u[3*b] = hb[b].u.x; u[3*b+1] = hb[b].u.y; u[3*b+2] = hb[b].u.z; q[4*b] = hb[b].q.w; q[4*b+1] = hb[b].q.x; q[4*b+2] = hb[b].q.y; q[4*b+3] = hb[b].q.z; } CHK(cudaMemcpy(mx, dmx, 4*nb, cudaMemcpyDeviceToHost)); CHK(cudaMemcpy(pk, dpk, 4*nc, cudaMemcpyDeviceToHost));
  void *fr[] = {B, dI, dJ, dS, dL, dri, drj, dN, dA, dG, dk, dm, dM, dIv, dof, s, F, arm, u0, dmx, dpk, bad}; for (void *p : fr) cudaFree(p); free(hb); free(S); free(L); return done; }
