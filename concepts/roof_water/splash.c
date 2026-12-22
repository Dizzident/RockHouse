// Thin water film on a plane under gravity and wind (depth-averaged, laminar), finite volume, upwind. x across the joint (wind +x), s down the slope.
// P < 0: closed at the far side (a tray).
// q_x = h^2 tau/2mu + h^3/3mu (P - rho gn dh/dx),  q_s = h^3/3mu rho gs (- rho gn dh/ds).  gn < 0: hanging film, which drips at the Rayleigh-Taylor rate.
#include <math.h>
#include <stdlib.h>
#include <string.h>
double film(double *h, const double *src, const unsigned char *sink, int nx, int ns, double dx, double T, double gs, double gn, double ua, double H, double P, double tau0, double mu, double gam, double *out) {
  // out: [0] past x = L, [1] into the sink strip, [2] off the foot, [3] dripped, [4] supplied   (m3, over the last half of T)
  double *fx = calloc((nx+1)*ns, 8), *fs = calloc(nx*(ns+1), 8), t = 0, rho = 1000, *w = calloc(nx*ns, 8); memset(out, 0, 5 * 8);
  while (t < T) { double um = 1e-9;
    #define A(i,j) h[(i)*ns+(j)]
    for (int i = 0; i <= nx; i++) for (int j = 0; j < ns; j++) { double a = i ? A(i-1,j) : 0, b = i < nx ? A(i,j) : 0, m = i ? a : b, g = (i && i < nx) ? (b - a) / dx : 0, tau;
        if (tau0 >= 0) tau = tau0; else { double fi = .005 * (1 + 300 * m / (2 * H)); tau = fi * .5 * 1.29 * ua * ua; }
        double drv = (P > 0 ? P : 0) - (gn > 0 ? rho * gn * g : 0), v = m * tau / (2 * mu) + m * m * drv / (3 * mu); if (v < 0) { m = b; v = i < nx ? m * tau / (2 * mu) + m * m * drv / (3 * mu) : 0; if (v > 0) v = 0; }
        if (i == 0 || (i == nx && P < 0)) v = 0; fx[i*ns+j] = v * m; if (fabs(v) > um) um = fabs(v); if (gn > 0 && P <= 0) { double D = rho * gn * m * m * m / (3 * mu) / dx * 2; if (D > um) um = D; } }
    for (int i = 0; i < nx; i++) for (int j = 0; j <= ns; j++) { double m = j ? A(i,j-1) : 0, v = m * m * rho * gs / (3 * mu); fs[i*(ns+1)+j] = v * m; if (1.5 * v > um) um = 1.5 * v; }
    double dt = .3 * dx / um; if (dt > .25) dt = .25; if (dt > T - t) dt = T - t + 1e-12; int rec = t > T / 2;
    for (int i = 0; i < nx; i++) for (int j = 0; j < ns; j++) { double q = (fx[i*ns+j] - fx[(i+1)*ns+j] + fs[i*(ns+1)+j] - fs[i*(ns+1)+j+1]) / dx + src[i*ns+j]; double n = A(i,j) + dt * q; if (n < 0) n = 0;
        if (rec) out[4] += src[i*ns+j] * dt * dx * dx;
        if (gn < 0) { double r = pow(rho * gn, 2) * n * n * n / (12 * mu * gam), d = n * (1 - exp(-r * dt)); n -= d; if (rec) out[3] += d * dx * dx; }
        if (sink && sink[i*ns+j]) { if (rec) out[1] += n * dx * dx; n = 0; } A(i,j) = n; }
    if (rec) { for (int j = 0; j < ns; j++) out[0] += fx[nx*ns+j] * dx * dt; for (int i = 0; i < nx; i++) out[2] += fs[i*(ns+1)+ns] * dx * dt; }
    t += dt; }
  free(fx); free(fs); free(w); return t; }
