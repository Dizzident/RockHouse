"""v3 house: stones taken out in turn; what follows. python concepts/v3_house/lose.py "dict()" K N [kinds, comma between] [every how many]
What falls clear (over 0.3 m in the first second and a half) is then taken away too, as it would lie on the floor below, and the rest is run again, until nothing more falls: a stone hanging by joints it has left would otherwise pull at its neighbours for ever."""
import sys
from collections import Counter
import numpy as np
from blocks import House, model, F
from shake import rest
import sim


def follow(M, st, out, n=300, rounds=6):
    out = list(out); first = len(out); steps = []
    for _ in range(rounds):
        r = M.run(np.zeros((n, 3)), dr=.005, settle=0, tail=0, state=st, drop=[int(q) for q in out], stop=False); d = np.linalg.norm(r["left"], axis=1); d[out] = 0; new = [int(i) for i in np.flatnonzero(d > .3)]
        if not new: return out[first:], float(d.max()), steps
        steps.append(len(new)); out += new
    return out[first:], float(d.max()), steps + ["still falling"]


if __name__ == "__main__":
    kw = eval(sys.argv[1]); k, n = int(sys.argv[2]), int(sys.argv[3]); kinds = sys.argv[4].split(",") if len(sys.argv) > 4 else None; ev = int(sys.argv[5]) if len(sys.argv) > 5 else 1; M = model(House(**kw)); ok, u, r, st = rest(M); L = [i for i in range(len(M.m)) if kinds is None or str(M.kind[i]) in kinds][::ev][k::n]; O = []
    for i, d in sim.vanish(M, st, L, 200, group=2, apart=30.):
        w = [int(q) for q in np.flatnonzero(d > .05)]; fell, most, steps = follow(M, st, [i]) if w else ([], float(d.max()), []); O.append((len(fell), str(M.code[i]), (M.cen[i] / F).round(0).astype(int).tolist(), round(float(M.m0[fell].sum() / 1000), 1), dict(Counter(M.code[fell].tolist())), steps, f"the rest moved {most * 1000:.0f} mm"))
    O.sort(key=lambda q: -q[0]); print(len(O), "taken out in turn;", sum(o[0] > 0 for o in O), "bring others down;", sum(o[0] > 2 for o in O), "more than two; worst", O[:3])
