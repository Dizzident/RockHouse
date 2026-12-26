"""How many trucks, of which kind, have to arrive each week so a building made of pieces is never short of them.

  plan.py                                     this house, from its model and bill
  plan.py --pieces example_pieces.csv         any other building, from a list of pieces
  plan.py --finish 2028-10-31                 work back from a date: how many crews and trucks it takes
  plan.py --trucks quad=1,van=1               what gives if that is all there is
  plan.py --help                              every option

You give the pieces, the trucks (name, load, deck, $/km, $/h, loading times, how many) and the schedule in inputs.yaml or on the command line. It prints
the trucks a week of each kind through each stage, the busiest week, the trucks needed and, if there are too few, how late the work runs.
It writes loads.csv, load_pieces.csv (every piece and its place on the deck), days.csv, rates.csv, summary.json and stock.png.

METHOD. Pieces go in build order and get a setting day from the crew hours. Small parts are crated with their own kind. Each source is cut into loads that
are runs of its own build order, by dynamic programming: for every run the cheapest truck and the latest legal arrival, paying for the trip, the money tied up
in goods on site and a second move of goods that wait long. In the spring half-load season a load is light or comes before it. For one source with no
other limit that is the exact optimum over such runs. A yard that is too full is met by a rising rent on the crowded days, and too few trucks a day by sending
loads earlier: those two steps are rules of thumb, not an optimum. `bound` is a floor under any plan, so the gap is known."""
import argparse
import copy
import csv
import datetime as dt
import json
import math
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
import yaml

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE)); CASE = {"low": 0, "mid": 1, "high": 2}
tri = lambda x, sc="mid": x[CASE[sc]] if isinstance(x, (list, tuple)) else x        # one number, or [low, mid, high]
iso = lambda q: dt.date.fromordinal(int(q)).isoformat()


class TooTight(Exception):
    """The loads do not fit the yard, the trucks or the time before the start. short: m2 of yard missing, if that is what is missing. kind: the truck there are too few of."""
    def __init__(s, why, short=0., kind=None): super().__init__(why); s.short, s.kind = short, kind


# ---------------------------------------------------------------- calendar
def holidays(y):
    """Ontario public holidays (weekday rules; Easter by the usual algorithm)."""
    nth = lambda m, wd, n: [d for d in (dt.date(y, m, 1) + dt.timedelta(i) for i in range(28)) if d.weekday() == wd][n - 1]
    a, b, c = y % 19, y // 100, y % 100; d, e = b // 4, b % 4; g = (8 * b + 13) // 25; q = (19 * a + b - d - g + 15) % 30; i, k = c // 4, c % 4; l_ = (32 + 2 * e + 2 * i - q - k) % 7; m = (a + 11 * q + 22 * l_) // 451
    mo, da = divmod(q + l_ - 7 * m + 114, 31); good = dt.date(y, mo, da + 1) - dt.timedelta(2); vic = dt.date(y, 5, 24)
    while vic.weekday() != 0: vic -= dt.timedelta(1)
    return {dt.date(y, 1, 1), nth(2, 0, 3), good, vic, dt.date(y, 7, 1), nth(8, 0, 1), nth(9, 0, 1), nth(10, 0, 2), dt.date(y, 12, 25), dt.date(y, 12, 26)}


class Calendar:
    """Days as ordinals. `deliver`: days trucks run. `work`: days pieces are set."""
    def __init__(s, cfg):
        S, R = cfg["schedule"], cfg["roads"]; s.start = S["start"] if isinstance(S["start"], dt.date) else dt.date.fromisoformat(S["start"]); s.d0 = s.start.toordinal(); ds = [dt.date.fromordinal(s.d0 + i) for i in range(-500, 365 * 12)]; H = set().union(*(holidays(y) for y in range(ds[0].year, ds[-1].year + 1)))
        inside = lambda d, w: bool(w) and w[0] <= f"{d:%m-%d}" <= w[1]; wd = S["days_week"]
        s.deliver = np.array([d.toordinal() for d in ds if d.weekday() < wd and d not in H]); s.work = np.array([d.toordinal() for d in ds if d >= s.start and d.weekday() < wd and d not in H and not inside(d, S["winter_stop"])])
        s.base = ds[0].toordinal(); s.half = np.array([bool(R["spring_limit"]) and inside(d, R["spring_dates"]) for d in ds]); s.n = len(ds)
        s.latest = np.array([np.searchsorted(s.deliver, s.base + i, "right") - 1 for i in range(s.n)])              # index in deliver of the last truck day on or before a day
        full = np.where(~s.half[s.deliver - s.base], np.arange(len(s.deliver)), -1); s.last_full = np.maximum.accumulate(full)        # last truck day outside the half-load season
        s.last_light = np.maximum.accumulate(np.where(s.half[s.deliver - s.base], np.arange(len(s.deliver)), -1))            # last truck day inside it
        s.first = int(s.latest[s.d0 - s.base]) - 40                                                       # no goods earlier than 40 truck days (8 weeks) before the start

    def arrive(s, need, ahead): return s.latest[np.asarray(need) - s.base - 1] - ahead + 1                       # `ahead` clear truck days before the day it is set
    def spring(s, q): return bool(s.half[s.deliver[q] - s.base])


# ---------------------------------------------------------------- trucks and money
def trip_h(cfg, v, km, sc="mid"): F = cfg["fleet"][v]; return tri(F["load_h"], sc) + tri(F["unload_h"], sc) + tri(F["wait_h"], sc) + 2 * km / tri(cfg["roads"]["speed_kmh"], sc)


def truck(cfg, v, sc, km):
    """$ for one round trip of truck v to a source km away, lifting on and off included; and its parts: fixed $, $ per one-way km."""
    F = cfg["fleet"][v]; ph = tri(F["per_h"], sc); lift = tri(F["load_h"], sc) + tri(F["unload_h"], sc); fixed = (lift + tri(F["wait_h"], sc)) * ph; handle = lift * tri(cfg["site"]["lift_h"], sc); pk = 2 * tri(F["per_km"], sc)
    return max(fixed + pk * km, tri(F["minimum_h"], sc) * ph) + handle, fixed + handle, pk


def payload(cfg, v, spring=False): return cfg["fleet"][v]["payload_spring_t" if spring else "payload_t"]


# ---------------------------------------------------------------- pieces
def read_csv(path):
    """A list of pieces: code, count, weight_kg, length_m, width_m, height_m; and, if wanted, stage, order, fragile, stackable, source, hours, value.
    Sizes are as the piece lies on the truck. Weight may be weight_lb and sizes length_ft or length_in. Rows with the same order are set side by side."""
    F = dict(weight=dict(kg=.001, lb=.45359237e-3, t=1.), size=dict(m=1., ft=.3048, **{"in": .0254}, mm=.001)); rows = []; bad = []
    def get(r, name, kind):
        for u, k in F[kind].items():
            if (r.get(f"{name}_{u}") or "").strip(): return float(r[f"{name}_{u}"]) * k
        raise ValueError(f"no {name} (give {name}_{next(iter(F[kind]))})")
    yes = lambda x: str(x or "").strip().lower() in ("yes", "y", "true", "1")
    with open(path, newline="", encoding="utf-8-sig") as f:
        for ln, r in enumerate(csv.DictReader(f), 2):
            r = {(k or "").strip().lower(): (v or "") if not isinstance(v, list) else "" for k, v in r.items()}
            if not any(str(v).strip() for v in r.values()): continue
            try:
                n = int(r["count"]); t = get(r, "weight", "weight"); l, w, h = (get(r, k, "size") for k in ("length", "width", "height")); st = r.get("stackable", "").strip()
                if n < 1 or min(t, l, w, h) <= 0: raise ValueError("count, weight and sizes must be above zero")
                fragile = yes(r.get("fragile")); lay = 1 if fragile or st.lower() in ("", "no", "n", "false", "0") else int(st) if st.isdigit() and int(st) > 1 else 0          # 0: the usual number of layers
                rows.append(dict(code=r["code"].strip() or f"row {ln}", n=n, t=t, l=max(l, w), w=min(l, w), h=h, stage=r.get("stage", "").strip() or "All", order=float(r["order"]) if r.get("order", "").strip() else float(ln), fragile=fragile, layers=lay, source=r.get("source", "").strip() or "default", hours=float(r["hours"]) if r.get("hours", "").strip() else None, value=float(r["value"]) if r.get("value", "").strip() else None, line=ln))
            except (ValueError, KeyError) as e: bad.append(f"  line {ln}: {'no column ' + str(e) if isinstance(e, KeyError) else e}")
    if bad or not rows: raise SystemExit(f"{path} cannot be used:\n" + ("\n".join(bad) or "  it has no rows"))
    P = sorted(((r["order"], (k + .5) / r["n"], r["line"], r) for r in rows for k in range(r["n"])), key=lambda q: q[:3])
    return [dict(piece=i, code=r["code"], kind=r["code"], source=r["source"], t=r["t"], m3=r["l"] * r["w"] * r["h"], h=r["h"], w=r["w"], l=r["l"], layers=r["layers"], fragile=r["fragile"], value=r["value"], hours=r["hours"], extra_h=0., stage=r["stage"]) for i, (*_, r) in enumerate(P)]


def set_hours(rows, cfg):
    """Crew hours of every piece: its own if it has them, else so many a piece and a tonne."""
    S = cfg["schedule"]["setting_h"]; c = cfg["schedule"]["setting_case"]; a, b, k = tri(S["piece"], c), tri(S["tonne"], c), tri(S["hand_piece"], c)
    for r in rows: r["hours"] = (r["hours"] if r["hours"] is not None else k if r["t"] * 1000 <= S["hand_kg"] else a + b * r["t"]) + r["extra_h"]


def programme(rows, cfg, cal):
    """Setting day (ordinal) of every piece. Crew hours in all, working days, crew hours a day, crews."""
    S = cfg["schedule"]; H = np.cumsum([r["hours"] for r in rows]); one = S["hours_day"] * S["efficiency"]
    if S["finish"]:
        fin = S["finish"] if isinstance(S["finish"], dt.date) else dt.date.fromisoformat(S["finish"]); n = int(np.searchsorted(cal.work, fin.toordinal(), "right"))
        if n < 1: raise SystemExit("The finish date leaves no working day after the start")
        per = H[-1] / n
    else: per = S["crews"] * one
    k = np.floor((H - 1e-7) / per).astype(int)
    if k[-1] >= len(cal.work): raise SystemExit("The work runs over twelve years: more crews, or a faster rate")
    for r, q in zip(rows, k): r["day"] = int(cal.work[q])
    return float(H[-1]), int(k[-1]) + 1, per, per / one


def crates(rows, cfg):
    """Things to lift: a piece each, or a crate of small parts of one kind, filled in build order. A crate is needed when its first part is."""
    C = cfg["packing"]; c = C["crate"]; U = []; box = {}; wide = cfg["fleet"]; tall = min(f["deck_m"][2] for f in wide.values() if f["deck_m"][2] > 2)
    for n, r in enumerate(rows):
        lay = r["layers"] or C["stackable"] if "layers" in r else C["layers"].get(r["kind"], 2)
        if r.get("kind") in ("granite_roof", "granite_eave") and r["l"] > C["long_bar"]["over_m"]: lay = C["long_bar"]["layers"]
        if r["source"] == "steel" and C["split_wide_steel"] and r["w"] > 2.55: r = dict(r, w=r["w"] / 2, h=r["h"] * 2)                               # a ring wider than a truck, in two bolted halves
        if r["t"] * 1000 > C["crate_kg"] or r["source"] == "steel": U.append(dict(parts=[n], t=r["t"], h=r["h"], w=r["w"], l=r["l"], layers=lay, source=r["source"], fam=r["kind"])); continue
        q = (r["kind"], r["source"]); b = box.get(q)
        if b is None or b["net"] + r["t"] > c["t"] or b["vol"] + r["m3"] > c["m3"]:
            l, w, h = c["size_m"]; b = box[q] = dict(parts=[], t=c["tare_t"], net=0., vol=0., h=max(h, r["h"] + .1), w=max(w, r["w"] + .06), l=max(l, r["l"] + .06), layers=min(C["layers"]["crate"], lay), source=r["source"], fam="crate: " + r["kind"]); U.append(b)
        b["parts"].append(n); b["t"] += r["t"]; b["net"] += r["t"]; b["vol"] += r["m3"]
    for u in U: u["layers"] = max(1, min(u["layers"], int(tall / (u["h"] + .09)))); u["day"] = rows[u["parts"][0]]["day"]; u["code"] = rows[u["parts"][0]]["code"]; u["value"] = rows[u["parts"][0]].get("value")
    return U


def layout(units, deck, gap=.05):
    """Real places on the deck. Like pieces stand in stacks, the one needed first on top; stacks go in rows across the deck. Returns (length used, places) or None."""
    S = defaultdict(list)
    for u in units: S[u["fam"].replace("crate: ", "crate "), u["layers"], round(u["l"] / .3), round(u["w"] / .3), round(u["h"] / .3)].append(u)
    st = []
    for (_, lay, *_r), q in S.items():
        q = sorted(q, key=lambda u: u["parts"][0]); n = math.ceil(len(q) / lay)
        for i in range(n): s = q[i::n]; st.append((max(u["l"] for u in s), max(u["w"] for u in s), s))                 # the first n needed are all on top
    L, W, _ = deck; best = None
    for turn in (0, 1):
        R = [(a, b, s) if (turn == 0 and b <= W) or a > W else (b, a, s) for a, b, s in st]; R.sort(key=lambda r: (-r[0], -r[1])); rows_ = []; end = 0.; ok = True                      # r[0] along the deck, r[1] across
        for a, b, s in R:
            if b > W + 1e-9: ok = False; break
            for q in rows_:
                if q[2] + b <= W + 1e-9: q[3].append((q[0], q[2], a, b, s)); q[2] += b + gap; break
            else:
                if end + a > L + 1e-9: ok = False; break
                rows_.append([end, a, b + gap, [(end, 0., a, b, s)]]); end += a + gap
        if ok and (best is None or end < best[0]): best = (end, [p for q in rows_ for p in q[3]])
    return best


def fits(u, F, spring): return u["t"] <= F["payload_spring_t" if spring else "payload_t"] + 1e-9 and max(u["l"], u["w"]) <= F["deck_m"][0] and min(u["l"], u["w"]) <= F["deck_m"][1] and u["h"] + .09 <= F["deck_m"][2]


# ---------------------------------------------------------------- the plan
class Stream:
    """One source's units in build order, as arrays."""
    def __init__(s, name, units, cfg, value_t=None, km=None):
        q = cfg["sources"].get(name) or cfg["sources"]["default"]; s.name, s.u, s.km = name, units, q["km"] if km is None else km; s.veh = list(q["trucks"]); K = cfg["site"]; s.decks = {v: cfg["fleet"][v]["deck_m"] for v in s.veh}
        for u in units:
            if not any(fits(u, cfg["fleet"][v], False) for v in s.veh): raise SystemExit(f"No truck of source '{name}' can carry {u['code']}: {u['t']:.2f} t, {u['l']:.2f} x {u['w']:.2f} x {u['h']:.2f} m. Add a truck to that source, or make the piece smaller")
        s.m = np.array([u["t"] for u in units]); s.need = np.array([u["day"] for u in units]); s.a = np.array([u["l"] * u["w"] / u["layers"] for u in units]); s.hold = np.array([(u["value"] or value_t or K["value_t"]) * K["finance"] / 365 for u in units]); s.yard = s.a * K["yard_factor"]
        s.can = {v: np.array([fits(u, cfg["fleet"][v], False) for u in units]) for v in s.veh}; s.M, s.A, s.H, s.HN, s.Y = (np.r_[0, np.cumsum(x)] for x in (s.m, s.a, s.m * s.hold, s.m * s.hold * s.need, s.yard))
        s.limit = {v: cfg["packing"]["area_use"] * math.prod(s.decks[v][:2]) for v in s.veh}; s.jmax = {v: np.full(len(units), len(units)) for v in s.veh}


def solve(s, cfg, cal, rent, toll, sc="mid"):
    """Cheapest cutting of the stream into runs. rent: $ per m2 of yard on each calendar day. toll: $ a load of each kind on each truck day. Returns [(i, j, truck, index of the truck day)]."""
    n = len(s.m); K = cfg["site"]; F = np.full(n + 1, np.inf); F[n] = 0.; best = [None] * n; W = np.r_[0, np.cumsum(rent)]; T = {v: truck(cfg, v, sc, s.km)[0] for v in s.veh}; P = {(v, h): payload(cfg, v, h) for v in s.veh for h in (0, 1)}
    late = cal.arrive(s.need, K["days_ahead"]); YW = np.r_[0, np.cumsum(s.yard * W[s.need - cal.base + 1])]; top = max(P[v, 0] for v in s.veh); amax = max(s.limit.values()); stop = {v: np.array([np.argmin(s.can[v][i:]) + i if not s.can[v][i:].all() else n for i in range(n)]) if not s.can[v].all() else np.full(n, n) for v in s.veh}
    for i in range(n - 1, -1, -1):
        e = max(min(np.searchsorted(s.M, s.M[i] + top + 1e-9, "right") - 1, np.searchsorted(s.A, s.A[i] + amax + 1e-9, "right") - 1), i + 1); j = np.arange(i + 1, e + 1); m = s.M[j] - s.M[i]; a = s.A[j] - s.A[i]
        for q in {late[i], cal.last_full[late[i]], cal.last_light[late[i]] if late[i] - cal.last_light[late[i]] < 15 else late[i]}:          # just in time; full, before the half-load season; or light, at its end
            if q < cal.first and late[i] >= cal.first: continue
            day = cal.deliver[q]; h = cal.spring(q); k = max(i, np.searchsorted(s.need, day + K["rehandle_after_days"], "right")); c = s.HN[j] - s.HN[i] - day * (s.H[j] - s.H[i]) + (YW[j] - YW[i] - W[day - cal.base] * (s.Y[j] - s.Y[i])) + K["rehandle_t"] * np.maximum(s.M[j] - s.M[min(k, n)], 0) + F[j]
            for v in s.veh:
                ok = (m <= P[v, h] + 1e-9) & (j <= stop[v][i]) & ((j == i + 1) | (a <= s.limit[v] + 1e-9) & (j <= s.jmax[v][i]))
                if ok.any():
                    t = np.where(ok, c + T[v] + toll[v][q], np.inf); b = int(np.argmin(t))
                    if t[b] < F[i]: F[i] = t[b]; best[i] = (i, int(j[b]), v, int(q))
    out = []; i = 0
    while i < n: out.append(best[i]); i = best[i][1]
    return out


def fit(s, loads):
    """Lay every load out on its deck. A run that does not fit is cut back to what does; every longer run holding it is ruled out. True if all fit."""
    bad = 0
    for i, j, v, q in loads:
        if j - i == 1 or layout(s.u[i:j], s.decks[v]) is not None: continue
        bad += 1; k = j - 1
        while k > i + 1 and layout(s.u[i:k], s.decks[v]) is None: k -= 1
        s.jmax[v][:i + 1] = np.minimum(s.jmax[v][:i + 1], k)
    return bad == 0


class Busy:
    """Trucks in use, by kind and truck day. A round trip longer than the shift takes the truck for more than one day."""
    def __init__(b, cfg): b.cfg = cfg; b.n = defaultdict(float); b.dock = Counter()
    def share(b, v, km): h = trip_h(b.cfg, v, km); S = b.cfg["roads"]["shift_h"]; return (1 / int(S / h), 1) if h <= S else (1., math.ceil(h / S))
    def free(b, v, km, q): f, k = b.share(v, km); return all(b.n[v, q - x] + f <= b.cfg["fleet"][v]["count"] + 1e-9 for x in range(k))
    def take(b, v, km, q):
        f, k = b.share(v, km)
        for x in range(k): b.n[v, q - x] += f


def spread(loads, cfg, cal):
    """Never more loads a day than can be unloaded, or than the trucks can bring: the ones too many come earlier, out of the half-load season if they are heavy.
    Returns the loads, the trucks in use, and every move made: (kind, day it had, day it got)."""
    B = Busy(cfg); out = []; moved = []
    for s, i, j, v, q in sorted(loads, key=lambda x: -x[4]):
        m = s.M[j] - s.M[i]; light = m <= payload(cfg, v, True) + 1e-9; q0 = q
        while B.dock[q] >= cfg["site"]["trucks_day"] or not B.free(v, s.km, q) or cal.spring(q) and not light:
            q -= 1
            if q < 5: raise TooTight(f"there are not enough trucks of kind '{v}'", kind=v)
        B.dock[q] += 1; B.take(v, s.km, q); out.append((s, i, j, v, q)); moved.append((v, q0, q))
    return sorted(out, key=lambda x: (x[4], x[0].name, x[1])), B, moved


def yard_use(L, cal):
    """Gross m2 of yard in use at the end of each calendar day."""
    y = np.zeros(cal.n + 1)
    for s, i, j, v, q in L: y[cal.deliver[q] - cal.base] += s.yard[i:j].sum(); np.add.at(y, s.need[i:j] - cal.base, -s.yard[i:j])
    return np.cumsum(y)[:-1]


def optimise(streams, cfg, cal, sc="mid", tries=30):
    """The plan: [(stream, i, j, truck, index of truck day)]. Raises TooTight if none was found inside the yard and the fleet."""
    rent = np.zeros(cal.n); toll = {v: np.zeros(len(cal.deliver)) for v in cfg["fleet"]}; cap = cfg["site"]["yard_m2"]; best = None; good = stuck = 0; low = np.inf; why = None
    for t in range(tries):
        L = []
        for s in streams:
            for _ in range(120):
                q = solve(s, cfg, cal, rent, toll, sc)
                if fit(s, q): break
            else: raise RuntimeError("a load of " + s.name + " does not fit its deck")
            L += [(s, *x) for x in q]
        try: L, _, moved = spread(L, cfg, cal)
        except TooTight as e: why = e; toll[e.kind] += 150; continue                      # that kind is too scarce everywhere: lean on the others
        y = yard_use(L, cal); over = np.maximum(y - cap, 0); c = cost(L, cfg, cal, sc)["total"]; early = min(q for *_, q in L) < cal.first
        if over.max() <= 1e-6 and not early:
            if best is None or c < best[0]: best = (c, L)
            good += 1
            if t == 0 or good == 3: break
            rent = rent * .8; toll = {v: x * .9 for v, x in toll.items()}                 # it fits: try lower prices, in case that is cheaper and still fits
            continue
        if early: why = TooTight("goods would have to start arriving more than 8 weeks before the first piece is set")
        else: stuck = 0 if over.max() < low - 1 else stuck + 1; low = min(low, over.max())
        if best is None and stuck >= 12: break
        if early or over.max() > 1e-6:
            for v in toll:                                                                # days whose loads had to come much earlier for want of a truck cost more: another kind may be free
                z = np.zeros(len(cal.deliver) + 1); [np.add.at(z, [q1, q0 + 1], [1, -1]) for k, q0, q1 in moved if k == v and q0 - q1 > 5]; toll[v] += 60 * (np.cumsum(z)[:-1] > 0)
        rent = rent + np.minimum(60 / max((over > 0).sum(), 20), 2.) * np.maximum(over / cap, .08) * (over > 0)           # too full: the crowded days cost more
    if best is None: raise TooTight(f"the yard of {cap:,.0f} m2 would be about {low:,.0f} m2 too small", short=float(low)) if np.isfinite(low) else why
    return best[1]


def cost(L, cfg, cal, sc="mid"):
    K = cfg["site"]; r = defaultdict(float)
    for s, i, j, v, q in L: m = s.m[i:j]; w = s.need[i:j] - cal.deliver[q]; r["trucks"] += truck(cfg, v, sc, s.km)[0]; r["money tied up"] += float((m * s.hold[i:j] * w).sum()); r["second moves"] += K["rehandle_t"] * float(m[w > K["rehandle_after_days"]].sum())
    r["total"] = sum(r.values()); r["loads"] = len(L); return dict(r)


def bound(streams, cfg, cal, sc="mid"):
    """A floor under the cost of ANY plan that obeys the weights, the decks and the days ahead. A load of trip cost T within payload P and deck A costs at least
    T x (a m/P + (1 - a) area/A) spread over its pieces, for any a in 0..1; each piece then takes its own cheapest arrival, in or out of the half-load season."""
    K = cfg["site"]; tot = 0
    for s in streams:
        A = cal.arrive(s.need, K["days_ahead"]); best = 0
        for al in np.linspace(0, 1, 21):
            opt = []
            for q in (A, cal.last_full[A]):
                day = cal.deliver[q]; h = cal.half[day - cal.base]; w = s.need - day
                opt.append(np.min([truck(cfg, v, sc, s.km)[0] * (al * s.m / np.where(h, payload(cfg, v, True), payload(cfg, v)) + (1 - al) * s.a / math.prod(s.decks[v][:2])) for v in s.veh], axis=0) + s.m * s.hold * w + K["rehandle_t"] * s.m * (w > K["rehandle_after_days"]))
            best = max(best, np.minimum(*opt).sum())
        tot += best
    return tot


# ---------------------------------------------------------------- what the owner asks: how many trucks, when
def rates(X, L):
    """One row a stage: its dates, tonnes set a week, and for each kind of truck the loads, the loads a week that keep pace with the setting, and the most in one week."""
    rows, cal, cfg = X["rows"], X["cal"], X["cfg"]; names = list(dict.fromkeys(r["stage"] for r in rows)); D = {n: [r["day"] for r in rows if r["stage"] == n] for n in names}; T = {n: sum(r["t"] for r in rows if r["stage"] == n) for n in names}; N = defaultdict(Counter); W = defaultdict(Counter); wk = lambda q: int(cal.deliver[q]) - (int(cal.deliver[q]) - 1) % 7
    for s, i, j, v, q in L: n = rows[s.u[i]["parts"][0]]["stage"]; N[n][v] += 1; W[n, wk(q)][v] += 1
    out = []
    for n in names:
        a, b = min(D[n]), max(D[n]); w = max(((cal.work >= a) & (cal.work <= b)).sum() / cfg["schedule"]["days_week"], .2); r = dict(stage=n, start=iso(a), end=iso(b), working_weeks=round(float(w), 1), tonnes=round(T[n], 1), tonnes_a_week=round(float(T[n] / w), 1), loads=sum(N[n].values()), loads_a_week=round(sum(N[n].values()) / float(w), 2))
        for v in X["kinds"]: r[f"{v}_loads"] = N[n][v]; r[f"{v}_a_week"] = round(N[n][v] / float(w), 2); r[f"{v}_most_in_a_week"] = max([c[v] for (m, _), c in W.items() if m == n] or [0])
        out.append(r)
    tot = defaultdict(Counter)
    for s, i, j, v, q in L: tot[wk(q)][v] += 1
    k = max(tot, key=lambda d: sum(tot[d].values())); return out, dict(week_of=iso(k), loads=sum(tot[k].values()), by_truck=dict(tot[k])), tot


def trucks_needed(X, L):
    """The fewest of each kind with which these loads still arrive in time, inside the yard and not over 8 weeks before the start; the other kinds as given."""
    need = {}
    for v in sorted({v for *_, v, q in L}):
        for n in range(1, 60):
            c = copy.deepcopy(X["cfg"]); [f.__setitem__("count", 99) for f in c["fleet"].values()]; c["fleet"][v]["count"] = n
            try: K, *_ = spread(L, c, X["cal"])
            except TooTight: continue
            if yard_use(K, X["cal"]).max() <= c["site"]["yard_m2"] + 1e-6 and min(q for *_, q in K) >= X["cal"].first: need[v] = n; break
    return need


def late(X):
    """If the trucks or the yard are too small: send loads as early as they allow, most urgent source first, and let the crews wait when the next piece is not there.
    Returns the finish day, the crew days lost, and the loads sent of each kind. A simulation, not an optimum."""
    cfg, cal, rows = X["cfg"], X["cal"], X["rows"]; K = cfg["site"]; B = Busy(cfg); S = X["streams"]; at = {id(s): 0 for s in S}; there = np.zeros(len(rows), int) + 10 ** 9; yard = 0.; k = 0; idle = 0.; per = X["per"]; sent = Counter(); left = 0.; gone = np.zeros(len(rows)); gate = {id(s): s.name != "glass" for s in S}
    for s in S:
        for u, y in zip(s.u, s.yard): gone[u["parts"][0]] += y
    q = cal.first; work = set(cal.work.tolist()); day = int(cal.deliver[q])
    while k < len(rows):
        if day >= cal.base + cal.n - 1: return None
        if day in work:
            left += per
            while k < len(rows) and there[k] < day and rows[k]["hours"] <= left + 1e-9: left -= rows[k]["hours"]; yard -= gone[k]; k += 1
            if k < len(rows) and not there[k] < day: idle += left; left = 0.                                                           # the next piece is not there
        if q < len(cal.deliver) and cal.deliver[q] == day:
            h = cal.spring(q)
            while B.dock[q] < K["trucks_day"]:
                done = False
                for s in sorted((s for s in S if at[id(s)] < len(s.u)), key=lambda s: s.u[at[id(s)]]["parts"][0]):
                    i = at[id(s)]; soon = s.u[i]["parts"][0] <= k + 60; opts = [v for v in s.veh if B.free(v, s.km, q) and fits(s.u[i], cfg["fleet"][v], h)]
                    if not opts: continue
                    v = max(opts, key=lambda v: payload(cfg, v, h)); P = payload(cfg, v, h); j = i; m = a = 0.
                    while j < len(s.u) and fits(s.u[j], cfg["fleet"][v], h) and m + s.m[j] <= P + 1e-9 and (j == i or a + s.a[j] <= .75 * math.prod(s.decks[v][:2])) and (soon and j == i or yard + (s.Y[j + 1] - s.Y[i]) <= K["yard_m2"]): m += s.m[j]; a += s.a[j]; j += 1
                    if j == i or not (soon or m >= .85 * P or a >= .6 * math.prod(s.decks[v][:2]) or j == len(s.u)): continue
                    at[id(s)] = j; yard += s.Y[j] - s.Y[i]; B.dock[q] += 1; B.take(v, s.km, q); sent[v] += 1; done = True
                    if gate[id(s)]: there[[p for u in s.u[i:j] for p in u["parts"]]] = day
                    break
                if not done: break
            q += 1
        day += 1
    return dict(finish=day - 1, crew_days_lost=idle / per, loads=dict(sent))


# ---------------------------------------------------------------- putting it together
def prepare(cfg):
    """Pieces, calendar and sources, from the CSV or from this house."""
    cal = Calendar(cfg); X = dict(cfg=cfg, cal=cal); csv_ = cfg["pieces"]["csv"]
    if csv_: rows = read_csv(csv_); X.update(what=str(csv_))
    else:
        if cfg["pieces"]["house"]: os.environ["ROCKHOUSE_ROOT"] = str(cfg["pieces"]["house"])
        import takeoff as TK
        path = Path(cfg["pieces"]["bill"]); path = path if path.is_absolute() else TK.ROOT / path; bill = json.loads(path.read_text()); rows, B, P, h = TK.stone_and_steel(cfg, bill); val, freight = TK.values(bill); X.update(what=f"this house, bill {path}", bill=bill, B=B, P=P, h=h, val=val, freight=freight, TK=TK)
    K = cfg["site"]; lift = [r for r in rows if r["t"] * 1.1 > K["forklift_t"]]                     # with slings: the telehandler cannot take these off a truck, the site crane does
    for r in lift: r["extra_h"] += K["crane_lift_h"]
    X["by_crane"] = dict(pieces=len(lift), tonnes=round(sum(r["t"] for r in lift), 1), codes=sorted({r["code"] for r in lift}), crew_hours=round(len(lift) * K["crane_lift_h"]))
    set_hours(rows, cfg); H, days, per, crews = programme(rows, cfg, cal); X.update(rows=rows, hours=H, days=days, per=per, crews=crews); U = crates(rows, cfg); src = defaultdict(list)
    for u in U: src[u["source"]].append(u)
    value = {}
    if not csv_:
        for o in src: value[o] = val["steel"] / sum(u["t"] for u in src[o]) if o == "steel" else sum(v for k, v in val.items() if k in {r["kind"] for r in rows if r["source"] == o}) / sum(r["t"] for r in rows if r["source"] == o)
        st = defaultdict(list); g = cfg["glass"]; l, w, hh = g["pallet_size_m"]
        for n, r in enumerate(rows): st[r["part"]].append(n)
        for q in TK.glass_rows(bill, cfg): k = st[q["stage"]][min(int(q["frac"] * len(st[q["stage"]])), len(st[q["stage"]]) - 1)]; src["glass"].append(dict(parts=[k], t=g["pallet_m3"] * g["t_m3"] + .02, h=hh, w=w, l=l, layers=1, source="glass", fam="glass: " + q["part"], code="cellular glass", day=rows[k]["day"], value=None))
        value["glass"] = val["glass"] / sum(u["t"] for u in src["glass"])
    new = [o for o in src if o not in cfg["sources"]]
    if new: print(f"note: no source called {', '.join(new)} in the inputs; using the distance and trucks of 'default'")
    X["streams"] = [Stream(o, sorted(u, key=lambda u: (u["day"], u["parts"][0])), cfg, value.get(o)) for o, u in src.items()]; X["kinds"] = [v for v in cfg["fleet"] if any(v in s.veh for s in X["streams"])]
    K = cfg["site"]; big = max(rows, key=lambda r: r["t"]); X["heaviest"] = dict(code=big["code"], t=round(big["t"], 2)); X["warn"] = []
    if big["t"] * 1.1 > K["crane_t"]: X["warn"].append(f"{big['code']} weighs {big['t']:.2f} t ({big['t'] * 1.1:.2f} with slings): over the {K['crane_t']} t of the crane at full reach")
    return X


def verify(X, L):
    """The promises, as assertions. Raises if one is broken; returns what was checked."""
    cfg, cal, rows = X["cfg"], X["cal"], X["rows"]; seen = Counter(); K = cfg["site"]; done = []
    for s, i, j, v, q in L:
        day = cal.deliver[q]; m = sum(u["t"] for u in s.u[i:j]); F = cfg["fleet"][v]; assert m <= payload(cfg, v, cal.spring(q)) + 1e-6, "too heavy"; lay = layout(s.u[i:j], F["deck_m"]); assert lay is not None, "does not fit the deck"; R = lay[1]; assert sum(len(p[4]) for p in R) == j - i, "a piece has no place"
        for a, (x, y, w, d, st) in enumerate(R):
            assert x >= 0 and y >= 0 and x + w <= F["deck_m"][0] + 1e-6 and y + d <= F["deck_m"][1] + 1e-6, "over the edge"; assert sum(u["h"] + .09 for u in st) <= F["deck_m"][2] + 1e-6, "too high"
            assert all(p["parts"][0] <= r["parts"][0] for p, r in zip(st, st[1:])), "a piece needed first is under another"; assert all(x + w <= x2 + 1e-6 or x2 + w2 <= x + 1e-6 or y + d <= y2 + 1e-6 or y2 + d2 <= y + 1e-6 for x2, y2, w2, d2, _ in R[:a]), "overlap"
        assert cal.latest[min(s.need[i:j]) - cal.base - 1] - q + 1 >= K["days_ahead"], "later than the days ahead"
        if s.name != "glass" or cfg["pieces"]["csv"]:
            for u in s.u[i:j]:
                for n in u["parts"]: seen[n] += 1; assert day < rows[n]["day"], "delivered after it is needed"
    assert len(seen) == len(rows) and set(seen.values()) == {1}, "a piece is missing or doubled"; done.append(f"each of {len(rows):,} pieces is delivered exactly once, at least {K['days_ahead']} truck days before it is set"); done.append(f"none of {len(L)} loads is over its payload (spring limit too), its deck or its height; nothing overlaps; the first needed is on top")
    B = Busy(cfg); [(B.take(v, s.km, q), B.dock.update([q])) for s, i, j, v, q in L]; assert max(B.dock.values()) <= K["trucks_day"]; assert all(n <= cfg["fleet"][v]["count"] + 1e-6 for (v, _), n in B.n.items()), "more trucks than there are"; done.append(f"never more than {K['trucks_day']} loads a day, nor more trucks of a kind than there are")
    y = yard_use(L, cal); assert y.max() <= K["yard_m2"] + 1e-6 and y.min() > -1e-6; done.append(f"yard {y.max():,.0f} m2 at most, limit {K['yard_m2']:,}")
    for o in X["streams"]:
        z = np.zeros(cal.n); [np.add.at(z, cal.deliver[q] - cal.base, s.m[i:j].sum()) for s, i, j, v, q in L if s is o]; np.add.at(z, o.need - cal.base, -o.m); assert np.cumsum(z).min() > -1e-6 and abs(z.sum()) < 1e-5, "stock below zero"
    done.append("stock of every source is never below zero and ends at zero")
    if "bill" in X: done += verify_house(X)
    return done


def verify_house(X):                                                                # the heater stack carries no stone: its box only reaches under the planks notched round it
    rows, bill, TK, B, P = X["rows"], X["bill"], X["TK"], X["B"], X["P"]; stone = [t for t in bill["pieces"] if t["kind"] != "steel"]; C = Counter(r["code"] for r in rows if r["source"] != "steel"); T = {t["code"]: t["count"] for t in stone if t["kind"] != "granite_stack"}
    assert all(C[k] == n for k, n in T.items()) and sum(C.values()) == sum(t["count"] for t in stone); ft3 = sum(r["m3"] for r in rows if r["source"] != "steel") / TK.M3; want = sum(t["count"] * t["ft3"] for t in stone); assert abs(ft3 - want) < 2e-4 * want and len(rows) - sum(C.values()) == sum(t["count"] for t in bill["pieces"] if t["kind"] == "steel")
    pos = np.empty(len(P), int); pos[[r["piece"] for r in rows]] = np.arange(len(rows)); pairs = 0; ok = np.array([p.kind not in ("steel", "granite_sill") for p in P])
    for i in np.nonzero(ok)[0]:
        c = np.nonzero(np.abs(B[:, 5] - B[i, 2]) < .07)[0]; ox = np.minimum(B[c, 3], B[i, 3]) - np.maximum(B[c, 0], B[i, 0]); oy = np.minimum(B[c, 4], B[i, 4]) - np.maximum(B[c, 1], B[i, 1]); c = c[(ox > .3) & (oy > .3) & (np.array([P[k].kind not in ("granite_sill", "granite_stack") for k in c], bool) if len(c) else True)]; pairs += len(c); assert (pos[c] < pos[i]).all(), f"{P[i].code} is set before the stone under it"
    return [f"the bill: {sum(C.values()):,} stones of {len(T)} catalogue types and {ft3:,.0f} ft3 (bill {want:,.0f}) match", f"build order: in {pairs:,} pairs where one stone bears flat on another, the lower is set first"]


def day_table(X, L):
    cal, rows = X["cal"], X["rows"]; n = cal.n; inn, out, tr = np.zeros(n), np.zeros(n), defaultdict(lambda: np.zeros(n))
    for s, i, j, v, q in L:
        d = cal.deliver[q] - cal.base; tr[v][d] += 1
        if s.name != "glass" or "bill" not in X: inn[d] += sum(rows[k]["t"] for u in s.u[i:j] for k in u["parts"])
    for r in rows: out[r["day"] - cal.base] += r["t"]
    st = np.cumsum(inn - out); y = yard_use(L, cal); W = np.isin(np.arange(n) + cal.base, cal.work); cum = np.cumsum(out); used = np.nonzero(inn + out + sum(tr.values()))[0]; T = []; stage = {r["day"]: r["stage"] for r in rows}; now = rows[0]["stage"]
    for d in range(used.min(), used.max() + 1):
        date = dt.date.fromordinal(cal.base + d); now = stage.get(cal.base + d, now)
        if date.weekday() >= X["cfg"]["schedule"]["days_week"]: continue
        cover = int(W[d + 1:np.searchsorted(cum, cum[d] + st[d] - 1e-6) + 1].sum()) if st[d] > .01 else 0; T.append(dict(date=date.isoformat(), stage=now, setting=int(W[d] and out[d] > 0), half_load_season=int(cal.half[d]), **{f"{v}_loads": int(tr[v][d]) for v in X["kinds"]}, delivered_t=round(inn[d], 2), set_t=round(out[d], 2), stock_t=round(max(st[d], 0), 2), working_days_ahead=cover, yard_m2=round(max(y[d], 0), 1)))
    return T


def chart(X, T, path):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; import matplotlib.dates as md
    ink, soft, grid = "#191919", "#666666", "#e6e6e6"; blue, orange = "#257de0", "#f47230"; D = [dt.date.fromisoformat(t["date"]) for t in T]; plt.rcParams.update({"font.size": 10, "text.color": ink, "axes.labelcolor": soft, "xtick.color": soft, "ytick.color": soft}); first = next(i for i, t in enumerate(T) if t["set_t"] > 0); last = max(i for i, t in enumerate(T) if t["set_t"] > 0)
    f, (a, b) = plt.subplots(2, 1, figsize=(11, 7), sharex=True, height_ratios=[1.15, 1]); st = np.array([t["stock_t"] for t in T]); a.fill_between(D, st, step="post", color=blue, alpha=.16, lw=0); a.step(D, st, where="post", color=blue, lw=2); a.set_ylabel("tonnes on site"); a.set_title("Pieces waiting on site", loc="left", fontsize=11, color=ink)
    k = int(st.argmax()); a.annotate(f"most: {st[k]:,.0f} t", (D[k], st[k]), (8, -2) if k < len(D) * .8 else (-80, -2), textcoords="offset points", fontsize=9, color=ink); wk = defaultdict(lambda: [0, 0])
    for t, d in zip(T, D): w = d - dt.timedelta(d.weekday()); wk[w][0] += t["delivered_t"]; wk[w][1] += t["set_t"]
    w = sorted(wk); w = [w[0] + dt.timedelta(7 * i) for i in range((w[-1] - w[0]).days // 7 + 1)]; e = md.date2num(w + [w[-1] + dt.timedelta(7)]); b.stairs([wk[x][0] for x in w], e, color=blue, lw=2, label="delivered in the week"); b.stairs([wk[x][1] for x in w], e, color=orange, lw=2, label="set in the week"); b.set_ylabel("tonnes a week"); b.set_title("Delivered against set", loc="left", fontsize=11, color=ink); b.legend(frameon=False, loc="upper left", fontsize=9, ncol=2); spans = []
    for y in range(D[0].year, D[-1].year + 1):
        for w_, c, n in ((X["cfg"]["schedule"]["winter_stop"], "#dcdcdc", "winter\nstop"), (X["cfg"]["roads"]["spring_dates"] if X["cfg"]["roads"]["spring_limit"] else None, "#f1f1f1", "spring half\nloads")):
            if w_: spans.append((dt.date.fromisoformat(f"{y}-{w_[0]}"), dt.date.fromisoformat(f"{y}-{w_[1]}"), c, n))
    top = st.max() * 1.22; a.set_ylim(0, top); b.set_ylim(0, max(max(v) for v in wk.values()) * 1.2)
    for x0, x1, c, n in spans:
        if x1 < D[first] or x0 > D[last]: continue
        for q in (a, b): q.axvspan(x0, x1, color=c, lw=0, zorder=0)
        a.text(x0 + (x1 - x0) / 2, top * .985, n, ha="center", va="top", fontsize=8, color=soft, clip_on=True)
    for q in (a, b): q.grid(axis="y", color=grid, lw=.8); q.set_axisbelow(True); [q.spines[s].set_visible(False) for s in ("top", "right", "left")]; q.tick_params(length=0); q.yaxis.set_major_formatter(lambda v, _: f"{v:,.0f}")
    loc = md.AutoDateLocator(maxticks=13); b.xaxis.set_major_locator(loc); b.xaxis.set_major_formatter(md.ConciseDateFormatter(loc)); b.set_xlim(D[first] - dt.timedelta(10), D[last] + dt.timedelta(10)); f.tight_layout(); f.savefig(path, dpi=130); plt.close(f)


def write(X, L, out):
    """The files. Returns the summary."""
    cfg, cal, rows = X["cfg"], X["cal"], X["rows"]; out.mkdir(parents=True, exist_ok=True); num = {}
    with open(out / "loads.csv", "w", newline="") as f, open(out / "load_pieces.csv", "w", newline="") as g:
        w, z = csv.writer(f), csv.writer(g); w.writerow("load date source truck half_load_day cargo_t payload_t weight_% deck_% chains pieces lifts first_set_on last_set_on stage contents".split()); z.writerow("load order_in_build piece code kg set_on deck_x_m deck_y_m level_from_top fragile".split())
        for n, (s, i, j, v, q) in enumerate(L, 1):
            m = s.m[i:j].sum(); P = payload(cfg, v, cal.spring(q)); glass = s.name == "glass" and "bill" in X; C = Counter(rows[k]["code"] if not glass else "pallet" for u in s.u[i:j] for k in u["parts"])
            w.writerow([n, iso(cal.deliver[q]), s.name, v, int(cal.spring(q)), round(m, 2), P, round(100 * m / P), round(100 * s.a[i:j].sum() / math.prod(s.decks[v][:2])), 0 if glass else max(2, math.ceil(m * .5 / cfg["packing"]["chain_t"])), 0 if glass else sum(len(u["parts"]) for u in s.u[i:j]), j - i, iso(s.need[i:j].min()), iso(s.need[i:j].max()), rows[s.u[i]["parts"][0]]["stage"], " ".join(f"{k}x{a}" for k, a in C.most_common())])
            for x, y, *_, st in ([] if glass else layout(s.u[i:j], s.decks[v])[1]):
                for lev, u in enumerate(st, 1):
                    for k in u["parts"]: r = rows[k]; z.writerow([n, k + 1, r["piece"], r["code"], round(r["t"] * 1000, 2), iso(r["day"]), round(x, 2), round(y, 2), lev, int(r.get("fragile", False))])
    T = day_table(X, L); R, peak, _ = rates(X, L)
    for name, q in (("days.csv", T), ("rates.csv", R)):
        with open(out / name, "w", newline="") as f: w = csv.DictWriter(f, q[0].keys()); w.writeheader(); w.writerows(q)
    chart(X, T, out / "stock.png"); work = [t for t in T if t["setting"]]; c = cost(L, cfg, cal); lb = bound(X["streams"], cfg, cal); dy = Counter(q for *_, q in L)
    S = dict(what=X["what"], pieces=len(rows), tonnes=round(sum(r["t"] for r in rows), 1), heaviest=X["heaviest"], by_crane=X["by_crane"], warnings=X["warn"], crews=round(X["crews"], 2), crew_hours=round(X["hours"]), working_days=X["days"], first=iso(rows[0]["day"]), last=iso(rows[-1]["day"]), tonnes_set_a_working_day=round(sum(r["t"] for r in rows) / X["days"], 2), loads=len(L), loads_by_truck=dict(Counter(v for *_, v, q in L)), loads_by_source=dict(Counter(s.name for s, *_ in L)),
             rates=R, busiest_week=peak, busiest_day=max(dy.values()), trucks_given={v: cfg["fleet"][v]["count"] for v in X["kinds"]}, trucks_needed=trucks_needed(X, L), median_stock_t=float(np.median([t["stock_t"] for t in work])), median_working_days_ahead=float(np.median([t["working_days_ahead"] for t in work])), peak_stock_t=max(t["stock_t"] for t in T), peak_yard_m2=round(float(yard_use(L, cal).max())), cost_mid={k: round(v) for k, v in c.items()}, trucks_low_mid_high=[round(cost(L, cfg, cal, k)["trucks"]) for k in CASE], floor=round(lb), gap=round((c["total"] - lb) / lb, 3))
    return S


def show(S, cfg):
    N = {v: f["name"] for v, f in cfg["fleet"].items()}; used = [v for v in S["loads_by_truck"]]; print(f"\nPIECES    {S['what']}: {S['pieces']:,} pieces, {S['tonnes']:,.0f} t. Heaviest {S['heaviest']['code']}, {S['heaviest']['t']} t"); print(f"WORK      {S['crews']:g} crew(s), {S['crew_hours']:,} crew hours, {S['working_days']} working days: {S['first']} to {S['last']}, {S['tonnes_set_a_working_day']:g} t a day")
    print("\nTRUCKS A WEEK TO KEEP PACE (most in one week in brackets)"); w = max(len(r["stage"]) for r in S["rates"]); print(f"  {'stage':{w}}  {'dates':23}  {'t/week':>6}  " + "  ".join(f"{N[v][:18]:>18}" for v in used))
    for r in S["rates"]: print(f"  {r['stage']:{w}}  {r['start']} {r['end']}  {r['tonnes_a_week']:6.0f}  " + "  ".join(f"{r[v + '_a_week']:.1f} ({r[v + '_most_in_a_week']})".rjust(18) for v in used))
    p = S["busiest_week"]; print(f"\nPEAK      week of {p['week_of']}: {p['loads']} loads (" + ", ".join(f"{n} {N[v]}" for v, n in p["by_truck"].items()) + f"). Most in a day: {S['busiest_day']}"); print("TRUCKS    " + ", ".join(f"{N[v]}: {S['trucks_needed'].get(v, '?')} needed, {S['trucks_given'][v]} given" for v in used))
    print(f"STOCK     usually {S['median_stock_t']:,.0f} t, {S['median_working_days_ahead']:g} working days ahead. Most: {S['peak_stock_t']:,.0f} t, {S['peak_yard_m2']:,} m2 of yard"); a, b, c = S["trucks_low_mid_high"]; print(f"COST      {S['loads']} loads, ${b:,} for trucks and lifting (${a:,} to ${c:,}). With money tied up in stock: ${S['cost_mid']['total']:,}. No plan can be under ${S['floor']:,} ({S['gap']:.0%} below)")
    c = S["by_crane"]
    if c["pieces"]: print(f"UNLOAD    {c['pieces']:,} pieces, {c['tonnes']:,.0f} t, are over the telehandler's {cfg['site']['forklift_t']} t with slings: the site crane takes them off the truck ({c['crew_hours']} crew hours, counted)")
    for q in S["warnings"]: print("WARNING   " + q)


def too_tight(X, why, short=0.):
    """The trucks, the yard or the time are too small: says how late it runs, and what would fix it."""
    cfg = X["cfg"]; r = late(X); plan = X["rows"][-1]["day"]; print(f"\nTOO TIGHT  This cannot keep pace: {why}."); fix = []
    if r: print(f"  If goods come whenever there is room, the last piece is set about {iso(r['finish'])}, not {iso(plan)}: {max(r['finish'] - plan, 0) / 7:.0f} weeks late, {r['crew_days_lost']:.0f} crew working days lost waiting." if r["finish"] > plan else "  If goods come whenever there is room, the crews can still finish about on time, but some pieces land later than the days ahead you asked for.")
    else: print("  With what you have the work would not finish in twelve years.")
    def test(f, tries=16):
        c = copy.deepcopy(cfg); f(c)
        try: L = optimise(X["streams"], c, X["cal"], tries=tries); return L, c
        except TooTight as e: return e
    a = test(lambda c: [q.__setitem__("count", 99) for q in c["fleet"].values()])
    if isinstance(a, tuple):
        n = trucks_needed(dict(X, cfg=a[1]), a[0])
        if any(k > cfg["fleet"][v]["count"] for v, k in n.items()): fix.append("trucks: " + ", ".join(f"{cfg['fleet'][v]['name']} {k} (you gave {cfg['fleet'][v]['count']})" for v, k in n.items()))
    for f in (1.1, 1.5, 3, 10):
        if not short: break
        b = test(lambda c: c["site"].__setitem__("yard_m2", cfg["site"]["yard_m2"] + short * f))
        if isinstance(b, tuple): fix.append(f"yard: the same trucks and {yard_use(b[0], X['cal']).max():,.0f} m2 of yard (you gave {cfg['site']['yard_m2']:,.0f})"); break
    for f in (.9, .8, .7, .6, .5, .4, .3, .2, .15, .1, .05):
        c = copy.deepcopy(cfg); c["schedule"].update(crews=X["crews"] * f, finish=None)
        try: Z = prepare(c); optimise(Z["streams"], c, Z["cal"], tries=12); fix.append(f"time: the same trucks and yard, but {X['crews'] * f:.2g} crews in place of {X['crews']:.2g}; the last piece is then set {iso(Z['rows'][-1]['day'])}, not {iso(plan)}"); break
        except TooTight: continue
    print("  Any one of these fixes it:" if fix else "  Neither trucks, yard nor fewer crews fixes it alone. Try a shorter road, fewer days ahead or a new start date"); [print("    " + q) for q in fix]
    return dict(fits=False, why=why, planned_finish=iso(plan), fixes=fix, likely_finish=iso(r["finish"]) if r else None, crew_days_lost=round(r["crew_days_lost"], 1) if r else None)


def load_inputs(a):
    cfg = yaml.safe_load(Path(a.inputs).read_text()); num = lambda x: float(x) if "." in x else int(x); S = cfg["schedule"]
    if a.pieces: cfg["pieces"]["csv"] = a.pieces
    if a.house: cfg["pieces"]["house"] = a.house
    if a.bill: cfg["pieces"]["bill"] = a.bill
    for k in ("crews", "start", "finish"):
        if getattr(a, k) is not None: S[k] = getattr(a, k)
    if a.crews and not a.finish: S["finish"] = None
    if a.days_ahead is not None: cfg["site"]["days_ahead"] = a.days_ahead
    if a.yard is not None: cfg["site"]["yard_m2"] = a.yard
    if a.km is not None: [q.__setitem__("km", a.km) for k, q in cfg["sources"].items() if k != "spoil"]
    if a.no_spring_limit: cfg["roads"]["spring_limit"] = False
    for q in (a.trucks or "").split(","):
        if q:
            k, _, n = q.partition("=")
            if k not in cfg["fleet"] or not n.isdigit() or int(n) < 1: raise SystemExit(f"--trucks: '{q}' should be like quad=2. Kinds: {', '.join(cfg['fleet'])}")
            cfg["fleet"][k]["count"] = int(n)
    for o, q in cfg["sources"].items():
        for v in q.get("trucks", []):
            if v not in cfg["fleet"]: raise SystemExit(f"Source '{o}' uses a truck '{v}' that is not in the fleet")
    return cfg


def options():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); A = p.add_argument
    A("--inputs", default=str(HERE / "inputs.yaml"), help="the settings file (default: inputs.yaml beside this program)"); A("--pieces", metavar="CSV", help="list of pieces of another building"); A("--bill", help="bill.json of this house"); A("--house", help="folder holding the rockhouse package"); A("--out", help="folder for the results (default: results, or results_<name of the CSV>)")
    A("--start", type=dt.date.fromisoformat, help="first piece set, YYYY-MM-DD"); A("--finish", type=dt.date.fromisoformat, help="target date of the last piece; works out the crews"); A("--crews", type=float); A("--days-ahead", type=int, help="truck days a piece lands before it is set"); A("--yard", type=float, metavar="M2"); A("--km", type=float, help="one-way distance, for every source"); A("--trucks", metavar="KIND=N,...", help="how many of a kind there are, e.g. quad=2,van=1"); A("--no-spring-limit", action="store_true", help="the roads have no spring half-load season"); return p


def main():
    a = options().parse_args(); cfg = load_inputs(a); out = Path(a.out) if a.out else HERE / ("results_" + Path(cfg["pieces"]["csv"]).stem if cfg["pieces"]["csv"] else "results"); X = prepare(cfg)
    try: L = optimise(X["streams"], cfg, X["cal"])
    except TooTight as e: S = too_tight(X, str(e), e.short); out.mkdir(parents=True, exist_ok=True); (out / "too_tight.json").write_text(json.dumps(S, indent=1)); print("  No loads list was written: change an input and run again."); sys.exit(2)
    ok = verify(X, L); S = write(X, L, out); S["checks"] = ok; S["fits"] = True; (out / "summary.json").write_text(json.dumps(S, indent=1, default=float)); (out / "inputs_used.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False, allow_unicode=True)); (out / "too_tight.json").unlink(missing_ok=True); show(S, cfg); print("CHECKED   " + "\n          ".join(ok)); print(f"\nFiles in {out}")


if __name__ == "__main__": main()
