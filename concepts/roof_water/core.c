// Roof water core: cells on an (x, y, z) grid, z up, index i = (x * ny + y) * nz + z. Compiled by water.py (gcc -O3 -shared).
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#define ID(x,y,z) (((int64_t)(x)*ny+(y))*nz+(z))
// even-odd fill of polygon edges (y0,z0,y1,z1 in cells) into x layers xa..xb-1
void fill(int16_t *g, int nx, int ny, int nz, const double *e, int ne, int xa, int xb, int16_t v) {
  double *c = malloc(sizeof(double) * (ne + 1));
  for (int y = 0; y < ny; y++) { double yc = y + .5; int n = 0;
    for (int k = 0; k < ne; k++) { double a = e[4*k], b = e[4*k+2]; if ((a <= yc) != (b <= yc)) c[n++] = e[4*k+1] + (yc - a) / (b - a) * (e[4*k+3] - e[4*k+1]); }
    for (int i = 1; i < n; i++) { double t = c[i]; int j = i; while (j && c[j-1] > t) { c[j] = c[j-1]; j--; } c[j] = t; }
    for (int i = 0; i + 1 < n; i += 2) { int z0 = (int)ceil(c[i] - .5), z1 = (int)ceil(c[i+1] - .5); if (z0 < 0) z0 = 0; if (z1 > nz) z1 = nz;
      for (int x = xa; x < xb; x++) for (int z = z0; z < z1; z++) g[ID(x,y,z)] = v; } }
  free(c); }
// straight rain along (dx,dy,-1) cells a layer: rained |= bit for every air cell a drop reaches from the open top or the open -y / +y / x sides
void rain(const int16_t *g, uint8_t *r, int nx, int ny, int nz, double dx, double dy, int zlo, int zhi) {   // zlo, zhi: the open -y and +y sides are weather above these layers, cut roof below
  uint8_t *a = malloc((size_t)nx * ny), *b = malloc((size_t)nx * ny); int sub = (int)ceil(fmax(1, fmax(fabs(dx), fabs(dy)))); double ox = 0, oy = 0; int px = 0, py = 0; memset(a, 1, (size_t)nx * ny);
  for (int z = nz - 1; z >= 0; z--) for (int s = 0; s < sub; s++) {
    ox += dx / sub; oy += dy / sub; int sx = (int)lround(ox) - px, sy = (int)lround(oy) - py; px += sx; py += sy;
    for (int x = 0; x < nx; x++) for (int y = 0; y < ny; y++) { int u = x - sx, w = y - sy; int open = (u < 0 || u >= nx) ? 0 : (w < 0 || w >= ny) ? (w < 0 ? dy > 0 && z >= zlo : dy < 0 && z >= zhi) : a[(size_t)u*ny+w];   // the x sides are cuts through the roof, not weather
      if (u < 0 || u >= nx) open = w < 0 ? dy > 0 && z >= zlo : w >= ny ? dy < 0 && z >= zhi : a[(size_t)(u < 0 ? 0 : nx-1)*ny + w];
      int air = g[ID(x,y,z)] == 0; b[(size_t)x*ny+y] = open && air; if (open && air) r[ID(x,y,z)] = 1; }
    uint8_t *t = a; a = b; b = t; }
  free(a); free(b); }
// spill level: the lowest crest water at a cell must top to run off outside (bucket priority flood by z)
void spill(const int16_t *g, const uint8_t *out, int16_t *D, int nx, int ny, int nz) {
  int64_t N = (int64_t)nx*ny*nz, *head = malloc(sizeof(int64_t) * nz); int32_t *next = malloc(sizeof(int32_t) * N); for (int z = 0; z < nz; z++) head[z] = -1;
  for (int64_t i = 0; i < N; i++) D[i] = 32000;
  for (int64_t i = 0; i < N; i++) if (out[i] && !g[i]) { int z = i % nz; D[i] = z; next[i] = (int32_t)head[z]; head[z] = i; }
  int64_t st[6] = {(int64_t)ny*nz, -(int64_t)ny*nz, nz, -nz, 1, -1};
  for (int l = 0; l < nz; ) { int64_t i = head[l]; if (i < 0) { l++; continue; } head[l] = next[i]; int z = i % nz, y = (i / nz) % ny, x = i / nz / ny;
    for (int k = 0; k < 6; k++) { if ((k==0&&x==nx-1)||(k==1&&x==0)||(k==2&&y==ny-1)||(k==3&&y==0)||(k==4&&z==nz-1)||(k==5&&z==0)) continue; int64_t j = i + st[k]; if (g[j] || D[j] != 32000) continue; int zz = j % nz, d = zz > l ? zz : l; D[j] = d; next[j] = (int32_t)head[d]; head[d] = j; } }
  free(head); free(next); }
// S: level steps from a wet surface cell to the nearest place where the water drops off it (255: none within 254)
void falls(const int16_t *g, uint8_t *S, int nx, int ny, int nz) {
  int64_t N = (int64_t)nx*ny*nz, cap = N / 8 + 1000, n = 0, a = 0; int32_t *q = malloc(4 * cap); int64_t st[4] = {(int64_t)ny*nz, -(int64_t)ny*nz, nz, -nz}; memset(S, 255, N);
  for (int64_t i = 0; i < N; i++) { int z = i % nz; if (!g[i] && (z == 0 || !g[i-1])) S[i] = 0; }
  #define SUP(j) (!g[j] && S[j] == 255)
  for (int pass = 0; pass < 2; pass++) { int64_t m = pass ? n : 0; for (int64_t i = pass ? a : 0; i < (pass ? n : N); i++) { int64_t c = pass ? q[i] : i; if (pass ? S[c] >= 254 : S[c] != 0) continue; int y = (c / nz) % ny, x = c / nz / ny;
      for (int k = 0; k < 4; k++) { if ((k==0&&x==nx-1)||(k==1&&x==0)||(k==2&&y==ny-1)||(k==3&&y==0)) continue; int64_t j = c + st[k]; if (SUP(j) && n < cap) { S[j] = S[c] + 1; q[n++] = (int32_t)j; } } } (void)m; }
  free(q); }
// Least head (1/16 cell) the wind must supply in all for water to reach each cell: one pressure difference across the whole joint, spent once.
// Down: free. Up: 16 a cell, free inside a pool (z < D, the level at which it would run off outside). Level: free in a pool or towards the nearest
// drop; `cost` across a draining surface; 4 x cost through open air. Dial's shortest path. Returns the nearest target's cell or -1.
int64_t least(const int16_t *g, const uint8_t *src, const int16_t *D, const uint8_t *S, const uint8_t *tgt, int16_t *A, int32_t *par, int nx, int ny, int nz, int amax, int cost, int ends) {
  int64_t N = (int64_t)nx*ny*nz, st[6] = {(int64_t)ny*nz, -(int64_t)ny*nz, nz, -nz, 1, -1}; enum { K = 32 }; int32_t *q[K]; int64_t n[K] = {0}, c[K], left = 0, hit = -1;
  for (int k = 0; k < K; k++) q[k] = malloc(4 * (c[k] = 1 << 16));
  #define PUT(a, j) do { int k_ = (a) % K; if (n[k_] == c[k_]) q[k_] = realloc(q[k_], 4 * (c[k_] *= 2)); q[k_][n[k_]++] = (int32_t)(j); left++; } while (0)
  for (int64_t i = 0; i < N; i++) { A[i] = 32767; if (par) par[i] = -1; if (src[i] && !g[i]) A[i] = 0; }
  for (int64_t i = 0; i < N; i++) if (A[i] == 0) { int z = i % nz, y = (i / nz) % ny, x = i / nz / ny, e = 0;      // only the skin of the rained region
      int64_t v[6] = {x < nx-1 ? i+st[0] : -1, x ? i+st[1] : -1, y < ny-1 ? i+st[2] : -1, y ? i+st[3] : -1, z < nz-1 ? i+1 : -1, z ? i-1 : -1}; for (int k = 0; k < 6; k++) if (v[k] >= 0 && !g[v[k]] && A[v[k]]) e = 1; if (e || tgt[i]) PUT(0, i); }
  for (int a = 0; left && a <= amax && hit < 0; a++) { int b = a % K; while (n[b]) { int64_t i = q[b][--n[b]]; left--; if (A[i] != a) continue; if (tgt[i]) { hit = i; break; }
      int z = i % nz, y = (i / nz) % ny, x = i / nz / ny; if (ends && (y == 0 || (ends > 1 && y == ny-1))) continue; int pool = D[i] > z, air = !pool && S[i] == 0;
      for (int k = 0; k < 6; k++) { if ((k==0&&x==nx-1)||(k==1&&x==0)||(k==2&&y==ny-1)||(k==3&&y==0)||(k==4&&z==nz-1)||(k==5&&z==0)) continue; int64_t j = i + st[k]; if (g[j]) continue;
        int w = k == 5 ? 0 : k == 4 ? (D[i] > z + 1 ? 0 : 16) : pool ? 0 : air ? 4 * cost : (S[i] != 255 && S[j] < S[i] ? 0 : cost); if (a + w < A[j]) { A[j] = a + w; if (par) par[j] = (int32_t)i; PUT(a + w, j); } } } }
  for (int k = 0; k < K; k++) free(q[k]); return hit; }
