"""Which refused block goes where on the roof, and what marks it carries: no Blender here, so that the picture (roof.py) and the game's stones (pieces.py, marks.exr)
get the same answer. A stone is (V, T): its points in metres, z up, and its triangles. Stones are taken in the order of their centres, and every mark is found on
the stone's shape (a plumb line on to its weather face), so neither the mesher's numbering nor its triangles change anything.

MODE is the one place that decides the roof: RH_ROOF if it is set (empty or "chosen": v3's chosen granite; "mixed"; "sorted"), else "sorted" for v4
(RH_FINISH=plain) and the chosen granite for v3."""
import math, os, random
import numpy as np

MODE = os.environ.get("RH_ROOF", "sorted" if os.environ.get("RH_FINISH", "") == "plain" else "")
MODE = "" if MODE == "chosen" else MODE
if MODE not in ("", "mixed", "sorted"): raise SystemExit("RH_ROOF: chosen (or empty), mixed or sorted, not " + MODE)
FT = .3048
HUES = dict(cool=(.965, .995, 1.035), neutral=(1.0, 1.0, 1.0), buff=(1.045, 1.0, .945), pink=(1.075, .965, .955))


def block_of_stone(rnd):
    """One reject: its colour (lightness as the eye sees it, hue). One in four has a vein, one in three knots, one in six a rusty bloom."""
    return dict(light=rnd.uniform(.83, 1.17), hue=rnd.choices(("cool", "neutral", "buff", "pink"), (.34, .22, .26, .18))[0])


def shares(rnd, n, f):
    k = set(rnd.sample(range(n), round(n * f))); return [i in k for i in range(n)]


def pile(rnd, n):
    P = [block_of_stone(rnd) for i in range(n)]
    for key, f in (("vein", .25), ("knot", 1 / 3), ("rust", 1 / 6)):
        for p, has in zip(P, shares(rnd, n, f)): p[key] = has
    for p in P: p["seed"] = rnd.random() * 1e6
    return P


class Face:
    """The faces of a stone that look up, the stone's centre at the origin: where marks are put."""
    def __init__(s, V, T):
        t = V[T]; n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); a = np.linalg.norm(n, axis=1); t, n = t[a > 1e-9], n[a > 1e-9] / a[a > 1e-9, None]
        up = n[:, 2] > .45; s.t, s.n = (t[up], n[up]) if up.any() else (t, n)
        s.lo, s.hi = s.t.reshape(-1, 3).min(0), s.t.reshape(-1, 3).max(0)
        s.reach = s.lo[2] + .55 * (s.hi[2] - s.lo[2])                     # the lower part, which the slab above does not cover

    def under(s, x, y):
        """The highest point of these faces on the plumb line at (x, y), and the face's normal; None off the stone."""
        a, b, c = s.t[:, 0], s.t[:, 1], s.t[:, 2]; d = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1]); ok = np.abs(d) > 1e-12; d = np.where(ok, d, 1.)
        u = ((b[:, 1] - c[:, 1]) * (x - c[:, 0]) + (c[:, 0] - b[:, 0]) * (y - c[:, 1])) / d; v = ((c[:, 1] - a[:, 1]) * (x - c[:, 0]) + (a[:, 0] - c[:, 0]) * (y - c[:, 1])) / d
        hit = ok & (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9)
        if not hit.any(): return None
        z = np.where(hit, u * a[:, 2] + v * b[:, 2] + (1 - u - v) * c[:, 2], -np.inf); i = int(z.argmax())
        return np.array((x, y, z[i])), s.n[i]

    def point(s, rnd):
        best = None
        for _ in range(60):
            q = s.under(rnd.uniform(s.lo[0], s.hi[0]), rnd.uniform(s.lo[1], s.hi[1]))
            if q is None: continue
            best = q
            if q[0][2] <= s.reach: break
        return best if best is not None else (s.t[0].mean(0), s.n[0])


def features(face, block):
    """The block's marks (metres, from the stone's centre): tone (what multiplies the photo, linear), vein = (normal, offset, half width, +1 pale / -1 dark / 0),
    knots and rust as (centre, radius), radius 0: none."""
    r = random.Random(block["seed"]); zero = np.zeros(3)
    A = dict(tone=tuple((block["light"] ** 2.2) * c for c in HUES[block["hue"]]), vein=(zero, 0., 0., 0), knots=[(zero, 0.), (zero, 0.)], rust=(zero, 0.))
    if block["vein"]:                                                    # a plane through the block: it shows as a line at one angle on the face and goes on over the edge
        p, n = face.point(r); along = np.array((1., 0, 0)); slope = np.cross(n, along); slope /= np.linalg.norm(slope); a = r.choice((-1, 1)) * r.uniform(.35, 1.2)
        line = along * math.cos(a) + slope * math.sin(a); vn = np.cross(n, line); vn /= np.linalg.norm(vn); vn = vn + n * r.uniform(-.35, .35); vn /= np.linalg.norm(vn)
        half = r.uniform(1.0, 4.0) * .0254 / 2; kind = r.choice((1, 1, -1))
        A["vein"] = (vn, float(vn @ p), half, kind)
    if block["knot"]:
        for k in range(r.choice((1, 1, 2))):
            p, _ = face.point(r); A["knots"][k] = (p, r.uniform(2.0, 8.0) * .0254 / 2)
    if block["rust"]:
        p, _ = face.point(r); A["rust"] = (p, r.uniform(.3, .65))
    return A


def lay(stones, mode=MODE, seed=17):
    """[(V, T)] -> ([block], [course], [features]) in the order given, positions in the stones' own frame."""
    rnd = random.Random(seed); n = len(stones)
    C = [(V.min(0) + V.max(0)) / 2 for V, _ in stones]
    canon = sorted(range(n), key=lambda i: tuple(int(math.floor(C[i][a] / .05 + .317)) for a in (2, 1, 0)))
    low = [float(stones[i][0][:, 2].min()) for i in range(n)]; levels = []                          # courses, from the eaves to the ridge stones
    for z in sorted(low):
        if not levels or z - levels[-1] > .35 * FT: levels.append(z)
    course = [max(k for k, z in enumerate(levels) if low[i] >= z - 1e-6) for i in range(n)]
    P = pile(rnd, n)                                                     # P[k] goes to stone canon[k]
    if mode == "sorted":
        more = P + pile(rnd, int(n * .7))                                # the yard holds more than one roof: the pink and the rusty stay behind
        keep = [p for p in more if p["hue"] != "pink" and not p["rust"]]
        rnd.shuffle(keep); keep = keep[:n]
        keep.sort(key=lambda p: p["light"] + .012 * ("cool", "neutral", "buff").index(p["hue"]))      # darkest at the eaves, palest at the ridge
        order = sorted(range(n), key=lambda k: (course[canon[k]], rnd.random())); P = [None] * n
        for k, p in zip(order, keep): P[k] = p
    block = [None] * n
    for k, i in enumerate(canon): block[i] = P[k]
    out = []
    for i, (V, T) in enumerate(stones):
        c = C[i]; A = features(Face(np.round(V - c, 5), np.asarray(T)), block[i])
        if block[i]["vein"]: vn, off, half, kind = A["vein"]; A["vein"] = (vn, off + float(vn @ c), half, kind)
        A["knots"] = [(p + c, r) if r else (p, 0.) for p, r in A["knots"]]; p, r = A["rust"]; A["rust"] = (p + c, r) if r else (p, 0.)
        out.append(A)
    print("roof", mode, ":", n, "stones,", len(levels), "courses;", sum(b["vein"] for b in block), "veined,", sum(b["knot"] for b in block), "knotted,", sum(b["rust"] for b in block), "rusty")
    return block, course, out
