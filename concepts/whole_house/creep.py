"""Whole-house study, analysis 7: slow movement. Each year the stones shrink in winter and grow in summer; joints open, stones settle a hair, and the growth pushes back. Does the house walk apart?
  .venv/bin/python concepts/whole_house/creep.py SWING_K CYCLES MU [soft] [beds]     -> one line of JSON
SWING_K: winter to summer change of the stones' mean temperature: about 45 for an empty, unheated house, 10 for a lived-in one (ASSUMED). soft: joints four times softer, for creep of beds over centuries (ASSUMED).
A joint opens in winter by expansion x swing x the half lengths of the two stones. Level joints stay shut: a stone that shrinks still rests on the one below (`beds` opens them too, which drops every stone for an instant and makes the house walk: an artefact). SWING 0 is the control: what the simulator itself lets drift. Stones do not slide on their own beds as they grow in this model: only what the opening joints let happen is in it."""
import json, sys
import numpy as np
import sim
ALPHA = dict(sandstone=11e-6, granite=8e-6)      # per K, usual handbook values

if __name__ == "__main__":
    sw, N, mu = float(sys.argv[1]), int(sys.argv[2]), float(sys.argv[3]); soft = "soft" in sys.argv; M, st = sim.settled(mu, "soft" if soft else "", (lambda M: setattr(M, "kn", M.kn / 4)) if soft else None)
    mat = np.load(sim.OUT / "blocks.npz")["mat"].astype(str); al = np.where(np.char.startswith(mat, "granite"), ALPHA["granite"], ALPHA["sandstone"]); jj = np.maximum(M.j, 0); li = abs(((M.pt - M.cen[M.i]) * M.n).sum(1)); lj = abs(((M.pt - M.cen[jj]) * M.n).sum(1)) * (M.j >= 0); g0 = np.maximum(M.g, 0); dg = (M.j >= 0) * (1 if "beds" in sys.argv else abs(M.n[:, 2]) < .5) * sw * (al[M.i] * li + al[jj] * lj)
    nb = len(M.m); u0 = st[: 13 * nb].reshape(-1, 13)[:, :3].copy(); D = []; V = []; rib = M.kind.astype(str) == "sandstone_rib"
    for c in range(N):
        for q in (.33, .67, 1., .67, .33, 0., 0., 0., 0.):         # autumn, winter, spring, then summer until it is at rest
            if q == 0 and M.g is g0 and r["speed"] < 3e-3: break
            M.g = g0 + q * dg if q else g0; r = M.run(settle=.6, state=st); st = r["state"]; st[: 13 * nb].reshape(-1, 13)[:, 3:9] = 0
        H = globals().setdefault('HIST', []); H.append((r["u"] - u0).copy()); d = np.linalg.norm(r["u"] - u0, axis=1) * 1000; D.append([round(float(x), 3) for x in (np.median(d), np.percentile(d, 99), d.max(), d[rib].max())]); V.append(round(float(r["speed"]), 4)); print(c, D[-1], V[-1], file=sys.stderr, flush=True)
    # who is still on the move: mm a year over the last quarter, and whether that is slowing (over the quarter before)
    q_ = max(1, N // 4); v1 = np.linalg.norm(HIST[-1] - HIST[-1 - q_], axis=1) * 1000 / q_ if N > q_ else d * 0; v0 = np.linalg.norm(HIST[-1 - q_] - HIST[-1 - 2 * q_], axis=1) * 1000 / q_ if N > 2 * q_ else v1; o = np.argsort(-v1)[:12]
    movers = dict(over_0p05=int((v1 > .05).sum()), over_0p05_before=int((v0 > .05).sum()), top=[(str(M.code[k]), (M.cen[k] / sim.F).round(1).tolist(), round(float(v1[k]), 3), round(float(v0[k]), 3), round(float(d[k]), 1)) for k in o])
    i = int(np.argmax(d)); D = np.array(D); h = N // 2; rate = (D[-1] - D[h - 1]) / (N - h); print(json.dumps(dict(swing=sw, mu=mu, soft=soft, cycles=N, mm_median_p99_max_rib=D.tolist(), mm_a_year_late=rate.round(4).tolist(), speed_left=V, movers=movers, worst=[str(M.code[i]), (M.cen[i] / sim.F).round(1).tolist()])))
