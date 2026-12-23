"""Whole-house stability study, analysis 4: everything uncertain varied together, many times.
  .venv/bin/python concepts/whole_house/whatif.py K of N COUNT [LO HI]     -> out/whole_house/whatif_K.jsonl
Each run is one possible house in one possible earthquake: friction, joint stiffness, stone weight, sawing error, softness of the rock under each footing, snow, granite worn off the
roof and walls, the earthquake's shape and direction, and its strength (LO to HI times the 1 in 2,475-year motion, spread evenly in log). Then how it ends. whatif_report.py turns the ends into chances.
All the spreads are ASSUMED (no quarry or site tests yet)."""
import json, sys
import numpy as np
import sim, quake, imperfect


def draw(n, lo, hi):
    from scipy.stats import qmc, norm
    U = qmc.LatinHypercube(9, seed=7).random(n); q = lambda j, a, b: a + (b - a) * U[:, j]
    return dict(mu=q(0, .45, .75), stiff=10 ** q(1, -.6, .4), gamma=1 + .03 * norm.ppf(U[:, 2]).clip(-2, 2), tol=q(3, 0, 3.2), rock=10 ** q(4, -1, .3), snow=q(5, 0, 2.), worn_mm=q(6, 0, 87), scale=np.exp(q(7, np.log(lo), np.log(hi))), turn=q(8, 0, 360))


def build(c, seed):
    r = np.random.default_rng(seed); M = sim.house(c["mu"], snow_kpa=c["snow"]); b = np.load(sim.OUT / "blocks.npz"); M.mat = b["mat"]; g = M.j < 0
    M.kn = M.kn * c["stiff"]; M.kn[g] *= c["rock"] / c["stiff"] * np.exp(r.normal(0, .5, len(M.m)))[M.i[g]]                  # each footing stone's rock differs from its neighbour's
    skin = np.maximum(M.m - M.m0, 0); lost = c["worn_mm"] / 1000 / .25                                                      # share of a 10 in granite skin gone
    d = -lost * .7 * skin * np.char.endswith(M.kind.astype(str), "plank"); M.load[:, 2] -= d * sim.G; M.m = (M.m + d); M.m *= c["gamma"]; M.I *= c["gamma"]; M.load *= c["gamma"]
    if c["tol"] > .05: imperfect.spoil(M, c["tol"], seed)
    M.weigh(); return M


if __name__ == "__main__":
    k, n, N = int(sys.argv[1]), int(sys.argv[3]), int(sys.argv[4]); lo, hi = (float(sys.argv[5]), float(sys.argv[6])) if len(sys.argv) > 6 else (1., 6.); D = draw(N, lo, hi); O = open(sim.OUT / f"whatif_{k}.jsonl", "a" if len(sys.argv) > 7 else "w")
    FROM = int(sys.argv[7]) if len(sys.argv) > 7 else 0
    for s in range(k, N, n):
        if s < FROM: continue
        c = {a: float(v[s]) for a, v in D.items()}; M = build(c, 1000 + s); r = M.run(settle=4.); st = r["state"]; d = np.linalg.norm(r["u"], axis=1); R, u = imperfect.measure(M, r); st[: 13 * len(M.m)].reshape(-1, 13)[:, 3:9] = 0
        out = dict(run=s, **{a: round(v, 3) for a, v in c.items()}, rest_speed=round(r["speed"], 5), rest_settle_mm=[round(float(v) * 1000, 1) for v in np.percentile(d, [50, 100])], rest_breaks=sum(v["breaks"] for v in R["use_of_MOR"].values()), rest_worst=R["worst"][0])
        a = quake.motion(100 + s)[:2400] * c["scale"]; t = np.radians(c["turn"]); a[:, :2] = a[:, :2] @ np.array([[np.cos(t), np.sin(t)], [-np.sin(t), np.cos(t)]])
        e = M.run(a, dr=quake.DT, settle=0, tail=1, state=st); L = np.linalg.norm(e["left"], axis=1); fell = e["max"] > .3
        out.update(stopped=e["stopped"], worst_mm=round(float(e["max"].max()) * 1000), left_mm=round(float(np.percentile(L, 99)) * 1000, 1), over_100mm=int((e["max"] > .1).sum()), over_300mm=int(fell.sum()), first=[(str(M.kind[i]), str(M.code[i]), (M.cen[i] / .3048).round(1).tolist()) for i in np.argsort(-e["max"])[:3]]); O.write(json.dumps(out) + "\n"); O.flush()
