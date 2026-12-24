"""Whole-house study, analysis 6: water and ice against the basement walls. The rock cut round the basement fills to a height above the footings while the inside stays dry (both drains blocked, the relief shafts choked).
  .venv/bin/python concepts/whole_house/water.py     -> out/whole_house/water.json
Water: weight x depth, on the outer face of every outer basement wall stone. Ice: an even push over the band of wall within FROST ft of the ground (ASSUMED depth), stepped up; `free` counts moved stones that carry no stone (under the west door)."""
import json
import numpy as np
import sim
FROST = 6.0


def outer(M):
    f = M.cen / sim.F; k = (M.kind.astype(str) == "sandstone_wall") & (M.box[:, 5] < .1) & (M.box[:, 5] > -16 * sim.F); b = M.box; s = [(k & (f[:, 1] < .2), 1, 1), (k & (f[:, 1] > 49.8), 1, -1), (k & (f[:, 0] < .2), 0, 1), (k & (f[:, 0] > 111.8), 0, -1)]; return s, b


if __name__ == "__main__":
    M, st = sim.settled(.6); M.load = M.load.copy(); L0 = M.load.copy(); s, b = outer(M); zb = min(b[k][:, 2].min() for k, _, _ in s); R = dict(wall_foot_ft=round(zb / sim.F, 2)); u0 = st[: 13 * len(M.m)].reshape(-1, 13)[:, :3]
    from imperfect import measure
    M.mat = np.load(sim.OUT / "blocks.npz")["mat"]
    has = np.zeros(len(M.m), bool); up = M.n[:, 2]; j = np.maximum(M.j, 0); has[M.i[(up > .5) & (M.j >= 0)]] = True; has[j[(up < -.5) & (M.j >= 0)]] = True      # stones with another on top
    def go(name, p):
        M.load = L0.copy()
        for k, ax, sg in s: z = (b[k][:, 2] + b[k][:, 5]) / 2; M.load[k, ax] += sg * p(z) * (b[k][:, 4 - ax] - b[k][:, 1 - ax]) * (b[k][:, 5] - b[k][:, 2])
        r = M.run(settle=2.5, state=st); d = np.linalg.norm(r["u"] - u0, axis=1) * 1000; q = measure(M, r)[1]; w = np.any([k for k, _, _ in s], 0); i = int(np.argmax(np.where(w, d, 0))); R[name] = dict(moved=int((d > 100).sum()), free=int(((d > 100) & ~has).sum()), loaded_mm=round(float(d[w & has].max()), 1), most_mm=round(float(d.max()), 1), wall_mm=round(float(d[w].max()), 1), at=(M.cen[i] / sim.F).round(1).tolist(), over_long_term=int((q[w] > .2).sum()), use=round(float(q[w].max()), 2)); print(name, R[name], flush=True); return R[name]["moved"]
    go("dry", lambda z: 0 * z); top = -zb
    import sys
    for h in () if "ice" in sys.argv else (.25, .5, .75, 1.): go(f"water {h:g} of the wall's height ({top * h / sim.F:.1f} ft)", lambda z: 9810 * np.maximum(0, zb + top * h - z))
    for kpa in (10, 25, 50, 100):
        go(f"ice {kpa} kPa in the top {FROST:g} ft", lambda z: kpa * 1000. * (z > -FROST * sim.F))
    (sim.OUT / ("ice.json" if "ice" in sys.argv else "water.json")).write_text(json.dumps(R, indent=1))
