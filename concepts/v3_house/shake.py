"""v3 house: stone by stone in made-up earthquakes (v2's records, all three directions at once). 1 = 1 in 2,475 years at the lot; 2.1 = about 1 in 10,000 (ESTIMATE).
python concepts/v3_house/shake.py "dict(tw=1.25)" 0,1,2 1,2.1,3.15 [mu]"""
import sys, time
from collections import Counter
import numpy as np
from blocks import House, model, F
import quake


def rest(M, settle=4.):
    r = M.run(settle=settle); st = r["state"]; u = np.linalg.norm(r["u"], axis=1); ok = u.max() < .06 and r["speed"] < 2e-3; st[: 13 * len(M.m)].reshape(-1, 13)[:, 3:9] = 0; return ok, u, r, st


def where(M, d, k=3): return [(str(M.code[i]), (M.cen[i] / F).round(0).astype(int).tolist(), round(float(d[i] * 1000))) for i in np.argsort(-d)[:k]]


def shake(M, st, rec, sc, n=2600): r = M.run(quake.motion(rec)[:n] * sc, dr=quake.DT, settle=0, tail=1, state=st.copy()); return r["max"], np.linalg.norm(r["left"], axis=1), r["stopped"]


if __name__ == "__main__":
    kw = eval(sys.argv[1]); mu = float(sys.argv[4]) if len(sys.argv) > 4 else .6; h = House(**kw); M = model(h, mu); ok, u, r, st = rest(M); print(sys.argv[1], f"mu {mu}: {len(M.m)} stones, {M.m0.sum() / 1000:.0f} t, at rest {ok}: most {u.max() * 1000:.1f} mm", flush=True)
    if ok:
        for sc in map(float, sys.argv[3].split(",")):
            for q in map(int, sys.argv[2].split(",")):
                t = time.time(); d, L, s = shake(M, st, q, sc); print(f"  {sc}x record {q}: most {d.max() * 1000:.0f} mm, left {L.max() * 1000:.0f}, over 0.3 m: {dict(Counter(str(c) for c in M.code[d > .3]))} {'STOPPED' if s else ''} {where(M, d)} {time.time() - t:.0f} s", flush=True)
