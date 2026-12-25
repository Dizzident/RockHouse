"""v3 study: the house half built. python concepts/v3/stages.py [words of the names]
The two wings go up together on two rolling centres, ring by ring; steel struts across the hall at the springing carry the push of one wing to the other until the hall is closed. No hill yet, or the hill on part of it."""
import sys
import numpy as np
from shake import House, Section, BEST, model, rest, where, F


def case(nm, keep=lambda p: True, strut=0., hill=lambda x, y, z: 0., porch=False, flank=None, load=None):
    """keep: which stones stand. strut: kN per m of house pushing the two inner walls apart at the springing."""
    h = House(Section(**BEST), porch=porch); h.S = [p for p in h.S if keep(p)]
    for p in h.S:
        if p["q"]: k = hill(*p["qp"]); p["q"] *= k; p["push"] = p["push"] * k
        if strut and p["kind"] in ("saddle", "wedge"): b = p["m"].bounding_box(); p["push"] = p["push"] + np.array([(-1 if p["part"] == "W" else 1) * strut * (b[4] - b[1]) * F, 0, 0])
        if load: load(p)
    M = model(h, flank=flank); r = M.run(settle=5.); u = np.linalg.norm(r["u"], axis=1); ok = u.max() < .05 and r["speed"] < 2e-3
    print(f"{nm:58s} {'stands' if ok else 'FALLS '} most {min(u.max(), 9.99) * 1000:6.1f} mm, speed {r['speed']:.0e}" + ("" if ok else f"  first {where(M, u, 2)}"), flush=True); return ok


wing = lambda *w: lambda p: p["kind"] in ("wall", "saddle", "wedge") or p["part"] in w
C = {"walls alone": dict(keep=wing()), "both wings, no hall, no struts": dict(keep=wing("W", "E")), **{f"both wings, no hall, struts {k} kN/m": dict(keep=wing("W", "E"), strut=k) for k in (15, 30, 45, 60, 80, 100)}, "west wing alone, no struts": dict(keep=wing("W")), "hall alone, no wings": dict(keep=wing("M")),
     "all three vaults, no hill": {}, "hill on the west wing only": dict(hill=lambda x, y, z: float(x < -19)), "hill on the hall only": dict(hill=lambda x, y, z: float(abs(x) < 19)), "hill on both wings, not the hall": dict(hill=lambda x, y, z: float(abs(x) > 17)), "hill on the south half only": dict(hill=lambda x, y, z: float(y < 26)),
     "a 20 t excavator over the hall's crown, half the hill on": dict(hill=lambda *a: .5, load=lambda p: p.update(q=p["q"] + 20 / 4) if p["kind"] == "vault" and p["part"] == "M" and p["qp"] and abs(p["qp"][0]) < 3.2 and abs(p["qp"][1] - 26) < 3 else None), "the same over the west wing": dict(hill=lambda *a: .5, load=lambda p: p.update(q=p["q"] + 20 / 4) if p["kind"] == "vault" and p["part"] == "W" and p["qp"] and abs(p["qp"][0] + 33) < 3.2 and abs(p["qp"][1] - 26) < 3 else None),
     "porches alone, no hill behind them": dict(porch=True)}
if __name__ == "__main__":
    for n, k in C.items():
        if len(sys.argv) < 2 or any(a in n for a in sys.argv[1:]): case(n, **k)
