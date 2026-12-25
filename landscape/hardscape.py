"""driveway.glb (setts + edging), walls.glb (gate piers, dry-stone walls, steps, bench), path.glb (flagstones to the lake). UV0 is in metres."""
import numpy as np
from scipy.spatial import ConvexHull
from world import *
from glb import Mesh, write, FT

rng = np.random.default_rng(3); UP = np.array([0, 0, 1.])


def boxuv(v, n, off): a = np.abs(n).argmax(1); u = np.where(a == 0, v[:, 1], v[:, 0]); w = np.where(a == 2, -v[:, 1], -v[:, 2]); return np.c_[u, w] * FT + off


def emit(M, mat, v, f, ao=1., shade=None):
    """Flat-shaded stone; vertex colour R = random per stone, G = 0, B = AO."""
    p = v[f].reshape(-1, 3); n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9); n = np.repeat(n, 3, 0); M.add(mat, p, n, boxuv(p, n, rng.random(2) * 4), (rng.random(), 0, ao, 1), np.arange(len(p)).reshape(-1, 3))


def hull(p): h = ConvexHull(p, qhull_options="QJ"); f = h.simplices.copy(); c = p.mean(0); n = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]]); s = ((p[f[:, 0]] - c) * n).sum(1) < 0; f[s] = f[s][:, ::-1]; return f


def stone(M, mat, c, size, yaw, n=15, pw=.34, tilt=.05, ao=1.):
    """Rough quarried stone: a box with every corner knocked off unevenly."""
    c8 = np.array([[i & 1, i >> 1 & 1, i >> 2 & 1] for i in range(8)]) * 2. - 1; d = np.concatenate([c8 * rng.uniform(.80, 1.02, (8, 3)), c8 * rng.uniform(.80, 1.02, (8, 3))]); ax = rng.integers(0, 3, 8); d[range(8), ax] *= rng.uniform(.55, .85, 8); d[range(8, 16), (ax + 1) % 3] *= rng.uniform(.55, .85, 8); v = d * np.asarray(size) / 2; a, b = rng.normal(0, tilt, 2); v[:, 2] += a * v[:, 0] + b * v[:, 1]
    cs, sn = np.cos(yaw), np.sin(yaw); v = np.c_[v[:, 0] * cs - v[:, 1] * sn, v[:, 0] * sn + v[:, 1] * cs, v[:, 2]] + c; emit(M, mat, v, hull(v), ao)


def block(M, mat, lo, hi, ch=.05, jit=.012, yaw=0., at=(0, 0, 0)):
    """Dressed block with chamfered, slightly uneven arrises."""
    lo, hi = np.asarray(lo, float), np.asarray(hi, float); P = []
    for i in range(8):
        s = np.array([i & 1, i >> 1 & 1, i >> 2 & 1]); q = np.where(s, hi, lo)
        for k in range(3): w = np.where(s, -1, 1) * ch; w[k] = 0; P.append(q + w)
    v = np.array(P) + rng.normal(0, jit, (24, 3)); f = hull(v); cs, sn = np.cos(yaw), np.sin(yaw); v = np.c_[v[:, 0] * cs - v[:, 1] * sn, v[:, 0] * sn + v[:, 1] * cs, v[:, 2]] + at; emit(M, mat, v, f)


def strip(M, L, i0, i1, nu=8, zlift=0., crown=.09):
    p, n, z, s, hw = (L[k][i0:i1:2] for k in ("p", "n", "z", "s", "hw")); t = np.linspace(-1, 1, nu + 1); V = (p[:, None] - n[:, None] * (hw[:, None] * t)[..., None]); Z = z[:, None] + zlift + crown * (1 - t ** 2) - crown; V = np.dstack([V, Z]); m = len(p)
    gz = np.gradient(z, s); T = np.c_[-n[:, 1] * -1, n[:, 0] * -1]; T = np.c_[n[:, 1], -n[:, 0]]; nm = np.c_[-T * gz[:, None], np.ones(m)][:, None] + np.dstack([(-n[:, None] * (2 * crown * t / hw[:, None])[..., None]), np.zeros((m, nu + 1))]); uv = np.dstack([hw[:, None] * t * FT, np.broadcast_to(-s[:, None] * FT, (m, nu + 1))])
    a = (np.arange(m - 1)[:, None] * (nu + 1) + np.arange(nu)).ravel(); f = np.concatenate([np.c_[a, a + nu + 2, a + 1], np.c_[a, a + nu + 1, a + nu + 2]]); V = V.reshape(-1, 3); q = np.cross(V[f[:, 1]] - V[f[:, 0]], V[f[:, 2]] - V[f[:, 0]])[:, 2]; f[q < 0] = f[q < 0][:, ::-1]; M.add("setts", V, nm.reshape(-1, 3), uv.reshape(-1, 2), (.5, 0, 1, 1), f)


def edging(M, pts, zs, skip):
    """Low dry-stone kerb along a polyline."""
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(pts, axis=0).T))]; a = 0.
    while a < s[-1]:
        l = rng.uniform(.7, 1.5); q = np.array([np.interp(a + l / 2, s, pts[:, k]) for k in (0, 1)]); z = np.interp(a + l / 2, s, zs); r = np.array([np.interp(min(a + l, s[-1]), s, pts[:, k]) for k in (0, 1)]) - [np.interp(a, s, pts[:, k]) for k in (0, 1)]
        if not skip(q): h = rng.uniform(.6, .95); stone(M, "stone", (*q, z + rng.uniform(.2, .34) - h / 2), (l * 1.04, rng.uniform(.5, .75), h), np.arctan2(r[1], r[0]), 13)
        a += l


def driveway():
    M = Mesh(); d = np.hypot(*(DRIVE["p"] - RING_C).T); i1 = int(np.argmax(d < RING_R + RING_W / 2 - 1.5)) + 2; strip(M, DRIVE, 4, i1); strip(M, SPUR, 0, len(SPUR["s"]))
    n = 120; th = np.linspace(0, 2 * np.pi, n + 1); t = np.linspace(-1, 1, 9); R = RING_R + t * RING_W / 2; C, S = np.cos(th)[:, None], np.sin(th)[:, None]; V = np.dstack([RING_C[0] + R * C, RING_C[1] + R * S, np.broadcast_to(GRADE - .09 * t ** 2, (n + 1, 9))]); uv = np.dstack([np.broadcast_to(t * RING_W / 2 * FT, (n + 1, 9)), np.broadcast_to(-th[:, None] * RING_R * FT, (n + 1, 9))])
    a = (np.arange(n)[:, None] * 9 + np.arange(8)).ravel(); f = np.concatenate([np.c_[a, a + 1, a + 10], np.c_[a, a + 10, a + 9]]); nm = np.dstack([C * .026 * t, S * .026 * t, np.ones((n + 1, 9))]); M.add("setts", V.reshape(-1, 3), nm.reshape(-1, 3), uv.reshape(-1, 2), (.5, 0, 1, 1), f)
    ap = lambda q: rect_dist(WALK, *q) < .6 or rect_dist(APRON, *q) < .5 or drive_edge(np.array([q[0]]), np.array([q[1]]))[0] < -.05
    for L, a, b in ((DRIVE, 16, i1 + 8), (SPUR, 0, len(SPUR["s"]))):
        for s in (-1, 1): edging(M, L["p"][a:b] + s * L["n"][a:b] * (L["hw"][a:b, None] + .3), L["z"][a:b], ap)
    for r in (-1, 1): q = RING_C + (RING_R + r * (RING_W / 2 + .3)) * np.c_[np.cos(th), np.sin(th)]; edging(M, q, np.full(n + 1, GRADE), ap)
    return M


def wall(M, pts, h, t=1.5, cap=True):
    """Dry-stone wall: staggered courses, then flat cap stones. Follows the ground."""
    pts = np.asarray(pts, float); s = np.r_[0, np.cumsum(np.hypot(*np.diff(pts, axis=0).T))]; at = lambda a: np.array([np.interp(a, s, pts[:, k]) for k in (0, 1)]); zg = lambda q: float(height(np.array([q[0]]), np.array([q[1]]))[0]); z = -.5; c = 0
    while z < h - (.3 if cap else 0):
        ch = rng.uniform(.42, .72); a = rng.uniform(-.4, 0)
        while a < s[-1]:
            l = rng.uniform(.8, 2.1) * (1.2 if c == 0 else 1); m = min(max(a + l / 2, 0), s[-1]); q = at(m); r = at(min(m + .5, s[-1])) - at(max(m - .5, 0)); stone(M, "stone", (*q, zg(q) + z + ch / 2), (l * 1.05, t * rng.uniform(.92, 1.1), ch * 1.12), np.arctan2(r[1], r[0]), 16, ao=.8 if z < .3 else 1); a += l
        z += ch; c += 1
    a = 0.
    while cap and a < s[-1]: l = rng.uniform(1.6, 2.8); m = min(a + l / 2, s[-1]); q = at(m); r = at(min(m + .5, s[-1])) - at(max(m - .5, 0)); stone(M, "stone", (*q, zg(q) + z + .12), (l * 1.02, t * 1.16, .34), np.arctan2(r[1], r[0]), 18, .25, .01); a += l


def gate(M):
    i = int(np.argmin(np.abs(DRIVE["p"][:, 1] - GATE_Y))); p, n = DRIVE["p"][i], DRIVE["n"][i]; yaw = np.arctan2(n[1], n[0]); out = []
    for s in (-1, 1):
        c = p + s * n * 9.6; z0 = float(height(*c[:, None])[0]) - .8; z = 0.; w = 1.75; k = 0
        while z < 7.6:
            h = rng.choice([.75, .95, 1.15]); j = rng.uniform(-.6, .6); g = .02; r = rng.uniform(-.05, .05, 4)
            if k % 2: block(M, "granite", (-w + r[0], -w + r[1], z + g), (j, w + r[2], z + h - g), .05, .014, yaw, (*c, z0)); block(M, "granite", (j + g, -w + r[3], z + g), (w + r[0], w + r[1], z + h - g), .05, .014, yaw, (*c, z0))
            else: block(M, "granite", (-w + r[0], -w + r[1], z + g), (w + r[2], j, z + h - g), .05, .014, yaw, (*c, z0)); block(M, "granite", (-w + r[3], j + g, z + g), (w + r[0], w + r[1], z + h - g), .05, .014, yaw, (*c, z0))
            z += h; k += 1
        block(M, "granite", (-w + .04, -w + .04, 0), (w - .04, w - .04, z), .02, .0, yaw, (*c, z0 - .02)); block(M, "granite", (-w - .3, -w - .3, z), (w + .3, w + .3, z + .62), .09, .01, yaw, (*c, z0)); block(M, "granite", (-w + .35, -w + .35, z + .6), (w - .35, w - .35, z + .95), .14, .01, yaw, (*c, z0)); T = np.array([n[1], -n[0]]); t = np.linspace(0, 1, 9)[:, None]; e = c + s * n * 1.9
        wall(M, e + s * n * 17 * t - T * -6 * t ** 2, 2.5, 1.7); out.append(c)
    return out


def steps(M):
    """Granite slabs wherever the path is steeper than 1 in 8; returns the stations that carry flagstones instead."""
    s, z, p, n = PATH["s"], PATH["z"], PATH["p"], PATH["n"]; g = np.abs(gaussian_filter1d(np.gradient(z, s), 2)); st = g > .125; i = 0; k = 0
    while i < len(s) - 1:
        if not st[i]: i += 1; continue
        j = i + 1
        while j < len(s) - 1 and abs(z[j] - z[i]) < .52 and st[j]: j += 1
        c = p[(i + j) // 2]; T = p[j] - p[i]; yaw = np.arctan2(T[1], T[0]); l = max(np.hypot(*T), 1.2); block(M, "granite", (-l / 2 - .35, -2.6 + rng.uniform(-.2, .1), -.62), (l / 2 + .1, 2.6 + rng.uniform(-.1, .2), 0), .05, .02, yaw, (*c, z[i] + .03)); k += 1; i = j
    return st, k


def flagstones(M, steep):
    s, z, p, n = PATH["s"], PATH["z"], PATH["p"], PATH["n"]; a = 1.2; k = 0
    while a < s[-1] - 1:
        l = rng.uniform(1.9, 3.0); i = min(int(a + l / 2), len(s) - 1)
        if not steep[i]:
            j = rng.uniform(-.5, .5) if rng.random() < .6 else None; spans = [(-2.05, 2.05)] if j is None else [(-2.1, j - .07), (j + .07, 2.1)]; T = np.array([n[i][1], -n[i][0]]); gz = np.interp(a + l, s, z) - np.interp(a, s, z)
            for x0, x1 in spans:
                m = rng.integers(6, 9); q = np.sort(rng.uniform(0, 6.283, m) * .35 + np.linspace(0, 6.283, m, endpoint=False) * .65 + rng.uniform(0, .6)); e = np.c_[np.cos(q), np.sin(q)]; e = np.sign(e) * np.abs(e) ** .55; e = e * [(l - .14) / 2, (x1 - x0) / 2] * rng.uniform(.9, 1.0, (m, 1)); c = p[i] + n[i] * (x0 + x1) / 2
                top = np.c_[c + e[:, :1] * .96 * T + e[:, 1:] * .96 * n[i], np.interp(a + l / 2 + e[:, 0], s, z) + .07 + rng.normal(0, .008, m)]; mid = np.c_[c + e[:, :1] * T + e[:, 1:] * n[i], top[:, 2] - .04]; bot = mid - [0, 0, .35]; v = np.concatenate([top, mid, bot]); r = np.arange(m); r1 = (r + 1) % m
                f = [(0, b, b + 1) for b in range(1, m - 1)] + [t for b, d in zip(r, r1) for t in ((b, b + m, d + m), (b, d + m, d), (b + m, b + 2 * m, d + 2 * m), (b + m, d + 2 * m, d + m))]; f = np.array(f); cc = v.mean(0); q_ = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); sg = ((v[f].mean(1) - cc) * q_).sum(1) < 0; f[sg] = f[sg][:, ::-1]; emit(M, "flagstone", v, f); k += 1
        a += l
    return k


def branch(M):
    """The drive to v3's front walk, off the west side of the forecourt: setts and kerbs. Made last, so that nothing else's random numbers move."""
    i0 = int(np.argmax(np.hypot(*(BRANCH["p"] - RING_C).T) > RING_R + RING_W / 2 - 1.5)); strip(M, BRANCH, max(i0 - 2, 0), len(BRANCH["s"]))
    ap = lambda q: rect_dist(WALK, *q) < .6 or rect_dist(APRON, *q) < .5 or drive_edge(np.array([q[0]]), np.array([q[1]]))[0] < -.05
    for s in (-1, 1): edging(M, BRANCH["p"][i0:] + s * BRANCH["n"][i0:] * (BRANCH["hw"][i0:, None] + .3), BRANCH["z"][i0:], ap)


def main():
    M = driveway()
    W = {k: Mesh() for k in ("gate_piers", "forecourt_wall", "garden_wall", "steps_and_walls", "bench")}; g = gate(W["gate_piers"]); print("gate piers at", np.round(g, 1).tolist())
    a = np.radians(np.linspace(48, 148, 40)); wall(W["forecourt_wall"], RING_C + 47 * np.c_[np.cos(a), np.sin(a)], 1.5, 1.6); wall(W["garden_wall"], [(130.6, -22), (131.4, -5), (131.2, 14), (130.4, 34)], 1.5, 1.5)          # between the apron (x 128) and the E stone yard (x 134)
    st, k = steps(W["steps_and_walls"]); e = np.flatnonzero(np.diff(st.astype(int)) == 1); print("stone steps", k, "in", len(e), "flights; max path grade", round(float(np.abs(np.gradient(PATH["z"], PATH["s"])).max()), 3))
    for i in e:
        for s in (-1, 1): q = PATH["p"][i + 2] + s * PATH["n"][i + 2] * 3.3; wall(W["steps_and_walls"], [q, q + s * PATH["n"][i + 2] * 9 + [0, rng.uniform(-2, 2)]], 1.1, 1.5)
    b = LOOK + (9, 5); zb = float(height(*b[:, None])[0]); [block(W["bench"], "granite", (x - .5, -.7, -.5), (x + .5, .7, 1.12), .06, .03, .2, (*b, zb)) for x in (-2.2, 2.2)]; block(W["bench"], "granite", (-3.4, -.85, 1.12), (3.4, .85, 1.55), .07, .03, .2, (*b, zb))
    print("walls tris", write(OUT / "walls.glb", W, FT), {k: m.tris() for k, m in W.items()}); P = Mesh(); k = flagstones(P, st); print("flagstones", k, "tris", write(OUT / "path.glb", {"path": P}, FT))
    branch(M); t = write(OUT / "driveway.glb", {"driveway": M}, FT); print("driveway tris", t, "length ft", round(DRIVE["s"][-1], 1), "max grade", round(float(np.abs(np.gradient(DRIVE["z"], DRIVE["s"])).max()), 3), "| v3 branch ft", round(BRANCH["s"][-1], 1), "max grade", round(float(np.abs(np.gradient(BRANCH["z"], BRANCH["s"])).max()), 3))


if __name__ == "__main__": main()
