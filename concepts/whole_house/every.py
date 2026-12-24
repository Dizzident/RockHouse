"""Take out every stone of the cross walls and gables, one at a time (sim.vanish), and count what drops by more than 100 mm.
  .venv/bin/python concepts/whole_house/every.py [K N]     -> every_K.jsonl"""
import json, sys
import numpy as np
import sim

if __name__ == "__main__":
    k, n = map(int, sys.argv[1:3] or (0, 1)); M, st = sim.settled(); f = M.cen / .3048; w = (M.kind.astype(str) == "sandstone_wall") & (abs(f[:, :1] - np.array([-1, 37, 75, 113])).min(1) < 1.2); L = np.random.default_rng(1).permutation(np.nonzero(w)[0]); print(len(L), "stones", flush=True)
    with open(sim.OUT / f"every_{k}.jsonl", "w") as O:
        for i, d in sim.vanish(M, st, L[k::n], 400):
            h = d > .1; O.write(json.dumps(dict(code=str(M.code[i]), at=f[i].round(1).tolist(), fell=int((d > .3).sum()), down100=int(h.sum()), t100=round(float(M.m0[h].sum()) / 1000, 1), top=round(float(f[h][:, 2].max()), 1) if h.any() else None)) + "\n"); O.flush()
