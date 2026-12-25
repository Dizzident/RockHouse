"""v3 study: the stone-by-stone house in made-up earthquakes (v2's records). python concepts/v3/shake.py MU RECORDS SCALES [key=value of Section or House ...]      e.g. .6 0,1,2 1,2.1,3.15 south=6. flank=1.5"""
import json, sys, time
import numpy as np
from blocks import House, Section, BEST, model, F
import quake
def split(kw): hk = {k: kw.pop(k) for k in ("L", "ell", "south", "north", "brk", "tf", "front", "porch", "tp", "rows", "doors", "pier", "worn", "allow", "edge", "row", "block", "back") if k in kw}; return kw, hk
def rest(M, settle=4.):
    r = M.run(settle=settle); st = r["state"]; u = np.linalg.norm(r["u"], axis=1); ok = u.max() < .05 and r["speed"] < 2e-3; st[: 13 * len(M.m)].reshape(-1, 13)[:, 3:9] = 0; return ok, u, r, st
def where(M, d, k=4): return [(str(M.code[i]), (M.cen[i] / F).round(0).tolist(), round(float(d[i] * 1000))) for i in np.argsort(-d)[:k]]
def shake(M, st, rec, sc, n=3200): r = M.run(quake.motion(rec)[:n] * sc, dr=quake.DT, settle=0, tail=1, state=st); L = np.linalg.norm(r["left"], axis=1); return dict(rec=rec, scale=sc, most_mm=round(float(r["max"].max() * 1000)), left_mm=round(float(L.max() * 1000)), left_med=round(float(np.median(L) * 1000), 1), fell=int((r["max"] > .3).sum()), stopped=r["stopped"], where=where(M, r["max"]), warm_left=round(float(L[~np.isin(M.mat, ["granite"])].max() * 1000)))
if __name__ == "__main__":
    mu = float(sys.argv[1]); recs = [int(x) for x in sys.argv[2].split(",")]; sc = [float(x) for x in sys.argv[3].split(",")]; kw = {k: eval(v) for k, v in (a.split("=") for a in sys.argv[4:])}; fl = kw.pop('flank', None); sk, hk = split(kw)
    h = House(Section(**{**BEST, **sk}), **hk); M = model(h, mu, flank=fl); ok, u, r, st = rest(M); f = np.linalg.norm(r["F0"], axis=1) / M.a / 1e6; print(f"{len(M.m)} stones, at rest {ok}: most {u.max() * 1000:.1f} mm, speed {r['speed']:.0e}, joints to {f.max():.1f} MPa", where(M, u, 3), flush=True)
    if ok:
        for s_ in sc:
            for q in recs: t = time.time(); d = shake(M, st, q, s_); print(json.dumps(d), f"{time.time() - t:.0f} s", flush=True)
