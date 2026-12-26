"""Which refused block goes where on a roof of granite that quarries refuse for its colour, and what marks it carries. One answer for Blender's pictures, the
game's finished house and its loose stones: v4 (concepts/v3_house: roof.py, pieces.py) and v2 (roof_v2, used by scene.py and pieces.py). No Blender here and
nothing heavy, so that Blender's own Python can import it too. A stone is (V, T): its points in metres, z up, and its triangles. Stones are taken in the order of
their centres, and every mark is found on the stone's shape (a plumb line on to its weather face), so neither the mesher's numbering nor its triangles change
anything."""
import math, random
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
ATTRS = ("rj_tone", "rj_vn", "rj_vein", "rj_k1", "rj_k2", "rj_kr", "rj_rust")     # the point attributes in Blender; values() gives them in this order
MARKS = 8                                                                          # texels a stone in marks.exr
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
    """The block's marks (metres, from the stone's centre): tone (what multiplies the photo, linear), vein = (normal, offset, half width, kind: its sign pale (+) or dark (-), its size the
    strength, 1 full; 0 none), knots and rust as (centre, radius), radius 0: none."""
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


def lay(stones, mode="", seed=17, height=None):
    """[(V, T)] -> ([block], [course], [features]) in the order given, positions in the stones' own frame. Courses run by each stone's lowest point, or by
    height (a number a stone, m) where that says better how high it lies."""
    rnd = random.Random(seed); n = len(stones)
    C = [(V.min(0) + V.max(0)) / 2 for V, _ in stones]
    canon = sorted(range(n), key=lambda i: tuple(int(math.floor(C[i][a] / .05 + .317)) for a in (2, 1, 0)))
    low = [float(stones[i][0][:, 2].min()) for i in range(n)] if height is None else list(height); levels = []                          # courses, from the eaves to the ridge stones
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


def values(A):
    """A stone's features as the seven ATTRS."""
    vn, off, half, kind = A["vein"]; (k1, r1), (k2, r2) = A["knots"]; rust, rr = A["rust"]
    return np.array((A["tone"], vn, (off, half, float(kind)), k1, k2, (r1, r2, rr), rust), "f4")


def texels(D, r, k, A):
    """A stone's features in marks.exr, from column k of row r. 0 tone rgb, w 1 marked | 1 vein normal, offset | 2 half width, kind | 3, 4 knot centre,
    radius | 5 rust centre, radius."""
    vn, off, half, kind = A["vein"]; D[r, k] = (*A["tone"], 1); D[r, k + 1] = (*vn, off); D[r, k + 2] = (half, kind, 0, 0)
    for t, (p, rad) in enumerate((*A["knots"], A["rust"])): D[r, k + 3 + t] = (*p, rad)


# ------------------------------------------------------------ v2
PARTS = ("granite_roof_S", "granite_roof_N", "granite_ridge")
DIM = .90            # v2: the sorted roof on average as dark as the chosen granite it replaces (its photo times its tone against the four shades it had)
VEIN = .40           # v2's pale veins: at full strength they read as chalk strokes over a roof as big as its


def plain(tone):
    """No vein, knot or bloom."""
    zero = np.zeros(3); return dict(tone=(tone,) * 3, vein=(zero, 0., 0., 0), knots=[(zero, 0.), (zero, 0.)], rust=(zero, 0.))


def roof_v2(P):
    """P: the pieces of v2 (pieces.Shell(h).P) -> {index in P: features}, metres, the model's axes, for every stone of the three roof parts. The kinds cut from
    refused granite (kit/stones.yaml reject.colour) are sorted: darkest at the eaves, palest at the ridge. The planks among them stay chosen granite, one quiet
    grey, the mean of the sorted ones."""
    import yaml
    kinds = set(yaml.safe_load((ROOT / "kit/stones.yaml").read_text())["reject"]["colour"]["kinds"])
    I = [i for i, p in enumerate(P) if p.part in PARTS]; R = [i for i in I if P[i].kind in kinds]; S = []
    for i in R:
        q = P[i].m.to_mesh(); S.append((np.asarray(q.vert_properties)[:, :3].astype(float) * FT, np.asarray(q.tri_verts).astype(int)))
    F = lay(S, "sorted", height=[float(V[:, 2].max()) for V, _ in S])[2]      # by the top: a verge bar's leg hangs below the course it belongs to
    for A in F:
        A["tone"] = tuple(DIM * c for c in A["tone"]); vn, off, half, kind = A["vein"]
        if kind > 0: A["vein"] = (vn, off, half, VEIN * kind)
    mean = float(np.mean([A["tone"] for A in F])); out = dict(zip(R, F))
    out.update({i: plain(mean) for i in I if i not in out})
    return out
