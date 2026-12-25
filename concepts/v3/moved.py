"""v3 study: one variant of the house, several made-up earthquakes: how far stones move, and which ones move over 0.3 m.
python concepts/v3/moved.py "dict(worn=.82)" 0,1,2 2.1        keys of row.Section, blocks.House, or flank (see blocks.model); mu for the friction"""
import sys
from collections import Counter
import numpy as np
from shake import BEST, House, Section, model, quake, rest, split
if __name__ == "__main__":
    kw = eval(sys.argv[1]); fl, mu = kw.pop("flank", None), kw.pop("mu", .6); sk, hk = split(kw); M = model(House(Section(**{**BEST, **sk}), **hk), mu, flank=fl); ok, u, r, st = rest(M); print(sys.argv[1], len(M.m), "stones, at rest", ok, round(u.max() * 1000, 1), "mm", flush=True); warm = ~np.isin(M.mat, ["granite"])
    for sc in sys.argv[3].split(","):
        for q in map(int, sys.argv[2].split(",")): r = M.run(quake.motion(q)[:2600] * float(sc), dr=quake.DT, settle=0, tail=1, state=st.copy()); d = r["max"]; print(f"record {q} at {sc}x: most {d.max() * 1000:.0f} mm, inside {d[warm].max() * 1000:.0f} mm; over 0.3 m: {dict(Counter(str(c) for c in M.code[d > .3]))}", "STOPPED" if r["stopped"] else "", flush=True)
