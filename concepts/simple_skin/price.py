"""What v2's roof would cost with v3's kind of skin: plain lapped granite slabs from rib line to rib line, on stepped granite rafters over the ribs (README.md). v2's own price book and code; v2's bill of 2026-12-24.
python concepts/simple_skin/price.py [thickness of the slabs, in]"""
import copy, json, math, os, sys
from pathlib import Path
MAIN = Path(os.environ.get("RH_MAIN", Path(__file__).resolve().parents[2])); sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from rockhouse import cost as K
BILL = json.loads((MAIN / "out/v2/bill.json").read_text()); OLD = ("granite_roof", "granite_verge", "granite_eave", "granite_ridge", "granite_strip", "granite_strut")
LINES = [-4.75, 9, 18, 27, 37, 50, 62, 75, 85, 94, 103, 116.75]                       # ft: the ribs, cross walls and, at the ends, the verges; the end slabs overhang the gables
COS = math.cos(math.radians(49.4)); EXP, LAP = 2 * 27.6586 / 12, .75                  # exposed: two of v2's courses, so that its planks and their slots stay; lap as in v3
SLOPES = [(-4.75, 116.75, 37.5)] * 2 + [(34.25, 77.75, 7.5)]                          # from, to, ft in plan from eave to ridge: both sides, and the hall's deeper eave on the south


def piece(kind, name, n, dims, passes=6, positioned=0, v=None, a=None, reject=False):
    x, y, z = dims; return dict(kind=kind, name=name, count=round(n), ft3=v or x * y * z, ft2=a or 2 * (x * y + y * z + x * z), faces=passes, passes=passes, positioned=positioned, reject=reject, chiral=False)


def new(t=.75):
    P = []; w = EXP + LAP; rows = [math.ceil(r / COS / EXP) for *_, r in SLOPES]; n = {}
    for (a, b, r), k in zip(SLOPES, rows):
        for u, v in zip(LINES, LINES[1:]):
            u, v = max(u, a), min(v, b)
            if v - u > 1: n[round((v - u) * 2) / 2] = n.get(round((v - u) * 2) / 2, 0) + k
    P += [piece("granite_roof", f"slab {l:g} ft", c, (l, w, t), 6 + 2 + 3 + 1) for l, c in sorted(n.items())]                 # two slots for the loose strips, the groove for its keys, a drip under the lower edge
    inner = len(LINES) - 2; raf = sum(k * (inner if a < 0 else 3) for (a, *_), k in zip(SLOPES, rows)); tilt = t + .04
    P += [piece("granite_roof", "rafter stone, stepped, with a gutter", raf + 2 * sum(rows[:2]), (EXP, 1.18, .25 + tilt / 2), 6 + 4)]                                                                    # the last: over the gables
    P += [piece("granite_strut", "stub through the insulation", 4 * (raf + 2 * sum(rows[:2])), (.33, .33, 1.2)), piece("granite_strip", "loose strip in a slab joint", raf, (w, .33, .035)), piece("granite_strut", "key, half", 4 * raf, (.25, .25, .5))]
    P += [piece("granite_strip", "strip that closes the gap behind a slab's head", sum(k * (b - a) / 6 for (a, b, _), k in zip(SLOPES, rows)), (6, .33, .33)), piece("granite_verge", "barge stone over the planks' ends", 2 * sum(rows[:2]), (EXP, 1.0, 1.5), 8)]
    P += [piece("granite_ridge", "ridge stone", 11, (11, 3.9, .75), 8)]; return P, rows, w


def run(t=.75, sc="mid"):
    B = copy.deepcopy(BILL); r0 = K.price(B, sc); old = [p for p in B["pieces"] if p["kind"] in OLD]; B["pieces"] = [p for p in B["pieces"] if p["kind"] not in OLD]; r1 = K.price(B, sc); P, rows, w = new(t); B["pieces"] += P; r2 = K.price(B, sc); return r0, r1, r2, old, P, rows, w


if __name__ == "__main__":
    for t in ([float(a) / 12 for a in sys.argv[1:]] or [.75, 1.]):
        for sc in ("low", "mid", "high"):
            r0, r1, r2, old, P, rows, w = run(t, sc)
            if sc == "low": print(f"slabs {t * 12:g} in thick, {w:.2f} ft wide, {rows} rows; {sum(p['count'] for p in old):,} stones in {len(old)} shapes become {sum(p['count'] for p in P):,} in {len(P)}; {sum(p['count'] * p['ft3'] for p in old):,.0f} ft3 become {sum(p['count'] * p['ft3'] for p in P):,.0f}; heaviest {max(p['ft3'] for p in P) * .0283 * 2.7:.1f} t")
            print(f"  {sc:5s} house {r0['total'] / 1e6:7.2f}M; its roof skin now {(r0['total'] - r1['total']) / 1e6:6.2f}M, new {(r2['total'] - r1['total']) / 1e6:6.2f}M, house then {r2['total'] / 1e6:7.2f}M: saves {(r0['total'] - r2['total']) / 1e6:6.2f}M")
        for p in P: print(f"    {p['count']:5d} x {p['name']:48s} {p['ft3']:6.2f} ft3 {p['ft2']:6.1f} ft2, {p['passes']} passes")
