"""v3 house: heat where a bare inner stone wall runs through the lining into the cold outer stone, on a flat section, steady. python concepts/v3_house/heat.py
The section is the same at a facade (seen from above) and along the roof (seen along the house): cold leaf, drained gap, lining, room; the inner wall stands in the middle of it, half of it modelled.
wrap: m of lining carried along both faces of the inner wall (an oak or plaster reveal beside the windows). Values of params.yaml: granite 2.8, sandstone 2.3 W/mK, Rsi 0.13, Rse 0.04."""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
W = .36                                                          # m, thickness of the inner wall


def dew(t, rh): g = np.log(rh) + 17.62 * t / (243.12 + t); return 243.12 * g / (17.62 - g)


def section(wrap=.75, leaf=.36, ins=.2, wall=True, ks=2.3, to=-26., ti=21., d=.02, half=1.4, deep=3.2, wt=.08, brk=0., rse=.04, top=None, thaw=()):
    """W/m of joint, both faces, and the coldest inside surface. rse: resistance outside, more under snow; top: a list to fill with (x, C, W/m2) along the outer face; thaw: its cells held at 0 C, where snow melts. brk: m of the wall's thickness line cut by cellular glass (not used: nothing that carries may be foam)."""
    x = np.arange(d / 2, half, d); y = np.arange(d / 2, deep, d); X, Y = np.meshgrid(x, y, indexing="ij"); k = np.full(X.shape, np.nan); y0 = leaf + .025; y1 = y0 + ins + .03; inn = X < W / 2
    k[Y < leaf] = 2.8; k[(Y >= leaf) & (Y < y0)] = .025 / .13; k[(Y >= y0) & (Y < y0 + ins)] = .04; k[(Y >= y0 + ins) & (Y < y1)] = .20; k[~inn & (X < W / 2 + wt) & (Y >= y1) & (Y < y1 + wrap)] = .04
    if wall: k[inn & (Y >= leaf)] = ks; k[inn & (Y < leaf)] = 2.8
    else: k[inn] = np.nan if False else k[-1][None, :].repeat(inn.any(1).sum(), 0)[inn[inn.any(1)]] if False else k[inn]; k[X < W / 2 + wt] = np.broadcast_to(k[-1], X.shape)[X < W / 2 + wt]
    room = np.isnan(k); n = np.full(X.shape, -1); n[~room] = np.arange((~room).sum()); I, J, V, B = [], [], [], np.zeros((~room).sum()); S = []
    def link(a, b, g): I.extend([a, a]); J.extend([a, b]); V.extend([g, -g])
    N, Mx = X.shape
    for i in range(N):
        for j in range(Mx):
            if room[i, j]: continue
            a = n[i, j]
            if j == 0: hot = i in thaw; g = d / ((1e-3 if hot else rse) + d / 2 / k[i, j]); e = 0. if hot else to; I.append(a); J.append(a); V.append(g); B[a] += g * e; top is None or top.append((i, a, g, e))
            for u, v in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                p, q = i + u, j + v
                if not (0 <= p < N and 0 <= q < Mx): continue
                if room[p, q]: g = d / (.13 + d / 2 / k[i, j]); I.append(a); J.append(a); V.append(g); B[a] += g * ti; S.append((a, g, i, j))
                else: link(a, n[p, q], 1 / (1 / (2 * k[i, j]) + 1 / (2 * k[p, q])))
    t = spsolve(coo_matrix((V, (I, J)), shape=(len(B), len(B))).tocsr(), B); top is None or top.__setitem__(slice(None), [(x[i], t[a], g * (t[a] - e) / d) for i, a, g, e in top]); q = sum(g * (ti - t[a]) for a, g, *_ in S); ts = [(ti - g * (ti - t[a]) / d * .13, y[j], x[i]) for a, g, i, j in S]; return 2 * q, min(ts)


if __name__ == "__main__":
    for nm, kw in (("facade, lining 200 mm", dict(leaf=.36, ins=.20)), ("roof, slab 229 mm, lining 280 mm", dict(leaf=.229, ins=.28))):
        base, _ = section(wall=False, wrap=0, **kw)
        for ks in (2.3, 3.5):
            for wrap in (0., .3, .6, .75, 1.):
                q, (tm, ym, xm) = section(wrap=wrap, ks=ks, **kw); _, (ta, *_) = section(wrap=wrap, ks=ks, to=-9., **kw); print(f"{nm}, sandstone {ks} W/mK, lining {wrap:.2f} m along the wall: adds {(q - base) / 47:.2f} W/K per m; coldest inside {tm:.1f} C at -26 outside, {ta:.1f} C at -9 (dew point at 21 C: 35% {dew(21, .35):.1f}, 40% {dew(21, .4):.1f})")
