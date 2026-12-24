"""Whole-house study, analysis 5: the house half built. Only the stones of a stage stand, with no floors, skins, snow or props, in calm air and in wind.
  .venv/bin/python concepts/whole_house/stages.py [K of N [part of a stage's name ...]]     -> out/whole_house/stages_K.jsonl
Wind: WIND kPa of push and suck together on every upright face of the stage (ASSUMED: a 1-in-10-year gust on a building site). A stage fails if a stone moves more than 100 mm."""
import json, sys
import numpy as np
import sim
WIND = .75; RISE = ["RS11", "RS12", "RS13", "RS14", "RS15", "RS16", "RS17", "RS18", "RS19", "RK20", "RW22", "RW23", "RW24", "RW25", "RW26", "RW27", "RW28", "RW29", "RW30", "RW31", "RC1", "RC2", "RC3", "RL"]


def stages(M):
    f = M.cen / sim.F; kd, co = M.kind.astype(str), M.code.astype(str); top = M.box[:, 5] / sim.F; rib = kd == "sandstone_rib"; plank = np.char.endswith(kd, "plank") | (kd == "granite_key"); wall = kd == "sandstone_wall"; pier = np.isin(kd, ["granite_pier", "granite_tie"]); foot = kd == "footing"
    lv = np.array([next((k for k, r in enumerate(RISE) if c.startswith(r)), -1) for c in co]); cross = wall & ((abs(f[:, 0] - 37) < 1.3) | (abs(f[:, 0] - 75) < 1.3)); gable = wall & ((f[:, 0] < .2) | (f[:, 0] > 111.8)) & (f[:, 1] > -.3) & (f[:, 1] < 50.3); long_ = wall & ~cross & ~gable
    up = lambda n: rib & (lv <= RISE.index(n)); S = {}; low = foot | ((wall | pier) & (top < 28.2)) | (rib & (top < 28.2)); body = foot | long_ | pier; ends = body | cross | gable
    S["basement walls alone, to the main floor"] = foot | ((wall | pier | rib) & (top < .2)); S["everything to the attic floor"] = low
    S["gables and cross walls to the peak, no roof"] = low | ends; S["cross walls to the peak, gables stopped at the attic floor"] = low | body | cross
    for n in ("RS14", "RS17", "RS19", "RK20", "RW22", "RW24"): S[f"rib feet up to {n}, no props, piers level with them"] = low | body | up(n)
    for n in ("RS15", "RS17", "RS19"): z = top[rib & (lv == RISE.index(n))].max(); S[f"rib feet up to {n}, no props, piers three courses behind"] = foot | (wall & (top < z + .1)) | (pier & (top < z - 5.1)) | up(n)
    one = abs(f[:, 0] - 9) < 1.6; S["one rib closed, frame gone, no bracing"] = low | body | (rib & one & (lv <= RISE.index("RC3"))); S["one rib whole, no bracing"] = low | body | (rib & one); S["all eight ribs, no roof stones"] = low | body | rib; S["ribs, gables and cross walls, no roof stones"] = low | ends | rib
    south = f[:, 1] < 25
    for n in (4, 9, 14): S[f"ribs, planks {n} courses ahead on the south slope, none on the north"] = low | ends | rib | (plank & south & (f[:, 1] < -1 + n * 1.6))
    S["ribs, south slope planked, north slope bare"] = low | ends | rib | (plank & south); S["west wing planked, the rest bare"] = low | ends | rib | (plank & (f[:, 0] < 37)); S["all roof stones, no floors"] = np.ones(len(co), bool); return S


def push(M, on, ax, sg):
    """Horizontal wind force on each standing stone that has nothing standing beside it on the windward side."""
    b = M.box; L = np.zeros((len(M.m), 3)); A = (b[:, 4 - ax] - b[:, 1 - ax]) * (b[:, 5] - b[:, 2]); jj = np.maximum(M.j, 0); live = on[M.i] & (M.j >= 0) & on[jj]; n = M.n[:, ax] * sg; cov = np.zeros(len(M.m), bool); cov[M.i[live & (n < -.5)]] = True; cov[jj[live & (n > .5)]] = True; w = on & ~cov & (b[:, 5] > 0); L[w, ax] = sg * WIND * 1000 * A[w]; return L


if __name__ == "__main__":
    k, n = (int(sys.argv[1]), int(sys.argv[3])) if len(sys.argv) > 3 else (0, 1); M = sim.house(.6, snow_kpa=0, floors=False); w0 = np.zeros_like(M.load); w0[:, 2] = -M.m0 * sim.G; S = stages(M); J = [(s, w, 1.) for s in S for w in (None, (0, 1), (0, -1), (1, 1))] + [(s, w, q) for s in S if "peak" in s or "ribs, gables" in s for w in ((0, 1), (0, -1)) for q in (.25, .5)]; only = sys.argv[4:]; J = [q for q in J if not only or any(o in q[0] for o in only)]; O = open(sim.OUT / f"stages_{k}.jsonl", "w")
    for s, w, qw in J[k::n]:
        on = S[s]; M.off = (~on).astype(np.uint8); M.load = w0 + (qw * push(M, on, *w) if w else 0); r = M.run(settle=2.5); d = np.linalg.norm(r["u"], axis=1) * on; bad = d > .1; t = np.argsort(-d)[:3]
        q = dict(stage=s, kpa=WIND * qw if w else 0, wind="calm" if w is None else ("+x" if w == (0, 1) else "-x" if w == (0, -1) else "+y"), stones=int(on.sum()), moved=int(bad.sum()), tonnes=round(float(M.m0[bad].sum() / 1000), 1), most_mm=round(float(d.max() * 1000), 1), p99_mm=round(float(np.percentile(d[on], 99) * 1000), 1), speed=round(float(r["speed"]), 3), worst=[(str(M.code[i]), (M.cen[i] / sim.F).round(1).tolist()) for i in t]); print(json.dumps(q), file=O, flush=True); print(s, "|", q["wind"], q["kpa"], q["moved"], q["tonnes"], q["most_mm"], q["speed"], flush=True)
