"""The three small buildings, stone by stone, with v3's own code (concepts/v3_house): one bay, gable walls at the sides, lapped granite slabs from gable to gable.
v3's blocks.py is read and run here with one line left out (it assumes five bays), and nothing in concepts/v3_house is changed. Feet; x east, y north from the outer south face, z up from the floor.
`python concepts/small_building/shell.py` lists the stones."""
import copy, math, os, sys, types
from collections import Counter
from functools import lru_cache
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]; V3 = ROOT / "concepts/v3_house"; OUT = ROOT / "out/small_building"; OUT.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("WH_OUT", str(OUT)); os.environ.setdefault("RH_MAIN", "/games/Projects/RockHouse"); os.environ.pop("RH_FRONT", None)
for q in (ROOT, ROOT / "concepts/whole_house", V3): sys.path.append(str(q)) if str(q) not in sys.path else None

# v3's blocks.py, as the module "blocks" that its quant.py, plan.py and export.py import
_src = (V3 / "blocks.py").read_text(); _a = _src.index("h.frame = ("); _b = _src.index("; h.g = [", _a); _src = _src[:_a] + "h.frame = (0, 0)" + _src[_b:]
B = types.ModuleType("blocks"); B.__file__ = str(V3 / "blocks.py"); sys.modules["blocks"] = B; exec(compile(_src, B.__file__, "exec"), B.__dict__)
M_, F = B.M_, B.F
z = lambda k: k * 2 * M_                                                 # the top of course k over the floor, ft (a course is 720 mm)


def joints(a, b, below, shun=()):
    """v3's fill(), but the course is its own mirror image between a and b: the same costs, every way of cutting tried."""
    best = None
    def go(J):
        nonlocal best
        u = J[-1]
        if u == b:
            if any(a + b - q not in J for q in J): return
            c = 0.
            for p, q in zip(J, J[1:]):
                c += {4: 1., 3: 1.12, 2: 1.3, 1: 2.6}[q - p]
                if q != b: c += (50. if q in below else .35 * (q - 1 in below or q + 1 in below)) + 5. * (q in shun)
            if best is None or c < best[0]: best = (c, J)
            return
        for l in (4, 3, 2, 1):
            if u + l <= b: go(J + [u + l])
    go([a]); return best[1]


class Shell(B.House):
    """One bay. open_full: the south side is open from gable to gable, and the gable walls run to the south face in every course."""
    def __init__(h, bay, D, head, open_, open_full=False, **k):
        h._wall, h.open_full = False, open_full
        super().__init__(open_=open_, bays=(bay,), D=D, head=head * M_, front="now", **k)

    def wall(h, i):
        h._wall = True; super().wall(i); h._wall = False

    def lay(h, k, spans, O, below, shun=()):
        if h._wall and h.open_full: spans = [(0 if a == 1 else a, b) for a, b in spans]
        L = h.DM; hole = sorted((o[0], o[1]) for o in O if o[2] < h.rock + (k + 1) * h.c - .01 and o[3] > h.rock + k * h.c + .01); lin = sorted((o[0] - 1, o[1] + 1) for o in O if len(o) == 4 and abs(o[3] - h.rock - k * h.c) < .01)
        out, J, seg = [], set(), []
        for a, b in spans:
            cut = [(max(a, u), min(b, v), False) for u, v in hole if u < b and v > a] + [(max(a, u), min(b, v), True) for u, v in lin if u < b and v > a]; at = a
            for u, v, is_lintel in sorted(cut) + [(b, b, False)]:
                if u > at: seg.append((at, u))
                if is_lintel: out.append((u, v, True)); J |= {u, v}
                at = max(at, v)
        for a, b in seg:
            mirrored = (L - b, L - a)
            if mirrored == (a, b): q = joints(a, b, below, shun)
            elif mirrored in seg: q = joints(a, b, below, shun) if a + b < L else [L - x for x in joints(L - b, L - a, below, shun)][::-1]
            else: q = B.fill(a, b, below, shun)
            out += [(x, y, False) for x, y in zip(q, q[1:])]; J |= set(q)
        return out, J


# ------------------------------------------------------------ the three, and the fallback of the first
def _open(S=(), N=(), gable=()): return dict(S=[list(S)], N=[list(N)], walls=[list(gable), list(gable)])
DESIGNS = {
    # A: one bay of 11 modules, 12 deep, eaves at 8
    "A": dict(bay=11, D=12, head=8, open_=_open(S=[(-1, 11, 0., 99.)]), open_full=True),                      # no south wall at all: it passed, so this is A
    "A_piers": dict(bay=11, D=12, head=8, open_=_open(S=[(2, 8, 0., z(3))])),                                            # the fallback: a 6-module opening between two piers, under a lintel
    # B: the same shell; door and glass in the same 6-module opening, two small windows in each gable, the stove's pier between them
    "B": dict(bay=11, D=12, head=8, open_=_open(S=[(2, 8, 0., z(3))], gable=[(3, 5, z(1), z(3)), (7, 9, z(1), z(3))])),
    # C: one bay of 15, 16 deep, eaves at 10; slabs 10 3/4 in thick, so that their own weight stays within a fifth of their strength
    "C": dict(bay=15, D=16, head=10, t=.9, open_=_open(S=[(4, 10, 0., z(4))], N=[(3, 5, z(2), z(3)), (9, 11, z(2), z(3))], gable=[(5, 7, z(1), z(3)), (9, 11, z(1), z(3)), (5, 7, z(4), z(5)), (9, 11, z(4), z(5))])),
}
DESIGNS["C_thin"] = {**DESIGNS["C"], "t": .75}                                                                    # the cheaper variant, with the house's 9 in slab: it breaks that rule
NAMES = {"C_thin": "Guest cabin with 9 in slabs", "A": "Stone Room", "B": "Hut", "C": "Guest cabin", "A_piers": "Stone Room with two piers"}
BENCH = True


def bench(h):
    """A's seat: v3's whole blocks (4 x 2 x 1 modules) laid flat on the floor along the back and the sides; 14 in high, 28 in deep."""
    x0 = h.x0; at = lambda u: x0 + u * M_; n = h.LM; y = n - 3                  # modules from the outer west face; y: the front edge of the back seat
    boxes = [(1, y, 5, n - 1), (5, y, 7, n - 1), (7, y, 11, n - 1)]             # 4 + 2 + 4 across the back
    boxes += [(x, a, x + 2, a + 4) for x in (1, n - 3) for a in (1, 5)]          # 4 + 4 along each side
    for a, b, c, d in boxes:
        q = B.box(b * M_, 0., d * M_, M_); h.add(B.along_x(q, at(a), at(c)), "bench", "bench", "granite", poly=q)


@lru_cache(None)
def build(name, seat=True):
    h = Shell(**DESIGNS[name])
    if name.startswith("A") and seat: bench(h)
    return h


def eaves(h, name):
    """Loose granite strips that close the slot between the head of a long wall and the lowest slab: from .05 ft behind the wall's outer face to .05 ft short of its inner face (a strip only .4 ft deep slid at about 180 km/h of wind by hand, and was a sliver after 87 mm of wear), up to .03 ft under the slab at the strip's outer edge.
    They run between the two gable walls, in mirrored lengths. None on the open front of A. Kept apart from the house's own stones: priced on a line of their own."""
    n = DESIGNS[name]["bay"] - 1; J = joints(0, n, set()); x0 = h.X[0] + M_ / 2; z0 = h.head; z1 = h.head + h.nose + .05 * math.tan(h.b) - .03; out = []
    d = M_ - .1
    for part, y0 in (("S", .05), ("N", h.D - .05 - d)):
        if part == "S" and h.open_full: continue
        for a, b in zip(J, J[1:]):
            q = B.box(x0 + a * M_, z0, x0 + b * M_, z1); out.append(dict(m=B.along_y(q, y0, y0 + d), kind="eave", part=part, mat="granite", poly=q))
    return out


def closed(h, name):
    """The building with its strips, for the simulator and the drawings."""
    g = copy.copy(h); g.S = h.S + eaves(h, name); return g


def tonnes(p): return p["m"].volume() * F ** 3 * B.GAM[p["mat"]] / B.G


if __name__ == "__main__":
    for n in DESIGNS:
        h = build(n); top = max(p["m"].bounding_box()[5] for p in h.S); big = max(h.S, key=tonnes); L = h.X[-1] - h.X[0] + M_
        print(f"{n:7s} outside {L:.2f} x {h.D:.2f} ft, eaves {h.head:.2f}, ridge {top:.2f}; {len(h.S)} stones without keys and strips, {sum(map(tonnes, h.S)):.0f} t, heaviest {tonnes(big):.2f} t {big['kind']} {big['part']} ({', '.join(f'{v:.1f}' for v in (big['m'].bounding_box()[3] - big['m'].bounding_box()[0], big['m'].bounding_box()[4] - big['m'].bounding_box()[1]))} ft); {dict(Counter(p['kind'] for p in h.S))}")
