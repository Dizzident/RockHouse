"""Roof water study (owner, 2026-12-22): can rain, wind, wear, blockage or ice get water past the granite roof skin?
The real stones of rockhouse.pieces are cut into 3/16 in cells in six places; core.c finds where rain strikes, what drains, and how much head wind must supply to lift
water before it reaches the drained cavity over the insulation. Nothing in rockhouse/ uses this.
  uv run python concepts/roof_water/water.py ZONE OPTION STUDY      zones: zones(); options: A today, A2 today with a 1 in gutter, B one loose strip, D is A2 with a loose strip behind the lap, H the house as built since 2026-12-22 (all-stone roof: the kit's own strips behind the lap, 54 in verge bars, plate struts); studies: leak, age, ice; results to out/roof_water/*.json"""
import ctypes, json, math, subprocess, sys, tempfile, os
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path[:0] = [str(ROOT), str(ROOT / "concepts/roof_joint")]
from manifold3d import Manifold
from rockhouse.model import House
from rockhouse import stone, heater as HT
OUT = ROOT / "out/roof_water"; OUT.mkdir(parents=True, exist_ok=True); V = float(os.environ.get("CELL", 3 / 16)); MM = V * 25.4
SO = OUT / "core.so"
if not SO.exists() or SO.stat().st_mtime < (Path(__file__).parent / "core.c").stat().st_mtime:
    t = f"{SO}.{os.getpid()}"; subprocess.run(["gcc", "-O3", "-shared", "-fPIC", "-o", t, str(Path(__file__).parent / "core.c"), "-lm"], check=True); os.replace(t, SO)
C = ctypes.CDLL(str(SO)); C.least.restype = ctypes.c_int64; P = lambda a: a.ctypes.data_as(ctypes.c_void_p) if a is not None else None; d_ = ctypes.c_double
DN = 13.75             # option D: depth of its strip below the weather face (in)
SIDE = float(os.environ.get("SIDE", .1875))           # head used in crossing a draining surface sideways, per unit of distance: about the 10 degree fall of the wash (3/16; ASSUMED)


def shell(opt):
    """The house's stones, with the roof's field and eave bars of option A (today) or B (one loose strip, concepts/roof_joint)."""
    if opt == "B":
        import study; real = stone.roof_bar
        def bar(J, kind="field", L=None, left=True, right=True, leg=None, top=False, end=False, over=False):
            if L in (None, 36) and left and right and not leg and not over and kind in ("field", "eave"): stone.roof_bar = real; m = study.option(J, kind, "B"); stone.roof_bar = bar; return m
            return real(J, kind, L, left, right, leg, top, end, over)
        stone.roof_bar = bar
    from rockhouse.pieces import Shell
    h = House()
    if opt == "D":                                                                  # A2 with one loose strip across the inner half of the lap, behind the gutter: a second line
        real_ = stone.roof_bar
        def bar_(J, kind="field", L=None, left=True, right=True, *a, **k):
            m = real_(J, kind, L, left, right, *a, **k); w = L or J.width
            if left: m -= Manifold.cube((2.5, .375, 180)).translate((-1, DN, -60))
            if right: m -= Manifold.cube((2.5, .375, 180)).translate((w - J.gap - 1.5, DN, -60))
            return m
        stone.roof_bar = bar_
    if opt in ("A2", "D"): h.p["stone_unit"]["roof"]["groove_d"] = 1.0       # today's joint with the gutter 1 in deep, not 2: it no longer cuts through the lip
    return Shell(h)


CX, CY = (float(os.environ.get(k, d)) for k, d in (("CX", 13), ("CY", 6)))         # where the fine box on one joint corner sits in the field
def zones(h):
    """name: (x0, x1, y0, y1) in inches; z follows the roof."""
    Z = [[round(v * 12) for v in z] for z in h.roof_zones]; e = Z[0][2]; r = h.D * 6; S = HT.STACK
    return dict(corner=(Z[0][0] + 100 + CX, Z[0][0] + 126 + CX, e + 142 + CY, e + 158 + CY), field=(Z[0][0] + 100, Z[0][0] + 148, e + 131, e + 171), eave=(Z[0][0] + 100, Z[0][0] + 148, e - 4, e + 72), ridge=(Z[0][0] + 100, Z[0][0] + 144, r - 26, r + 26), verge=(Z[0][0] - 3, Z[0][0] + 45, e + 131, e + 171),
                hallstep=(Z[1][0] - 22, Z[1][0] + 26, e - 22, e + 22), stack=(S["x"][0] * 12 - 19, S["x"][0] * 12 + 6, S["y"][0] * 12 - 26, S["y"][1] * 12 + 26))      # the whole stack from slope to slope: a cut through it would let the weather in at the cut (2026-12-22)


def fat_strip(S, p):
    """A kit strip drawn filling its kerf across (1/4 in is thinner than the cells hold): it leans on one face of the kerf in fact, and its ends keep their play."""
    J = S.kit.R; q = J.u["strip"]; t = q["t"]; q["t"] = q["kerf"] - .015
    try: m = stone.side_strip(J, "ridge" if p.code == "RBr" else "field")
    finally: q["t"] = t
    return m.transform(np.asarray(p.T))


class Zone:
    def __init__(self, S, name, opt="A"):
        h = S.h; self.h, self.name, self.opt = h, name, opt; x0, x1, y0, y1 = zones(h)[name]; f = lambda y: h.z_top(min(max(y / 12, -99), h.D / 2)) * 12
        z1 = max(f(y0), f(y1), f(min(y1, h.D * 6)) if y1 > h.D * 6 else -1e9) + (16 if name == "ridge" else 36 if name == "stack" else 12); th = 36 / math.cos(h.pitch) + 4; z0 = min(f(y0), f(min(y1, h.D * 12 - y1)) if y1 > h.D * 6 else 1e9) - (th if name != "eave" else 26); z0 = max(z0, z1 - 122)
        if name == "corner": z0 = f(y0) - 21 / math.cos(h.pitch); z1 = f(y1) + 3
        self.o = np.array([x0, y0, z0], float); self.n = tuple(int(round(q / V)) for q in (x1 - x0, y1 - y0, z1 - z0)); self.g = np.zeros(self.n, np.int16); self.pc = [None]
        lo, hi = self.o / 12, np.array([x1, y1, z1]) / 12
        for p in S.P:
            b = p.m.bounding_box()
            if p.kind == "granite_strip":
                if opt != "H": continue
                p.m = fat_strip(S, p)
            if p.kind != "steel" and all(b[i] < hi[i] and b[i + 3] > lo[i] for i in range(3)): self.put(p.m, p.kind, p.code, p.key)
        if opt in "BD": self.strips(S)
        self.hinge(); gl = np.broadcast_to((self.depth >= 19) & (self.depth < 32) & self.inroof, self.n); self.g[gl & (self.g == 0)] = -1        # cellular glass: a solid here (its dry board joints are not a barrier: water in the cavity is judged by where it runs)
        self.g0 = self.g.copy()

    def put(self, m, kind, code, key=None):
        """Fill the cells of one stone: cut it across x; between the x planes of its corners the section does not change."""
        self.pc.append((kind, code, key)); v = len(self.pc) - 1; X = np.unique(np.round(np.asarray(m.to_mesh().vert_properties)[:, 0] * 12, 3)); mt = m.transform([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0]])       # (y, z, x)
        for a, b in zip(X, X[1:]):
            ia, ib = (int(math.ceil((q - self.o[0]) / V - .5)) for q in (a, b)); ia, ib = max(ia, 0), min(ib, self.n[0])
            if ia >= ib: continue
            E = [(*(np.asarray(q) * 12 - self.o[1:]) / V, *(np.asarray(w) * 12 - self.o[1:]) / V) for pl in mt.slice((a + b) / 24).to_polygons() for q, w in zip(pl, np.roll(pl, -1, 0))]
            if E: E = np.array(E, float); C.fill(P(self.g), *self.n, P(E), len(E), ia, ib, ctypes.c_int16(v))

    def strips(self, S):
        """Option B's loose strips: 1/4 in thick, resting on the strip below, in the kerfs of every joint between two of its bars."""
        import study; K = self.h; J = S.kit.R; from rockhouse.pieces import roof_axes
        B = [p for p in S.P if p.code in ("RF", "REF") and self._near(p)]; L = J.course - .1
        for p in B:
            T = np.asarray(p.T); w = J.width; n1 = (study.FRONT if self.opt == "B" else DN) + study.KW; n0 = n1 - .36; k = J.slope; f0 = J.slope * DN + .06; L1 = J.course + J.lap - .1; q = stone.bar(stone._cs([(n0, f0), (n1, f0), (n1, f0 + L1), (n0, f0 + L1)]), w - J.gap - 1.43, w + 1.43) if self.opt == "D" else stone.bar(stone._cs([(n0, k * n0 + .06), (n1, k * n1 + .06), (n1, k * n1 + L), (n0, k * n0 + L)]), w - J.gap - study.KD + .07, w + study.KD - .07)
            self.put(q.transform(T), "strip", "RB")                                     # drawn filling its kerf (a 1/4 in strip is thinner than the cells can hold); it leans on the inner face of its kerfs, its foot on the wash of the course below

    def _near(self, p):
        b = p.m.bounding_box(); return all(b[i] * 12 < self.o[i] + self.n[i] * V + 40 and b[i + 3] * 12 > self.o[i] - 40 for i in range(3))

    def hinge(self):
        """Cells by place: depth n below the weather plane (in), and the targets: the drained cavity over the insulation, or anything lower."""
        nx, ny, nz = self.n; y = self.o[1] + (np.arange(ny) + .5) * V; z = self.o[2] + (np.arange(nz) + .5) * V; ym = np.minimum(y, self.h.D * 12 - y); top = self.h.z_top(0) * 12 + self.h.tan * ym
        self.depth = ((top[:, None] - z[None]) * math.cos(self.h.pitch)).astype(np.float32); leg = self.h.LEG * 12; e = self.h.roof_zones[0][2] * 12; self.inroof = np.broadcast_to((ym > e + leg)[:, None], self.depth.shape) if self.name in ("eave",) else np.ones(self.depth.shape, bool)
        self.cav = (self.depth > 18.3) & (self.depth < 19) & (self.inroof & (ym > e + leg + 2)[:, None] if self.name == "eave" else True)
        self.sup = np.broadcast_to(self.cav, self.n); x = self.o[0] + (np.arange(self.n[0]) + .5) * V; Z = self.h.roof_zones; zx = {"verge": Z[0][0] * 12, "hallstep": Z[1][0] * 12}.get(self.name)
        if self.name == "stack":
            y = self.o[1] + (np.arange(self.n[1]) + .5) * V; Q = HT.STACK; self.sup = np.broadcast_to((self.depth > 15) & (self.depth < 19), self.n) & ~((x > Q["x"][0] * 12 + 3)[:, None, None] & ((y > Q["y"][0] * 12 + 3) & (y < Q["y"][1] * 12 - 3))[None, :, None])      # not the flue; the joint round the stack counts: below it is the attic
        if zx is not None: self.sup = self.sup & (x > zx + 7)[:, None, None]                # inside the verge leg: beyond it is open air

    def rained(self, tilts=(0, 15, 30, 45, 60), sides=(0, .35, -.35)):
        r = np.zeros(self.n, np.uint8)
        sky = lambda j: int(np.argmax(self.depth[j] < -.1)) if (self.depth[j] < -.1).any() else self.n[2]
        lo = 0 if self.name == "eave" else sky(0); hi = sky(-1)
        for t in tilts:
            for s in sides:
                for sg in ((1, -1) if self.name in ("ridge", "stack") and t else (1,)): C.rain(P(self.g), P(r), *self.n, d_(s * math.tan(math.radians(max(t, 20)))), d_(sg * math.tan(math.radians(t))), lo, hi)
        return r

    def outside(self, r):
        """Where water has left the roof: struck by rain, or in the open air below the eave."""
        o = r.copy()
        o[:, 0, :] = 1                                                          # the cut across the slope: water runs on down the roof
        if self.name in ("ridge", "stack"): o[:, -1, :] = 1
        if self.name == "verge": o[0] = 1
        return o

    def head(self, r=None, extra=0, tgt=None, hmax=420.0, src=None, outs=None):
        """(least lift in mm of water that brings it to a target, its path [(x, y, z, depth) in]); None if hmax does not."""
        r = self.rained() if r is None else r; o = self.outside(r) if outs is None else outs; D = np.empty(self.n, np.int16); C.spill(P(self.g), P(o), P(D), *self.n); t = (self.sup & (self.g == 0) if tgt is None else tgt).astype(np.uint8)
        self.D = D; A = np.empty(self.n, np.int16); F = np.empty(self.n, np.uint8); C.falls(P(self.g), P(F), *self.n); par = np.empty(self.n, np.int32)
        i = C.least(P(self.g), P(r if src is None else src), P(D), P(F), P(t), P(A), P(par), *self.n, int(hmax / MM * 16), int(round(16 * SIDE)), 2 if self.name in ("ridge", "stack") else 1)
        if i < 0: return None, []
        b = float(A.ravel()[i]) / 16 * MM; W = []; pf = par.ravel(); self.A = A
        while i >= 0 and len(W) < 20000: x, y, z = np.unravel_index(i, self.n); W.append((x, y, z)); i = pf[i]
        W = W[::-1]; W = np.array(W); return round(b, 1), [[*(round(float(q), 1) for q in self.o + (w + .5) * V), round(float(self.depth[w[1], w[2]]), 1)] for w in W[:: max(1, len(W) // 40)]]


def seams(z):
    """Worst case for stone laid on stone: no bed is watertight, so a film passes every contact between two stones (one cell opened each side)."""
    g = z.g; o = np.zeros(z.n, bool)
    for ax in range(3):
        a = [slice(None)] * 3; b = list(a); a[ax] = slice(1, None); b[ax] = slice(None, -1); a, b = tuple(a), tuple(b); d = (g[a] != g[b]) & (g[a] > 0) & (g[b] > 0); o[a] |= d
    g[o] = 0


def bars(z, S): return [p for p in S.P if p.kind in ("granite_roof", "granite_eave") and p.code in ("RF", "REF") and z._near(p)]


def choke(z, S, what):
    """Grit, moss or ice in the drains of every bar: the weep through the land, or the gutter as well."""
    J = S.kit.R; k = J.slope; c = J.course; gx = J.side_lap / 2 + J.gap + 1 - J.groove_w / 2; a = gx + J.width / 2; keep = z.g.copy()
    for p in bars(z, S):
        hw = max(.75, J.groove_w / 2); n0, n1 = J.lip - J.land, J.lip; m = stone.bar(stone._cs([(n0, c + k * n0), (n1, c + k * n1), (n1, c + k * n1 + J.gap), (n0, c + k * n0 + J.gap)]), a - hw, a + hw)
        if what == "gutter": m += Manifold.cube((J.groove_w, J.groove_d + .1, 27.6)).translate((gx - J.groove_w / 2, J.side_lip + J.gap - .1, 14.0))
        z.put(m.scale((1 / 1,) * 3).transform(np.asarray(p.T)), "debris", what)
    z.g[keep != 0] = keep[keep != 0]


def leak(z, S):
    R = {}; r = z.rained(); R["direct_rain_cells"] = int((r.astype(bool) & z.sup & (z.g == 0)).sum()); R["target_cells"] = int((z.sup & (z.g == 0)).sum()); R["as_built"], R["path"] = z.head(r)
    if z.opt != "B":
        choke(z, S, "weep"); R["weeps_blocked"] = z.head(z.rained())[0]; choke(z, S, "gutter"); R["gutters_blocked"] = z.head(z.rained())[0]
    B = sorted(bars(z, S), key=lambda p: sum(abs((p.m.bounding_box()[i] + p.m.bounding_box()[i + 3]) * 6 - z.o[i] - z.n[i] * V / 2) for i in (0, 1)))
    if B and z.name != "corner":
        key = {q[2]: i for i, q in enumerate(z.pc) if q}; b = key.get(B[0].key)
        if b: z.g[:] = z.g0; z.g[z.g == b] = 0; z.put(B[0].m.translate((.3 / 12, 0, 0)), "granite_roof", "shifted"); R["one_bar_slid_0.3in"] = z.head(z.rained())[0]
    z.g[:] = z.g0; seams(z); R["beds_leaking"] = z.head(z.rained())[0]
    # The second line (the roof's glass boards) is judged in boards.py: here the glass is one solid with no joints, so it would always seem tight.
    return R


def age(z, S):
    """Wear in steps: granite within the step's loss of a rain-struck cell goes (edges lose from both sides). In the open the loss is RATE mm in 1,000 years;
    inside a joint narrower than 1 1/2 in, where drops do not beat and grit does not blow, it is SHELTER of that (unknown: both ends are run)."""
    from scipy.ndimage import distance_transform_edt as edt
    mm, sh = float(os.environ.get("RATE", 8.7)), float(os.environ.get("SHELTER", 1)); step = 1000 if sh == 1 else 2000; gran = np.array([False] + [q[0].startswith("granite") or q[0] == "strip" for q in z.pc[1:]] + [False]); L = []; a = b = 0.0; e32 = lambda m: edt(m).astype(np.float32)
    for yr in range(0, 10001, step):
        r = z.rained().astype(bool); L.append(dict(year=yr, direct=int((r & z.sup & (z.g == 0)).sum()), lift=z.head(r.astype(np.uint8))[0]))
        if yr == 10000 or L[-1]["direct"] > 200: break
        big = e32(z.g == 0) > .75 / V; op = r & (e32(~big) <= .85 / V); del big; a += mm * step / 1000 / MM; b += sh * mm * step / 1000 / MM
        cut = e32(~op) <= a
        if b >= 1: cut |= e32(~r) <= b; b -= math.floor(b)
        a -= math.floor(a); z.g[cut & gran[z.g]] = 0
    z.sect(f"age_{mm:g}_{sh:g}"); return dict(rate=mm, shelter=sh, steps=L)


def ice(z, S):
    """An ice sheet over the lowest 14 in of the slope, frozen into the joints it covers, as thick as named (in): does the melt that ponds behind it get in with no wind?"""
    R = {}; y = z.o[1] + (np.arange(z.n[1]) + .5) * V
    for t in (0.5, 1, 2, 4, 8):
        z.g[:] = z.g0; r = z.rained((0,)); low = y < y[0] + (18 if z.name == "eave" else 14); m = np.broadcast_to((z.depth > -t) & (z.depth < float(os.environ.get("ICE", 11.4))) & low[:, None], z.n); z.g[m & (z.g == 0)] = len(z.pc) - 1; r[z.g != 0] = 0; R[str(t)], R[f"path{t}"] = z.head(r)
    return R


def sect(self, tag):
    from PIL import Image; rng = np.random.default_rng(3); pal = rng.integers(90, 215, (len(self.pc) + 1, 3)).astype("u1"); pal[0] = 255; g = self.g[self.n[0] // 3].T[::-1].copy(); a = pal[np.clip(g, 0, len(self.pc))]; a[g == -1] = (60, 60, 60); g0 = self.g0[self.n[0] // 3].T[::-1]; a[(g == 0) & (g0 > 0)] = (255, 205, 190)
    Image.fromarray(a).save(OUT / f"{tag}_{self.name}_{self.opt}.png")


Zone.sect = sect
if __name__ == "__main__":
    name, opt, what = sys.argv[1:4]; S = shell(opt); z = Zone(S, name, opt); z.pc.append(("ice", "ice", None)); res = dict(leak=leak, age=age, ice=ice)[what](z, S); (OUT / f"{what}_{name}_{opt}{os.environ.get('TAG', '')}.json").write_text(json.dumps(res)); print(name, opt, what, {k: v for k, v in res.items() if "path" not in k})
