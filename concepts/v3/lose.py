"""v3 study: every stone of the house taken out in turn; what follows it. python concepts/v3/lose.py K N   (part K of N) [words in the names of the stones] [key=value]"""
import json, sys
import numpy as np
from collections import Counter
from shake import House, Section, BEST, split, model, rest, F
import sim
if __name__ == "__main__":
    k, n = int(sys.argv[1]), int(sys.argv[2]); kw = {a: eval(v) for a, v in (q.split("=") for q in sys.argv[4:])}; sk, hk = split(kw); h = House(Section(**{**BEST, **sk}), **hk); M = model(h); ok, u, r, st = rest(M); only = sys.argv[3] if len(sys.argv) > 3 else ""; L = [i for i in range(len(M.m)) if any(w in str(M.code[i]) for w in only.split(","))][k::n]; O = []
    for i, d in sim.vanish(M, st, L, 600, group=6, apart=18.): O.append((i, int((d > .3).sum()), int((d > .025).sum()), round(float(M.m0[d > .3].sum() / 1000), 1), dict(Counter(M.code[d > .3].tolist()))))
    json.dump([(i, str(M.code[i]), (M.cen[i] / F).round(1).tolist(), a, b, t, c) for i, a, b, t, c in O], open(f"/games/Projects/RockHouse-v3/out/v3/lose_{k}.json", "w")); print(len(O), "done; bring others down:", sum(a > 0 for _, a, *_ in O), "most", max(a for _, a, *_ in O), sorted([(a, str(M.code[i]), (M.cen[i] / F).round(0).tolist()) for i, a, *_ in O], reverse=True)[:4])
