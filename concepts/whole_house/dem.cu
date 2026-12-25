// Rigid blocks with dry joints, explicit in time, on the graphics card. Each contact point carries a share of a joint face: a spring that only pushes, and
// friction. Points of one joint face are worked in fours, which share the two stones, the normal and the friction (2026-12-24: the memory traffic, not the sums, set the speed). Moves are small against the block size: a point stays on its two faces (no loss of area as stones slide), so it tells when stones start to go, not where they land.
#include <cuda_runtime.h>
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <cstring>
#include <algorithm>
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

struct P4 { R x, y, z, a; };                             // a point from stone i's centre, and its area
struct S4 { R x, y, z, p; };                             // its shear, and the greatest pressure so far
struct Gr { int i, j; V n, d; R kn, mu; };               // four points: the stones, normal, centre of i seen from centre of j, stiffness, friction
struct Wr { V f, ti, tj; };                              // what the four push with: on j, and turning i and j

// keep: also write each point's force out (F), for the few steps that want it
template <bool keep> __global__ void force(int n, const Body *__restrict__ B, const Gr *__restrict__ H, const P4 *__restrict__ X, const R *__restrict__ G, S4 *__restrict__ s, Wr *__restrict__ W, V *__restrict__ F, R kt, R beta, R dt, int track) {
  int g = blockIdx.x * blockDim.x + threadIdx.x; if (g >= n) return; Gr h = H[g]; Wr o = {v3(0,0,0), v3(0,0,0), v3(0,0,0)}; if (h.kn == 0) { W[g] = o; if (keep) for (int m = 0; m < 4; m++) F[m*n+g] = v3(0,0,0); return; }
  Body a = B[h.i], b; if (h.j >= 0) b = B[h.j]; V nn = h.n + turn(a.q, h.n);
  for (int m = 0; m < 4; m++) { int c = m*n + g; P4 x = X[c]; if (x.a <= 0) continue; V ri = v3(x.x, x.y, x.z), ti = turn(a.q, ri), ui = a.u + ti, uj = v3(0,0,0), vj = uj, pj = uj;
    if (h.j >= 0) { V rj = ri + h.d, tj = turn(b.q, rj); pj = rj + tj; uj = b.u + tj; vj = b.v + crs(b.w, pj); }
    if (h.mu < 0) { S4 z = s[c]; V d = uj - ui; R k = h.kn * x.a, top = -h.mu * x.a, f = k * (-G[c] - dot(nn, d) - z.x); if (f < 0) f = 0; if (f > top) { z.x += (f - top) / k; f = top; } if (track) { R p = f / x.a; if (p > z.p) z.p = p; } s[c] = z; V Q_ = f * nn; if (keep) F[c] = Q_; o.f = o.f + Q_; o.ti = o.ti + crs(ri + ti, Q_); continue; }      // earth fill (mu: minus the pressure it bears, Pa): pushes, no friction, gives way for good at that pressure and leaves a gap when the stone comes back
    V d = uj - ui; R u = G[c] + dot(nn, d); if (u > 0 || dot(d, d) > (R).09) { S4 z = s[c]; if (z.x != 0 || z.y != 0 || z.z != 0) { z.x = z.y = z.z = 0; s[c] = z; } if (keep) F[c] = v3(0,0,0); continue; }      // open, or the two faces have slid a foot apart: no longer touching
    V arm = ri + ti + d, w = vj - (a.v + crs(a.w, arm)); S4 z = s[c];      // both stones feel the force at one place, j's point: no spin from nowhere once they have slid apart
    R k = h.kn * x.a, vn = dot(nn, w), f = -k * u - beta * k * vn; if (f < 0) f = 0; V sh = v3(z.x, z.y, z.z) + dt * (w - vn * nn); sh = sh - dot(nn, sh) * nn; V T = (-kt * k) * sh; R t = sqrtf(dot(T, T)), q = h.mu * f;
    if (t > q) { R e = t > 0 ? q / t : 0; T = e * T; sh = e * sh; } else { V T2 = T + (-beta * kt * k) * (w - vn * nn); R t2 = sqrtf(dot(T2, T2)); if (t2 > q) T2 = (q / t2) * T2; T = T2; }
    if (track) { R p = f / x.a; if (p > z.p) z.p = p; } z.x = sh.x; z.y = sh.y; z.z = sh.z; s[c] = z; V Q_ = f * nn + T; if (keep) F[c] = Q_; o.f = o.f + Q_; o.ti = o.ti + crs(arm, Q_); if (h.j >= 0) o.tj = o.tj + crs(pj, Q_); }
  W[g] = o; }
__global__ void move(int n, Body *__restrict__ B, const int *__restrict__ S, const int *__restrict__ L, const Wr *__restrict__ W, const R *__restrict__ M, const R *__restrict__ Iv, V acc, R dt, R damp, V *__restrict__ u0, R *__restrict__ mx, int track, const unsigned char *__restrict__ off, int *__restrict__ bad) {
  int b = blockIdx.x * blockDim.x + threadIdx.x; if (b >= n || off[b]) return; Body a = B[b]; V f = a.fg, t = v3(0,0,0);
  for (int k = S[b]; k < S[b+1]; k++) { int c = L[k]; if (c >= 0) { f = f - W[c].f; t = t - W[c].ti; } else { c = -c - 1; f = f + W[c].f; t = t + W[c].tj; } }
  f = f - M[b] * acc; const R *q = Iv + 9 * b; V al = v3(q[0]*t.x+q[1]*t.y+q[2]*t.z, q[3]*t.x+q[4]*t.y+q[5]*t.z, q[6]*t.x+q[7]*t.y+q[8]*t.z); R e = 1 - damp * dt;
  a.v = e * a.v + (dt / M[b]) * f; a.w = e * a.w + dt * al; a.u = a.u + dt * a.v; V h = (R).5 * dt * a.w; Q p = a.q; Q z = {p.w - h.x*p.x - h.y*p.y - h.z*p.z, p.x + h.x*p.w + h.y*p.z - h.z*p.y, p.y + h.y*p.w + h.z*p.x - h.x*p.z, p.z + h.z*p.w + h.x*p.y - h.y*p.x};
  R l = 1 / sqrtf(z.w*z.w + z.x*z.x + z.y*z.y + z.z*z.z); a.q.w = l*z.w; a.q.x = l*z.x; a.q.y = l*z.y; a.q.z = l*z.z; B[b] = a; if (track) { V d = a.u - u0[b]; R m = sqrtf(dot(d, d)); if (!(m >= 0)) *bad = 1 << 20; if (m > (R).3 && mx[b] <= (R).3) atomicAdd(bad, 1); if (m > mx[b]) mx[b] = m; } }   // stones that have moved a foot: counted once each

// One run. rec: na x 3 ground acceleration (m/s2) at step dr, after `settle` seconds under the standing loads with damping. watch: bodies whose path is kept every `ev` steps.
extern "C" int run(int nb, int nc, const float *M, const float *Iinv, const float *fg, const unsigned char *off, const int *I, const int *J, const float *ri, const float *rj, const float *N, const float *A, const float *G, const float *kn, const float *mu,
                   float kt, float beta, float dt, float settle, float adamp, const float *rec, int na, float dr, float tail, int nw, const int *watch, int ev, float *path, float *u, float *q, float *mx, float *pk, float *F0, float *speed, int stop, const float *s0, float *s1, int nd, const int *drop) {      // s0, s1: state in and out (nb Body without its load, 13 floats, then nc shears); drop: stones that vanish as the shaking starts
  Body *hb = (Body*)calloc(nb, sizeof(Body)); for (int b = 0; b < nb; b++) { hb[b].q.w = 1; hb[b].fg = v3(fg[3*b], fg[3*b+1], fg[3*b+2]); }
  // points of one joint face together, by stone, normal, stiffness and friction, then in fours
  int *o = (int*)malloc(4 * (size_t)nc); for (int c = 0; c < nc; c++) o[c] = c;
  auto same = [&](int a, int b) { return I[a] == I[b] && J[a] == J[b] && kn[a] == kn[b] && mu[a] == mu[b] && N[3*a] == N[3*b] && N[3*a+1] == N[3*b+1] && N[3*a+2] == N[3*b+2]; };
  std::stable_sort(o, o + nc, [&](int a, int b) { if (I[a] != I[b]) return I[a] < I[b]; if (J[a] != J[b]) return J[a] < J[b]; for (int m = 0; m < 3; m++) if (N[3*a+m] != N[3*b+m]) return N[3*a+m] < N[3*b+m]; if (kn[a] != kn[b]) return kn[a] < kn[b]; return mu[a] < mu[b]; });
  int *gr = (int*)malloc(4 * (size_t)nc), *at = (int*)malloc(4 * (size_t)nc), ng = 0; for (int c = 0, m = 0; c < nc; c++, m++) { if (c == 0 || m == 4 || !same(o[c], o[c-1])) { ng++; m = 0; } gr[c] = ng - 1; at[o[c]] = m; }
  Gr *hg = (Gr*)calloc(ng, sizeof(Gr)); P4 *hx = (P4*)calloc(4 * (size_t)ng, sizeof(P4)); R *hG = (R*)calloc(4 * (size_t)ng, 4); S4 *hs = (S4*)calloc(4 * (size_t)ng, sizeof(S4)); V *hF = (V*)calloc(4 * (size_t)ng, 12);
  for (int e = 0; e < nc; e++) { int c = o[e], g = gr[e]; at[c] = at[c] * ng + g; int k = at[c]; Gr h = {I[c], J[c], v3(N[3*c], N[3*c+1], N[3*c+2]), v3(rj[3*c]-ri[3*c], rj[3*c+1]-ri[3*c+1], rj[3*c+2]-ri[3*c+2]), kn[c], mu[c]}; hg[g] = h; hx[k].x = ri[3*c]; hx[k].y = ri[3*c+1]; hx[k].z = ri[3*c+2]; hx[k].a = A[c]; hG[k] = G[c];
    if (s0) { const float *z = s0 + 13*(size_t)nb + 3*(size_t)c; hs[k].x = z[0]; hs[k].y = z[1]; hs[k].z = z[2]; } }
  int *S = (int*)calloc(nb + 1, 4), *L = (int*)malloc(8 * (size_t)ng); for (int g = 0; g < ng; g++) { S[hg[g].i+1]++; if (hg[g].j >= 0) S[hg[g].j+1]++; } for (int b = 0; b < nb; b++) S[b+1] += S[b];
  int *w = (int*)malloc(4 * nb); for (int b = 0; b < nb; b++) w[b] = S[b]; for (int g = 0; g < ng; g++) { L[w[hg[g].i]++] = g; if (hg[g].j >= 0) L[w[hg[g].j]++] = -g - 1; } free(w);
  if (s0) for (int b = 0; b < nb; b++) { const float *z = s0 + 13*b; hb[b].u = v3(z[0],z[1],z[2]); hb[b].v = v3(z[3],z[4],z[5]); hb[b].w = v3(z[6],z[7],z[8]); hb[b].q.w = z[9]; hb[b].q.x = z[10]; hb[b].q.y = z[11]; hb[b].q.z = z[12]; }
  Body *B; Gr *dg; P4 *dx; S4 *s; Wr *W; int *dS, *dL, *bad; V *F, *u0, *hu = (V*)malloc(12 * nb); R *dG, *dM, *dIv, *dmx; unsigned char *dof, *ho = (unsigned char*)malloc(nb); memcpy(ho, off, nb);
  #define UP(d, h, bytes) CHK(cudaMalloc((void**)&d, bytes)); CHK(cudaMemcpy(d, h, bytes, cudaMemcpyHostToDevice))
  #define ZE(d, bytes) CHK(cudaMalloc((void**)&d, bytes)); CHK(cudaMemset(d, 0, bytes))
  UP(B, hb, nb * sizeof(Body)); UP(dg, hg, ng * sizeof(Gr)); UP(dx, hx, 4*(size_t)ng * sizeof(P4)); UP(dG, hG, 16*(size_t)ng); UP(s, hs, 4*(size_t)ng * sizeof(S4)); UP(dS, S, 4*(nb+1)); UP(dL, L, 4*(size_t)S[nb]); UP(dM, M, 4*nb); UP(dIv, Iinv, 36*nb); UP(dof, off, nb);
  ZE(W, ng * sizeof(Wr)); ZE(F, 48*(size_t)ng); ZE(u0, 12*nb); ZE(dmx, 4*nb); ZE(bad, 4);
  auto forces = [&]() { int r = cudaMemcpy(hF, F, 48*(size_t)ng, cudaMemcpyDeviceToHost); for (int c = 0; c < nc; c++) { V z = hF[at[c]]; F0[3*c] = z.x; F0[3*c+1] = z.y; F0[3*c+2] = z.z; } return (cudaError_t)r; };
  int gc = (ng + 255) / 256, gb = (nb + 255) / 256, ns = (int)(settle / dt), nr = na ? (int)((na * dr + tail) / dt) : 0, done = 0, np = 0;
  for (int k = 0; k < ns + nr; k++) { int tr = k >= ns; V acc = v3(0,0,0); R dmp = tr ? 0 : adamp;
    if (tr) { float t = (k - ns) * dt / dr; int a = (int)t; float f = t - a; if (a + 1 < na) acc = v3(rec[3*a]*(1-f)+rec[3*a+3]*f, rec[3*a+1]*(1-f)+rec[3*a+4]*f, rec[3*a+2]*(1-f)+rec[3*a+5]*f); }
    if (k == ns) { CHK(cudaMemcpy(hb, B, nb*sizeof(Body), cudaMemcpyDeviceToHost)); double e = 0; for (int b = 0; b < nb; b++) { hu[b] = hb[b].u; if (!off[b]) e = fmax(e, sqrt(dot(hb[b].v, hb[b].v))); } CHK(cudaMemcpy(u0, hu, 12*nb, cudaMemcpyHostToDevice)); *speed = e; if (F0) CHK(forces());
      if (nd) { for (int a = 0; a < nd; a++) { int b = drop[a]; ho[b] = 1; for (int c = S[b]; c < S[b+1]; c++) hg[L[c] >= 0 ? L[c] : -L[c]-1].kn = 0; } CHK(cudaMemcpy(dof, ho, nb, cudaMemcpyHostToDevice)); CHK(cudaMemcpy(dg, hg, ng * sizeof(Gr), cudaMemcpyHostToDevice)); } }
    bool kp = F0 && (k == ns - 1 || k == ns + nr - 1); if (kp) force<true><<<gc, 256>>>(ng, B, dg, dx, dG, s, W, F, kt, beta, dt, tr || k > ns - 200); else force<false><<<gc, 256>>>(ng, B, dg, dx, dG, s, W, F, kt, beta, dt, tr || k > ns - 200);
    move<<<gb, 256>>>(nb, B, dS, dL, W, dM, dIv, acc, dt, dmp, u0, dmx, tr, dof, bad);
    if (tr && nw && (k - ns) % ev == 0) { CHK(cudaMemcpy(hb, B, nb*sizeof(Body), cudaMemcpyDeviceToHost)); for (int b = 0; b < nw; b++) { V d = hb[watch[b]].u; path[3*(np*nw+b)] = d.x; path[3*(np*nw+b)+1] = d.y; path[3*(np*nw+b)+2] = d.z; } np++; }
    if (tr && stop && k % 2000 == 0) { int x; CHK(cudaMemcpy(&x, bad, 4, cudaMemcpyDeviceToHost)); if (x > stop) { done = 1; break; } } }
  CHK(cudaMemcpy(hb, B, nb*sizeof(Body), cudaMemcpyDeviceToHost)); if (s1) { for (int b = 0; b < nb; b++) { float *z = s1 + 13*b; Body a = hb[b]; float y[13] = {a.u.x,a.u.y,a.u.z,a.v.x,a.v.y,a.v.z,a.w.x,a.w.y,a.w.z,a.q.w,a.q.x,a.q.y,a.q.z}; for (int m = 0; m < 13; m++) z[m] = y[m]; } }
  CHK(cudaMemcpy(hs, s, 4*(size_t)ng * sizeof(S4), cudaMemcpyDeviceToHost)); for (int c = 0; c < nc; c++) { S4 z = hs[at[c]]; pk[c] = z.p; if (s1) { float *y = s1 + 13*(size_t)nb + 3*(size_t)c; y[0] = z.x; y[1] = z.y; y[2] = z.z; } }
  if (!nr) { double e = 0; for (int b = 0; b < nb; b++) if (!off[b]) e = fmax(e, sqrt(dot(hb[b].v, hb[b].v))); *speed = e; if (F0) CHK(forces()); }
  for (int b = 0; b < nb; b++) { u[3*b] = hb[b].u.x; u[3*b+1] = hb[b].u.y; u[3*b+2] = hb[b].u.z; q[4*b] = hb[b].q.w; q[4*b+1] = hb[b].q.x; q[4*b+2] = hb[b].q.y; q[4*b+3] = hb[b].q.z; } CHK(cudaMemcpy(mx, dmx, 4*nb, cudaMemcpyDeviceToHost));
  void *fr[] = {B, dg, dx, dG, s, dS, dL, dM, dIv, dof, W, F, u0, dmx, bad}; for (void *p : fr) cudaFree(p); void *fh[] = {hb, S, L, o, gr, at, hg, hx, hG, hs, hF, hu, ho}; for (void *p : fh) free(p); return done; }
