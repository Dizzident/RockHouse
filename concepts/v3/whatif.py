"""v3 study: the house at rest under what may happen to it. python concepts/v3/whatif.py [part of the names]"""
import sys
import numpy as np
from shake import House, Section, BEST, model, rest, where, shake, F
import imperfect
KW = {}
def limed(M): warm = M.mat.astype(str) == "sandstone"; return warm[M.i] & (warm[np.maximum(M.j, 0)] | (M.j < 0))          # the warm house is laid in lime; the porches may have lost theirs
def case(nm, hill=None, push=None, snow=None, spoil=None, mu=.6, quake_=None, **hk):
    h = House(Section(**{**BEST, **KW}), **hk)
    for p in h.S:
        if hill and p["q"]: p["q"] *= hill(*p["qp"])
        if push is not None: p["push"] = p["push"] * push(p)
    M = model(h, mu, snow=snow)
    if spoil: imperfect.limed = limed; imperfect.spoil(M, *spoil)
    r = M.run(settle=5.); u = np.linalg.norm(r["u"], axis=1); f = np.linalg.norm(r["F0"], axis=1) / M.a / 1e6; s = imperfect.bending(M, r["F0"]); lim = np.where(M.mat == "granite", 10.3, 6.0); q = s / lim; o = np.argsort(-q)[:3]
    print(f"{nm:46s} moved: median {np.median(u) * 1000:5.1f} most {u.max() * 1000:6.1f} mm, speed {r['speed']:.0e}, joints to {f.max():.1f} MPa, bending {q.max():.2f} of strength at {[(str(M.code[i]), (M.cen[i] / F).round(0).tolist()) for i in o[:1]]}, over 0.2: {(q > .2).sum()}" + (f"; worst {where(M, u, 2)}" if u.max() > .02 else ""), flush=True)
    if quake_: st = r["state"]; st[: 13 * len(M.m)].reshape(-1, 13)[:, 3:9] = 0; print("   ", {k: v for k, v in shake(M, st, *quake_).items() if k != "where"}, flush=True)
C = {"as built": {}, "snow 5.5 kPa everywhere": dict(snow=lambda x: 5.5), "snow 5.5 kPa on the west half": dict(snow=lambda x: 5.5 * (x < 0)), "snow 11 kPa drifted on the middle": dict(snow=lambda x: 11. * (abs(x) < 17)), "flanks washed away (no side pressure)": dict(push=lambda p: 0 if "vault" in p["kind"] else 1),
     "no hill at all": dict(hill=lambda *a: 0., push=lambda p: 0), "west wing dug out, the rest covered": dict(hill=lambda x, y, z: 0. if x < -19 else 1., push=lambda p: 0 if p["m"].bounding_box()[0] < -19 else 1), "hall dug out, wings covered": dict(hill=lambda x, y, z: 0. if abs(x) < 17 else 1.), "a trench 9 ft wide over the west wing's crown": dict(hill=lambda x, y, z: 0. if abs(x + 33) < 4.5 else 1.),
     "south half dug out": dict(hill=lambda x, y, z: 0. if y < 27 else 1.), "hill soaked, half as heavy again": dict(hill=lambda *a: 1.5), "stones 3.2 mm out, seed 1": dict(spoil=(3.2, 1)), "stones 3.2 mm out, seed 2": dict(spoil=(3.2, 2)), "stones 1.6 mm out, seed 1": dict(spoil=(1.6, 1)), "friction 0.4": dict(mu=.4),
     "limed: stones 3.2 mm out, the lime leaves 0.4": dict(spoil=(3.2, 1, .4)), "limed: the same, seed 2": dict(spoil=(3.2, 2, .4)), "worn: porches 250 mm back": dict(worn=.82, quake_=(1, 2.1)), "shaken: no hill at all": dict(hill=lambda *a: 0., push=lambda p: 0, quake_=(1, 2.1)), "shaken: flanks gone": dict(push=lambda p: 0 if "vault" in p["kind"] else 1, quake_=(1, 2.1)),
     "shaken: stones 3.2 mm out, no lime": dict(spoil=(3.2, 1), quake_=(1, 2.1)), "shaken: snow 3.2 kPa": dict(snow=lambda x: 3.2, quake_=(2, 2.1)), "shaken: hall dug out": dict(hill=lambda x, y, z: 0. if abs(x) < 17 else 1., quake_=(1, 1.))}
if __name__ == "__main__":
    KW.update({k: eval(v) for k, v in (a.split("=") for a in sys.argv[1:] if "=" in a)}); W = [a for a in sys.argv[1:] if "=" not in a]
    for n, k in C.items():
        if not W or any(a in n for a in W): case(n, **k)
