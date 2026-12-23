"""Whole-house stability study, analysis 1: the house shaken in all three directions at once by made-up earthquakes that match the lot's hazard spectrum.
  .venv/bin/python concepts/whole_house/quake.py RECORD FRICTION SCALE ...      one line of JSON a run     (SCALE 1 = 1 in 2,475 years; 2.1 = about 1 in 10,000, an estimate)
Records: 20 s, random phases, shaped and corrected until their response spectrum (5% damping) is within a few percent of the target from 0.03 to 3 s. The spectrum the
hazard tool gives starts at 0.2 s; it is held flat down to 0.05 s and falls to the peak ground acceleration at 0.02 s (ASSUMED; hard rock in the east may peak higher there)."""
import json, sys
import numpy as np
import sim
DT, N = .005, 4000; T = np.geomspace(.02, 4, 90)


def target(per):
    import yaml; c = yaml.safe_load((sim.ROOT / "params.yaml").read_text())["climate"]["spectrum"]; x = [.02, .05, .2, .5, 1, 2, 5, 10]; y = [c["pga"], c[.2], c[.2], c[.5], c[1.0], c[2.0], c[5.0], c[10.0]]; return np.exp(np.interp(np.log(per), np.log(x), np.log(y)))


def response(a, per, z=.05):
    """Peak pseudo-acceleration of a line of oscillators (exact step for a straight-line input)."""
    from scipy.signal import lfilter
    out = []; k = 4 if per.min() < .04 else 2; b = np.interp(np.arange(len(a) * k) / k, np.arange(len(a)), a); d = DT / k
    for p in per:
        w = 2 * np.pi / p; wd = w * np.sqrt(1 - z * z); E = np.exp(-z * w * d); K = wd * d; Cc = E * np.cos(K); Ss = E * np.sin(K); Sp = Ss / K
        out.append(abs(lfilter([1 - Sp, 2 * Sp - 2 * Cc, E * E - Sp], [1, -2 * Cc, E * E], b)).max())       # Irvine's ramp-invariant filter, absolute acceleration
    return np.array(out)


def record(seed):
    r = np.random.default_rng(seed); t = np.arange(N) * DT; env = np.where(t < 2, (t / 2) ** 2, np.where(t < 8, 1, np.exp(-.35 * (t - 8)))); f = np.fft.rfftfreq(N, DT); a = r.normal(size=N) * env; tg = target(T)
    for _ in range(25):
        q = tg / response(a, T); g = np.interp(np.log(np.maximum(f, 1e-3)), np.log(1 / T[::-1]), q[::-1]); A = np.fft.rfft(a) * g * (f > .15) * (f < 60); a = np.fft.irfft(A, N) * np.minimum(1, env * 20)
    return a


def motion(q): return np.c_[record(3 * q + 1), record(3 * q + 2), .67 * record(3 * q + 3)] * sim.G


def report(M, r):
    k = np.argsort(-r["max"])[:6]; mm = lambda a: round(float(a) * 1000, 1); L = np.linalg.norm(r["left"], axis=1); part = {str(n): [mm(np.median(r["max"][M.kind == n])), mm(r["max"][M.kind == n].max()), mm(np.median(L[M.kind == n])), mm(L[M.kind == n].max())] for n in np.unique(M.kind)}
    return dict(worst_mm=mm(r["max"].max()), left_mm=mm(L.max()), left_over_10mm=int((L > .01).sum()), over_100mm=int((r["max"] > .1).sum()), fell=[(str(M.kind[i]), str(M.code[i]), (M.cen[i] / .3048).round(1).tolist()) for i in np.nonzero(r["max"] > .3)[0][:12]], n_fell=int((r["max"] > .3).sum()), stopped=r["stopped"], part_median_max_left=part, peak_MPa=round(float(np.percentile(r["peak"], 99.9)) / 1e6, 2), where=[(str(M.kind[i]), str(M.code[i]), (M.cen[i] / .3048).round(1).tolist(), mm(r["max"][i]), mm(L[i])) for i in k])


if __name__ == "__main__":
    q, mu = int(sys.argv[1]), float(sys.argv[2]); M, st = sim.settled(mu)
    for sc in map(float, sys.argv[3:]):
        r = M.run(motion(q)[:3200] * sc, dr=DT, settle=0, tail=1, state=st); print(json.dumps(dict(record=q, scale=sc, mu=mu, **report(M, r))), flush=True)
        if r["stopped"]: break
