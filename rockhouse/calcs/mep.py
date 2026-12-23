"""Building services sizing (owner, 2026-12-19): room-by-room heating and cooling loads, the ground-source heat pump and its bore field in
Shield granite, radiant floors (heating and cooling above the dew point) and where fan-coils must help, the dedicated outdoor-air unit (ERV with
a dehumidifying coil), hot water, the well, drainage, the septic system (OBC Part 8), the CEC Rule 8-200 service, the generator and its propane,
and the three-day battery. Inputs: params `mep` (every ASSUMED value is marked there) and the envelope (rockhouse.calcs.envelope).
A DESIGN-STAGE sizing for the engineers, not a stamped mechanical or electrical design. SI inside; plans in feet like the model."""
import math
from functools import lru_cache
import numpy as np
from ..model import House, FT

M2 = FT * FT
HALL = ("Great hall", "Entry", "Gallery west", "Gallery east", "Bridge")         # one air volume: loads and floors are added up as the hall zone


def kind(r):
    """Room type for gains, floors and ventilation."""
    n = r.name.lower()
    for k, ws in (("mech", ("mechanical",)), ("bath", ("ensuite", "bath", "powder")), ("bed", ("bedroom",)), ("kitchen", ("kitchen",)), ("dining", ("dining",)),
                  ("family", ("family", "den", "music", "library")), ("theater", ("theater",)), ("lobby", ("lobby", "lower hall")), ("bar", ("bar", "wine room")), ("rec", ("rec room",)),
                  ("office", ("office", "studio")), ("gym", ("gym",)), ("laundry", ("laundry", "mudroom")), ("closet", ("closet", "pantry", "storage", "linen", "vestibule", "wine", "av /")),
                  ("stair", ("stair",)), ("corridor", ("corridor",))):
        if any(w in n for w in ws): return k
    return "hall" if r.name in HALL else "default"


def es(t): return 610.94 * math.exp(17.625 * t / (t + 243.04))                  # Pa, Magnus
def W_rh(t, rh, p=98.0): pw = rh * es(t); return .622 * pw / (p * 1000 - pw)
def W_wb(t, twb, p=98.0): ws = W_rh(twb, 1.0, p); return ((2501 - 2.326 * twb) * ws - 1.006 * (t - twb)) / (2501 + 1.86 * t - 4.186 * twb)
def dew(W, p=98.0): pw = W * p * 1000 / (.622 + W); a = math.log(pw / 610.94); return 243.04 * a / (17.625 - a)


def E1(x):
    """Exponential integral E1 (series for small x, continued fraction for large)."""
    if x < 1.0: return -0.5772156649 - math.log(x) + sum((-1) ** (k + 1) * x ** k / (k * math.factorial(k)) for k in range(1, 25))
    f = 0.0
    for k in range(60, 0, -1): f = k / (1 + k / (x + f))
    return math.exp(-x) / (x + f)


def fls(k, al, H, D, t, r):
    """Mean temperature rise of one bore per W/m drawn over time t at distance r: the finite line source (Claesson and Javed 2011), so that a field
    settles towards a steady state over decades, which the infinite line does not."""
    from scipy.integrate import quad
    from scipy.special import erf
    i = lambda x: x * erf(x) - (1 - math.exp(-x * x)) / math.sqrt(math.pi)
    f = lambda s: math.exp(-(r * s) ** 2) * (2 * i(H * s) + 2 * i((H + 2 * D) * s) - i((2 * H + 2 * D) * s) - i(2 * D * s)) / (H * s * s)
    a = 1 / math.sqrt(4 * al * t); return quad(f, a, max(6 / r, 4 * a), limit=200)[0] / (4 * math.pi * k)


def exposure(h):
    """Per room (inner faces, ft2): outer wall by side and height band, windows and doors by side, roof, gable, basement floor and walls."""
    L, D = h.L, h.D; lv = h.lv; g = lv["grade"]; ze = h.z_plank(0); tol = .75; out = {}
    zp = lambda y: h.z_plank(min(y, D - y))
    band = {"basement": (lv["basement"], lv["main"]), "main": (lv["main"], lv["second"]), "second": (lv["second"], lv["attic"]), "attic": (lv["attic"], ze)}
    for r in h.rooms:
        e = dict(wall=0.0, gable=0.0, bg_thin=0.0, bg_thick=0.0, roof=0.0, roof_hall=0.0, floor=0.0, sides={}, win={}, door={}, perim=0.0, big=0.0)
        hall_main = r.name in ("Great hall", "Entry"); gallery = r.name in HALL and not hall_main
        z0, z1 = band[r.level]
        if hall_main: z1 = lv["attic"]                                               # the hall's walls rise past the galleries to the attic floor
        for q in r.rects:
            sides = [("W", q[0] < tol, q[3] - q[1], q[1], q[3]), ("E", q[2] > L - tol, q[3] - q[1], q[1], q[3]), ("S", q[1] < tol, q[2] - q[0], q[0], q[2]), ("N", q[3] > D - tol, q[2] - q[0], q[0], q[2])]
            for s, on, ln, a, b in sides:
                if not on or gallery: continue
                e["sides"][s] = e["sides"].get(s, 0) + ln; e["perim"] += ln
                if r.level == "basement":
                    zt = h.p["thermal"]["base"]["thick_below"]; e["wall"] += ln * (z1 - g); e["bg_thin"] += ln * (g - zt); e["bg_thick"] += ln * (zt - z0)
                elif r.level == "attic" and s in "WE":                               # gable: the knee band to the plank line, the triangle above
                    ys = np.linspace(a, b, 60); e["wall"] += ln * (ze - z0); e["gable"] += float(np.trapezoid([max(0.0, zp(y) - ze) for y in ys], ys))
                else: e["wall"] += ln * (z1 - z0)
            if r.level == "attic":
                A = (q[2] - q[0]) * (q[3] - q[1]) / math.cos(h.pitch); hall = h.hall_x[0] < (q[0] + q[2]) / 2 < h.hall_x[1]
                e["roof_hall" if hall else "roof"] += A
            if r.level == "basement": e["floor"] += (q[2] - q[0]) * (q[3] - q[1])
        out[r.id] = e
    for o in h.openings:                                                             # windows and doors to the room they light
        if o.wall not in "SNWE": continue
        rid = None
        for lvl in (o.level, "main"):
            for r in h.rooms:
                if r.level != lvl or r.name in HALL and r.name not in ("Great hall", "Entry"): continue
                for q in r.rects:
                    on = {"S": q[1] < tol, "N": q[3] > D - tol, "W": q[0] < tol, "E": q[2] > L - tol}[o.wall]
                    a, b = (q[0], q[2]) if o.wall in "SN" else (q[1], q[3])
                    if on and a - .5 <= o.c <= b + .5: rid = r.id; break
                if rid: break
            if rid: break
        if rid is None: continue
        e = out[rid]; k = "door" if o.kind == "door" else "win"; e[k][o.wall] = e[k].get(o.wall, 0) + o.w * o.h
        if o.kind == "bigwindow": e["big"] += o.w * o.h
    return out


def ventilation(h, R):
    """OBC 9.32.3.3 total ventilation capacity (params mep.doas.obc, ASSUMED reading) and ASHRAE 62.2-2019 Qtot; the larger is the DOAS flow."""
    o = h.p["mep"]["doas"]["obc"]; q = {}; beds = [r for r in h.rooms if kind(r) == "bed"]
    prim = next((r for r in beds if "Primary" in r.name), beds[0] if beds else None)
    for r in h.rooms:
        k = kind(r)
        if k in ("closet", "stair", "corridor", "mech") or r.name in HALL[2:]: v = 0
        elif r is prim: v = o["primary"]
        elif k == "bed": v = o["bed"]
        elif r.level == "basement" and r.finish == "unfinished": v = o["basement"]
        else: v = o["room"]
        q[r.id] = v
    area = sum(r.area for r in h.rooms if r.finish == "finished" and r.name not in HALL[2:]) * M2
    q622 = .15 * area + 3.5 * (len(beds) + 1)
    return q, sum(q.values()), q622, len(beds), area


@lru_cache(maxsize=4)
def run(h=None):
    h = h or House(); from .envelope import envelope
    E = envelope(h); T = E["tradeoff"]; P = h.p["mep"]; c = h.p["thermal"]; ds = P["design"]; S = P["solar"]; G = P["gains"]; RF = P["radiant"]; DO = P["doas"]
    ti, to, tdeep = c["t_in"], h.p["climate"]["t_heat"], c["t_deep"]; dTa, dTg = ti - to, ti - tdeep
    X = exposure(h); Uw, Uwin, Ud = E["wall"]["U"], c["window"]["U"], c["door_U"]; Ur, Urh = E["roof"]["U"], E["roof_hall"]["U"]; b = E["base"]
    # ---- transmission, room by room, scaled to the whole-house UA of the trade-off (the room split is by exposure; the total is the envelope calc's)
    ground_br = sum(v for k, v in T["bridges"].items() if "footing" in k or "pad" in k or "floor's glass" in k)
    raw = {}
    for r in h.rooms:
        e = X[r.id]; win = sum(e["win"].values()) * M2; dr = sum(e["door"].values()) * M2
        wall = max(0.0, e["wall"] * M2 - win - dr) + e["gable"] * M2
        air = Uw * wall + Uwin * win + Ud * dr + Ur * e["roof"] * M2 + Urh * e["roof_hall"] * M2 + b["U_bg_thin"] * e["bg_thin"] * M2 + b["U_bg_thick"] * e["bg_thick"] * M2
        raw[r.id] = dict(zm=(h.lv[r.level] + (h.lv["attic"] if r.name in ("Great hall", "Entry") else h.lv[r.level] + 14)) / 2, air=air, ground=T["U_slab"] * e["floor"] * M2, ext=wall + win + dr + (e["roof"] + e["roof_hall"]) * M2, win=win, perim=e["perim"])
    Ld = T["load"]; sa = Ld["transmission_air"] / dTa / max(1e-9, sum(v["air"] for v in raw.values()))          # the envelope calc's UA (bridges included), split by exposure
    sg_ = Ld["transmission_ground"] / dTg / max(1e-9, sum(v["ground"] for v in raw.values())); ext_tot = sum(v["ext"] for v in raw.values())
    from .envelope import leakage
    a = c["air"]; V = T["load"]["volume_m3"]; inf_ua = lambda ach50, t=to: leakage(h, ach50, t)["kg_s"] * 1006; HU = P["humid"]
    rows = []; vq, Qobc, Q622, nbed, Afl = ventilation(h, None); Qd = max(Qobc, Q622)
    for r in h.rooms:
        k = kind(r); v = raw[r.id]; A = r.area * M2; sh = v["ext"] / ext_tot
        ua_air = v["air"] * sa; ua_g = v["ground"] * sg_
        rows.append(dict(id=r.id, name=r.name, level=r.level, kind=k, zone="hall" if r.name in HALL else r.id, A=A, ua_air=ua_air, ua_g=ua_g, ext_share=sh, zm=v["zm"], win=v["win"], q_vent=vq[r.id]))
    # the cold air comes in low and leaves high (stack): each room's emitter is sized on its share of the stack inflow and of the wind (params emitter_wind)
    lk0 = Ld["leak"]
    zn = Ld["leak"]["z_n"]; fin_ = [x["ext_share"] * max(0.0, zn - x["zm"]) ** a["n_exp"] for x in rows]; sf_ = sum(fin_)
    for x, f_ in zip(rows, fin_): x["stack_share"] = f_ / sf_
    # ---- moisture: the outdoor air (leaked, and ventilated past the ERV's latent recovery) brought to the indoor RH, less what the people give off
    def rh_set(t): return c["rh_winter"] + (HU["rh_cold"] - c["rh_winter"]) * min(1.0, max(0.0, (HU["t_reset"] - t) / (HU["t_reset"] - to)))
    def moist(ach50, Q, t, rh=None): return max(0.0, (leakage(h, ach50, t)["kg_s"] + 1.2 * Q / 1000 * (1 - DO["eff_lat"])) * (W_rh(ti, rh_set(t) if rh is None else rh, ds["p_atm"]) - W_rh(t, HU["rh_out"], ds["p_atm"])) - HU["gain_kg_day"] / 86400)     # kg/s
    HFG = 2.5e6
    # ---- heating: the envelope calc's basis (its 150 L/s, dry), the services design (DOAS flow, humidified), a poorer blower-door test, and the house as it was drawn
    def heat(ach50, Q, eff, size=False, t=to):
        ui = inf_ua(ach50, t); room = {x["id"]: (x["ua_air"] + ui * (math.hypot(lk0["stack"] * x["stack_share"], lk0["wind"] * P["emitter_wind"] * x["ext_share"]) / lk0["kg_s"] if size else x["ext_share"])) * (ti - t) + x["ua_g"] * dTg for x in rows}
        vent = 1.2 * Q * (1 - eff) * (ti - t); return room, vent, sum(room.values()) + vent
    HD = P["hood"]; mua_kw = 1.2 * HD["makeup_ls"] / 1000 * 1006 * (HD["t_makeup"] - to) / 1000; mua_day = lambda t: 1.2 * HD["makeup_ls"] * 1.006 * (HD["t_makeup"] - t) * HD["hours_day"] / 24        # kW at the coil; W, its daily mean
    def plant(ach50, t=to, rh=None): return heat(ach50, Qd, DO["eff_design"], t=t)[2] + moist(ach50, Qd, t, rh) * HFG + mua_day(t)
    _, v0, H0 = heat(a["ach50"], a["vent_ls"], a["hrv_eff"]); room_d, vent_d, Hdry = heat(a["ach50"], Qd, DO["eff_design"]); Hd = plant(a["ach50"]); Ht = plant(P["airtight"]["fallback_ach50"]); room_s = heat(a["ach50"], Qd, DO["eff_design"], True)[0]
    kg_h = moist(a["ach50"], Qd, to) * 3600; Hum = kg_h / 3600 * HFG; H15 = plant(1.5, rh=c["rh_winter"]) - mua_day(to)       # as drawn before 2026-12-23: 1.5 ACH50, no air barrier, 40% RH held
    hum = next((s for s in HU["units_kg_h"] if s >= kg_h), HU["units_kg_h"][-1])
    for x in rows: x["heat"] = room_s[x["id"]]; x["heat_even"] = room_d[x["id"]]
    # ---- cooling: conduction (massive walls and roof at an equivalent dT), glass, sun, people, lights, equipment; latent separately
    Wo = W_wb(ds["t_out_summer"], ds["twb_out_summer"], ds["p_atm"]); Wi = W_rh(ds["t_cool_in"], ds["rh_cool_in"], ds["p_atm"]); hfg = 2.45e6
    ui_c = leakage(h, a["ach50"], ds["t_out_summer"], ds["t_cool_in"])["kg_s"] * 1006                                    # summer: the same leaks at the summer temperature difference and wind
    for x in rows:
        r = next(q for q in h.rooms if q.id == x["id"]); e = X[x["id"]]; k = x["kind"]; A = x["A"]
        sol = sum(S["shgf"][s] * S["shgc"] * S["shade"][s] * a_ * M2 for s, a_ in e["win"].items()) - S["shgf"]["S"] * S["shgc"] * (S["shade"]["S"] - S["shade"]["bigwindow"]) * e["big"] * M2
        cond = Uwin * x["win"] * (ds["t_out_summer"] - ds["t_cool_in"]) + (x["ua_air"] - Uwin * x["win"]) * S["dT_wall"] + (Ur * e["roof"] + Urh * e["roof_hall"]) * M2 * (S["dT_roof"] - S["dT_wall"])
        n = G["people"].get(k, G["people"]["default"]) if k not in ("closet", "stair", "corridor", "mech") else 0; eq = G["equip"].get(k, G["equip"]["default"]) if k not in ("closet", "stair", "corridor", "mech") else (0, 0)
        if r.finish == "unfinished": n, eq = 0, (0, 0)
        inf = ui_c * x["ext_share"] * (ds["t_out_summer"] - ds["t_cool_in"])
        x["cool_s"] = max(0.0, cond) + sol * S["storage"] + (n * G["person"][0] + G["light_w_m2"] * A + eq[0]) * G["storage"] + inf
        x["lat_inf"] = ui_c / 1006 * x["ext_share"] * (Wo - Wi) * hfg; x["cool_l"] = n * G["person"][1] + eq[1] + x["lat_inf"]
        x["sun"] = sol; x["people"] = n; x["eq"] = eq; x["sens_people"] = n * G["person"][0] * G["storage"]
    # ---- the hall zone is one volume: add its rooms up, put its floors together (main hall and entry, gallery decks)
    zones = {}
    for x in rows: zones.setdefault(x["zone"], []).append(x)
    # ---- DOAS flow to the rooms: the OBC shares scaled up to the design flow; summer supply credit
    sc = Qd / max(1e-9, Qobc)
    for x in rows: x["q_sup"] = x["q_vent"] * sc
    # ---- radiant floors and fan-coils, by zone
    tdp = dew(Wi, ds["p_atm"]); tf_min = max(RF["tf_min_cool"], tdp + RF["dew_margin"]); Z = []
    for zid, xs in zones.items():
        k = "hall" if zid == "hall" else "mech" if zid == "0E1" else xs[0]["kind"]; A = sum(x["A"] for x in xs); fa = RF["active"].get(k, RF["active"]["default"]); r0 = next(q for q in h.rooms if q.id == xs[0]["id"])
        if r0.finish == "unfinished" or k == "mech": fa = 0.0 if k == "mech" else RF["active"].get("closet")
        tf = RF["tf_max"].get(k, RF["tf_max"]["default"]); qh = 8.92 * max(0.0, tf - ti) ** 1.1; ap = min(A * fa, sum(X[x["id"]]["perim"] for x in xs) * FT * RF["perim_m"]); qp = 8.92 * max(0.0, RF["tf_perim"] - ti) ** 1.1; qc = RF["c_cool"] * (ds["t_cool_in"] - tf_min)
        H = sum(x["heat"] for x in xs); Cs = sum(x["cool_s"] for x in xs); Cl = sum(x["cool_l"] for x in xs); qs = sum(x["q_sup"] for x in xs)
        doas_c = 1.2 * qs * (ds["t_cool_in"] - DO["t_supply_cool"]) * DO["boost"]
        cap_h = qh * A * fa + (qp - qh) * ap if k not in ("bath",) else qh * A * fa; cap_c = qc * A * fa + doas_c; need_h = max(0.0, H - cap_h); need_c = max(0.0, Cs - cap_c)
        tf_need = ti + (H / max(1e-9, A * fa) / 8.92) ** (1 / 1.1) if A * fa > 0 and H > 0 else ti
        fc = max(need_h, need_c) * 1.2 if max(need_h, need_c) > RF["fc_min_w"] else 0.0
        Z.append(dict(zone=zid, name="Great hall, entry and galleries" if zid == "hall" else "Plant room" if zid == "0E1" else xs[0]["name"], unit="unit heater" if zid == "0E1" else "fan-coil", level="main" if zid == "hall" else "basement" if zid == "0E1" else xs[0]["level"], kind=k, rooms=[x["id"] for x in xs], A=A, active=fa,
                      heat=H, cool_s=Cs, cool_l=Cl, cap_h=cap_h, cap_c=cap_c, doas_c=doas_c, tf_need=tf_need, tf_max=tf, need_h=need_h, need_c=need_c, fancoil_kw=fc / 1000, q_sup=qs))
    fcs = [z for z in Z if z["fancoil_kw"] > 0]
    sizes = [1.5, 2.5, 3.5, 5.0, 7.0]
    for z in fcs:
        need = z["fancoil_kw"]; n = 1
        while need / n > sizes[-1]: n += 1
        z["fancoil_n"] = n; z["fancoil_size"] = next(s for s in sizes if s >= need / n)
    # ---- the plant: GSHP modules, cooling, DOAS coil
    npl = sum(x["people"] for x in rows); occ = min(npl, G["occupants"]); dv = G["equip_diversity"]               # the block load: the most people at once, equipment diversity
    cool_peak_s = sum(x["cool_s"] for x in rows) - (npl - occ) * G["person"][0] * G["storage"] - (1 - dv) * sum(x["eq"][0] for x in rows) * G["storage"]
    cool_peak_l = occ * G["person"][1] + dv * sum(x["eq"][1] for x in rows) + sum(x["lat_inf"] for x in rows)
    Wout_erv = Wo - DO["eff_lat"] * (Wo - Wi); Qb = Qd * DO["boost"] / 1000 * 1.2                        # kg/s
    Ws = Wi - cool_peak_l / (Qb * hfg); sup_dp = dew(max(Ws, 1e-4), ds["p_atm"])
    coil_lat = Qb * max(0.0, Wout_erv - Ws) * hfg; t_after = ds["t_out_summer"] - DO["eff_sens"] * (ds["t_out_summer"] - ds["t_cool_in"])
    coil_sens = Qb * 1006 * max(0.0, t_after - min(sup_dp + 1, DO["t_supply_cool"])); reheat = Qb * 1006 * max(0.0, DO["t_supply_cool"] - (sup_dp + 1))
    cool_plant = cool_peak_s - sum(z["doas_c"] for z in Z) + coil_lat + coil_sens                   # the radiant + fan-coil share of the rooms, plus the coil
    gp = P["gshp"]; need_mod = Hd / gp["modules"] / gp["derate_design"] / 1000
    size = next((s for s in gp["sizes_kw"] if s >= need_mod), gp["sizes_kw"][-1]); cap_design = gp["modules"] * size * gp["derate_design"]
    # ---- annual energy and the bore field (ASHRAE three-pulse method, line source, borehole interference by superposition)
    hdd = c["hdd"]; ts_ = a["t_season"]; days_h = hdd / (18 - ts_); kWh_env = T["kWh_prop"]; kWh_air = (1.2 * Qd * (1 - DO["eff_sens"]) + inf_ua(a["ach50"], ts_)) * hdd * 24 / 1000
    kWh_hum = moist(a["ach50"], Qd, ts_) * HFG * days_h * 24 / 1000; kWh_mua = mua_day(ts_) * days_h * 24 / 1000
    Q_heat = kWh_env + kWh_air + kWh_hum + kWh_mua; Q_cool = cool_plant / 1000 * gp["cool_eflh"]
    q_a = (Q_heat * (1 - 1 / gp["scop"]) - Q_cool * (1 + 1 / gp["eer_cool"])) * 1000 / 8760
    dh = P["dhw"]; dhw_day = dh["persons"] * 50 * 4.186 * (dh["t_store"] - dh["t_cold"]) / 3600; dhw_g = dhw_day * (1 - 1 / dh["cop"]) / 24 * 1000      # the hot water heat pump draws on the same loop, all year (kWh/day, 50 L at 60 C a person, ASSUMED)
    q_a += dhw_g
    q_m = Q_heat * gp["jan_hdd_share"] * (1 - 1 / gp["scop"]) * 1000 / 744 + dhw_g; q_h = Hd * (1 - 1 / gp["cop_design"]) + dh["hp_kw"] * 1000 * (1 - 1 / dh["cop"])
    gd = P["ground"]; k_, al = gd["k"], gd["k"] / gd["rho_c"]; rb = gd["r_bore"]
    Gf = lambda t: E1(rb * rb / (4 * al * t)) / (4 * math.pi * k_)
    t1, t2, t3 = gd["years"] * 365 * 86400, 30 * 86400, 6 * 3600; tf_ = t1 + t2 + t3
    own = lambda t, r: fls(k_, al, gd["depth"], gd["top"], t, r); far = lru_cache(maxsize=None)(lambda r: own(t1, r))
    Rga, Rgm, Rgd = own(tf_, rb) - own(t2 + t3, rb), Gf(t2 + t3) - Gf(t3), Gf(t3)
    tp = 0.0; Lb = 1000.0
    for n in range(1, 80):                                                              # the fewest bores that hold the fluid limit to the last year, every other bore of the field counted
        xy = [(i % gd["cols"] * gd["spacing"], i // gd["cols"] * gd["spacing"]) for i in range(n)]
        tp = q_a / (n * gd["depth"]) * np.mean([sum(far(round(math.hypot(xi - xj, yi - yj), 6)) for xj, yj in xy if (xi, yi) != (xj, yj)) for xi, yi in xy]) if n > 1 else 0.0
        head = gd["t_g"] - gd["t_f_min"] - tp; Lb = (q_a * Rga + q_m * Rgm + q_h * (gd["R_b"] + Rgd)) / head if head > 0 else 1e9
        if Lb <= n * gd["depth"]: break
    nb = n; t_fluid = gd["t_g"] - tp - (q_a * Rga + q_m * Rgm + q_h * (gd["R_b"] + Rgd)) / (nb * gd["depth"]); bores = [(gd["field_origin"][0] + (i % gd["cols"]) * gd["spacing"] / FT, gd["field_origin"][1] + (i // gd["cols"]) * gd["spacing"] / FT) for i in range(nb)]
    # ---- hot water
    pk40 = sum(n_ * l_ for n_, l_ in dh["peak_hour"].values()); pk60 = pk40 * (dh["t_use"] - dh["t_cold"]) / (dh["t_store"] - dh["t_cold"])
    rec = dh["hp_kw"] * 3600 / (4.186 * (dh["t_store"] - dh["t_cold"])); store = max(0.0, pk60 - rec) / dh["usable"]; ntank = max(2, math.ceil(store / dh["tank_l"]))
    # ---- fixtures, drainage, supply
    F = fixtures(h); FX = P["fixtures"]; dfu = {k: sum(FX[t][0] * n_ for t, n_ in v.items()) for k, v in F["groups"].items()}; sfu = sum(FX[t][1] * n_ for t, n_ in F["total"].items())
    tot_dfu = sum(dfu.values()); dr = P["drain"]
    pick = lambda tbl, fu, mn=3: next(int(s) for s in sorted(tbl, key=int) if int(s) >= mn and tbl[s] >= fu)
    stacks = {k: pick(dr["stack"], v, 4 if F["wc"].get(k, 0) > 0 else 3) for k, v in dfu.items() if k.startswith("stack")}
    bdrain = pick(dr["h2"], tot_dfu, 4); gpm = 1.7 * sfu ** .68; peak_ls = gpm * .0631
    # ---- well
    wl = P["well"]; day = dh["persons"] * wl["lpd_person"] + kg_h * 24; cistern = max(day * wl["cistern_days"], (peak_ls - wl["yield_ls"]) * 7200 * .25)
    well_ok = wl["yield_ls"] * 86400 >= day * 1.5
    # ---- septic
    sp = P["septic"]; net_ = sum(r.area for r in h.rooms if r.level != "basement" and r.finish == "finished") * M2; fin_above = net_ * sp["partitions"]       # the galleries and the bridge are finished floor (review S2)
    Qb_ = next(q for n_, q in reversed(sp["beds"]) if nbed >= n_) + max(0, nbed - 5) * sp["per_bed_over5"]
    qa_ = sum(math.ceil(max(0.0, min(fin_above, b_) - a_) / 10) * l_ for a_, b_, l_ in sp["area_steps"]); qf_ = max(0, math.ceil(tot_dfu - sp["fu_over"])) * sp["per_fu"]
    Qs = Qb_ + max(qa_, qf_); stone = Qs / sp["stone_loading"]; sand = Qs * sp["sand_T"] / 850; tank = Qs * sp["tank_days"]
    side = math.sqrt(max(stone, sand)); fill = (side + 2 * 1.0) * (side + 2 * 1.0 + sp["mantle_m"])      # bed + 1 m shoulders, plus the mantle on one side
    # ---- electrical: CEC 8-200, design-day demand, generator, battery
    el = P["elec"]; living = sum(r.area for r in h.rooms if r.level != "basement") * M2 + .75 * sum(r.area for r in h.rooms if r.level == "basement") * M2
    basic = el["base_w"][0] + el["base_w"][1] * math.ceil(max(0.0, living - el["base_w"][2]) / el["base_w"][2])
    hp_in = cap_design * 1000 / gp["cop_design"]; space = min(hp_in, el["space_first_w"]) + max(0.0, hp_in - el["space_first_w"]) * el["space_rest"]
    cool_in = cool_plant / gp["eer_cool"]; dhw_in = dh["hp_kw"] * 1000 / dh["cop"]
    WI = walkins(h)
    big = [("walk-in cooler and freezer", WI["elec_w"]), ("dishwasher", 1800), ("well pump", 1500), ("booster pump", 1100), ("fan-coils", 300 * sum(z.get("fancoil_n", 0) for z in fcs)), ("DOAS coil fans and reheat", 1500),
           ("wine cooling CU-W and bar refrigeration", 1800), ("arcade and popcorn", 1400), ("make-up air fan, hood", HD["fan_w"] + 400), ("propane vaporizer", 2000), ("service cabinet heater", 400), ("radon fan", P["radon"]["fan_w"])]      # the basement wine room, bar and lobby (owner 2026-12-20)
    other = sum(w for _, w in big if w > 1500 or _ == "DOAS coil fans and reheat"); oth = min(other, el["other_first_w"]) + max(0.0, other - el["other_first_w"]) * el["other_rest"]
    calc = basic + max(space, cool_in) + dhw_in + oth; amps = calc / el["volts"]; service = next(s for s in el["sizes_a"] if s >= max(amps * el["growth"], 100))
    pumps_kw = .3 + .2 * len(Z) / 10 + .4; erv_kw = .35 * (Qd / 150)                                   # circulators, loop pump; ERV fans (ASSUMED)
    peak_kw = Hd / 1000 / gp["cop_design"] + pumps_kw + erv_kw + dhw_in / 1000 + el["base_peak_kw"] + 1.1 + HD["fan_w"] / 1000 + sum(kw for k__, (kw, hr) in el["daily"].items() if hr >= 24)
    snap_heat = plant(a["ach50"], ds["t_snap"]) / 1000                                # kW of heat at the snap mean: envelope, air, moisture and the hood's make-up air
    daily = {k__: kw * hr for k__, (kw, hr) in el["daily"].items()} | {"make-up air fan": HD["fan_w"] / 1000 * HD["hours_day"]}
    day_whole = snap_heat * 24 / gp["cop_snap"] + dhw_day / dh["cop"] + (pumps_kw + erv_kw) * 24 + el["base_load_kwh_day"] + sum(daily.values())
    day_whole += WI["kwh_day"]                                                        # the walk-in cooler and freezer run on every day, and are essential
    ess = dict(P["essentials_kw"], ventilation=[erv_kw, 24.0], walk_ins=[WI["kwh_day"] / 24, 24.0]); day_ess = sum(kw * hr for kw, hr in ess.values()); bt = P["battery"]
    batt = lambda d: d * bt["days"] / (bt["dod"] * bt["eta"] * bt["eol"]); mod = lambda kwh: math.ceil(kwh / bt["module_kwh"]) * bt["module_kwh"]
    gn = P["generator"]; gen_need = max(peak_kw, day_whole / 24 + gn["charge_kw"]) * gn["margin"]; gen = next((s for s in gn["sizes_kw"] if s >= gen_need), gn["sizes_kw"][-1])
    lpd = day_whole / gn["eff"] / 7.03; tank_l = lpd * gn["days"] / gn["fill"]; tank_usg = next((t for t in gn["tanks_usg"] if t * 3.785 >= tank_l), gn["tanks_usg"][-1])
    # ---- propane vapour: the generator at full output and the range together, against the tank's own boil-off (none counted under -15 F) and the vaporizer
    kwh_kg = 12.87; need_kg = (gen / gn["eff"] + gn["range_kw"]) / kwh_kg; avg_kg = lpd * 7.03 / kwh_kg / 24; D_, L_ = gn["tank_in"][tank_usg]
    nat = lambda t: D_ * L_ * gn["k_20pct"] * float(np.interp(t * 1.8 + 32, [-15.001, -15, -10, -5, 0, 5, 10], [0, .25, .5, .75, 1, 1.25, 1.5])) / 3412 / kwh_kg      # kg/h with the tank 20% full
    vap = next((s for s in gn["vaporizers_kg_h"] if s >= need_kg), gn["vaporizers_kg_h"][-1])
    # ---- one heat pump module lost: the indoor temperature that holds for good at the design cold, humidifier off, one firing of the heater a day
    from .heater import KWH_KG, ETA, FUEL
    one = size * gp["derate_design"]; fire = ETA * KWH_KG * FUEL / 24; uaa = sum(x["ua_air"] for x in rows) + inf_ua(a["ach50"]) + 1.2 * Qd * (1 - DO["eff_design"]); uag = sum(x["ua_g"] for x in rows)
    hold = lambda kw: (kw * 1000 + uaa * to + uag * c["t_deep"]) / (uaa + uag)
    # ---- the hood, the make-up air and the house's pressure; radon suction; the heater's outdoor air is in calcs.heater
    lk = leakage(h, a["ach50"], to); dep = (HD["exhaust_ls"] / 1000 / lk["C"]) ** (1 / a["n_exp"]); RN = P["radon"]; A_ = math.pi * (RN["pipe_in"] * .0254) ** 2 / 4; v_ = RN["flow_ls"] / 1000 / A_
    from .. import services as SV
    rn_len = SV.length(next(r for r in SV.RUNS if r["id"] == "V-RN")) * FT; rn_loss = (.022 * rn_len / (RN["pipe_in"] * .0254) + 5) * .6 * v_ ** 2; gable = 27.0; rho = lambda t: 98000 / (287.05 * (t + 273.15))
    passive = 9.81 * (rho(to) - rho(ti)) * (gable - h.lv["basement"]) * FT                # a passive pipe can end no higher than the attic floor at the gable: the roof stays unpierced
    return dict(humid=dict(kg_h=kg_h, unit=hum, kw=Hum / 1000, rh=rh_set(to), kwh_year=kWh_hum, dW=kg_h / 3600 / (1.2 * Qd / 1000), supply_W=W_rh(ti, rh_set(to), ds["p_atm"]) * DO["eff_lat"] + W_rh(to, HU["rh_out"], ds["p_atm"]) * (1 - DO["eff_lat"]) + kg_h / 3600 / (1.2 * Qd / 1000), max_W=W_rh(HU["t_supply"], HU["supply_rh_max"], ds["p_atm"])),
                outage=dict(t_one=hold(one), t_fire=hold(one + fire), t_hold=hold(one + fire + P["outage"]["backup_kw"]), one_kw=one, fire_kw=fire, freed_kw=one / gp["cop_design"]),
                hood=dict(exhaust=HD["exhaust_ls"], makeup=HD["makeup_ls"], coil_kw=mua_kw, day_kwh=mua_day(to) * 24 / 1000, depress=dep),
                radon=dict(house=lk["suction"], passive=passive, fan=RN["fan_pa"] - rn_loss, loss=rn_loss),
                propane=dict(need_kg=need_kg, avg_kg=avg_kg, natural_design=nat(to), natural_snap=nat(ds["t_snap"]), vaporizer=vap), daily=daily, leak=lk,
                rows=rows, zones=Z, fancoils=fcs, exposure=X, scale=dict(air=sa, ground=sg_),
                heat=dict(tradeoff=T["load"]["total"], check=H0, design=Hd, dry=Hdry, humid=Hum, makeup=mua_day(to), fallback=Ht, as_drawn=H15, vent_design=vent_d, t_heat=to, dTa=dTa, dTg=dTg,
                          transmission=T["load"]["transmission_air"] + T["load"]["transmission_ground"], inf_design=inf_ua(a["ach50"]) * dTa, ach50=a["ach50"], ach50_fallback=P["airtight"]["fallback_ach50"]),
                cool=dict(sens=cool_peak_s, lat=cool_peak_l, people=npl, occ=occ, plant=cool_plant, coil_lat=coil_lat, coil_sens=coil_sens, reheat=reheat, sup_dp=sup_dp, dp_in=tdp, tf_min=tf_min, Wo=Wo, Wi=Wi),
                doas=dict(Q=Qd, Q_obc=Qobc, Q_622=Q622, boost=Qd * DO["boost"], beds=nbed, area=Afl, vent=vq),
                gshp=dict(module_kw=size, modules=gp["modules"], cap_design=cap_design, need=Hd / 1000, cool=cool_plant / 1000, Q_heat=Q_heat, Q_cool=Q_cool, q_a=q_a, q_m=q_m, q_h=q_h,
                          L=Lb, n=nb, depth=gd["depth"], years=gd["years"], spacing=gd["spacing"], t_fluid=t_fluid, dhw_a=dhw_g, tp=tp, Rga=Rga, Rgm=Rgm, Rgd=Rgd, bores=bores, w_per_m=q_h / Lb, elec_kwh=Q_heat / gp["scop"] + Q_cool / gp["eer_cool"]),
                dhw=dict(peak40=pk40, peak60=pk60, recovery_lph=rec, store=store, tanks=ntank, tank_l=dh["tank_l"], day_kwh=dhw_day),
                fixtures=F, dfu=dfu, sfu=sfu, dfu_total=tot_dfu, stacks=stacks, building_drain=bdrain, peak_ls=peak_ls,
                well=dict(day=day, cistern=cistern, yield_ls=wl["yield_ls"], ok=well_ok, depth=wl["depth_m"]),
                septic=dict(Q=Qs, Q_beds=Qb_, Q_area=qa_, Q_fu=qf_, area_m2=fin_above, net_m2=net_, route=sp["route"], stone=stone, sand=sand, tank=tank, fill=fill, side=side, limit=sp["limit_lpd"]),
                elec=dict(living=living, basic=basic, space=space, hp_in=hp_in, cool_in=cool_in, dhw=dhw_in, other=oth, other_loads=big, calc=calc, amps=amps, service=service,
                          peak_kw=peak_kw, pumps_kw=pumps_kw, erv_kw=erv_kw),
                battery=dict(day_whole=day_whole, day_ess=day_ess, snap_heat=snap_heat, t_snap=ds["t_snap"], whole_usable=day_whole * bt["days"], whole_nominal=mod(batt(day_whole)), whole_need=batt(day_whole), whole_modules=math.ceil(batt(day_whole) / bt["module_kwh"]),
                             ess_usable=day_ess * bt["days"], ess_nominal=mod(batt(day_ess)), ess_need=batt(day_ess), ess_modules=math.ceil(batt(day_ess) / bt["module_kwh"]), ess_pcs_kw=math.ceil(sum(kw for kw, hr in ess.values()) * bt["pcs_margin"] * 1.5 / 5) * 5, pcs_kw=math.ceil(peak_kw * bt["pcs_margin"] / 5) * 5,
                             heater_day=6.5 * 24 / gp["cop_snap"]),
                generator=dict(kw=gen, need=gen_need, lpd=lpd, tank_usg=tank_usg, tank_l=tank_l, days=gn["days"]), walkins=WI)


def walkins(h):
    """Walk-in cooler and freezer (owner, 2026-12-20; model.House.pantry): the box load over a day (ASHRAE Refrigeration handbook method, simplified:
    panels, door air exchange, product pull-down, unit-cooler fans, the freezer's electric defrost), the refrigerating capacity that carries it in
    `run_hours`, and the electricity of the water-cooled condensing units (COP to the ground loop). Params mep.walkin, ASSUMED values."""
    P = h.p["mep"]["walkin"]; out = {}; t = h.WALKIN_WALL
    for key, q in h.pantry["walkins"].items():
        k = "freezer" if "freezer" in key else "cooler"; b = q["box"]; w, d, hh = (b[2] - b[0]) * FT, (b[3] - b[1]) * FT, q["h"] * FT
        A = 2 * (w * d + w * hh + d * hh); dT = P["room_c"] - q["temp"]; trans = A / P["panel_rsi"] * dT * 24 / 1000           # kWh/day through the panels
        V = (w - 2 * t * FT) * (d - 2 * t * FT) * (hh - 2 * t * FT); air = P["openings_day"][k] * P["air_per_opening"] * V * 1.2 * P["dh_kj_kg"][k] / 3600
        prod = P["product_kg_day"][k] * P["product_kj_kg"][k] / 3600; fans = P["fan_w"][k] * 24 / 1000; dfr = P["defrost_kwh_day"][k]
        load = trans + air + prod + fans + dfr; cap = load / P["run_hours"] * P["margin"]; el = load / P["cop"][k] + fans + dfr + P["door_heater_w"][k] * 24 / 1000
        out[key] = dict(area_m2=A, inside_ft2=q["area"], dT=dT, trans=trans, air=air, product=prod, fans=fans, defrost=dfr, load=load, cap_kw=cap, kwh_day=el, temp=q["temp"],
                        cu_kw=next(s_ for s_ in P["cu_sizes_kw"] if s_ >= cap), reject_kw=cap * (1 + 1 / P["cop"][k]))
        w = out[key]; w["elec_w"] = w["cu_kw"] * 1000 / P["cop"][k] + P["fan_w"][k] + P["door_heater_w"][k] + P["defrost_w"][k]     # running, defrost on: the service calc's load
    return dict(boxes=out, kwh_day=sum(v["kwh_day"] for v in out.values()), reject_kw=sum(v["reject_kw"] for v in out.values()), elec_w=sum(v["elec_w"] for v in out.values()))


def fixtures(h):
    """Plumbing fixtures from the model's items, grouped by the stack or drain that takes them (rockhouse.services)."""
    from .. import services as SV
    T, groups, wc = {}, {}, {}
    for f in SV.fixtures(h):
        T[f["type"]] = T.get(f["type"], 0) + 1; g = groups.setdefault(f["group"], {}); g[f["type"]] = g.get(f["type"], 0) + 1
        if f["type"] == "wc": wc[f["group"]] = wc.get(f["group"], 0) + 1
    return dict(total=T, groups=groups, wc=wc, list=SV.fixtures(h))


def checks(h, add):
    """Services checks for calcs.checks.run."""
    R = run(h); P = h.p["mep"]; hd, g, el = R["heat"], R["gshp"], R["elec"]
    add("Services", "Room loads add up to the envelope calc's design heat load (its own ventilation and air leakage)", abs(hd["check"] - hd["tradeoff"]) / hd["tradeoff"], 0.02, "-",
        f"rooms + 150 L/s ventilation {hd['check'] / 1000:.1f} kW against {hd['tradeoff'] / 1000:.1f} kW (calcs.envelope); the room split is by exposure, the total is the envelope's")
    add("Services", f"Heat pump: {g['modules']} x {g['module_kw']} kW modules (B0/W35) against the design heat load at {hd['t_heat']} C, no masonry heater", hd["design"] / 1000, g["cap_design"], "kW",
        f"design {hd['design'] / 1000:.1f} kW with the DOAS flow ({R['doas']['Q']:.0f} L/s) and {hd['ach50']:g} ACH50; of it air leakage {hd['inf_design'] / 1000:.1f}, moisture {hd['humid'] / 1000:.1f}, the hood's make-up air {hd['makeup'] / 1000:.1f} (a day's mean). If the test only reaches {hd['ach50_fallback']:g} ACH50: {hd['fallback'] / 1000:.0f} kW; with 1.5 and no named air barrier, as first drawn: {hd['as_drawn'] / 1000:.0f} kW. Capacity derated to the design fluid")
    o = R["outage"]; oc = P["outage"]
    add("Services", f"One heat pump module lost at {hd['t_heat']} C for good: the indoor temperature held against {oc['t_min']:g} C (K over the outdoors)", oc["t_min"] - hd["t_heat"], o["t_hold"] - hd["t_heat"], "K",
        f"one module {o['one_kw']:.0f} kW alone holds {o['t_one']:.0f} C, with one firing of the heater a day ({o['fire_kw']:.1f} kW mean) {o['t_fire']:.0f} C, with the {oc['backup_kw']:g} kW element in the buffer tank {o['t_hold']:.0f} C. Humidifier off")
    add("Services", "Buffer tank's back-up element against the power the lost module leaves free", oc["backup_kw"], o["freed_kw"], "kW", "Interlocked: it cannot run with both modules on, so the service and the generator stay as they are")
    u = R["humid"]; add("Services", f"Humidifier: moisture for {100 * u['rh']:.0f}% indoors at {hd['t_heat']} C", u["kg_h"], u["unit"], "kg/h",
        f"wetted media in the DOAS supply, {u['kw']:.1f} kW of heat from the heat pump, {u['kwh_year'] / 1000:.0f} MWh a year. The set point resets from {100 * h.p['thermal']['rh_winter']:.0f}% to {100 * u['rh']:.0f}% in cold snaps")
    add("Services", "Humidifier: humidity ratio of the supply air against the limit that keeps the ducts dry", u["supply_W"] * 1000, u["max_W"] * 1000, "g/kg", f"{100 * P['humid']['supply_rh_max']:.0f}% at {P['humid']['t_supply']:g} C supply")
    H_ = R["hood"]; hp_ = P["hood"]
    add("Services", "Kitchen hood: make-up air against its exhaust", H_["exhaust"], H_["makeup"], "L/s", f"its own unit (MAU), {H_['coil_kw']:.0f} kW coil on the buffer for {hp_['hours_day']:g} h a day ({H_['day_kwh']:.0f} kWh), air at {hp_['t_makeup']:g} C. "
        f"Interlocked: no make-up air, no hood. Without it the hood would pull the tight house down by {H_['depress']:.0f} Pa")
    add("Services", "Kitchen hood on: house depressurization with the heater alight (make-up fan 10% short)", (max(0, H_["exhaust"] - .9 * H_["makeup"]) / 1000 / R["leak"]["C"]) ** (1 / h.p["thermal"]["air"]["n_exp"]), hp_["depress_max"], "Pa", "Usual limit with a fuel-burning appliance indoors (from memory of CSA practice)")
    add("Services", "Carbon monoxide alarms: bedrooms, and each storey's room with a burner or by the heater", R["doas"]["beds"] + 4, P["co_alarms"], "-", "Hard-wired, interconnected, battery backed (reading of OBC 9.33.4 ASSUMED)")
    rn = R["radon"]; add("Services", "Radon: suction under the floor's membrane against the house's own pull at the design cold", rn["house"] + P["radon"]["margin_pa"], max(rn["fan"], .1), "Pa",
        f"the warm tall house pulls {rn['house']:.0f} Pa on its basement floor; a passive pipe that ends at the attic floor pulls {rn['passive']:.0f} and cannot win, and the roof stays unpierced: so a fan, {P['radon']['fan_w']} W. "
        f"Pipe loss {rn['loss']:.0f} Pa at {P['radon']['flow_ls']:g} L/s ASSUMED; the field in the gravel must be measured, then a 91 day radon test")
    pr = R["propane"]; add("Services", "Propane vapour at the design cold: generator at full output and the range, against the vaporizer", pr["need_kg"], pr["natural_design"] + pr["vaporizer"], "kg/h",
        f"the {R['generator']['tank_usg']} USWG tank, 20% full, boils off about {pr['natural_design']:.0f} kg/h at {hd['t_heat']} C and {pr['natural_snap']:.1f} at {P['design']['t_snap']:g} C by itself: an electric vaporizer, on the generator's own panel and the battery")
    from .. import services as SV
    add("Services", "Gas lines under another machine's pad", len(SV.pads_crossed()), .5, "-", "A leak must not collect under a cabinet (review S10)")
    add("Services", "Heat pump cooling capacity against the cooling plant load (radiant, fan-coils, DOAS coil)", R["cool"]["plant"] / 1000, g["modules"] * g["module_kw"] * .95, "kW", "Cooling at 16-18 C water is close to the B0/W35 heating rating (ASSUMED)")
    add("Services", f"Bore field: {g['n']} bores of {g['depth']:.0f} m in Shield granite (k {P['ground']['k']} W/mK ASSUMED)", g["L"], g["n"] * g["depth"], "m",
        f"ASHRAE three-pulse method: annual {g['q_a'] / 1000:.1f} kW, January {g['q_m'] / 1000:.1f} kW, peak {g['q_h'] / 1000:.1f} kW to the ground; fluid {P['ground']['t_f_min']} C at the design, "
        f"the hot water's share counted ({g['dhw_a'] / 1000:.1f} kW all year). {g['spacing']:g} m apart, the bores chill each other by {g['tp']:.2f} K after {g['years']} years (finite line source); {g['w_per_m']:.0f} W/m at the peak. Thermal response test required")
    for z in R["zones"]:
        if z["A"] <= 0 or (z["kind"] == "mech" and z["fancoil_kw"] == 0): continue
        if z["heat"] > 500 and z["fancoil_kw"] == 0:
            add("Services", f"Radiant floor, heating: {z['name']} ({z['level']})", z["heat"] / 1000, z["cap_h"] / 1000, "kW",
                f"{z['A']:.0f} m2 x {z['active']:.2f} active at {z['tf_max']:g} C surface (EN 1264), a 1 m perimeter strip at {P['radiant']['tf_perim']:g} C; all at {z['tf_max']:g} C it would need {z['tf_need']:.1f} C")
        if z["fancoil_kw"] > 0:
            add("Services", f"{z['unit'].capitalize()}: {z['name']} ({z['level']}): floor shortfall covered", max(z["need_h"], z["need_c"]) / 1000, z["fancoil_n"] * z["fancoil_size"], "kW",
                f"heating {z['heat'] / 1000:.1f} kW (floor {z['cap_h'] / 1000:.1f}), cooling {z['cool_s'] / 1000:.1f} kW sensible (floor and DOAS {z['cap_c'] / 1000:.1f}); {z['fancoil_n']} x {z['fancoil_size']:g} kW concealed")
    c = R["cool"]
    add("Services", "Radiant cooling stays above the dew point (floor minimum against the room dew point + margin)", c["dp_in"] + P["radiant"]["dew_margin"], c["tf_min"], "C",
        f"room {P['design']['t_cool_in']} C / {100 * P['design']['rh_cool_in']:.0f}%: dew point {c['dp_in']:.1f} C; the DOAS holds the humidity, a dew-point sensor stops the floor first", kind="max")
    add("Services", "DOAS: supply dew point needed to take the latent load, against the coil's reach (as vapour pressure)", es(P["doas"]["coil_min_dp"]), es(c["sup_dp"]), "Pa",
        f"supply dew point {c['sup_dp']:.1f} C, the coil and its DX stage reach {P['doas']['coil_min_dp']:g} C; latent {c['lat'] / 1000:.1f} kW in the rooms, {R['doas']['boost']:.0f} L/s in summer (boost {P['doas']['boost']}); coil {(c['coil_lat'] + c['coil_sens']) / 1000:.1f} kW", kind="max")
    add("Services", "DOAS flow against OBC 9.32.3.3 capacity and ASHRAE 62.2", max(R["doas"]["Q_obc"], R["doas"]["Q_622"]), R["doas"]["Q"], "L/s", f"OBC {R['doas']['Q_obc']:.0f} L/s, 62.2 {R['doas']['Q_622']:.0f} L/s, {R['doas']['beds']} bedrooms")
    d = R["dhw"]; add("Services", "Hot water: storage plus one hour's recovery against the peak hour (60 C equivalent)", d["peak60"], d["tanks"] * d["tank_l"] * P["dhw"]["usable"] + d["recovery_lph"], "L",
                      f"peak hour {d['peak40']:.0f} L at 40 C; {d['tanks']} x {d['tank_l']} L at 60 C, heat pump {P['dhw']['hp_kw']} kW")
    w = R["well"]; add("Services", "Well: assumed yield over a day against 1.5 x the daily demand", w["day"] * 1.5, P["well"]["yield_ls"] * 86400, "L/day",
                       f"{P['dhw']['persons']} people x {P['well']['lpd_person']} L; cistern {w['cistern']:.0f} L buffers the peak ({R['peak_ls']:.2f} L/s). Yield ASSUMED: pump test the well")
    for k, s in R["stacks"].items(): add("Services", f"Drainage: {k} at {s} in", R["dfu"][k], P["drain"]["stack"][s], "FU", "OBC 7.4.10 (ASSUMED table values)")
    add("Services", f"Drainage: building drain {R['building_drain']} in at 2%", R["dfu_total"], P["drain"]["h2"][R["building_drain"]], "FU", "to the septic tank; basement fixtures by an above-floor ejector")
    s = R["septic"]; over = s["Q"] > s["limit"]; bd = SV.SITE["bed"]["box"]
    add("Services", f"Septic: {s['Q']:.0f} L/day against the OBC Part 8 limit of {s['limit']} L/day" + (": OVER, so the ministry's approval (ECA) is designed and priced" if over and s["route"] == "ECA" else ""), 1.0 if over and s["route"] != "ECA" else .5, .9, "-",
        f"{R['doas']['beds']} bedrooms {s['Q_beds']} L + the greater of floor area ({s['area_m2']:.0f} m2 with the galleries and the partitions: {s['Q_area']} L) and fixture units ({s['Q_fu']} L). Under the limit with one attic bedroom fewer, or about 75 m2 less finished floor")
    add("Services", "Septic: dispersal bed and mantle needed against the bed drawn", s["fill"], (bd[2] - bd[0]) * (bd[3] - bd[1]) * M2, "m2", "SITE bed, C-101")
    add("Services", f"Service size {el['service']} A against the CEC 8-200 calculated load with {P['elec']['growth']:g} x for growth", el["amps"] * P["elec"]["growth"], el["service"], "A", f"{el['calc'] / 1000:.1f} kW at {P['elec']['volts']} V: basic {el['basic'] / 1000:.0f}, heat pump {el['space'] / 1000:.1f}, hot water {el['dhw'] / 1000:.1f}, others {el['other'] / 1000:.1f}")
    gn = R["generator"]; add("Services", f"Generator {gn['kw']} kW propane against the design-day demand with battery charging", gn["need"] / P["generator"]["margin"], gn["kw"] / P["generator"]["margin"], "kW",
                             f"peak {el['peak_kw']:.1f} kW; margin {P['generator']['margin']}; tank {gn['tank_usg']} USWG for {gn['days']:g} days at {gn['lpd']:.0f} L/day")
    for n_, w in R["walkins"]["boxes"].items():
        add("Services", f"{n_.capitalize()}: condensing unit {w['cu_kw']:g} kW against the day's box load carried in {P['walkin']['run_hours']:g} h ({w['temp']:g} C)", w["cap_kw"], w["cu_kw"], "kW",
            f"{w['inside_ft2']:.0f} sf inside; panels {w['trans']:.1f}, door air {w['air']:.1f}, product {w['product']:.1f}, fans {w['fans']:.1f}, defrost {w['defrost']:.1f} kWh/day; {w['kwh_day']:.1f} kWh/day electric")
    b = R["battery"]; bt = P["battery"]; k_ = bt["dod"] * bt["eta"] * bt["eol"]
    add("Services", f"Battery: three days, whole house at a {b['t_snap']:g} C cold snap, usable at end of life", b["whole_usable"], b["whole_nominal"] * k_, "kWh",
        f"{b['day_whole']:.0f} kWh/day ({b['snap_heat']:.1f} kW of heat, heat pump COP {P['gshp']['cop_snap']}); {b['whole_modules']} x {bt['module_kwh']:g} kWh modules = {b['whole_nominal']:.0f} kWh nominal; PCS {b['pcs_kw']} kW")
    add("Services", "Battery, essentials only (well, septic, fridges, lights, network, fans, circulators): three days, usable at end of life", b["ess_usable"], b["ess_nominal"] * k_, "kWh",
        f"{b['day_ess']:.0f} kWh/day; {b['ess_modules']} x {bt['module_kwh']:g} kWh = {b['ess_nominal']:.0f} kWh nominal. The heater and a propane space heater carry the house")
