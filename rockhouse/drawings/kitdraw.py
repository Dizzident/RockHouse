"""The stones of the model, cut and seen, for the drawings.

Every stone drawn through here is a catalogue solid set in place by pieces.Shell, so every joint on a sheet is where the
model puts it. A view is a 3 x 4 matrix from world feet to (u, v, d): u and v are the drawing axes and d points at the
viewer. cut() slices the stones on d = 0; seen() projects whole stones on to the drawing plane, far ones first."""
import numpy as np
import shapely.geometry as sg
from shapely.ops import unary_union
from ..pieces import Shell

MAT = {"granite": "granite", "granite_roof": "granite", "granite_smooth": "granite", "sandstone": "sandstone", "stainless": "steel"}
_CACHE = {}


class Model:
    def __init__(self, h):
        self.h = h; self.S = Shell(h); self.P = self.S.P; self.K = self.S.kit
        self.B = np.array([p.m.bounding_box() for p in self.P])                      # x0 y0 z0 x1 y1 z1, feet


def model(h):
    """The Shell of this house, built once."""
    k = id(h)
    if k not in _CACHE: _CACHE.clear(); _CACHE[k] = (h, Model(h))
    return _CACHE[k][1]


def view(h, kind, at=0.0):
    """S, N, W, E: elevations from outside (u runs left to right as seen). x: section at x = at looking west (u = y).
    y: section at y = at looking north (u = x). z: plan at z = at looking down (u = x, v = y)."""
    L, D = h.L, h.D
    M = {"S": [[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0]], "N": [[-1, 0, 0, L], [0, 0, 1, 0], [0, 1, 0, 0]],
         "W": [[0, -1, 0, D], [0, 0, 1, 0], [-1, 0, 0, 0]], "E": [[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0]],
         "x": [[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, -at]], "y": [[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, at]],
         "z": [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, -at]]}[kind]
    return np.array(M, float)


def _boxes(Mo, M):
    """(u0, v0, d0, u1, v1, d1) of every piece in view M."""
    B = Mo.B; C = np.stack([B[:, [i, j, k]] for i in (0, 3) for j in (1, 4) for k in (2, 5)], 1)      # n x 8 x 3
    Q = C @ M[:, :3].T + M[:, 3]; return np.c_[Q.min(1), Q.max(1)]


def geom(cs):
    """CrossSection -> shapely: outer rings counter-clockwise, holes clockwise."""
    pos, neg = [], []
    for r in cs.to_polygons():
        r = np.asarray(r)
        if len(r) < 3: continue
        a = .5 * np.sum(r[:, 0] * np.roll(r[:, 1], -1) - np.roll(r[:, 0], -1) * r[:, 1]); p = sg.Polygon(r).buffer(0)
        if abs(a) > 1e-9: (pos if a > 0 else neg).append(p)
    g = unary_union(pos) if pos else sg.Polygon()
    return g.difference(unary_union(neg)) if neg else g


def _pick(Mo, M, sel, win):
    X = _boxes(Mo, M); ok = np.ones(len(X), bool)
    if win is not None: u0, v0, u1, v1 = win; ok &= (X[:, 3] > u0) & (X[:, 0] < u1) & (X[:, 4] > v0) & (X[:, 1] < v1)
    return [(i, X[i]) for i in np.nonzero(ok)[0] if sel(Mo.P[i])]


def cut(h, M, sel=lambda p: p.kind != "steel", win=None):
    """[(piece, polygon)] of the stones the plane d = 0 passes through."""
    Mo = model(h); out = []
    for i, b in _pick(Mo, M, sel, win):
        if b[2] < -1e-6 and b[5] > 1e-6:
            g = geom(Mo.P[i].m.transform(M).slice(0.0))
            if not g.is_empty: out.append((Mo.P[i], g))
    return out


def seen(h, M, sel=lambda p: p.kind != "steel", win=None, near=1e9, far=-1e9, key=None):
    """[(piece, outline, box)] of the stones wholly between d = far and d = near, in painting order: key(piece, box)
    (default: farthest first, then lowest first), so that nearer and upper stones cover what they hide."""
    Mo = model(h); out = []
    for i, b in _pick(Mo, M, sel, win):
        if b[5] <= near + 1e-6 and b[5] > far:
            g = geom(Mo.P[i].m.transform(M).project())
            if not g.is_empty: out.append((Mo.P[i], g, b))
    return sorted(out, key=key or (lambda q: (round(q[2][5], 2), q[2][1])))


GROUP = {"sandstone_wall": 0, "sandstone_rib": 0, "sandstone_plank": 0, "footing": 0, "granite_baffle": 0, "granite_wall": 1, "granite_head": 1, "granite_sill": 1,
         "granite_pier": 2, "granite_plank": 3, "granite_roof": 4, "granite_eave": 4, "granite_verge": 4, "granite_ridge": 5}


def elevation_key(q):
    """Skin, then piers (nearest last), then the roof in laying order, so each lip covers what it laps."""
    p, g, b = q; k = GROUP.get(p.kind, 0)
    if k == 2: return (k, round(b[5], 2), b[1], 0)
    if k >= 3: return (k, p.key[0] if k == 4 else 0, p.key[1] if k == 4 else b[1], 0)
    return (k, b[1], round(b[5], 2), 0)


def draw(v, items, fill=None, layer="joint", lw=None, z=2, hatch=True, clip=None):
    """Paint the pieces of cut() or seen(); fill: a material for all, a function of the piece, or None for their own."""
    for it in items:
        p, g = it[0], it[1]
        if clip is not None: g = g.intersection(clip)
        if g.is_empty: continue
        m = fill(p) if callable(fill) else fill or MAT.get(p.mat, "granite")
        v.poly(g, m, layer, lw=lw, z=z, hatch=hatch)


def counts(h, pre=None, kind=None):
    """{code: count} of the stones set, optionally only codes starting with `pre` or of one kind."""
    from collections import Counter
    return Counter(p.code for p in model(h).P if p.code and (pre is None or p.code.startswith(pre)) and (kind is None or p.kind == kind))


TONE = "sound granite that quarries refuse for its colour alone, sorted by tone: darkest at the eaves, palest at the ridge, no pink or rusty ones"


def bar_words(h):
    """The roof bars in a phrase, from the model."""
    from ..stone import roof_bars
    if roof_bars(h) != "bay": return f"{h.p['stone_unit']['roof']['width']:.0f} in long, one course high"
    B = model(h).K.bay; n = [q["n"] for q in B]; two = sum(q["courses"] == 2 for q in B)
    return f"{min(n)} to {max(n)} in long, {two} of the {len(B)} two courses high in one stone, most of those from rib to rib"
