"""v3 study: heat and water in the hill. `python concepts/v3/hill.py heat|edge|water`
heat: steady heat flow through the whole cross-section (vaults, walls, hill, rock), 2-D finite volumes: loss per degree and the coldest inside surface.  edge: the same along the house, where the warm vault ends at the glass and the cold porch begins.
water: what the hill keeps out, layer by layer, whole and spoiled. Handbook values, marked ASSUMED where no source is given."""
import math, sys
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
from row import Section
from plan import BEST
F = .3048
K = dict(soil=1.6, rubble=1.0, flags=2.8, clay=1.3, light=.14, heavy=1.6, stone=3.5, flank=2.0, rock=2.8, floor=3.5, cg=.045, glass=.8 * .07 / (1 - .8 * .17), granite=2.8, wood=.13)          # W/mK, damp; dolostone 3-5 (v2's sandstone 2.3); light: expanded clay 0.10-0.12 dry (Leca data sheet), damp ASSUMED
LAY = dict(soil=1.0, rubble=.6, flags=.45, clay=.25)                                                            # ft, from the top: the same 2.3 ft and the same weight as row.py's three layers
TI, TO, RH = 21., -35., .40


def solve(k, T, d, hi=1 / .13, he=1 / .04):
    """k: W/mK of each cell, nan for air; T: temperature of the air cells. d: cell, m. Returns the temperatures and the heat out of the warm air, W per m."""
    n = np.arange(k.size).reshape(k.shape); air = np.isnan(k); I, J, V = [], [], []; b = np.zeros(k.size); dg = np.zeros(k.size); W = []
    for ax in (0, 1):
        a = tuple(slice(None, -1) if q == ax else slice(None) for q in (0, 1)); c = tuple(slice(1, None) if q == ax else slice(None) for q in (0, 1)); A, B, na, nb = k[a], k[c], n[a], n[c]; aa, ab = air[a], air[c]
        m = ~aa & ~ab; g = 1 / (.5 / A[m] + .5 / B[m]); I += [na[m], nb[m]]; J += [nb[m], na[m]]; V += [-g, -g]; np.add.at(dg, na[m], g); np.add.at(dg, nb[m], g)
        for m, s, o, ks, t in ((~aa & ab, na, nb, A, T[c]), (aa & ~ab, nb, na, B, T[a])):
            h = np.where(t[m] > 0, hi, he); g = 1 / (.5 / ks[m] + 1 / (h * d)); np.add.at(dg, s[m], g); np.add.at(b, s[m], g * t[m]); W.append((s[m], g, t[m]))
    dg[air.ravel()] = 1; b[air.ravel()] = T[air]; I += [n.ravel()]; J += [n.ravel()]; V += [dg]
    x = spsolve(coo_matrix((np.concatenate(V), (np.concatenate(I), np.concatenate(J))), (k.size,) * 2).tocsc(), b); q = sum((g * (t - x[s]))[t > 0].sum() for s, g, t in W)
    surf = np.concatenate([np.c_[s, t - (t - x[s]) * g / (hi * d)][t > 0] for s, g, t in W]); return x.reshape(k.shape), q, surf


def dew(t, rh): a = math.log(rh) + 17.62 * t / (243.12 + t); return 243.12 * a / (17.62 - a)


def layers(s, X, Z, zt, Kc):
    """Conductivity of the hill at X, Z (ft) under the top zt."""
    d = zt - Z; a = np.cumsum(list(LAY.values())); return np.select([d < a[0], d < a[1], d < a[2], d < a[3]], [Kc[n] for n in LAY], Kc["light"])


def heat(d=.05, wrap=2.5, to=TO, show=True, Kc=K):
    """wrap: ft of light fill round the outer legs, between the stone and the rock fill of the flank."""
    s = Section(**BEST); x = np.arange(d / 2, 34, d) / F; z = np.arange(-16, 8., d) / F + d / 2 / F; X, Z = np.meshgrid(x, z, indexing="ij"); k = np.full(X.shape, np.nan); T = np.full(X.shape, to); zt = s.ztop(X)
    hill = (Z < zt) & (Z > s.rock); R = s.R; r = [np.hypot(X - s.xc[i], Z - s.zc[i]) for i in (1, 2)]; lev = np.where(X < s.half[1] + s.T / 2, s.hs + s.haunch * (s.crown[1] + s.t - s.hs), s.hs + s.haunch * (s.crown[2] + s.t - s.hs))
    k[hill] = layers(s, X, Z, zt, Kc)[hill]; out = X > s.xc[2] + R * .55; k[hill & (X < s.xc[2]) & (Z < lev)] = Kc["heavy"]; k[hill & out & (r[1] > R + s.ta + wrap) & (zt - Z > sum(LAY.values()))] = Kc["flank"]
    w0, w1 = s.half[1], s.half[1] + s.T; stone = ((X > w0) & (X < w1) & (Z < s.hs + 1.2)) | ((r[0] < R + s.t) & (X < w0 + .6) & (Z > s.hs - .5)) | ((r[1] < R + s.t) & (X > w1 - .6) & (Z > s.hs - .5)) | ((X > s.xc[2] + R * .5) & (r[1] < R + np.where(Z < 7, s.ta, s.t)))
    k[stone & (Z > s.rock)] = Kc["stone"]; room = (Z > 0) & (((r[0] < R) & (X < w0)) | ((X < w0) & (Z < s.hs)) | ((X > w1) & (r[1] < R) & (X < s.xc[2])) | ((X > w1) & (Z < s.hs) & (X < s.xc[2])) | ((X >= s.xc[2]) & (r[1] < R)))
    under = (Z <= 0) & (Z > s.rock) & (r[1] < R) & (X > w1) | (Z <= 0) & (Z > s.rock) & (X < w0); k[under] = np.where(Z[under] > -5 / 12, Kc["floor"], np.where(Z[under] > -21 / 12, Kc["light"], Kc["rubble"])); k[Z <= s.rock] = Kc["rock"]; T[room] = TI; k[room] = np.nan
    t, q, surf = solve(k, T, d); i, j = np.unravel_index(surf[:, 0].astype(int), k.shape); o = np.argmin(surf[:, 1]); G = 2 * q / (TI - to)
    if show: print(f"cross-section, {to} C outside: {G:.1f} W/K per m of house (with the ground), {G * 51.75 * F:.0f} W/K for the house; coldest inside surface {surf[o, 1]:.1f} C at x {x[i[o]]:.0f}, z {z[j[o]]:.1f} ft (dew point {dew(TI, RH):.1f}); back of the vaults {np.nanmin(np.where(stone & (Z > s.hs + 1), t, np.nan)):.1f} C at the coldest")
    return G, t, X, Z, k


def edge(d=.02, to=TO, strip=.6, fill=4.0, lip=.35, xvault=True):
    """Along the house at a crown: y inwards from the end of the warm vault (0). The cold porch ring lies beyond a joint `strip` ft wide filled with cellular glass; the glass stands `lip` ft inside the end."""
    s = Section(**BEST); y = np.arange(-6.1, 12, d / F) + d / 2 / F; z = np.arange(-6, s.t + fill + .01, d / F) + d / 2 / F; Y, Z = np.meshgrid(y, z, indexing="ij"); k = np.full(Y.shape, np.nan); T = np.full(Y.shape, to); top = s.t + fill                # z over the soffit
    hill = (Z >= s.t) & (Y > -5.1 + 1.5); k[hill] = layers(s, Y, Z, top, K)[hill]; k[(Y > -5.1) & (Y < -strip) & (Z >= 0) & (Z < s.t)] = K["granite"]; k[(Y > -5.1) & (Y < -5.1 + 2) & (Z >= s.t)] = K["granite"]; k[(Y >= -strip) & (Y < 0) & (Z >= 0) & (Z < s.t + 1.)] = K["cg"]
    k[(Y >= 0) & (Z >= 0) & (Z < s.t)] = K["stone"]; gl = (Z < 0) & (Y > lip) & (Y < lip + .23); k[gl] = K["glass"]; k[(Z < 0) & (Z > -.35) & (Y > lip) & (Y < lip + .23)] = K["wood"]; T[(Z < 0) & (Y > lip + .23)] = TI
    t, q, surf = solve(k, T, d); i, j = np.unravel_index(surf[:, 0].astype(int), k.shape); st = Z[i, j] > 0; o = np.argmin(np.where(st, surf[:, 1], 99)); return dict(coldest_stone=round(float(surf[o, 1]), 1), at_in=round(float((Y[i[o], j[o]] - lip - .23) * 12), 1), W_per_m=round(q, 1)), t, Y, Z, k


def water():
    s = Section(**BEST); L = 51.75 + 2 * (4.5 + .6); W = L * F; run = (s.xk[1]) * F; A = 2 * run * W; i = s.slope; hr = LAY["rubble"] * F; hc = LAY["clay"] * F; print(f"top of the hill {A:.0f} m2, water runs {run:.1f} m from the ridge to the edge at 1 in {1 / i:.0f}")
    n, D = .4, .075; m = n * D / (6 * (1 - n) * 1.25); v = n * 5.243 * math.sqrt(m) * i ** .54                                                                      # Wilkins (1956) for flow through rock fill
    for nm, mmh in (("code day, 110 mm in 24 h", 110 / 24), ("10,000-year hour, 100 mm/h, all of it soaking in", 100), ("cloudburst 200 mm/h, all of it soaking in", 200)): q = mmh / 3.6e6 * run; print(f"  rubble over the flags, {nm}: {q / v * 1000:.1f} mm deep at the edge of {hr * 1000:.0f}; a 12 in lap stands {i * 305:.0f} mm")
    for nm, ks in (("clean", v / i), ("half silted, k 0.01 m/s", .01), ("silted to sand, k 0.001 m/s", .001)): c = ks * i * hr / run; print(f"  drain {nm}: carries {c * 3.6e6:.1f} mm/h over the whole top before it stands full")
    for nm, k, days, head in (("as built, k 1e-9, water 2 in deep 30 days a year", 1e-9, 30, .05), ("ten times leakier, drain silted, soaked 120 days a year", 1e-8, 120, .5), ):
        p = k * (head + hc) / hc * days * 86400; print(f"  through the clay and the flags, {nm}: {p * 1000:.0f} mm a year, {p * A:.1f} m3, {p * A / days * 1000:.0f} L a wet day for the whole hill")
    print(f"  measured under compacted-clay covers left to roots and frost in wet climates (US EPA test covers): to about 200 mm a year: {.2 * A:.0f} m3 a year, {.2 * A / 3.15e7 * 1000 * 1000:.1f} mL a second into two valleys")
    a, fall = .15, .01; Q = 1 / .02 * (a * a) * (a * a / (4 * a)) ** (2 / 3) * math.sqrt(fall); print(f"  one valley channel 6 x 6 in at 1 in 100 carries {Q * 1000:.1f} L/s")
    zs = s.hs + s.t * math.cos(s.th[1]); print(f"  valley floor {zs:.1f} ft over the floor; crowns of the wings {s.crown[0] + s.t:.1f}")
    kr = 1e-9; Av = 2 * 2 * 6.5 * 51.75 * F * F; print(f"  all four outlets blocked and the valleys full to 6 ft: through 40 mm of lime render (k 1e-9 m/s, ASSUMED) {kr * (1.8 / 2 + .04) / .04 * Av * 86400 * 1000:.0f} L a day over {Av:.0f} m2: it would show inside, and nothing would fall")


if __name__ == "__main__":
    for a in sys.argv[1:] or ["heat", "edge", "water"]:
        if a == "heat":
            for w in (0., 1.5, 2.5, 4.): print(f"light fill {w} ft round the legs:", end=" "); heat(wrap=w)
        elif a == "edge":
            for kw in ({}, dict(lip=0.), dict(lip=-.25), dict(lip=-.4), dict(lip=-.4, strip=.75), dict(lip=-.3, strip=.6, to=-30.)): print(kw, edge(**kw)[0])
        else: water()
