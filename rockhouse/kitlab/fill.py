"""Fill every wall run of the v2 shell with stock lengths, course by course, and count the pieces.

A run is a stretch of one course between two fixed ends (a pier, a jamb, a corner or a rake). fill() tiles it from the
stock lengths so that no perpend sits within `lap` of a perpend in the course below. A run that cannot be tiled is
reported, never silently trimmed: those are the cut-to-fit closers the kit is trying to remove."""
import random
from collections import Counter
from . import plan as P

STOCK = {36: 1.0, 18: 1.7, 24: 5.0}           # sandstone lengths and how much the filler dislikes each. 24 is the closer: the 24 in
                                              # wythe and the 112 x 50 ft plan are not whole half blocks
XSTOCK = {36: 1.0, 18: 1.7, 24: 5.0, 30: 6.0} # cross walls need a second closer (30) because their door jambs are off the half-block lattice
GRANITE = {36: 1.0, 18: 1.7}                  # the granite skin needs no closer: its runs are whole half blocks
PREFS = [(a, b) for a in range(0, 36, 6) for b in range(0, 36, 6) if min((a - b) % 36, (b - a) % 36) >= 12]   # joint lattices for even and odd courses


def fill(a, b, avoid=(), stock=STOCK, lap=9, grid=P.MODULE, stack=40.0, rng=None, pref=None, off=0.6):
    """Lengths that tile [a, b], or None if no combination of stock lengths does. avoid = perpends of the neighbouring
    courses: a perpend within `lap` of one costs `stack`, so it is used only when nothing else fits. pref = where this
    course would like its perpends (inches modulo one block); one off that lattice costs `off`, which pushes the closers
    to the ends of the run, next to the corner or jamb, as a mason would set them. Returns the cheapest tiling."""
    n = round((b - a) / grid)
    if n < 0 or abs(a + n * grid - b) > 1e-6: return None
    if n == 0: return []
    bad = [any(abs(a + i * grid - j) < lap for j in avoid) for i in range(n + 1)]; best = [None] * (n + 1); best[0] = (0.0, [])
    for i in range(n):
        if best[i] is None: continue
        for l, c in stock.items():
            k = i + round(l / grid)
            if k > n: continue
            v = best[i][0] + c * (1 + rng.random() if rng else 1)
            if k < n: v += stack if bad[k] else off if pref is not None and round(a + k * grid - pref) % P.BLOCK else 0
            if best[k] is None or v < best[k][0]: best[k] = (v, best[i][1] + [l])
    return best[n][1] if best[n] else None


class Wall:
    """Counts pieces of one leaf. add(course index, a, b, ...) fills one run; `left`/`right` = "rake" puts a raking end
    piece (bottom 36, top 18) there. pref = (lattice for even courses, lattice for odd courses), see fill()."""
    def __init__(self, name, family, stock=STOCK, pref=None):
        self.name, self.family, self.stock, self.pref = name, family, stock, pref
        self.spec = Counter(); self.joints = {}; self.bad = []; self.runs = 0; self.length = 0.0; self.R = []

    @property
    def n(self):
        c = Counter(self.spec)
        for run in self.R:
            for l in run["r"]: c[(run["f"], l)] += 1
        return c

    def add(self, k, a, b, left="sq", right="sq", family=None, ahead=()):
        f = family or self.family; self.runs += 1; self.length += b - a
        if left == "rake" and right == "rake" and b - a <= 54:
            self.spec[(f + ".apex", round(b - a))] += 1; return
        if left == "rake": self.spec[(f + ".rake", 36)] += 1; a += 36
        if right == "rake": self.spec[(f + ".rake", 36)] += 1; b -= 36
        if b - a < -1e-6: self.bad.append((self.name, k, a, b)); return
        fixed = ([a] if left == "rake" else []) + ([b] if right == "rake" else [])       # the inner end of a raking stone is a perpend too
        run = dict(k=k, a=a, b=b, f=f, fixed=fixed, ahead=list(ahead), r=None); self._fill(run)
        if run["r"] is None: self.bad.append((self.name, k, a, b)); return
        self.R.append(run); self._put(run)

    def _joints(self, run):
        x = run["a"]; js = list(run["fixed"])
        for l in run["r"][:-1]: x += l; js.append(x)
        return js

    def _take(self, run):
        for j in self._joints(run): self.joints[run["k"]].remove(j)

    def _put(self, run): self.joints.setdefault(run["k"], []).extend(self._joints(run))

    def _fill(self, run, rng=None):
        k = run["k"]; old = run["r"]
        run["r"] = fill(run["a"], run["b"], list(self.joints.get(k - 1, ())) + list(self.joints.get(k + 1, ())) + run["ahead"], self.stock, rng=rng,
                        pref=self.pref[k % 2] if self.pref and not rng else None)      # a kick is free to move the closers anywhere
        if run["r"] is None: run["r"] = old

    def relax(self, passes=8, kicks=600, seed=1):
        """Refill each run against both neighbouring courses until no perpend stacks. The first fill only knows the
        courses already laid; this is the mason looking one course ahead. If plain refilling sticks, a run in an
        offending course is refilled with its closers shuffled, alone or together with a run it lies on (seeded, so the
        result is repeatable), and the change is kept only when the wall has no more stacked perpends than before."""
        for _ in range(passes):
            if not self.stacked(): break
            changed = False
            for run in self.R:
                old = run["r"]; self._take(run); self._fill(run); self._put(run); changed |= run["r"] != old
            if not changed: break
        rng = random.Random(seed); s0 = self.stacked() if kicks else 0
        for _ in range(kicks):
            if not s0: break
            hot = {k for k, js in self.joints.items() for j in js for d in (-1, 1) for i in self.joints.get(k + d, ()) if abs(i - j) < 9}
            run = rng.choice([r for r in self.R if r["k"] in hot]); group = [run]
            near = [r for r in self.R if abs(r["k"] - run["k"]) == 1 and r["a"] < run["b"] and r["b"] > run["a"]]
            if near and rng.random() < .6: group.append(rng.choice(near))
            keep = [list(r["r"]) for r in group]
            for r in group: self._take(r)
            for r in group: self._fill(r, rng); self._put(r)
            s1 = self.stacked()
            if s1 <= s0: s0 = s1
            else:
                for r, old in zip(group, keep): self._take(r); r["r"] = old; self._put(r)
        return self

    def closers(self): return sum(v for (f, l), v in self.n.items() if l not in (P.BLOCK, P.HALF))

    def stacked(self):
        """Perpends that sit within 9 in of one in the course below (bond defects)."""
        return sum(1 for k, js in self.joints.items() for j in js for i in self.joints.get(k - 1, ()) if abs(i - j) < 9)


def cut(a, b, holes):
    """[a, b] minus the holes, as a list of intervals."""
    out = [(a, b)]
    for h0, h1 in sorted(holes):
        out = [seg for s0, s1 in out for seg in ((s0, min(s1, h0)), (max(s0, h1), s1)) if seg[1] - seg[0] > 1e-6]
    return out


def courses(z0, z1): return [(k, z0 + P.COURSE * i) for i, k in enumerate(range(round(z0 / P.COURSE), round(z1 / P.COURSE)))]


def openings(wall):
    """(a, b, z0, z1) along the wall in inside coordinates."""
    return [(c - w / 2, c + w / 2, z0, z1) for n, c, w, z0, z1 in P.OPENINGS if n == wall]


def holes(ops, z, sills=True):
    """Stretches of the course whose bottom is at z that standard pieces do not fill: the opening itself, the through-wall
    sill course under it and the flat-arch head course over it (springers reach 18 in past each jamb)."""
    h = [(a, b) for a, b, z0, z1 in ops if z0 <= z < z1]
    h += [(a - P.HALF, b + P.HALF) for a, b, z0, z1 in ops if abs(z - z1) < 1e-6]
    if sills: h += [(a, b) for a, b, z0, z1 in ops if abs(z + P.COURSE - z0) < 1e-6]
    return h


def tuned(build):
    """Build one wall with each pair of joint lattices (even courses, odd courses) and keep the one that bonds with no
    stacked perpend and the fewest closers."""
    tries = []
    for pref in [None] + PREFS:
        w = build(pref).relax(kicks=0); tries.append(((len(w.bad), w.stacked(), w.closers(), sum(w.n.values())), len(tries), w))
    tries.sort(key=lambda t: t[:2])
    if not tries[0][0][1]: return tries[0][2]
    for key, _, w in tries[:6]:                                       # none is clean: shuffle the closers of the best few
        if not w.relax().stacked(): return w
    return min((t[2] for t in tries[:6]), key=lambda w: (len(w.bad), w.stacked(), w.closers()))


def shell(piers=P.PIER_X, doors=P.XDOORS, plank_z0=P.PLANK_Z0, stock=STOCK, xstock=XSTOCK, granite=GRANITE):
    """All coursed walls of the shell. Returns (walls, extras) where extras counts the opening pieces."""
    W = {}; X = Counter(); base = P.LEVELS["rock"]; eave = plank_z0 - P.TS * P.TAN          # roof underside at the outer sandstone face: 399
    rake_ok = abs(eave / P.COURSE - round(eave / P.COURSE)) < 1e-6
    full = int(eave // P.COURSE) * P.COURSE

    def skin_long(side):          # granite skin, south and north: panels between the piers (the piers are bonded through the skin to the sandstone)
        def build(pref):
            w = Wall("skin " + side, "GW", granite, pref); ops = openings(side)
            for (_, x0), (x1, _) in zip(piers[:-1], piers[1:]):
                for k, z in courses(base, full - P.COURSE):
                    for a, b in cut(x0, x1, holes(ops, z)): w.add(k, a, b)
                for a, b in cut(x0, x1, holes(ops, full - P.COURSE)): w.add(round(full / P.COURSE) - 1, a, b, family="GWT")     # bevelled top course under the soffit
            return w
        return build

    def skin_gable(side):         # granite skin, gables: between the corner piers, then the rake
        def build(pref):
            w = Wall("skin " + side, "GW", granite, pref); ops = [(a + P.TS, b + P.TS, z0, z1) for a, b, z0, z1 in openings(side)]; run = P.D + 2 * P.TS
            _rake(w, ops, 0, run, full, eave, rake_ok)                 # the rake fixes where its stones end, so fill it first and work down
            for k, z in reversed(courses(base, full)):
                for a, b in cut(0, run, holes(ops, z)): w.add(k, a, b)
            return w
        return build

    def sand(side):               # sandstone outer wythe: the corners lap on alternate courses
        def build(pref):
            w = Wall("sand " + side, "SH", stock, pref); ops = openings(side); long = side in "SN"; n = P.L if long else P.D
            if not long: _rake(w, ops, -P.TS, n + P.TS, full, eave, rake_ok, step=True)       # stepped top: level seats for the planks, square-ended bars
            for k, z in reversed(courses(P.LEVELS["basement"], full)):
                thru = (k % 2 == 0) == long; a0, b0 = (-P.TS, n + P.TS) if thru else (0, n)
                for a, b in cut(a0, b0, holes(ops, z)): w.add(k, a, b, family="SH" if z >= base else "SW")          # below rock level there is no skin: plain bar
            if long:                                                                                                  # wedge course that closes the wall head under the planks
                for a, b in cut(-P.TS, n + P.TS, holes(ops, full)): w.add(round(full / P.COURSE), a, b, family="SWT")
            return w
        return build

    def cross(name):              # cross walls: full height, stepped (square-ended) top that seats the planks
        def build(pref):
            w = Wall("cross " + name, "SW", xstock or stock, pref); ops = [(c - d / 2, c + d / 2, z0, z1) for n, c, d, z0, z1 in doors if n == name]
            for k, z in courses(P.LEVELS["basement"], P.z_plank(P.D / 2) - (P.PLANK_Z0 - plank_z0)):
                step = max(0.0, (z + P.COURSE - plank_z0) / P.TAN); step = -(-step // P.MODULE) * P.MODULE
                if P.D - 2 * step < P.HALF: break
                hs = [(a, b) for a, b, z0, z1 in ops if z0 <= z < z1] + [(a - 6, b + 6) for a, b, z0, z1 in ops if abs(z - z1) < 1e-6 and b - a <= 42]
                for a, b in cut(step, P.D - step, hs): w.add(k, a, b)
            return w
        return build

    for side in "SN": W["skin " + side] = tuned(skin_long(side))
    for side in "WE": W["skin " + side] = tuned(skin_gable(side))
    for side in "SNWE": W["sand " + side] = tuned(sand(side))
    for name in ("CW", "CE"):
        W["cross " + name] = tuned(cross(name))
        for n, c, d, z0, z1 in doors:
            if n != name: continue
            if d <= 42: X[("SL", round(d) + 12)] += 1                                                               # one-piece lintel, 6 in bearings
            else: X[("SAV", 16)] += 16; X[("SAS", 24)] += 2                                                         # the 20 ft kitchen arch: voussoirs and springers
    # --- pieces at the outside openings: through-wall granite sill bars and a five- or seven-piece flat arch
    for side in "SNWE":
        for a, b, z0, z1 in openings(side):
            X[("GSL", 36)] += round((b - a) / P.BLOCK); X[("GHS", 36)] += 2; X[("GHV", 18)] += 2 if b - a <= 72 else 4; X[("GHK", 36)] += 1
    return W, X


def _rake(w, ops, a0, b0, z0, eave, ok, fam=None, step=False):
    """Courses of a gable above the eave: each is one half block shorter at both ends than the one below. step=True
    ends each course square one half block further in (a stepped top) instead of with a raking stone."""
    if not ok: w.bad.append((w.name, "rake", "the roof line misses the course joints: every raking stone is a special")); return
    i = 0
    while b0 - a0 - 2 * P.HALF * i >= P.BLOCK - 1e-6:
        z = z0 + P.COURSE * i; a, b = a0 + P.HALF * i, b0 - P.HALF * i; k = round(z / P.COURSE)
        segs = cut(a, b, holes(ops, z))
        if step: segs = cut(a + P.HALF, b - P.HALF, holes(ops, z))
        for s0, s1 in segs:                                           # ahead: where the raking stones of the next course will end
            if step: w.add(k, s0, s1, family=fam)
            else: w.add(k, s0, s1, "rake" if s0 == a else "sq", "rake" if s1 == b else "sq", family=fam, ahead=(a + P.HALF + P.BLOCK, b - P.HALF - P.BLOCK))
        i += 1


# ---------- piers ----------
def piers(stock=STOCK, depth_extra=P.TG, xs=P.PIER_X):
    """Granite buttress piers in plain blocks, bonded through the skin zone to the sandstone face (so no skin stands
    behind a pier and the thrust crosses solid stone). A 36 in pier is one row of 36 x 21 blocks along the thrust; wider
    piers add an 18 or 24 in row, which swaps sides on alternate courses. The top steps down one half block per course
    under the roof. Keys are (row width, length): a plain cuboid. The first block of each run stands in the skin plane,
    where a skin panel ends against it on one or both sides: it takes the baffle kerf of the wall bar in that side."""
    w = Wall("piers", "GC", stock); top = P.PLANK_Z0 - P.TS * P.TAN; row = 0; w.kerfs = {}      # kerfs: skin panels that end against each row
    for side in "SN":
        for (x0, x1), d in zip(xs, P.PIER_DEPTH[side]):
            wide = x1 - x0; rows = [36] + ([wide - 36] if wide > 36 else [])
            for rw in rows:
                row += 1; w.kerfs[row] = 2 if len(rows) == 1 else 1
                for k, z in courses(P.LEVELS["rock"], top):
                    reach = min(d + depth_extra, (top - z - P.COURSE) / P.TAN)
                    if reach < P.HALF - 1e-6: continue
                    a = row * 10000.0; w.add(k + row * 100, a, a + reach, family="GC%d" % rw)
    return w


# ---------- roof ----------
def roof():
    """Counts of the roof bars, eave, ridge and verge trims and the planks. Lengths along the roof are counted in half
    bars: a course an odd number of halves long takes one half bar (at alternate ends); an even one takes none or two."""
    n = Counter(); x0, x1 = P.ROOF_X; hv = (x1 - x0) / P.HALF; nc = (P.D / 2 - P.EAVE["wing"]) / P.HALF; hall = (P.EAVE["wing"] - P.EAVE["hall"]) / P.HALF
    hh = (P.HALL_ROOF_X[1] - P.HALL_ROOF_X[0]) / P.HALF; off = (P.HALL_ROOF_X[0] - x0) / P.HALF
    assert all(abs(v - round(v)) < 1e-6 for v in (hv, nc, hall, hh, off)), "roof is off the half-block lattice"
    hv, nc, hall, hh, off = (round(v) for v in (hv, nc, hall, hh, off))

    def course(h, k, start=0):                                               # (bars, half bars) of course k over h halves starting `start` halves from the roof end
        lead = (start + k) % 2; tail = (h - lead) % 2; return (h - lead - tail) // 2, lead + tail

    for side in range(2):
        for k in range(1, nc - 1):                                            # field courses between the eave course and the ridge course
            b, h = course(hv, k); n[("GR", 36)] += b; n[("GR", 18)] += h
    for k in range(hall):                                                     # hall zone, south: the wing-eave line is a field course there, then three more
        b, h = course(hh, k, off); n[("GR", 36)] += b; n[("GR", 18)] += h
    n[("GRE", 18)] = 2 * hv                                                   # eave units (hall south eave included: the same length along x)
    n[("GRR", 18)] = hv                                                       # ridge saddle units
    n[("GRV", 28)] = 2 * 2 * nc + 2 * hall                                    # verge cover strip, one per course end
    # planks: one per bay per course, under every course (the eave block has a leg that covers the plank ends, as in v2).
    # The end-bay plank runs on over the gable to the verge in one piece: a separate verge plank would tip (see the report).
    S = P.SUPPORTS; ends = (x0 + P.PLANK_END, x1 - P.PLANK_END)
    for i, (a, b) in enumerate(zip(S[:-1], S[1:])):
        a = ends[0] if i == 0 else a; b = ends[1] if i == len(S) - 2 else b; inhall = a >= P.CROSS[0] and b <= P.CROSS[1]
        n[("SPH" if inhall else "SP", b - a)] += 2 * nc + (hall if inhall else 0)
    n[("SPE", P.CROSS[0] - P.HALL_ROOF_X[0] - P.PLANK_END)] = 2 * hall         # short planks on the cross-line piers at each side of the hall roof
    return n, dict(blocks=hv / 2, courses=nc, hall_courses=hall, hall_blocks=hh / 2)
