// Water film in the slit between two lapped slabs, seen in section: x runs up the slit from its mouth (x = 0) to the head of the lower slab (x = L); the last cells before the mouth stand for the open slab below.
// Compiled by rain.py (gcc). out: past the head of the slab, back out of the mouth, fed (m2), how far up the film got (m), water lost where it filled the slit, thickest film (m).
// The air is driven through by dp(t): one speed at a time from the losses along the slit, faster where the film is thick. q = h^2 tau / 2 mu + h^3 / 3 mu (-dp/dx - rho g sin - rho g cos dh/dx), no faster than rough turbulent flow.
#include <math.h>
#include <stdlib.h>
#include <string.h>
void lap(int n, int no, double dx, double T, int nt, const double *dp, double H, double Kin, double Kout, double gs, double gc, double feed, double mu, double fi0, double *out) {
  double rho = 1000, ra = 1.29, t = 0, *h = calloc(n, 8), *q = calloc(n + 1, 8), *u = calloc(n, 8), *g = calloc(n, 8); memset(out, 0, 6 * 8); double hm = 0;
  while (t < T) { double P = dp[(int)fmin(nt - 1, t / T * nt)], sg = P < 0 ? -1 : 1, R = 0; P = fabs(P);
    int a = sg > 0 ? no : n - 1, z = sg > 0 ? n - 1 : no; double w = fmax(H - h[a], .05 * H), we = fmax(H - h[z], .05 * H); R = Kin / (w * w) + Kout / (we * we);
    for (int i = no; i < n; i++) { double G = fmax(H - h[i], .05 * H); R += .046 * dx / (2 * G) / (G * G); } double Q = sqrt(2 * P / ra / R), um = 1e-6;
    for (int i = 0; i < n; i++) { double G = fmax(H - h[i], .05 * H); u[i] = i < no ? 0 : sg * Q / G; g[i] = i < no ? 0 : sg * .046 / (2 * G) * .5 * ra * u[i] * u[i]; }      // Pa/m lost along the slit
    for (int i = 0; i <= n; i++) { double hl = i ? h[i-1] : 0, hr = i < n ? h[i] : 0, ue = i == 0 ? u[0] : i == n ? u[n-1] : .5 * (u[i-1] + u[i]), dph = i == 0 ? g[0] : i == n ? g[n-1] : .5 * (g[i-1] + g[i]);
      double dh = i && i < n ? (hr - hl) / dx : 0;
      double drv = dph - rho * gs - rho * gc * dh, m = 0, v = 0;
      for (int k = 0; k < 2; k++) { m = k ? hr : hl; double tau = (ue < 0 ? -1 : 1) * fi0 * (1 + 300 * m / (2 * H)) * .5 * ra * ue * ue; v = m * tau / (2 * mu) + m * m * drv / (3 * mu); double vt = sqrt(8 * m * fabs(1.5 * tau / fmax(m, 1e-6) + drv) / rho / .03); if (fabs(v) > vt) v = v > 0 ? vt : -vt; if ((k == 0 && v > 0) || (k == 1 && v < 0)) break; if (k == 0) continue; v = 0; }
      q[i] = v * m; if (fabs(v) > um) um = fabs(v); }
    double hx = 0; for (int i = 0; i < n; i++) if (h[i] > hx) hx = h[i]; double dt = fmin(.3 * dx / (1.5 * um), .2 * dx * dx * 3 * mu / (rho * gc * hx * hx * hx + 1e-12)); if (dt > .01) dt = .01; if (dt > T - t) dt = T - t + 1e-12;
    if (q[n] < 0) q[n] = 0; if (q[0] > 0) q[0] = 0;
    for (int i = 0; i < n; i++) { h[i] += dt * (q[i] - q[i+1]) / dx; if (i >= no - 8 && i < no) h[i] += dt * feed / (8 * dx); if (h[i] < 0) h[i] = 0; if (h[i] > .95 * H) { out[4] += (h[i] - .95 * H) * dx; h[i] = .95 * H; } }
    out[0] += q[n] * dt; out[1] -= q[0] * dt; out[2] += feed * dt; int far = 0; for (int i = no; i < n; i++) if (h[i] > 2e-5) far = i - no + 1; if (far * dx > out[3]) out[3] = far * dx; if (hx > hm) hm = hx; t += dt; }
  out[5] = hm; free(h); free(q); free(u); free(g); }
