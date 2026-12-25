"""v3's stones as loose pieces for the game's build mode: the files rockhouse/pieces.py writes for v2 (pieces.glb, data.exr, pieces.json, rock.glb, P_sawn*), in out/house_v3/pieces (or RH_OUT/pieces).

  <main>/.venv/bin/python concepts/v3_house/pieces.py      RH_MAIN: the checkout with landscape/ and out/ (default: this one)

The stones are blocks.py's own solids (House().S) moved to the game's feet (x east from the outer west face), plus the chimney of export.outside().
Order: the footing course; all the walls course by course, each arch from both springers to its key after the legs and before what it carries;
the roof slabs from both eaves up; the ridge; the chimney. A stone is never set before one it rests on (checked here)."""
import heapq, json, math, os, sys
from collections import Counter
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
MAIN = Path(os.environ.get("RH_MAIN") or HERE.parents[1]).resolve()
sys.path[:0] = [str(MAIN), str(MAIN / "landscape")]
import rockhouse.pieces as PC                 # lay(), quat(), write_exr(), flat(), ground_height(), sawn_sandstone(): imported before blocks.py, which puts its own checkout first
import glb, world
from manifold3d import Manifold, Mesh
sys.path.insert(0, str(HERE))
import blocks as B
import export as E
import rejects as RJ

OUT = Path(os.environ.get("RH_OUT") or MAIN / "out/house_v3").resolve() / "pieces"      # as game.py
SOURCES = (HERE / "blocks.py", HERE / "export.py", HERE / "pieces.py") + ((HERE / "rejects.py",) if RJ.MODE else ())
PHASE = dict(foot=(.0, .06, .030), wall=(.06, .70, .034), slab=(.70, .93, .036), ridge=(.93, .965, .036), chimney=(.965, 1.0, .030))      # start, end, flight time of one stone


def fingerprint():
    """What rh.pieces_fresh repeats: the sha1 over the files pieces.json names, by their paths from out/."""
    import hashlib; h = hashlib.sha1(); names = [os.path.relpath(f, MAIN / "out") for f in SOURCES]
    for n in names: h.update(n.encode() + b"\0" + (MAIN / "out" / n).read_bytes() + b"\0")
    return h.hexdigest(), names


def chimney(h):
    """The chimney's stones, as export.outside() draws them."""
    _, (v, f) = E.outside(h)["porch_chimneys"]
    return Manifold(Mesh(vert_properties=np.asarray(v, "f4"), tri_verts=np.asarray(f, "u4"))).decompose()


def stones(h):
    """[dict(m, part, kind, mat, outer)] in the game's feet."""
    dx = h.LM * B.M_ / 2; out = []
    for p in h.S:
        m = p["m"]; b = m.bounding_box(); part = p["part"]
        outer = p["kind"] in ("slab", "ridge") or part in ("S", "N", "W0", "W5") or b[1] < .01 or b[4] > h.D - .01 or (part in ("W2", "W3") and h.front in B.DEEP and b[4] > B.SETBACK * B.M_ + .5)
        out.append(dict(m=m.translate((dx, 0, 0)), part=part, kind=p["kind"], mat=p["mat"], outer=outer))
    out += [dict(m=m.translate((dx, 0, 0)), part="C", kind="chimney", mat="granite", outer=True) for m in chimney(h)]
    out += [dict(m=E.cube(x0 + .01, y0, z0, x1 - .01, y1, z1).translate((dx, 0, 0)), part=side, kind="eave", mat="granite", outer=True) for side, x0, y0, z0, x1, y1, z1 in E.eave_strips(h)]
    return out


def indoors(x, y):
    """game.py's rule for the finished house (sawn()): where a face of an outdoor stone stands in a room, it is sawn smooth."""
    return 1.15 < x < 69.72 and 1.30 < y < (29.78 if 26.43 < x < 44.43 else 31.77)


def faces(m, cut):
    """[(sawn, v, n, f)] of one stone: flat-shaded triangles; with cut, the stone is split on the planes where outdoors ends and each face put on its side."""
    parts = [m]
    CUTS = (((1, 0, 0), 1.15), ((1, 0, 0), 26.43), ((1, 0, 0), 44.43), ((1, 0, 0), 69.72), ((0, 1, 0), 1.30), ((0, 1, 0), 29.78), ((0, 1, 0), 31.77)); b = m.bounding_box()
    through = [(no.index(1), at) for no, at in CUTS if b[no.index(1)] + 1e-4 < at < b[no.index(1) + 3] - 1e-4]       # the planes that pass through this stone
    if cut:
        for no, at in CUTS:
            parts = [q for p in parts for q in p.split_by_plane(no, at) if not q.is_empty()]
    G = {}
    for p in parts:
        v, n, f = PC.flat(p)
        if not cut: return [(False, v, n, f)]
        for k, at in through: f = f[~np.all(np.abs(v[f][:, :, k] - at) < 1e-4, axis=1)]        # no faces where the two sides were parted: they are inside the stone
        c = v[f].mean(1); inside = np.array([indoors(x, y) for x, y in c[:, :2]])
        for side in (False, True):
            F = f[inside == side]
            if len(F): use = np.unique(F); G.setdefault(side, []).append((v[use], n[use], np.searchsorted(use, F)))
    out = []
    for side, L in G.items():
        o = np.cumsum([0] + [len(v) for v, _, _ in L]); out.append((side, np.concatenate([v for v, _, _ in L]), np.concatenate([n for _, n, _ in L]), np.concatenate([f + a for (_, _, f), a in zip(L, o)])))
    return out


def rock(h):
    """The cleaned rock under the whole apron (world.py's rectangle for v3, which the terrain is cut out of): flat just under the footings, rising over the
    last 8 ft to just under the ground at its edges. It is seen while the house is in pieces; the finished apron covers it."""
    x0, y0, x1, y1 = -16., -27., 87., 57.; xs = np.linspace(x0, x1, 53); ys = np.linspace(y0, y1, 43); X, Y = np.meshgrid(xs, ys); x, y = X.ravel(), Y.ravel()
    d = np.minimum.reduce([x - x0, x1 - x, y - y0, y1 - y]); side = np.argmin([x - x0, x1 - x, y - y0, y1 - y], axis=0)
    edge = world.height(np.where(side == 0, x0, np.where(side == 1, x1, x)) + world.V3_DX, np.where(side == 2, y0, np.where(side == 3, y1, y)))[0]
    t = np.clip(1 - d / 8., 0, 1); t = t * t * (3 - 2 * t); rough = .06 * np.random.default_rng(3).random(len(x)) * (d > 0)
    z = (h.rock - .01 - rough) * (1 - t) + (edge - .15) * t; v = np.c_[x, y, z]; nx = len(xs)          # the outer edge stays under the ground, or its corners show as pale chips
    f = np.array([tri for j in range(len(ys) - 1) for i in range(nx - 1) for a in [j * nx + i] for tri in ((a, a + 1, a + nx + 1), (a, a + nx + 1, a + nx))])
    n = np.zeros_like(v); fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    for k in range(3): np.add.at(n, f[:, k], fn)
    return v, n / np.linalg.norm(n, axis=1)[:, None], f


def carriers(S):
    """under[i]: the stones that stone i presses on when it is let down .08 ft (the slabs lie .04 ft off their seats in blocks.py)."""
    box = np.array([s["m"].bounding_box() for s in S]); under = [set() for _ in S]; order = np.argsort(box[:, 0])
    for a, i in enumerate(order):
        for j in order[a + 1:]:
            if box[j, 0] > box[i, 3] + .05: break
            if np.any(box[j, 1:3] > box[i, 4:6] + .05) or np.any(box[i, 1:3] > box[j, 4:6] + .05): continue
            for u, v in ((i, j), (j, i)):                                     # does u carry v?
                if S[u]["kind"] == "chimney" != S[v]["kind"]: continue          # the chimney passes through the roof as drawn: it carries none of it
                over = lambda dz: (S[v]["m"].translate((0, 0, dz)) ^ S[u]["m"]).volume() - base
                base = 0.; base = over(0.); d = over(-.08)
                if d > 1e-4 and d > over(.08) + 1e-4: under[v].add(int(u))          # it runs into u going down, not going up
    return under


def arches(S):
    """The rings, each as its stones' indices from one springer to the other (blocks.py adds them in that order)."""
    out = []
    for i, s in enumerate(S):
        if s["kind"] != "arch": continue
        b = s["m"].bounding_box()
        if out and S[out[-1][-1]]["part"] == s["part"] and i == out[-1][-1] + 1 and b[1] - S[out[-1][-1]]["m"].bounding_box()[1] < 3: out[-1].append(i)
        else: out.append([i])
    return out


def order(h, S):
    """The building order: indices. Ready stones are taken lowest course first, round the house; an arch's stones by their place in the ring."""
    under = carriers(S); R = arches(S); ring = {i: n for n, r in enumerate(R) for i in r}
    need = [set(u) for u in under]
    for r in R:
        n = len(r)
        for k, i in enumerate(r): need[i] = {q for q in need[i] if ring.get(q) != ring[i]} | ({r[k - 1]} if 0 < k <= n // 2 else set()) | ({r[k + 1]} if n // 2 <= k < n - 1 else set())
    spring = [min(S[i]["m"].bounding_box()[2] for i in r) for r in R]           # an arch stands on its legs and on the skewbacks beside its springers (the stones of that course)
    beside = lambda i, n: S[i]["m"].bounding_box()[2] <= spring[n] + .1
    for i in ring: need[i] = {q for q in need[i] if q in ring or beside(q, ring[i])}
    for i in range(len(S)):
        for q in list(need[i]):
            if q in ring and i not in ring:
                need[i] -= {q} if beside(i, ring[q]) else set()
                if not beside(i, ring[q]): need[i] |= set(R[ring[q]])               # closed before anything rests on it
    z = [s["m"].bounding_box()[2] for s in S]; c = [np.add(s["m"].bounding_box()[:3], s["m"].bounding_box()[3:]) / 2 for s in S]
    phase = ["foot" if s["kind"] == "foot" else s["kind"] if s["kind"] in ("slab", "ridge", "chimney") else "wall" for s in S]; P = list(PHASE)
    course = [round((v - h.rock) / h.c * 2) / 2 for v in z]
    course = [1000 if s["kind"] == "eave" else q for s, q in zip(S, course)]           # the eave strips: after the last wall course, before the first slab
    for r in R:
        for k, i in enumerate(r): course[i] = course[r[0]] + .5 * min(k, len(r) - 1 - k) / 2
    key = lambda i: (P.index(phase[i]), course[i], math.atan2((c[i][1] - h.D / 2) / (h.D / 2), (c[i][0] - h.LM * B.M_ / 2) / (h.LM * B.M_ / 2)), i)
    late = [(j, i) for i in range(len(S)) for j in need[i] if P.index(phase[j]) > P.index(phase[i])]
    for j, i in late: print("  rests on a later stage:", S[i]["part"], S[i]["kind"], np.round(S[i]["m"].bounding_box(), 2).tolist(), "on", S[j]["part"], S[j]["kind"], np.round(S[j]["m"].bounding_box(), 2).tolist())
    assert not late, "a stone rests on one of a later stage"
    out = []; done = set()
    for stage in P:                                                           # one stage after the other; inside it, what is ready, lowest first
        I = [i for i in range(len(S)) if phase[i] == stage]; left = {i: len(need[i] - done) for i in I}; up = {i: [] for i in I}
        for i in I:
            for j in need[i] - done:
                if j not in up: raise AssertionError("stones carry each other: " + str([(S[k]["part"], S[k]["kind"], np.round(S[k]["m"].bounding_box(), 2).tolist(), [(S[q]["part"], S[q]["kind"], np.round(S[q]["m"].bounding_box(), 2).tolist()) for q in need[k] - done]) for k in range(len(S)) if phase[k] == phase[j] and k not in done][:6]))
                up[j].append(i)
        heap = [(key(i), i) for i in I if not left[i]]; heapq.heapify(heap)
        while heap:
            _, i = heapq.heappop(heap); out.append(i); done.add(i)
            for j in up[i]:
                left[j] -= 1
                if not left[j]: heapq.heappush(heap, (key(j), j))
    assert len(out) == len(S), f"{len(S) - len(out)} stones carry each other"
    at = {i: n for n, i in enumerate(out)}
    early = [(i, j) for i in range(len(S)) for j in under[i] if at[j] > at[i] and i not in ring and j not in ring]
    assert not early, "a stone is set before one it rests on: " + str([(S[i]["part"], S[i]["kind"], S[j]["part"], S[j]["kind"]) for i, j in early[:5]])
    assert all(at[j] < at[i] for i in range(len(S)) for j in need[i]), "the order breaks what a stone needs"
    loose = [i for i in range(len(S)) if not under[i] and S[i]["m"].bounding_box()[2] > h.rock + .05 and i not in ring]
    for i in loose: print("  nothing under", S[i]["part"], S[i]["kind"], np.round(S[i]["m"].bounding_box(), 2).tolist())
    return out, phase, c


class Piece:
    """As rockhouse.pieces.Piece, as far as lay() reads it."""
    def __init__(s, q, h):
        b = q["m"].bounding_box(); part = q["part"]; s.m = q["m"]; s.mat = q["mat"]; s.outer = q["outer"]; s.slide = (0, 0, 2.8); s.yard = "W" if (b[0] + b[3]) / 2 < h.LM * B.M_ / 2 else "E"
        s.kind = {"foot": "footing", "slab": "granite_roof", "ridge": "granite_ridge", "chimney": "granite_stack", "arch": "granite_head", "eave": "granite_strip"}.get(q["kind"], f"{q['mat']}_wall")
        if q["kind"] == "slab":                                               # flat in the pile, its long side along the row
            t = h.b; side = -1 if part[0] == "N" else 1; s.axes = ((1, 0, 0), (0, side * math.cos(t), math.sin(t)), (0, -side * math.sin(t), math.cos(t))); s.lie = "n"
        else: s.axes = (((1, 0, 0), (0, 0, 1), (0, 1, 0)) if part in ("S", "N", "C") or q["kind"] == "ridge" else ((0, 1, 0), (0, 0, 1), (1, 0, 0))); s.lie = "s"


def flat_on_face(q):
    """The axes in the pile of a stone with a slanted bed or top (arch stones, the stones under the eaves' slope): down on the face it shows in the wall, its
    longest edge along the row, or nothing could be stacked on it."""
    from shapely.geometry import MultiPoint
    k = 1 if q["part"] in ("S", "N") else 0; uv = [a for a in range(3) if a != k]; v = np.asarray(q["m"].to_mesh().vert_properties)[:, :3].astype(float)
    R = np.array(MultiPoint(v[:, uv]).convex_hull.simplify(.03).exterior.coords); d = max(np.diff(R, axis=0), key=np.linalg.norm); d = d / np.linalg.norm(d)
    u = np.zeros(3); u[uv] = d; n = np.zeros(3); n[k] = 1
    return tuple(u), tuple(np.cross(n, u)), tuple(n)


def slanted(q, k):
    """Its outline in the wall (across axis k) fills less than 96 % of the box round it: a bed or the top is cut on a slope."""
    from shapely.geometry import MultiPoint
    uv = [a for a in range(3) if a != k]; v = np.asarray(q["m"].to_mesh().vert_properties)[:, :3].astype(float)
    H = MultiPoint(v[:, uv]).convex_hull; x0, y0, x1, y1 = H.bounds; return H.area < .96 * (x1 - x0) * (y1 - y0)


def settle(P, pos, Rs, V, c, ground):
    """Let every stone in the yards down until it lies on the ground or on the stones under it (lay() spaces a stack by the boxes round its stones)."""
    W = []
    for i, p in enumerate(P): W.append(p.m.translate(tuple(-c[i])).transform(np.c_[Rs[i], np.zeros(3)]).translate(tuple(pos[i])))
    box = np.array([m.bounding_box() for m in W]); done = []; gap = []; air = []; out = pos.copy()
    for i in sorted(range(len(P)), key=lambda i: box[i, 2]):
        b = box[i]; g = max(ground(x, y) for x in np.linspace(b[0], b[3], 4) for y in np.linspace(b[1], b[4], 4)) - .02; lo = g - b[2]
        near = [W[j] for j in done if box[j, 0] < b[3] and box[j, 3] > b[0] and box[j, 1] < b[4] and box[j, 4] > b[1]]
        hits = lambda dz: any((W[i].translate((0, 0, dz)) ^ q).volume() > 1e-5 for q in near)
        dz = 0.
        while dz > lo and not hits(max(dz - .15, lo)): dz = max(dz - .15, lo)
        if dz > lo:
            a, e = dz, max(dz - .15, lo)
            for _ in range(10): m = (a + e) / 2; a, e = (a, m) if hits(m) else (m, e)
            dz = a
        if dz <= lo + 1e-6: air.append(g - min(ground(x, y) for x in np.linspace(b[0], b[3], 4) for y in np.linspace(b[1], b[4], 4)))
        gap.append(-dz); W[i] = W[i].translate((0, 0, dz)); box[i] = W[i].bounding_box(); out[i, 2] += dz; done.append(i)
    print("yard stones let down:", sum(q > .08 for q in gap), "of", len(P), "by up to", round(max(gap), 2), "ft | on the ground:", len(air), "with at most", round(max(air), 2), "ft of air under a corner; the rest rest on stone")
    return out


MARKS = 8      # texels a stone in marks.exr


def marks(S):
    """marks.exr: MARKS texels a stone, cols stones to a row, stone i at (i % cols * MARKS, i // cols) as data.exr is laid out. Metres, x east, y north, z up, the
    origin data.exr uses (data.exr holds -y). 0 tone rgb, w 1 marked | 1 vein normal, offset | 2 half width, kind | 3, 4 knot centre, radius | 5 rust centre,
    radius. The roof's stones are marked (rejects.py chooses, as for the picture); the rest have tone 1 1 1, w 0."""
    cols = PC.COLS; D = np.zeros((math.ceil(len(S) / cols), cols * MARKS, 4), "f4"); D[:, 0::MARKS, :3] = 1
    I = [i for i, q in enumerate(S) if q["kind"] in ("slab", "ridge")]; G = []
    for i in I:
        m = E.roof_drawn(S[i]["m"]).to_mesh(); G.append((np.asarray(m.vert_properties)[:, :3].astype(float) * .3048, np.asarray(m.tri_verts).astype(int)))
    _, course, F = RJ.lay(G)
    for i, A in zip(I, F):
        r, k = i // cols, i % cols * MARKS; vn, off, half, kind = A["vein"]
        D[r, k] = (*A["tone"], 1); D[r, k + 1] = (*vn, off); D[r, k + 2] = (half, kind, 0, 0)
        for t, (p, rad) in enumerate((*A["knots"], A["rust"])): D[r, k + 3 + t] = (*p, rad)
    return D, {i: c for i, c in zip(I, course)}


def main():
    h = B.House(); S = stones(h); ids, phase, c = order(h, S); P = [Piece(q, h) for q in S]
    for p, q in zip(P, S):
        k = 1 if q["part"] in ("S", "N") else 0
        if q["kind"] == "arch" or (q["kind"] not in ("slab", "ridge", "chimney", "eave", "foot") and slanted(q, k)): p.axes, p.lie = flat_on_face(q), "n"; N = len(P); c = np.array(c)
    t0, dur = np.zeros(N), np.zeros(N)
    for g, (a, b, d) in PHASE.items():
        I = [i for i in ids if phase[i] == g]; dur[I] = d; t0[I] = np.linspace(a, b - d, len(I))
    PC.YARDS = dict(N=[], **{k: [list(v)] for k, v in world.V3_YARDS.items()}); ground = PC.ground_height()
    PC.YARDS["E"][0][2] = 118.                                             # past there the east yard climbs towards v2 (the site is levelled only so far): no pile on the slope
    at = lambda x, y: float(np.asarray(ground(x + world.V3_DX, y)).ravel()[0])
    pos, Rs, full, V = PC.lay(P, t0, c, lambda x, y: ground(x + world.V3_DX, y))
    pos = settle(P, pos, Rs, V, c, at)
    rng = np.random.default_rng(5); shade = rng.choice(4, N, p=[.38, .24, .14, .24])
    M = {}; M2 = np.diag([1., -1., 1.]); COLS = PC.COLS; D = np.zeros((math.ceil(N / COLS), COLS * 4, 4), "f4")
    for i, p in enumerate(P):
        slot = p.mat if p.mat != "granite" else "granite_smooth" if not p.outer else ("granite_roof_" if p.kind in ("granite_roof", "granite_ridge", "granite_stack") else "granite_") + "abcd"[shade[i]]      # granite seen only indoors keeps the finished house's own, baked (granite_in): the game does not show these pieces over it
        cut = p.outer and p.mat == "granite" and p.kind in ("footing", "granite_wall", "granite_head")      # as game.py cuts granite_out, _recess and _frame
        for sawn, v, n, f in faces(p.m, cut):
            s = "granite_smooth" if sawn else slot        # "smooth": build_world.py leaves these out of the finished house, whose own sawn faces (H_granite_in_*) have baked light
            M.setdefault(f"P_{s}", glb.Mesh()).add(f"V_{s}", v, n, np.tile((i % COLS, i // COLS + 2), (len(v), 1)), (1, 1, 1, 1), f)
        R = M2 @ Rs[i] @ M2; far = np.linalg.norm(pos[i] - c[i]); g = lambda q: np.array(q, float) * (1, -1, 1) * .3048; r, k = i // COLS, i % COLS * 4
        D[r, k] = (*g(c[i]), t0[i]); D[r, k + 1] = (*g(pos[i]), dur[i]); D[r, k + 2] = PC.quat(R); D[r, k + 3] = (*g(p.slide), (6 + .10 * far) * .3048)
    OUT.mkdir(parents=True, exist_ok=True); PC.OUT = OUT
    tri = glb.write(OUT / "pieces.glb", M, .3048)
    v, n, f = rock(h); uv = v[:, :2]; glb.write(OUT / "rock.glb", {"P_rock": glb.Mesh().add("V_rock", v, n, uv * .3048, (1, 1, 1, 1), f)}, .3048)
    PC.sawn_sandstone(); PC.write_exr(OUT / "data.exr", D)
    C = Counter(p.kind for p in P); vol = Counter()
    for p in P: vol[p.mat] += p.m.volume()
    extra = {}
    (OUT / "marks.exr").unlink(missing_ok=True)
    if RJ.MODE: PC.write_exr(OUT / "marks.exr", marks(S)[0]); extra = dict(marks="marks.exr")
    src, names = fingerprint(); C["eave strips"] = C.pop("granite_strip", 0)
    json.dump(dict(source=src, source_files=names, count=N, cols=COLS, rows=D.shape[0], kinds=C, volume_cf={k: round(v) for k, v in vol.items()}, yards={k: [list(v)] for k, v in world.V3_YARDS.items()}, phases=PHASE, **extra), open(OUT / "pieces.json", "w"), indent=1)
    np.savez(OUT / "check.npz", pos=pos, c=c, R=Rs, t0=t0, dur=dur)
    top = max(pos[i][2] + np.ptp(V[i] @ Rs[i].T, 0)[2] for i in range(N))
    print(N, "stones", tri, "triangles", dict(C), "| no room for", full, "| piles reach z", round(float(top), 1))


if __name__ == "__main__":
    main()
