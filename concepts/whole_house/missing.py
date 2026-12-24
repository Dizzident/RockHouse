"""Whole-house stability study, analysis 2: one stone vanishes from the house at rest; what follows it down?
  .venv/bin/python concepts/whole_house/missing.py [K of N [long]]     -> out/whole_house/missing_K.jsonl
One stone of every kind and place that matters. Stones fall free: they do not land on each other here, so what the falling stones break is not in these numbers."""
import json, os, sys
import numpy as np
import sim


def cases(M):
    f = M.cen / .3048; kd, co = M.kind.astype(str), M.code.astype(str); C = []; X = {"wing": 27., "hall": 50.}
    def near(sel, at, name):
        k = np.nonzero(sel)[0]
        if len(k): i = int(k[np.argmin(np.linalg.norm(f[k] - np.array(at), axis=1))]); C.append((name, i))
    lines = sorted(set(f[co == "RS11"][:, 0].round(0))); w = min(lines, key=lambda x: abs(x - 18)); hl = min(lines, key=lambda x: abs(x - 50)); print("rib lines", lines, "wing", w, "hall", hl)
    for nm, x in (("wing", w), ("hall", hl)):
        on = (kd == "sandstone_rib") & (abs(f[:, 0] - x) < 1.6) & (f[:, 1] < 25.4)
        for c in sorted(set(co[on])): near(on & (co == c), (x, 10, 40), f"{nm} rib stone {c}")
        p = (kd == "granite_pier") & (abs(f[:, 0] - x) < 2); y0 = f[p & (f[:, 1] < 25)][:, 1].min()
        for z in (-4, 2, 10, 20, 29):
            near(p, (x, y0, z), f"{nm} pier, outer block at z {z}"); near(p, (x, -3.6, z), f"{nm} pier, inner block at z {z}")
        near(kd == "footing", (x, -4, -6), f"{nm} footing block under the pier"); near(kd == "footing", (x, 0, -6), f"{nm} footing block under the wall")
        for z in (-3, 1, 8, 16, 22): near((kd == "sandstone_wall") & (abs(f[:, 0] - x) < 2.5), (x, -1, z), f"{nm} jamb block at z {z}")
        for c in ("PS", "PZ"): near(co == c, (x, -2.5, 20), f"{nm} pier strut {c}")
        for y in (0, 10, 21): near(np.char.endswith(kd, "plank"), (x + 5, y, 34 + 1.17 * y), f"{nm} roof plank at y {y}")
        near(co == "DK", (x + 5, 12, 48), f"{nm} deck key DK"); near(co == "DT", (x, 12, 48), f"{nm} deck key DT")
    for i in np.nonzero(np.char.startswith(co, "AV"))[0]: C.append((f"kitchen arch stone {co[i]} at y {f[i, 1]:.0f}", int(i)))
    for c in sorted(set(co[np.char.startswith(co, "AF")])): near(co == c, (75, 13, 12), f"arch filler {c}")
    for c in ("LR96", "LR132", "LR132f", "LR132b", "LR102", "RL24", "LT48", "SB36", "ST54", "BP12"): near(co == c, (56, 0, 12), f"wall stone {c}")
    for nm, x in (("cross wall CE", 75), ("cross wall CW", 37), ("west gable", -1), ("east gable", 113)):
        for y, z in ((3, -3), (22, 0), (25, 20), (47, 10), (25, 45), (25, 54)): near((kd == "sandstone_wall") & (abs(f[:, 0] - x) < 1.2), (x, y, z), f"{nm} at y {y}, z {z}")
        near((kd == "footing") & (abs(f[:, 0] - x) < 3), (x, 22, -6), f"{nm} footing")
    seen, out = set(), []
    for n, i in C:
        if i not in seen: seen.add(i); out.append((n, i))
    return out


if __name__ == "__main__":
    k, n = (int(sys.argv[1]), int(sys.argv[3])) if len(sys.argv) > 3 else (0, 1); M, st = sim.settled(); L = [c for c in cases(M) if os.environ.get("WH_ONLY", "") in c[0]]; print(len(L), "cases"); LONG = "long" in sys.argv; O = open(sim.OUT / f"missing_{'long_' if LONG else ''}{k}.jsonl", "w")
    if LONG:                                                                # those still on the move after 3 s are followed for 8
        old = [json.loads(l) for f in sim.OUT.glob("missing_[0-9].jsonl") for l in open(f)]; go = {d["i"] for d in old if d["next_mm"] > 30}; L = [c for c in L if c[1] in go]; print(len(L), "long")
    for name, i in L[k::n]:
        r = M.run(np.zeros((1600 if LONG else 600, 3)), dr=.005, settle=0, tail=0, state=st, drop=[i], stop=False); d = np.linalg.norm(r["left"], axis=1); d[i] = 0; mx = d; fell = np.nonzero(d > .3)[0]; tab = {}
        for q in fell: tab[str(M.kind[q])] = tab.get(str(M.kind[q]), 0) + 1
        O.write(json.dumps(dict(name=name, i=i, code=str(M.code[i]), at=(M.cen[i] / .3048).round(1).tolist(), kg=round(float(M.m0[i])), fell=len(fell), down100=int((d > .1).sum()), over_25mm=int((d > .025).sum()), fell_t=round(float(M.m0[fell].sum()) / 1000, 1), kinds=tab, next_mm=round(float(np.sort(d[d <= .3])[-1]) * 1000, 1), x=[round(float(v), 1) for v in ((M.cen[fell, 0].min() / .3048, M.cen[fell, 0].max() / .3048) if len(fell) else (0, 0))])) + "\n"); O.flush()
