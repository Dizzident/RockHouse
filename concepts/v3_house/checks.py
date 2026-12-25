"""v3 house: what may happen to it. python concepts/v3_house/checks.py "dict()" beds walk snow worn slip crack      (words in the names of the cases)
Bending is the largest tension on upright cuts through each stone from the forces that reach it (whole_house/imperfect.py); long-term limit 0.2 of the bending strength (params.yaml)."""
import sys, time
import numpy as np
from blocks import House, model, F
from shake import rest, shake, where
import imperfect


def cracked(h, L):
    """The slabs of L, (side, bay, course), broken across the middle."""
    for s, j, k in L:
        i = next(i for i, p in enumerate(h.S) if p["kind"] == "slab" and p["part"] == f"{s}{j}" and p["k"] == k); p = h.S.pop(i); b = p["m"].bounding_box(); h.S += [{**p, "m": m} for m in p["m"].split_by_plane([1., 0, 0], (b[0] + b[3]) / 2)]
    return h


C = {"as built": {}, "snow 3.2 kPa, code": dict(snow=lambda x, y: 3.2), "snow 5.5 kPa, 1 in 10,000 years": dict(snow=lambda x, y: 5.5), "snow 5.5 kPa on the north slope alone": dict(snow=lambda x, y: 5.5 * (y > 18)),
     "beds: stones 3.2 mm out, no lime, seed 1": dict(spoil=(3.2, 1)), "beds: 3.2 mm out, no lime, seed 2": dict(spoil=(3.2, 2)), "beds: 3.2 mm out, lime leaves 0.4, seed 1": dict(spoil=(3.2, 1, .4)), "beds: 3.2 mm out, lime leaves 0.4, seed 2": dict(spoil=(3.2, 2, .4)), **{f"walk: beds 3.2 mm out, no lime, draw {n}, record {r}": dict(spoil=(3.2, n), quake=(r, 2.1)) for n in range(1, 11) for r in (1, 4)},
     "slip: friction 0.4": dict(mu=.4), "slip: friction 0.4, shaken": dict(mu=.4, quake=(0, 3.15)), "slip: friction 0.5, shaken": dict(mu=.5, quake=(1, 5.25)),
     "worn 25 mm everywhere outside, shaken": dict(worn=.082, quake=(1, 3.15)), "worn 87 mm, shaken": dict(worn=.285, quake=(1, 3.15)), "worn 87 mm, snow 5.5 kPa": dict(worn=.285, snow=lambda x, y: 5.5), "worn 150 mm, shaken": dict(worn=.49, quake=(1, 2.1)),
     "floors: 2.5 kPa on them": dict(floors=2.5), "floors: 2.5 kPa, shaken": dict(floors=2.5, quake=(0, 3.15)), "floors: 2.5 kPa, shaken harder": dict(floors=2.5, quake=(1, 5.25)), "stage: no roof yet": dict(roof=False, quake=(1, .5)), "stage: no roof yet, full design earthquake": dict(roof=False, quake=(0, 1.)),
     "crack: a slab of an inner bay": dict(crack=[("S", 1, 3)]), "crack: a slab over the hall": dict(crack=[("S", 2, 4)]), "crack: three slabs one above another": dict(crack=[("N", 1, 2), ("N", 1, 3), ("N", 1, 4)])}


def case(nm, kw, mu=.6, snow=None, spoil=None, crack=None, quake=None, floors=0., **hk):
    h = House(**{**kw, **hk}); h = cracked(h, crack) if crack else h; M = model(h, mu, snow=snow, floors=floors)
    if spoil: imperfect.limed = lambda M: np.ones(len(M.a), bool); imperfect.spoil(M, *spoil)
    r = M.run(settle=5.); st = r["state"]; u = np.linalg.norm(r["u"], axis=1); f = np.linalg.norm(r["F0"], axis=1) / M.a / 1e6; s = imperfect.bending(M, r["F0"]); q = s / np.where(M.mat == "granite", 10.3, 6.0); o = np.argsort(-q)[:3]; b = M.kind == "slab"
    print(f"{nm:42s} moved most {u.max() * 1000:6.1f} mm, speed {r['speed']:.0e}, joints to {f.max():.1f} MPa, bending: slabs {q[b].max() if b.any() else 0:.2f}, others {q[~b].max():.2f} at {[(str(M.code[i]), (M.cen[i] / F).round(0).astype(int).tolist()) for i in np.argsort(-np.where(b, 0, q))[:1]]}, over 0.2: {int((q[~b] > .2).sum())} walls {int((q[b] > .2).sum())} slabs" + (f"; {where(M, u, 2)}" if u.max() > .03 else ""), flush=True)
    if quake: st[: 13 * len(M.m)].reshape(-1, 13)[:, 3:9] = 0; d, L, x = shake(M, st, *quake); print(f"      then record {quake[0]} at {quake[1]}x: most {d.max() * 1000:.0f} mm, left {L.max() * 1000:.0f}, fell {int((d > .3).sum())} {'STOPPED' if x else ''} {where(M, d, 2)}", flush=True)


if __name__ == "__main__":
    kw = eval(sys.argv[1])
    for n, k in C.items():
        if len(sys.argv) < 3 or any(a in n for a in sys.argv[2:]): case(n, kw, **k)
