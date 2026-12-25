"""The study of this house: every other material, distances, the worst things to ship, simple ways of doing it, and one input changed at a time.
  report.py                  writes results/study.json and results/takeoff.csv (run plan.py first for the loads)
  report.py --sensitivity    writes results/sensitivity.json"""
import copy
import csv
import datetime as dt
import json
import math
import sys
from collections import Counter, defaultdict
import numpy as np
import plan as P

STONE = ("granite", "sandstone"); OUT = P.HERE / "results"


def other_loads(R, cfg, cal, end):
    """Loads of the other goods, spread evenly over the time each is needed. Heavy ones keep out of the half-load season. A simple rule, not optimised."""
    out = []; span = end - cal.d0
    for r in R:
        v = r["vehicle"]; l, w, h = cfg["fleet"][v]["deck_m"]; pay = P.payload(cfg, v); vol = l * w * (h if v in ("van", "dump") else 2.2) * (1. if v == "dump" else .75); n, t = (12, r["t"] / 6) if v == "lowbed" else (max(math.ceil(r["t"] / pay), math.ceil(r["m3"] / vol)), None); t = t or r["t"] / n
        for k in range(n):
            q = cal.latest[int(cal.d0 + (r["start"] + (r["end"] - r["start"]) * (k + .5) / n) * span) - cal.base]; q = q if t <= P.payload(cfg, v, True) else cal.last_full[q]; out.append(dict(name=r["name"], group=r["group"], vehicle=v, t=t, m3=r["m3"] / n, day=int(cal.deliver[q])))
    return sorted(out, key=lambda x: x["day"])


def baseline(streams, cfg, cal, how):
    """family: full trucks of one family, before its first piece is needed. daily: each day's pieces only. full: full trucks in build order, at the last moment."""
    K = cfg["site"]; r = defaultdict(float); y = np.zeros(cal.n + 1); per = Counter()
    for s in streams:
        A = cal.arrive(s.need, K["days_ahead"]); v = s.veh[0]; T = P.truck(cfg, v, "mid", s.km)[0]; n = len(s.m); fam = [u["fam"] for u in s.u]; G = defaultdict(list)
        for i in range(n): G[fam[i] if how == "family" else int(A[i]) if how == "daily" else 0].append(i)
        for ix in G.values():
            q0 = int(cal.last_full[min(A[i] for i in ix)]); ix = sorted(ix, key=lambda i: (s.u[i]["code"], i)) if how == "family" else ix; cur = []; L = []; m = a = 0.
            for i in ix:
                q = q0 if how == "family" else int(A[cur[0] if cur else i])
                if cur and (m + s.m[i] > P.payload(cfg, v, cal.spring(q)) or a + s.a[i] > s.limit[v]): L.append(cur); cur = []; m = a = 0.
                cur.append(i); m += s.m[i]; a += s.a[i]
            for c in L + [cur]:
                q = q0 if how == "family" else int(A[c[0]]); day = cal.deliver[q]; w = s.need[c] - day; assert w.min() > 0; r["trucks"] += T; r["money and moves"] += float((s.m[c] * s.hold[c] * w).sum() + K["rehandle_t"] * s.m[c][w > K["rehandle_after_days"]].sum()); r["loads"] += 1; per[q] += 1; y[day - cal.base] += s.yard[c].sum(); np.add.at(y, s.need[c] - cal.base, -s.yard[c])
    return dict(loads=int(r["loads"]), trucks=round(r["trucks"]), money_and_moves=round(r["money and moves"]), total=round(r["trucks"] + r["money and moves"]), peak_yard_m2=round(float(np.cumsum(y).max())), most_loads_a_day=max(per.values()))


def per_family(X):
    """What each family costs to move if it travels only with its own kind, at mid."""
    cfg = X["cfg"]; F = defaultdict(lambda: defaultdict(float)); out = []
    for s in X["streams"]:
        v = s.veh[0]; T = P.truck(cfg, v, "mid", s.km)[0]
        for u in s.u: k = u["fam"].replace("crate: ", ""); k = "cellular glass" if k.startswith("glass") else k; f = F[k]; f["t"] += u["t"]; f["m3"] += cfg["glass"]["pallet_m3"] if s.name == "glass" else sum(X["rows"][n]["m3"] for n in u["parts"]); f["w"] += u["t"] / P.payload(cfg, v); f["a"] += u["l"] * u["w"] / u["layers"] / s.limit[v]; f["T"] = T; f["n"] += len(u["parts"])
    for k, f in F.items(): n = max(f["w"], f["a"]); val = X["val"].get("glass" if k == "cellular glass" else k); out.append(dict(family=k, pieces=int(f["n"]), t=round(f["t"], 1), t_a_load=round(f["t"] / n, 1), full_by="deck" if f["a"] > f["w"] else "weight", per_t=round(n * f["T"] / f["t"]), per_m3=round(n * f["T"] / f["m3"]), share_of_price=round(n * f["T"] / val, 3) if val else None))
    return sorted(out, key=lambda r: -r["per_t"])


def cut_where(X):
    """Haulage of the shell's stone cut at the quarry, on site or in a town shop, mid."""
    cfg, TK = X["cfg"], X["TK"]; S = TK.STONES; R = {}; tr = lambda km, v="quad": P.truck(cfg, v, "mid", km)[0]; km = {o: cfg["sources"][o]["km"] for o in STONE}
    for o in STONE:
        f = w = 0.; slot = S["slots"]["skin" if o == "granite" else "backing"]["default"]
        for t in X["bill"]["pieces"]:
            if t["kind"] != "steel" and (t["mat"] == "sandstone") == (o == "sandstone"): m = t["count"] * t["ft3"] * TK.M3 * TK.RHO[o]; f += m; w += m / np.mean(S["stones"][slot + ((S["reject"]["colour"]["suffix"] if t.get("reject") == "colour" else S["reject"]["suffix"]) if t.get("reject") else "")]["yield"])
        b = np.prod(S["reject"]["block_m"]) * TK.RHO[o]; R[o] = (f, w, f / 35.5, w / (int(P.payload(cfg, "quad") / b) * b))
    F, W = sum(r[0] for r in R.values()), sum(r[1] for r in R.values()); q = sum(r[2] * tr(km[o]) for o, r in R.items()); site = sum(r[3] * tr(km[o]) for o, r in R.items()) + (W - F) / P.payload(cfg, "dump") * tr(cfg["sources"]["spoil"]["km"], "dump"); town = sum(r[3] * tr(cfg["study"]["town_detour_km"]) + r[2] * tr(km[o]) for o, r in R.items())
    return dict(raw_per_finished=round(W / F, 2), **{k: dict(t=round(t), cost=round(c), per_finished_t=round(c / F)) for k, t, c in (("at_quarry", F, q), ("on_site", 2 * W - F, site), ("in_town", F + W, town))})


def sensitivity(cfg):
    out = []
    def go(name, f):
        c = copy.deepcopy(cfg); f(c)
        try: X = P.prepare(c); L = P.optimise(X["streams"], c, X["cal"]); P.verify(X, L); k = P.cost(L, c, X["cal"]); T = P.day_table(X, L); r = dict(loads=len(L), trucks=round(k["trucks"]), total=round(k["total"]), last=P.iso(X["rows"][-1]["day"]), median_stock_t=round(float(np.median([t["stock_t"] for t in T if t["setting"]]))), peak_stock_t=round(max(t["stock_t"] for t in T)), peak_yard_m2=round(float(P.yard_use(L, X["cal"]).max())), quads_needed=P.trucks_needed(X, L).get("quad"))
        except P.TooTight as e: r = dict(too_tight=str(e))
        out.append(dict(change=name, **r)); print(out[-1], flush=True)
    S = lambda a, b, v: lambda c: c[a].__setitem__(b, v)
    go("as given", lambda c: None); go("1 crew", S("schedule", "crews", 1)); go("3 crews", S("schedule", "crews", 3)); go("slow setting", S("schedule", "setting_case", "high")); go("fast setting", S("schedule", "setting_case", "low")); go("no winter stop", S("schedule", "winter_stop", None)); go("no spring limit", S("roads", "spring_limit", False)); go("1 day ahead", S("site", "days_ahead", 1)); go("10 days ahead", S("site", "days_ahead", 10)); go("yard 1,000 m2", S("site", "yard_m2", 1000)); go("no charge for money tied up", S("site", "finance", 0.)); go("start 1 September", S("schedule", "start", dt.date(2027, 9, 1))); go("1 quad", lambda c: c["fleet"]["quad"].__setitem__("count", 1)); return out


def main():
    a = P.options().parse_args([q for q in sys.argv[1:] if q != "--sensitivity"]); cfg = P.load_inputs(a); OUT.mkdir(exist_ok=True)
    if "--sensitivity" in sys.argv: (OUT / "sensitivity.json").write_text(json.dumps(sensitivity(cfg), indent=1)); return
    X = P.prepare(cfg); TK, cal, rows = X["TK"], X["cal"], X["rows"]; print("rockhouse from", list(TK.rockhouse.__path__)); L = P.optimise(X["streams"], cfg, cal); P.verify(X, L); R, spoil = TK.others(X["bill"], X["h"]); O = other_loads(R, cfg, cal, rows[-1]["day"]); T = defaultdict(float)
    for s in X["streams"]: T[s.name] += s.m.sum() if s.name == "glass" else sum(r["t"] for r in rows if r["source"] == s.name)
    st = sum(T[o] for o in STONE); tr = lambda v, sc, km: P.truck(cfg, v, sc, km); lines = {}; dist = {}
    for sc in P.CASE:
        for name, V in (("stone", [v for s, *_, v, q in L if s.name in STONE]), ("all", [v for *_, v, q in L] + [o["vehicle"] for o in O])): q = [tr(v, sc, 100)[1:] for v in V]; lines[f"{name} {sc}"] = dict(fixed=round(sum(a for a, _ in q)), per_km=round(sum(b for _, b in q)), loads=len(V))
    for km in cfg["study"]["km"]:
        for s in X["streams"]: s.km = km
        q = P.optimise(X["streams"], cfg, cal); dist[km] = {sc: dict(stone=round(sum(tr(v, sc, km)[0] for s, *_, v, _ in q if s.name in STONE)), all=round(sum(tr(v, sc, km)[0] for *_, v, _ in q) + sum(tr(o["vehicle"], sc, km)[0] for o in O))) for sc in P.CASE}; dist[km]["loads"] = len(q) + len(O)
    for s in X["streams"]: s.km = cfg["sources"][s.name]["km"]
    ck = cfg["study"]["co2_kg_km"]; co2 = tk = 0
    for s, i, j, v, q in L:
        if s.name in STONE: m = s.m[i:j].sum(); co2 += s.km * (2 * ck["empty"] + (cfg["study"]["co2_heavier"] * ck["full"] - ck["empty"]) * m / P.payload(cfg, v)); tk += m * s.km
    G = defaultdict(lambda: dict(loads=0, t=0., m3=0., cost=0.)); N = copy.deepcopy(G)
    for o in O:
        for q in (G[o["group"]], N[o["name"]]): q["loads"] += 1; q["t"] += o["t"]; q["m3"] += o["m3"]; q["cost"] += tr(o["vehicle"], "mid", cfg["sources"]["other"]["km"])[0]
    c = P.cost(L, cfg, cal); lb = P.bound(X["streams"], cfg, cal); nd = math.ceil(sum(s["t"] for s in spoil) / P.payload(cfg, "dump")); n_ = Counter(s.name for s, *_ in L); fam = defaultdict(lambda: [0, 0., 0.])
    for r in rows: k = fam[r["kind"]]; k[0] += 1; k[1] += r["t"]; k[2] += r["m3"]
    S = dict(what=X["what"], tonnes={k: round(v, 1) for k, v in T.items()} | dict(stone=round(st), other=round(sum(r["t"] for r in R)), inbound=round(sum(T.values()) + sum(r["t"] for r in R))), loads=dict(n_) | dict(stone=sum(n_[o] for o in STONE), other=len(O), inbound=len(L) + len(O)), spoil=dict(t=round(sum(s["t"] for s in spoil)), loads=nd, cost=round(nd * tr("dump", "mid", cfg["sources"]["spoil"]["km"])[0])), lines=lines, by_km=dist, per_load={v: [round(x, 2) for x in tr(v, "mid", 100)] for v in cfg["fleet"]}, stone_tonne_km={sc: [round(lines[f"stone {sc}"]["per_km"] / st, 3), round(dist[100][sc]["stone"] / st / 100, 3)] for sc in P.CASE}, co2=dict(kg_a_tonne_km=round(co2 / tk, 4), t=round(co2 / 1000, 1)),
             plan=dict(loads=len(L), trucks=round(c["trucks"]), money_and_moves=round(c["total"] - c["trucks"]), total=round(c["total"]), peak_yard_m2=round(float(P.yard_use(L, cal).max()))), floor=round(lb), gap=round(c["total"] / lb - 1, 3), baselines={k: baseline(X["streams"], cfg, cal, k) for k in ("full", "family", "daily")}, freight_in_cost_py_mid=round(X["freight"]), per_family=per_family(X), groups=G, goods={k: v | dict(per_t=round(v["cost"] / v["t"])) for k, v in sorted(N.items(), key=lambda q: -q[1]["cost"] / q[1]["t"])}, cut_where=cut_where(X))
    (OUT / "study.json").write_text(json.dumps(S, indent=1, default=float)); gl = next(s for s in X["streams"] if s.name == "glass")
    with open(OUT / "takeoff.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow("group name count tonnes m3 source".split()); w.writerows([("Steel" if k == "steel" else "Shell stone", k, v[0], round(v[1], 1), round(v[2], 1), "model, matches the bill") for k, v in sorted(fam.items(), key=lambda q: -q[1][1])]); w.writerow(("Cellular glass", "boards on pallets, spare included", len(gl.m), round(gl.m.sum(), 1), round(len(gl.m) * cfg["glass"]["pallet_m3"], 1), "bill volume; density from the maker"))
        w.writerows([(r["group"], r["name"], "", round(r["t"], 1), round(r["m3"], 1), r["source"] + ("; " + r["note"] if r["note"] else "")) for r in R] + [("Outbound spoil", s["name"], "", round(s["t"], 1), round(s["m3"], 1), s["source"]) for s in spoil])
    print(json.dumps({k: v for k, v in S.items() if k not in ("goods",)}, default=float))


if __name__ == "__main__": main()
