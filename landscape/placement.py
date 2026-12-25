"""placement.json: every instance as [x, y, z, yaw_deg, scale] in feet, model space. z is read off the terrain meshes."""
import json
import numpy as np
from scipy.interpolate import LinearNDInterpolator
from scipy.spatial import cKDTree
from world import *
from glb import read, FT

rng = np.random.default_rng(11); INFO = json.load(open(OUT / "_build/trees.json")); INFO.update(json.load(open(OUT / "_build/plants.json"))); OUTP = {}; HC = np.array([56., 25.])


def surface():
    P = np.concatenate([v for f in ("terrain_near", "terrain_far") for ps in read(OUT / f"{f}.glb").values() for (v, *_r) in ps.values()]) / FT; P = np.c_[P[:, 0], -P[:, 2], P[:, 1]]; _, i = np.unique(np.round(P[:, :2], 2), axis=0, return_index=True); return LinearNDInterpolator(P[i, :2], P[i, 2])


Z = surface()


def put(key, p, scale, yaw=None, sink=.1): p = np.atleast_2d(p); OUTP.setdefault(key, []).extend([[round(float(x), 2), round(float(y), 2), round(float(z) - sink * float(s), 2), round(float(w), 1), round(float(s), 3)] for (x, y), z, w, s in zip(p, Z(p), rng.uniform(0, 360, len(p)) if yaw is None else np.broadcast_to(yaw, len(p)), np.broadcast_to(scale, len(p)))])


class Grid:
    """Dart throwing with a radius per instance."""
    def __init__(s, c): s.c, s.g = c, {}
    def ok(s, p, r):
        i, j = int(p[0] // s.c), int(p[1] // s.c); n = int(np.ceil(2 * r / s.c)) + 1
        return all((q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2 >= (r + q[2]) ** 2 for a in range(-n, n + 1) for b in range(-n, n + 1) for q in s.g.get((i + a, j + b), ()))
    def add(s, p, r): s.g.setdefault((int(p[0] // s.c), int(p[1] // s.c)), []).append((p[0], p[1], r))


def scatter(n, box, dens, r, grid=None, tries=12):
    """Up to n points in box with acceptance density dens(x, y), min spacing 2r (to the grid's other members too)."""
    grid = grid or Grid(max(2 * r, .5)); P = rng.uniform((box[0], box[1]), (box[2], box[3]), (n * tries, 2)); P = P[rng.random(len(P)) < dens(P[:, 0], P[:, 1])]; out = []
    for p in P:
        if len(out) >= n: break
        if grid.ok(p, r): grid.add(p, r); out.append(p)
    return np.array(out).reshape(-1, 2)


# ------------------------------------------------------------ trees
#  half spacing ft; weights by stand type: upland maple, pine-oak ridge, hemlock hollow, shore, edge
FORM = {"whitepine_A": (6.5, .5, 2.2, .5, .6, .0), "whitepine_B": (8.5, .1, 1.2, .2, 1.4, .9), "whitepine_C": (7.5, 0, 1.1, 0, 2.2, .3), "whitepine_D": (4.5, .1, .8, .2, .5, 1.1), "hemlock_A": (6.0, .6, .1, 2.6, .5, .0), "hemlock_B": (5.5, .4, .1, 1.7, .6, .8), "hemlock_C": (4., .4, .1, 1.2, .4, 1.0),
        "whitespruce_A": (5.5, .3, .4, .9, .7, .1), "whitespruce_B": (5., .2, .4, .8, .7, .8), "whitespruce_C": (3.6, .1, .4, .5, .4, 1.0), "sugarmaple_A": (6.8, 2.6, .2, .6, 0, .1), "sugarmaple_B": (6., 2.1, .2, .5, 0, .5), "redmaple_A": (5.8, 1.0, .5, .5, .5, .3), "redmaple_B": (5.8, .3, .5, .2, .8, 1.2),
        "paperbirch_A": (5.5, .2, .3, .2, .9, 1.5), "paperbirch_B": (4.6, .6, .5, .4, .6, .7), "paperbirch_C": (5., .2, .4, .2, .9, 1.2), "redoak_A": (6.8, .7, 1.6, .1, .2, .1), "redoak_C": (5., .3, 1.2, 0, .4, .7)}
LOW = {"whitepine_C", "whitepine_D", "hemlock_B", "hemlock_C", "whitespruce_A", "whitespruce_B", "whitespruce_C"}; GATES = np.array([[302.9, 448.4], [319.6, 439.0]])
SPECIMEN = [("sugarmaple_C", -66, 176, 1.0), ("sugarmaple_C", 176, 176, 1.05), ("redmaple_C", -146, -30, 1.05), ("redoak_B", 250, -128, 1.0), ("sugarmaple_C", -148, 62, .95), ("redoak_B", -96, -118, 1.), ("paperbirch_A", -36, 174, 1.0), ("paperbirch_A", 124, 156, .95), ("paperbirch_C", 250, 186, 1.),
            ("whitepine_C", 2, -284, 1.05), ("whitepine_C", 182, -300, 1.1), ("whitepine_B", -34, -168, 1.), ("whitepine_B", 168, -196, .95), ("paperbirch_A", 102, -262, .85), ("paperbirch_C", -8, -316, .85), ("whitepine_D", 116, -322, .7), ("redmaple_C", 196, -128, .95), ("whitespruce_C", -30, -112, .9)]


def open_front(x, y): return (x > 28) & (x < 84) & (y > WALK[0][1]) & (y < 250)      # clear sight line from the turnaround to the front door


def trees():
    g = Grid(14.); names = list(FORM); rad = np.array([FORM[k][0] for k in names]); W = np.array([FORM[k][1:] for k in names]); got = {}
    for k, x, y, s in SPECIMEN:
        d = rect_dist(WALLS, x, y); assert d >= 62, (k, d); assert yard_dist(x, y) >= 8, (k, x, y, "yard"); assert drive_edge(np.array([x]), np.array([y]))[0] > 4, (k, x, y, "drive"); assert path_edge(np.array([x]), np.array([y]))[0] > 3, (k, "path"); g.add((x, y), 11); put(k, (x, y), s, sink=.2)
    P = rng.uniform((-760, -760), (870, 800), (90000, 2)); x, y = P.T; r = np.hypot(*(P - HC).T); z, rk = height(x, y, True); c = canopy(x, y); cor = corridor(x, y); m = (r < 720) & (rect_dist(WALLS, x, y) >= 64) & (yard_dist(x, y) >= 8) & (drive_edge(x, y) > 4.2) & (path_edge(x, y) > 3.5) & (rect_dist(WALK, x, y) > 9) & ~open_front(x, y) & (z > WATER + 1.4) & (rng.random(len(P)) < c * (1 - .72 * smooth(.45, .9, rk))); P, z, rk, cor = P[m], z[m], rk[m], cor[m]; x, y = P.T
    sl = slope(x, y, 12.); a, b = fbm(x / 170, y / 170, 301, 3), fbm(x / 140, y / 140, 311, 3); lap = (height(x + 60, y) + height(x - 60, y) + height(x, y + 60) + height(x, y - 60)) / 4 - z
    up, ri, ho = np.exp(4.5 * a), np.exp(4.5 * b - .5 + 3.5 * rk - .25 * lap), np.exp(-4.5 * a - 2 * b - .3 + .30 * lap); sh = 5 * np.exp(-np.maximum(z - WATER, 0) / 4.5); ed = 3.0 * (1 - smooth(6, 34, np.minimum(drive_edge(x, y), rect_dist(WALLS, x, y) - 60))) + 6 * cor + 1.2 * np.exp(-np.maximum(line_dist(ROAD, x, y)[0] - 16, 0) / 12); S = np.stack([up, ri, ho, sh, ed], 1); S /= S.sum(1, keepdims=True); Q = S @ W.T; Q = np.cumsum(Q / Q.sum(1, keepdims=True), 1); pick = (rng.random(len(P))[:, None] > Q).sum(1); n = 0; de, pe = drive_edge(x, y), path_edge(x, y)
    for i, p in enumerate(P):
        k = pick[i]; s = float(np.clip(rng.normal(1., .10), .78, 1.22)); R = rad[k] * s
        if cor[i] > .5 and rng.random() < .85: continue
        if names[k] in LOW and min(de[i], pe[i] + 2) < .8 * INFO[names[k]]["radius_m"] / FT * s: continue                  # keep low boughs off the drive and path
        if min(np.hypot(*(p - q)) for q in GATES) < 24: continue
        if g.ok(p, R): g.add(p, R); got.setdefault(names[k], []).append((*p, s)); n += 1
        if n >= 3700: break
    for k, L in got.items(): L = np.array(L); put(k, L[:, :2], L[:, 2], sink=.25)
    near = np.array([(q[0], q[1]) for c_ in g.g.values() for q in c_]); tk = cKDTree(near)
    dn = lambda x, y: canopy(x, y) * (.25 + .75 * np.exp(-np.maximum(np.minimum(drive_edge(x, y), path_edge(x, y)), 0) / 60)) * (rect_dist(WALLS, x, y) > 62) * (rect_dist(WALK, x, y) > 3) * (yard_dist(x, y) > 4) * (drive_edge(x, y) > 2.5) * (path_edge(x, y) > 2) * (height(x, y) > WATER + 1)
    S = scatter(620, (-420, -420, 560, 560), dn, 3.2); S = S[(np.minimum(np.hypot(*(S - GATES[0]).T), np.hypot(*(S - GATES[1]).T)) > 16) & (drive_edge(*S.T) > 5) & (tk.query(S)[0] > 3.2) & ~open_front(*S.T)]; w = rng.choice(4, len(S), p=[.34, .18, .28, .20])
    for j, k in enumerate(("sapling_maple", "sapling_birch", "sapling_hemlock", "sapling_pine")): q = S[w == j]; put(k, q, rng.uniform(.6, 1.5, len(q)), sink=.05)
    return tk


def far(tk):
    """Impostor-only trees: the ring round the near forest, the headlands, islands and the far shore."""
    R = 5200.; names = ["whitepine_A", "whitepine_B", "hemlock_A", "whitespruce_A", "sugarmaple_A", "sugarmaple_B", "redmaple_A", "paperbirch_B", "redoak_A"]; g = Grid(40.)
    P = rng.uniform(-R, R, (420000, 2)); x, y = P.T; r = np.hypot(*(P - HC).T); z = Z(P); fs = far_shore(x) - y; south = y < shore_y(x); ring = (r > 716) & (r < 1300) & ~south; vis = south & (fs > 0) & (fs < 3000); head = (r >= 1300) & ~south & (y < 700) & (r < 3600); back = (r >= 1300) & (r < 5200) & ~south & ~head; isl = south & (fs <= 0)
    rr = np.select([ring, isl, vis, head, back], [9.5, 8., np.clip(11 + fs * .009, 11, 24), 17., np.clip(20 + (r - 1300) * .010, 20, 48)], 0); m = (rr > 0) & (z > WATER + 2) & (r < R) & (line_dist(ROAD, x, y)[0] > 17); P, z, rr = P[m], z[m], rr[m]; a = fbm(P[:, 0] / 420, P[:, 1] / 420, 401, 3); o = np.argsort(rng.random(len(P))); got = {}; n = 0
    for i in o:
        p = P[i]
        if rr[i] < 10 and tk.query(p)[0] < 14: continue
        if g.ok(p, rr[i]): g.add(p, rr[i]); w = np.array([1.2, .9, 1.1, 1., 1., .8, .8, .7, .7]) * np.where(np.arange(9) < 4, np.exp(2.6 * a[i]), np.exp(-2.6 * a[i])); got.setdefault(names[rng.choice(9, p=w / w.sum())], []).append((*p, rng.uniform(.8, 1.2))); n += 1
    for k, L in got.items(): L = np.array(L); put("far_" + k, L[:, :2], L[:, 2], sink=1.)
    return n


# ------------------------------------------------------------ designed planting near the house
#      x, y, rx, ry, plants (juniper, blueberry, sweetfern, sedge), boulders
BEDS = [(-6, -40, 12, 9, 3), (118, -40, 12, 9, 3), (56, 209.4, 17, 17, 4), (33, 162, 9, 12, 2), (80, 164, 10, 12, 2), (20, -47, 16, 6, 2), (96, -46, 18, 7, 2), (112, 150, 13, 8, 2), (-10, 98, 9, 12, 2), (100, 246, 14, 8, 2)]      # none in the stone yards


def clear(x, y): return (rect_dist(APRON, x, y) > 1.) & (yard_dist(x, y) > 1.) & (rect_dist(WALK, x, y) > 1.) & (drive_edge(x, y) > 1.1) & (path_edge(x, y) > .4)


def beds():
    used = Grid(3.); G = Grid(4.)
    for cx, cy, rx, ry, nb in BEDS:
        ins = lambda x, y: ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 < 1; box = (cx - rx, cy - ry, cx + rx, cy + ry); B = scatter(nb * 2, box, lambda x, y: ins(x, y) & (rect_dist(APRON, x, y) > 4) & (yard_dist(x, y) > 3) & (rect_dist(WALK, x, y) > 4) & (drive_edge(x, y) > 4) & (path_edge(x, y) > 3.5), 2.6, G, 60)
        for q in B: k = rng.choice(["boulder_A", "boulder_B", "boulder_C", "boulder_D", "boulder_E"], p=[.28, .2, .2, .16, .16]); put(str(k), q, rng.uniform(.65, 1.25), sink=.45)
        for key, r, f, n, s in (("juniper_A", 2.1, 1., 7, (.75, 1.1)), ("juniper_B", 1.4, 1., 8, (.8, 1.2)), ("blueberry_A", .85, 1., 30, (.8, 1.3)), ("blueberry_B", .55, 1., 30, (.8, 1.3)), ("sweetfern_A", .9, 1., 8, (.7, 1.05))): k = rx * ry / 170; Q = scatter(max(2, int(n * k)), box, lambda x, y: ins(x, y) & clear(x, y) & (rect_dist(APRON, x, y) > r), r * .85, G, 30); put(key, Q, rng.uniform(*s, len(Q))) if len(Q) else None
    put("serviceberry_A", [(56.5, 215), (-12, 128), (84, 157)], [1.05, .95, .9]); put("serviceberry_B", [(49, 204), (-14, -50), (128, -50), (30, 154), (118, 160)], [.9, 1., 1.05, .9, .9])      # only the low form within 60 ft of the walls; return G


def understorey(G, tk):
    big = (-420, -420, 520, 520); Fg = Grid(3.); near = lambda x, y, s: np.exp(-np.maximum(np.minimum.reduce([drive_edge(x, y), path_edge(x, y), rect_dist(WALLS, x, y) - 70]), 0) / s)
    fern = lambda x, y: (rect_dist((-14, 76, 126, 87), x, y) <= 0) & clear(x, y) & (np.abs(x - 56) > 8.5) & (np.abs(x - 4.5) > 7)                 # fern beds along the shady north side
    N = scatter(620, (-14, 76, 126, 87), fern, .85, G, 12); w = rng.random(len(N)) < .7; put("woodfern_A", N[w], rng.uniform(.85, 1.25, w.sum())); put("woodfern_B", N[~w], rng.uniform(.8, 1.2, (~w).sum()))
    shade = lambda x, y: smooth(.35, .8, canopy(x, y)) * clear(x, y); wet = lambda x, y: smooth(-.15, .25, fbm(x / 46, y / 46, 321, 3))
    for k, r, n, s, d in (("woodfern_A", 1.1, 2000, (.7, 1.3), lambda x, y: near(x, y, 38) * wet(x, y)), ("woodfern_B", .8, 1300, (.7, 1.2), lambda x, y: near(x, y, 30) * wet(x, y)), ("bracken_A", 1.7, 1100, (.7, 1.25), lambda x, y: near(x, y, 45) * (1 - wet(x, y))), ("bracken_B", 1.3, 800, (.7, 1.2), lambda x, y: near(x, y, 45) * (1 - wet(x, y)))): Q = scatter(n, big, lambda x, y: shade(x, y) * d(x, y), r * .8, Fg, 40); put(k, Q, rng.uniform(*s, len(Q)))
    rockish = lambda x, y: (lambda q: smooth(.05, .3, q) * (1 - .8 * smooth(.6, .95, q)))(height(x, y, True)[1]) * clear(x, y) * (height(x, y) > WATER + 1) * near(x, y, 110)
    for k, r, n, s in (("juniper_A", 2.6, 170, (.7, 1.25)), ("juniper_B", 1.8, 200, (.7, 1.2)), ("blueberry_A", 1., 900, (.8, 1.5)), ("blueberry_B", .7, 800, (.8, 1.5)), ("sweetfern_A", 1.2, 420, (.7, 1.2))): Q = scatter(n, big, rockish, r * .9, Fg, 60); put(k, Q, rng.uniform(*s, len(Q)))
    shore = lambda x, y: np.exp(-((height(x, y) - WATER - 2.2) / 1.5) ** 2) * (y < -250) * (path_edge(x, y) > 4) * (np.hypot(*(np.stack([x, y]) - LOOK[:, None])) > 16) * (1 - .55 * corridor(x, y)); Q = scatter(150, (-420, -620, 560, -260), shore, 2.6, Fg, 60); w = rng.random(len(Q)) < .5; put("dogwood_A", Q[w], rng.uniform(.8, 1.25, w.sum())); put("dogwood_B", Q[~w], rng.uniform(.8, 1.3, (~w).sum()))
    edge = lambda x, y: np.clip(1 - np.abs(canopy(x, y) - .45) / .35, 0, 1) * (drive_edge(x, y) > 4) * (path_edge(x, y) > 4) * (rect_dist(WALLS, x, y) > 40) * clear(x, y) * ~open_front(x, y); Q = scatter(90, big, edge, 5, Fg, 120); w = rng.random(len(Q)) < .45; w &= rect_dist(WALLS, *Q.T) > 62; put("serviceberry_A", Q[w], rng.uniform(.75, 1.15, w.sum())); put("serviceberry_B", Q[~w], rng.uniform(.8, 1.2, (~w).sum()))
    mead = lambda x, y: np.clip(1 - cover(x, y).sum(-1) * 1.25, 0, 1) * clear(x, y) * (height(x, y) > WATER + .4) * np.maximum(np.exp(-np.maximum(np.minimum(path_edge(x, y), rect_dist(APRON, x, y)), 0) / 75), .10) * (np.hypot(x - RING_C[0], y - RING_C[1]) > 18); Mg = Grid(2.5); Mg.g = {}; box = (-110, -390, 225, 290)
    for lst, rr in (("juniper_A", 2.6), ("juniper_B", 1.7), ("blueberry_A", .9), ("boulder_A", 3.2), ("boulder_B", 2.8), ("boulder_C", 2.2)): [Mg.add((q[0], q[1]), rr * q[4]) for q in OUTP.get(lst, [])]
    tall = lambda x, y: smooth(6, 20, rect_dist(APRON, x, y)) * smooth(1, 7, path_edge(x, y)); dr = lambda x, y, s, t=.12: smooth(t, t + .18, fbm(x / 26, y / 26, s, 2)) * tall(x, y)
    for k, r, n, s, d in (("aster_A", .8, 420, (.75, 1.15), lambda x, y: dr(x, y, 331)), ("goldenrod_A", .9, 480, (.75, 1.15), lambda x, y: dr(x, y, 341)), ("daisy_A", .7, 380, (.8, 1.2), lambda x, y: dr(x, y, 351)), ("susan_A", .7, 320, (.8, 1.2), lambda x, y: dr(x, y, 361, .16)), ("grass_C", .95, 1900, (.75, 1.2), tall), ("grass_A", .95, 3400, (.7, 1.2), tall), ("grass_B", .68, 7200, (.7, 1.3), lambda x, y: 1 - .55 * tall(x, y))): Q = scatter(n, box, lambda x, y: mead(x, y) * d(x, y), r * .78, Mg, 26 if n < 1000 else 14); put(k, Q, rng.uniform(*s, len(Q)), sink=.03)
    Q = scatter(700, big, lambda x, y: np.clip(1 - np.abs(drive_edge(x, y) - 3.2) / 2.4, 0, 1) * clear(x, y), .7, Fg, 60); put("grass_B", Q, rng.uniform(.7, 1.2, len(Q)), sink=.03)        # drive verges
    Q = scatter(230, (28, 181, 84, 238), lambda x, y: (np.abs(np.hypot(x - RING_C[0], y - RING_C[1]) - 19.5) < 5.3) * clear(x, y), .62, Mg, 60); put("grass_B", Q, rng.uniform(.8, 1.35, len(Q)), sink=.03)       # forecourt island
    # rocks and dead wood
    bo = lambda x, y: (.05 + .9 * smooth(.1, .4, height(x, y, True)[1])) * (drive_edge(x, y) > 3.5) * (path_edge(x, y) > 3.2) * (rect_dist(APRON, x, y) > 12) * (rect_dist(WALK, x, y) > 6) * (yard_dist(x, y) > 3) * (height(x, y) > WATER - 2.5) * near(x, y, 150) * (np.hypot(x - LOOK[0], y - LOOK[1]) > 14); Q = scatter(330, big, bo, 3.4, None, 60); Q = Q[tk.query(Q)[0] > 4.5]; w = rng.choice(8, len(Q), p=[.16, .14, .12, .12, .14, .12, .1, .1]); [put(f"boulder_{c}", Q[w == j], rng.uniform(.6, 1.7, (w == j).sum()) ** 1.3, sink=.5) for j, c in enumerate("ABCDEFGH")]
    sh = lambda x, y: np.exp(-((height(x, y) - WATER) / 1.3) ** 2) * (np.hypot(x - LOOK[0], y - LOOK[1]) > 15); Q = scatter(150, (-320, -560, 460, -300), sh, 3., None, 60); w = rng.choice(5, len(Q)); [put(f"boulder_{'ABCDF'[j]}", Q[w == j], rng.uniform(.7, 1.6, (w == j).sum()), sink=.6) for j in range(5)]
    dw = lambda x, y: smooth(.5, .9, canopy(x, y)) * (yard_dist(x, y) > 3) * (drive_edge(x, y) > 11) * (path_edge(x, y) > 11) * near(x, y, 90); Q = scatter(64, big, dw, 9, None, 60); Q = Q[tk.query(Q)[0] > 3.5]; put("log_A", Q[::2], rng.uniform(.6, 1.15, len(Q[::2])), sink=.15); put("stump_A", Q[1::2], rng.uniform(.8, 1.5, len(Q[1::2])), sink=.15)


def lawn(step=2.75, seed=97, yards=None):
    """Mown turf on the stone yards and round the houses (they were a bare picture of grass). Its own random numbers: nothing else moves."""
    Y = yards or YARDS; r = np.random.default_rng(seed); x0, y0, x1, y1 = min(q[0] for q in Y) - 25, min(q[1] for q in Y) - 15, max(q[2] for q in Y) + 25, max(q[3] for q in Y) + 40
    if yards: x1 = min(x1, -131.)                                                 # east of that the other houses' turf already lies
    x, y = (q.ravel() for q in np.meshgrid(np.arange(x0, x1, step), np.arange(y0, y1, step))); x, y = x + r.uniform(-.35, .35, x.size), y + r.uniform(-.35, .35, x.size)
    ok = (rect_dist(APRON, x, y) > .9) & (rect_dist(WALK, x, y) > .9) & (drive_edge(x, y) > 1.6) & (path_edge(x, y) > 1.) & (cover(x, y).sum(-1) < .45) & (height(x, y) > WATER + 1); x, y = x[ok], y[ok]; w = r.random(len(x)) < .5
    for k, q in (("lawn_A", w), ("lawn_B", ~w)):
        P_ = np.c_[x[q], y[q]]; OUTP.setdefault(k, []).extend([[round(float(a), 2), round(float(b), 2), round(float(z), 2), round(float(t), 1), round(float(s), 3)] for (a, b), z, t, s in zip(P_, Z(P_), r.integers(0, 4, len(P_)) * 90 + r.uniform(-8, 8, len(P_)), r.uniform(.9, 1.15, len(P_)))])
    print("lawn squares", len(x))


SIGHT = np.array([[40., 212.], [V3_DX + 35.4, 40.]])      # from the forecourt to v3


def v3():
    """Clear what was drawn where v3 now stands (its apron, walk, yards, drive branch, view to the lake and the sight line from the forecourt), turf its yards.
    Everything else stays exactly as drawn; what stays takes its height from the new ground."""
    r = np.random.default_rng(131); apron, walk, walls, yards = APRON[-1], WALK[-1], WALLS[-1], YARDS[-len(V3_YARDS):]; a, b = SIGHT; u = b - a; gone = 0
    for k in list(OUTP):
        if k.startswith("far_") or not OUTP[k]: continue
        q = np.array(OUTP[k]); x, y = q[:, 0], q[:, 1]; tree = k.rsplit("_", 1)[0] in {"whitepine", "hemlock", "whitespruce", "sugarmaple", "redmaple", "paperbirch", "redoak"}; tall = tree or k.startswith(("sapling", "serviceberry"))
        yd = np.minimum.reduce([rect_dist(c, x, y) for c in yards]); de = line_edge(BRANCH, x, y)[0]
        out = (rect_dist(apron, x, y) <= 1.) | (yd <= (8 if tree else 1)) | (rect_dist(walk, x, y) <= (9 if tree else 1)) | (de <= (4.2 if tree else 1.1))
        if tall:
            out |= (rect_dist(walk, x, y) <= 25) & (y < 150)                      # nothing tall beside v3's front walk, between the drive branch and the apron
            t = np.clip(((q[:, :2] - a) @ u) / (u @ u), 0, 1); off = np.linalg.norm(q[:, :2] - a - t[:, None] * u, axis=1)
            out |= (rect_dist(walls, x, y) < (50 if tree else 20)) | (off < 8 + 22 * t) | ((corridor3(x, y) > .5) & (r.random(len(q)) < .9))
        near = rect_dist((V3_DX - 130, -200, -131, 260), x, y) <= 0; keep = ~out
        z = Z(q[:, :2]); sink = {True: .25, False: .05}[tree]
        OUTP[k] = [[v[0], v[1], round(float(h - sink * v[4]), 2), v[3], v[4]] if n and not k.startswith(("boulder", "lawn", "log", "stump")) else v for v, h, n, m in zip(OUTP[k], z, near, keep) if m]; gone += int((~keep).sum())
    print("v3: cleared", gone)
    lawn(seed=197, yards=yards)


def check():
    T = {k: np.array(v) for k, v in OUTP.items() if k.rsplit("_", 1)[0] in {"whitepine", "hemlock", "whitespruce", "sugarmaple", "redmaple", "paperbirch", "redoak"}}; A = np.concatenate(list(T.values())); x, y = A.T[:2]; r = np.hypot(x - HC[0], y - HC[1]); d, _ = cKDTree(A[:, :2]).query(A[:, :2], k=2)
    S = np.concatenate([np.array(v) for k, v in OUTP.items() if k.startswith("sapling")]); print("trees", len(A), "within 700 ft", int((r < 700).sum()), "| min trunk to wall ft", rect_dist(WALLS, x, y).min().round(1), "| saplings", len(S), "min to wall", rect_dist(WALLS, *S.T[:2]).min().round(1), "| min trunk to drive edge", drive_edge(x, y).min().round(1), "| to path edge", path_edge(x, y).min().round(1), "| min trunk spacing", d[:, 1].min().round(1), "| in water", int((A[:, 2] < WATER).sum()))
    F = {k: len(v) for k, v in OUTP.items() if k.startswith("far_")}; print("far", sum(F.values())); print({k: len(v) for k, v in sorted(OUTP.items()) if not k.startswith("far_")}); bad = [k for k, v in OUTP.items() if not np.isfinite(np.array(v)).all()]; print("non-finite:", bad)


if __name__ == "__main__":
    with without_v3(): tk = trees(); G = beds(); understorey(G, tk); far(tk); lawn()
    v3(); check(); json.dump({k: OUTP[k] for k in sorted(OUTP)}, open(OUT / "placement.json", "w"), separators=(",", ":"))
