"""What the what-if runs add up to: chances, and which assumption matters.  .venv/bin/python concepts/whole_house/whatif_report.py
Rate of shaking of at least s times the design motion: s^-1.88 / 2475 a year (through 1 in 2,475 at 1 and 1 in 10,000 at 2.1; the second is an ESTIMATE, and so is all beyond it)."""
import json
import numpy as np
from scipy.stats import spearmanr
import sim
R = sorted((json.loads(l) for f in sim.OUT.glob("whatif_[0-9].jsonl") for l in open(f)), key=lambda d: d["run"]); g = lambda k: np.array([d[k] for d in R], float); s = g("scale"); rate = lambda x: x ** -1.88 / 2475
print(len(R), "runs; collapses (over 30 stones down):", sum(d["stopped"] for d in R), "; runs in which any stone fell:", sum(d["over_300mm"] > 0 for d in R))
for a, b in ((1, 2.1), (2.1, 3.5), (3.5, 6.01)): q = (s >= a) & (s < b); print(f"  {a}-{b} x: {q.sum()} runs, a stone fell in {(g('over_300mm')[q] > 0).sum()}, more than 10 fell in {(g('over_300mm')[q] > 10).sum()}, 99% of the stones ended within (mm, median / worst run) {np.median(g('left_mm')[q]):.0f} / {g('left_mm')[q].max():.0f}")
def logistic(y):
    from scipy.optimize import minimize
    X = np.c_[np.ones(len(s)), np.log(s), (g("mu") - .6) / .1]; f = lambda b: np.logaddexp(0, -(2 * y - 1) * (X @ b)).sum() + .02 * (b ** 2).sum(); return minimize(f, np.zeros(3)).x
b = logistic((g("over_300mm") > 0).astype(float)); x = np.geomspace(1, 20, 4000)
for mu in (.5, .6, .7): p = 1 / (1 + np.exp(-(b[0] + b[1] * np.log(x) + b[2] * (mu - .6) / .1))); lam = -np.trapezoid(p, rate(x)); print(f"  a stone falls at least once in 10,000 years, friction {mu}: {100 * (1 - np.exp(-1e4 * lam)):.0f}%")
print("  chance of shaking stronger than 6 x in 10,000 years:", f"{100 * (1 - np.exp(-1e4 * rate(6))):.0f}%", "; collapse chance at up to 6 x, 95% sure below", f"{100 * (1 - .05 ** (1 / len(R))):.0f}% a run")
for y in ("left_mm", "worst_mm", "over_300mm", "rest_breaks"):
    v = g(y); print(y, {k: round(float(spearmanr(g(k), v)[0]), 2) for k in ("scale", "mu", "tol", "stiff", "rock", "snow", "worn_mm", "gamma")})
v = np.array([d["rest_settle_mm"][1] for d in R]); print("settling", {k: round(float(spearmanr(g(k), v)[0]), 2) for k in ("mu", "tol", "stiff", "rock", "snow", "worn_mm", "gamma")}, "range", v.min(), v.max())
