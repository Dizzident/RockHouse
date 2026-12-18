"""Choosing piece sizes so a few shapes build the whole house (the Lego problem).

  uv run python -m rockhouse.kit         -> out/v2/kit_study.json and a table

Four steps, each a function below:
1. quarry_yield: how many pieces of a size come out of a standard raw quarry block (three-axis guillotine packing,
   every orientation). Waste is paid for in raw stone, so it enters the cost directly.
2. rake_pitches: a roof pitch whose rise over half a block is a whole number of courses makes every sloped gable-end
   block the same shape (they just move up one course at a time). Otherwise every course needs its own rake cut.
3. choose_runs: a mixed-integer program (SciPy milp / HiGHS). Each wall run between corners and openings may take any
   length in its allowed range, on the module. In running bond, course A ends with r mod w and course B with
   (r - w/2) mod w, so a run's length decides which end pieces it needs. The program picks every run's length so the
   house needs the fewest end-piece types, paying for each type once (program, jig, first article) and for every
   inch a run moves away from its preferred length.
4. sweep: tries every block length and course height on the module and keeps the cheapest kit.
Dimensions are inches."""
import itertools
import json
import math
import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds
from .model import ROOT

QUARRY = {"granite": (118, 75, 63), "sandstone": (98, 59, 47)}      # typical gang-saw blocks, in (3.0 x 1.9 x 1.6 m; 2.5 x 1.5 x 1.2 m). ASSUMED
KERF = 0.25                                                           # in, diamond wire / blade


def quarry_yield(piece, block):
    """Share of a raw block that ends up as pieces of size `piece` (in), best of the six orientations."""
    best = 0
    for p in set(itertools.permutations(piece)):
        n = 1
        for d, b in zip(p, block): n *= int((b + KERF) // (d + KERF))
        best = max(best, n)
    return best * np.prod(piece) / np.prod(block), best


def rake_pitches(w, c, lo=40, hi=56):
    """Pitches (deg) where a block's half-length rises a whole number of courses: k*c over m*w/2."""
    out = set()
    for k in range(1, 7):
        for m in range(1, 7):
            a = math.degrees(math.atan(k * c / (m * w / 2)))
            if lo <= a <= hi: out.add((round(a, 2), k, m))
    return sorted(out)


def choose_runs(runs, w, module=6, per_type=4000, per_inch=150, limit=60):
    """runs: [(name, lo, hi, preferred)] in inches, on the module. Returns (lengths, end-piece types, cost)."""
    ends = {}; cand = []
    for j, (nm, lo, hi, pref) in enumerate(runs):
        for r in range(int(math.ceil(lo / module)) * module, int(hi) + 1, module):
            ea, eb = r % w, (r - w // 2) % w
            need = [e for e in (ea, eb) if e]
            for e in need: ends.setdefault(e, len(ends))
            cand.append((j, r, need, abs(r - pref) * per_inch))
    nz, ne = len(cand), len(ends)
    if nz == 0: return None
    c = np.r_[[q[3] for q in cand], np.full(ne, per_type)]
    A, lb, ub = [], [], []
    for j in range(len(runs)):                                   # each run takes exactly one length
        row = np.zeros(nz + ne); row[[i for i, q in enumerate(cand) if q[0] == j]] = 1; A.append(row); lb.append(1); ub.append(1)
    for i, q in enumerate(cand):                                 # a length can only be used if its end pieces are in the kit
        for e in q[2]:
            row = np.zeros(nz + ne); row[i] = 1; row[nz + ends[e]] = -1; A.append(row); lb.append(-np.inf); ub.append(0)
    res = milp(c, constraints=LinearConstraint(np.array(A), lb, ub), integrality=np.ones(nz + ne), bounds=Bounds(0, 1), options={"time_limit": limit})
    if res.x is None: return None
    pick = {runs[q[0]][0]: q[1] for i, q in enumerate(cand) if res.x[i] > .5}
    kit = sorted(e for e, k in ends.items() if res.x[nz + k] > .5)
    return pick, kit, res.fun


def sweep(runs, t_skin=12, t_back=30, module=6):
    """Every block length and course height on the module: raw-stone yield, rake pitches near 45-50 deg, end pieces."""
    out = []
    for w in range(36, 73, module):
        for c in (18, 21, 24, 28):
            if 168 % c: continue                                    # floor-to-floor 14 ft must be whole courses
            yg, _ = quarry_yield((w, c, t_skin), QUARRY["granite"]); ys, _ = quarry_yield((w, c, t_back), QUARRY["sandstone"])
            r = choose_runs(runs, w, module)
            if r is None: continue
            pick, kit, cost = r
            out.append(dict(w=w, c=c, yield_granite=round(yg, 3), yield_sandstone=round(ys, 3), pitches=rake_pitches(w, c), ends=kit,
                            types=2 + len(kit), moved=cost, runs=pick, t_skin_lb=round(w * c * t_skin / 1728 * 165), t_back_lb=round(w * c * t_back / 1728 * 145)))
    return sorted(out, key=lambda d: (d["types"], -d["yield_granite"] - d["yield_sandstone"]))
