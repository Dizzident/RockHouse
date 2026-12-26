"""v2's price, counted: the rooms, what the price leaves out, scaffold and cranes, and the grounds, item by item, in place of its flat allowances; then what other choices would save.
The rooms are first counted at the finish v2 had until 2026-12-25; the plainer finish of basement and attic, chosen that day, is then taken off (finish, chosen). areas.json is measured on the model of before.
Analysis only: it changes no bill and no price book.
python concepts/v2_count/count.py [bill.json]      default: out/v2/bill.json
Quantities: the plan (rockhouse.model.House), areas.json (measure.py, from the built model), the bill. Prices: v2's, v3's and v4's books where they have the thing, else kit/costs_v2_count.yaml."""
import json, math, sys
from pathlib import Path
import yaml
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from rockhouse import cost as K
from rockhouse.calcs import stairs
from rockhouse.model import House
book = lambda n: yaml.safe_load((ROOT / "kit" / n).read_text()); SC = ("low", "mid", "high"); F2 = .3048 ** 2; LV = ("basement", "main", "second", "attic")
N, V3, VH, V4, C = book("costs_v2_count.yaml"), book("costs_v3.yaml"), book("costs_v3_house.yaml"), book("costs_v4.yaml"), K.COST; A = json.loads((Path(__file__).parent / "areas.json").read_text())
BARE = 1100 + 800 + 350                                           # m2 of bare sandstone seen from inside: walls, planks over the attic (both from the model), sides of the ribs (ESTIMATE)
BIG, HALLS = "bigwindow", ("Great hall", "Entry", "Rec room")      # rooms of bare stone: no oak base


def at(e, s):
    """A price, or a quantity that depends on the scenario; the middle is the mean of low and high, as in rockhouse.cost."""
    e = e["v"] if isinstance(e, dict) and "v" in e else e
    return e[s] if isinstance(e, dict) else dict(low=e[0], mid=(e[0] + e[1]) / 2, high=e[1])[s] if isinstance(e, (list, tuple)) else e


def marked(x, s):
    for e in C["markups"].values(): x *= 1 + at(e, s)
    return x


swap = lambda n, old, new: lambda s: at(n, s) * (at(old, s) - at(new, s))      # dollars saved in scenario s: n of them at the new price, not the old
gone = lambda n, old: lambda s: at(n, s) * at(old, s)
add = lambda fs: lambda s: sum(f(s) for f in fs)
less = lambda f: lambda s: -f(s)


class Count:
    def __init__(q, bill):
        q.bill = bill; q.r = {s: K.price(bill, s) for s in SC}; q.h = h = House(); g = lambda s, k: sum(x for d in q.r[s]["groups"].values() for l, x in d.items() if l.startswith(k)); q.old = g
        side = lambda p, l: A[p].get(l, dict(side=0))["side"] / 2; flat = lambda p, l: A[p].get(l, dict(up=0))["up"]; tot = lambda f, p: sum(f(p, l) for l in LV); by = lambda f, p: {l: f(p, l) for l in LV}
        q.part = {l: side("partitions_" + l, l) for l in LV}; q.lin = by(side, "drywall_shell"); q.ceil = by(flat, "ceilings"); q.hall = tot(flat, "ceilings_hall"); q.oak = by(flat, "floor_oak"); q.flag = by(flat, "floor_flags")
        q.fin = {l: bill["floor_ft2"].get(l + ":finished", 0) for l in LV}; q.unf = sum(x for k, x in bill["floor_ft2"].items() if k.endswith(":unfinished")); q.F = sum(q.fin.values())
        q.trim = {l: q.fin[l] - sum(r.area for r in h.rooms if r.level == l and r.name in HALLS) for l in LV}; q.doors = {l: sum(d.level == l and not d.cased for d in h.doors) for l in LV}; q.stone_doors = {l: sum(o.kind == "xdoor" and o.level == l for o in h.openings) for l in LV}
        q.closet = dict(basement=0, main=7, second=round(4 * (16.6 + 4.95)), attic=30 + 2 * 8)                      # ft: coats; one long side and one end of four walk-ins; the linen room; 8 ft for each attic bedroom (the plan has none)
        q.fix = dict(attic=8, all=bill["services"]["fixtures"]); q.schedule(); q.rows = q.rooms() + q.missing() + q.temporary() + q.grounds()

    def schedule(q, crews=None):
        """How long the cranes stand there, from the hours the price book gives for setting every stone. s: scenario."""
        T = N["temporary"]; d = T["days"] | (dict(crews=crews) if crews else {}); q.crews = d["crews"]; st = C["stone_handling"]["setting"]; q.H = {s: q.old(s, "setting") / at(st["crew_h"], s) for s in SC}; q.crane_h = {s: q.H[s] + d["steel_h"] + d["frame_h"] + d["unload_h"] for s in SC}
        q.days = {s: q.crane_h[s] / (d["crews"] * d["hours"] * d["weather"]) for s in SC}; q.months = {s: q.days[s] / d["month"] for s in SC}; q.winters = {s: 0 if m <= 7 else math.ceil((m - 7) / 10) for s, m in q.months.items()}      # work starts in June and rests in January and February
        q.calendar = {s: q.months[s] + 2 * q.winters[s] for s in SC}; q.crane_share = {s: at(st["crew_h"], s) - 4 * at(T["mason_h"], s) for s in SC}; q.paid = {s: q.crane_h[s] * q.crane_share[s] for s in SC}
        q.crane = {s: d["crews"] * (q.months[s] + at(T["tail_months"], s)) * (at(T["crane_month"], s) + at(T["operator_month"], s)) for s in SC}

    def rooms(q):
        R, F3, FH, k = N["rooms"], V3["fitout"], VH["fitout"], lambda n: sum(A[n][l]["side"] for l in A[n]) / 2; P = "rooms"; w = q.part; low = w["basement"] + w["main"] + w["second"]; new = lambda n, x, u, e: (P, n, x, u, R[e], "new"); v3 = lambda n, x, u, e: (P, n, x, u, e, "v3")
        return [new("inner walls, basement to second floor", low, "ft2", "partition_ft2"), new("inner walls of the attic", w["attic"], "ft2", "partition_attic_ft2"), new("drywall on outer and cross walls", sum(q.lin.values()), "ft2", "lining_ft2"),
                new("ceilings, undersides of the galleries", sum(q.ceil.values()) - q.hall + A["gallery_deck_under"]["main"]["down"], "ft2", "ceiling_ft2"), new("ceiling over hall and entry, 24 ft up", q.hall, "ft2", "ceiling_hall_ft2"), new("boxes round rib ends, stair wells", k("rib_casings") + k("well_linings"), "ft2", "liner_ft2"),
                new("joists and boards on the steel beams", q.oak["main"] + sum(q.oak[l] + q.flag[l] for l in ("second", "attic")), "ft2", "joists_ft2"), new("steel trays under the 3 in flags", q.flag["main"], "ft2", "tray_ft2"), new("3 in granite flags", q.flag["main"], "ft2", "flag_ft2"),
                v3("oak floors", sum(q.oak.values()), "ft2", FH["floor_ft2"]), v3("granite tile, second floor and attic", q.flag["second"] + q.flag["attic"], "ft2", FH["floor_ft2"]), v3("basement stone floor honed, sealed", (q.flag["basement"] - q.unf) * F2, "m2", F3["floor_hone_m2"]),
                new("carpet, rubber", A["floor_theater"]["basement"]["up"] + 363, "ft2", "soft_floor_ft2"), new("granite thresholds", sum(d["up"] for d in A["thresholds"].values()), "ft2", "threshold_ft2"), v3("oak base, reveals, window boards", sum(q.trim.values()), "ft2", FH["trim_ft2"]), new("oak edges of galleries and wells", k("gallery_fascia") + k("gallery_well_fascia"), "ft2", "fascia_ft2"),
                v3("bare stone pointed, brushed, sealed", BARE, "m2", F3["stone_inside_m2"]), new("sound-absorbing plaster and felt", 1, "", "echo"), v3("kitchen", 1, "", F3["kitchen"]), new("pantry: shelves, cupboards, counter", 1, "", "pantry_joinery"), new("walk-in cooler", 1, "", "cooler"), new("walk-in freezer", 1, "", "freezer"),
                v3("four ensuites", 4, "", F3["bath_primary"]), new("two attic baths", 2, "", "bath_attic"), v3("powder room", 1, "", F3["powder"]), v3("closets, linen room, coats", sum(q.closet.values()), "ft", F3["closet_ft"]), new("laundry, mudroom, washer, dryer", 1, "", "laundry_mud"), v3("study, library, office", 1, "", F3["office_loft"]),
                new("theater: fabric walls", k("theater_walls"), "ft2", "theater_wall_ft2"), new("theater: ceiling", A["ceiling_theater"]["basement"]["down"], "ft2", "theater_ceiling_ft2"), new("theater: platforms", 12.7 * 19.4 + 6.2 * 19.4, "ft2", "riser_ft2"), new("theater: seats", 15, "", "theater_seat"), new("theater: screen wall, doors, sealing", 1, "", "theater_rest"),
                new("reserve cellar: racks", 17.8 + 13. + 14.5, "ft", "wine_rack_ft"), new("reserve cellar: insulation, door", 1, "", "wine_room"), new("gym mirrors", 1, "", "mirrors"), new("backing, access panels, touching up", q.F, "ft2", "backing_ft2"), new("finishers' travel and board", 1, "", "travel"), new("bins, boards over finished work", 1, "", "waste"),
                v3("cleaning", q.F + q.unf, "ft2", F3["clean_ft2"]), new("plant, store and AV rooms", q.unf, "ft2", "unfinished_ft2")]

    def missing(q):
        M = N["missing"]; h = q.h; P = "missing"; s = stairs.run(h); G = [(l, len(p), sum(math.dist(a, b) for a, b in zip(p, p[1:]))) for l, E in h.floor_guards.items() for p in E]; q.guards = sum(x for *_, x in G) - q.bill["heater"]["glass_guard_ft"]; curved = sum(x for l, n, x in G if n > 2 and (l != "second" or x < 5))
        new = lambda n, x, u, e: (P, n, x, u, M[e], "new"); number = lambda *k: sum(p["count"] for p in q.bill["pieces"] if p["kind"] in k); q.helix = 2 * 181.      # ft along the slope at the glass, 4.9 ft from the post
        return [(P, "spiral stairs: posts, spokes, rings, rods", s["steel_t"] - s["extra_t"], "t", C["steel_t"], "v2"), new("spiral stairs: granite treads", 144, "", "fin"), new("spiral stairs: curved glass", q.helix, "ft", "helix_ft"), new("spiral stairs: handrail", 2 * 175., "ft", "rail_ft"), new("spiral stairs: drawings, trial, erection", 2, "", "stair_set"),
                (P, "glass guards, curved", curved, "ft", C["heater"]["glass_guard_ft"], "v2"), (P, "glass guards, straight", q.guards - curved, "ft", VH["guards_ft"], "v3"), (P, "oak doors in the stone walls", sum(q.stone_doors.values()), "", C["int_door"], "v2"),
                (P, "sprinklers", q.F + q.unf, "ft2", VH["sprinkler_ft2"], "v3"), new("sprinkler pump, valves, alarm", 1, "", "pump"), new("roof planks loaded at the quarry", number("sandstone_plank", "granite_plank"), "", "proof_stone"), (P, "rib stones sounded for seams", number("sandstone_rib"), "", dict(v=K.STONES["stones"]["quartz_sandstone_reclaimed"]["inspect"]), "v2"), new("one bay tilted and shaken", 1, "", "proof_bay"), new("friction and spray tests, report", 1, "", "proof_rest"),
                new("way out of the basement", 1, "", "areaway"), new("granite steps at the front door", 1, "", "entry_steps"), (P, "washed stone round the basement walls", 138., "m3", C["gravel_m3"], "v2")]

    def temporary(q):
        T = N["temporary"]; h = q.h; P = "temporary"; t = h.tw; L, D, eave, top = h.L + 2 * t, h.D + 2 * t, h.z_top(-t) + 1, h.ridge + 1; q.face = (2 * L * eave + D * (eave + top)) * F2; q.flanks = sum(2 * abs(p[5] - p[4]) for p in h.piers) * eave * F2; q.scaffold = q.face + q.flanks / 2
        m = lambda a, b: {s: q.months[s] + at(T[b], s) for s in SC}; new = lambda n, x, u, e: (P, n, x, u, T[e], "new"); hire = {s: at(T["scaffold_m2"], s) + at(T["scaffold_month"], s) * q.calendar[s] * at(T["scaffold_share"], s) for s in SC}
        return [(P, "two cranes, beyond what the setting price pays", 1, "", {s: max(0, q.crane[s] - q.paid[s]) for s in SC}, "new"), new("cranes brought and taken away", {s: 2 * q.crews * (1 + q.winters[s]) for s in SC}, "", "crane_move"), (P, "moving the ribs' frame, unloading heavy bars", T["days"]["frame_h"] + T["days"]["unload_h"], "h", C["stone_handling"]["setting"]["crew_h"], "v2"),
                new("telehandler", m(0, "handler_tail"), "months", "handler_month"), new("its driver, who keeps the yard", m(0, "handler_tail"), "months", "handler_hand"), (P, "scaffold round the house", q.scaffold, "m2", hire, "new"), new("scaffold: engineer, inspections", 1, "", "scaffold_design"),
                new("decks, towers, stair tower, guard rails", 1, "", "inside"), new("centres for arches and lintels", 1, "", "centring"), new("shelters, winter covers, heat", 1, "", "weather")]

    def grounds(q):
        get = lambda e: (V4["grounds"][e["as"]], "v4") if e.get("as") in V4["grounds"] else (VH[e["as"]], "v3") if "as" in e else (e, "new"); short = dict(clearing="clearing", base="drive: base", court="ring: base", yard="crane stand, stone yard", setts="granite setts", kerbs="stone edging", apron="stone apron round the house", walks="walks to the doors", path="path to the lake", path_steps="its steps, bench", walls="dry-stone walls", gate_piers="gate piers", topsoil="topsoil", sod="lawn", grading="backfill, grading", shrubs="shrubs", ferns="ferns", trees="trees", boulders="boulders", care="watering, weeding", culvert="culvert, entrance", power_line="power and telephone line", protection="protection")
        return [("grounds", short[k], e["n"], e["unit"].split(" ")[0] if e["unit"].split(" ")[0] in ("m2", "m3", "m", "ft2") else "", *get(e)) for k, e in N["grounds"].items()]

    def amount(q, row, s): return at(row[2], s) * at(row[4], s)
    def sum(q, part, s): return sum(q.amount(r, s) for r in q.rows if r[0] == part)
    def today(q, part, s): return dict(rooms=q.old(s, "finished rooms") + q.old(s, "unfinished rooms"), missing=0., temporary=q.old(s, "scaffold, cranes"), grounds=q.old(s, "site works"))[part]
    def counted(q, s): return q.r[s]["direct"] + sum(q.sum(p, s) - q.today(p, s) for p in PARTS) - sum(f(s) for _, f in q.chosen())

    def finish(q, L):
        """v4's finish on the floors L in place of the one counted in the rows: {what: the direct dollars saved in a scenario}."""
        R, F3, FH, I, O, W, E, X = N["rooms"], V3["fitout"], VH["fitout"], V4["inside"], V4["openings"], V4["water"], V4["power"], N["plainer"]; S = C["services"]; rows = {r[1]: r for r in q.rows}; of = lambda d: sum(d[l] for l in L)
        tile = sum(q.flag[l] for l in L if l in ("second", "attic")); smooth = sum(2 * q.part[l] + q.lin[l] + q.ceil[l] for l in L); low, up, top = "basement" in L, "second" in L, "attic" in L
        d = dict(floors=add([swap(of(q.oak), FH["floor_ft2"], I["floor_oak_ft2"]), swap(tile, FH["floor_ft2"], I["floor_tile_ft2"])]), walls=gone(smooth, 1.), trim=swap(of(q.trim), FH["trim_ft2"], I["trim_ft2"]), doors=swap(of(q.doors) + of(q.stone_doors), C["int_door"], O["int_door"]),
                 lamps=swap(of(q.fin), S["lighting_ft2"], E["lighting_ft2"]), network=add([swap(of(q.fin), S["low_voltage_ft2"], E["network_ft2"]), less(gone(int(low), X["av_theater"]))]), closets=swap(of(q.closet), F3["closet_ft"], I["closet_ft"]), taps=swap(q.fix["attic"] * top + (q.fix["all"] - q.fix["attic"]) * up, S["fixture_fitout"], W["fixture"]))
        if low: d |= dict(theater=add([swap(rows["theater: fabric walls"][2], R["theater_wall_ft2"], R["lining_ft2"]), swap(rows["theater: ceiling"][2], R["theater_ceiling_ft2"], R["ceiling_ft2"]), swap(15, R["theater_seat"], X["seat"])]), racks=swap(rows["reserve cellar: racks"][2], R["wine_rack_ft"], X["rack_ft"]))
        if top or up: d |= dict(baths=add([swap(2 * top, R["bath_attic"], I["bath"])] + ([swap(4, F3["bath_primary"], I["bath_primary"]), swap(1, F3["powder"], I["powder"])] if up else [])))
        if "main" in L: d |= dict(pantry=add([lambda s: sum(q.amount(rows[n], s) for n in ("pantry: shelves, cupboards, counter", "walk-in cooler", "walk-in freezer")), less(gone(1, I["pantry"]))]), laundry=swap(1, R["laundry_mud"], I["laundry_mud"]), study=swap(1, F3["office_loft"], X["office"]))
        return d

    def chosen(q):
        """The owner's choices of 2026-12-25, built and drawn: what they take off the rows. The windows from a maker's range are in the bill and the price book."""
        return [("v4's finish in basement and attic", add(list(q.finish(("basement", "attic")).values())))]

    # ---- the second table: each entry gives the direct dollars saved in a scenario, against the counted price of the house as chosen
    def plainer(q):
        R, F3, FH, O, X = N["rooms"], V3["fitout"], VH["fitout"], V4["openings"], N["plainer"]; S = C["services"]; of = lambda d, L: sum(d[l] for l in L); done = lambda l: less(add(list(q.finish((l,)).values())))
        rows = {r[1]: r for r in q.rows}; drop = lambda *names: add([lambda s, n=n: q.amount(rows[n], s) for n in names]); group = lambda g: lambda s: sum(q.r[s]["groups"][g].values()); q.whole = b = q.finish(("main", "second")); At = q.fin["attic"]
        c = add([drop("inner walls of the attic", "two attic baths", "gym mirrors"), gone(q.lin["attic"], R["lining_ft2"]), gone(q.ceil["attic"], R["ceiling_ft2"]), gone(q.oak["attic"] + q.flag["attic"], FH["floor_ft2"]), gone(363, R["soft_floor_ft2"]), gone(A["thresholds"]["attic"]["up"], R["threshold_ft2"]), gone(q.trim["attic"], FH["trim_ft2"]), gone(q.closet["attic"], F3["closet_ft"]),
                 gone(q.doors["attic"], C["int_door"]), gone(q.fix["attic"], S["fixture_fitout"]), gone(q.fix["attic"] / 2, S["plumbing_fixture"]), gone(.85 * At, S["lighting_ft2"]), gone(.85 * At, S["low_voltage_ft2"]), gone(.7 * At, S["wiring_ft2"]), gone(.7 * At * F2, S["radiant_m2"]), gone(1000 * .6, F3["stone_inside_m2"]), gone(At, R["backing_ft2"]), gone(At, F3["clean_ft2"]), gone(.25, R["echo"]), gone(.25, R["travel"]), less(gone(1, X["attic_stubs"])), done("attic"), swap(q.stone_doors["attic"], C["int_door"], O["int_door"])])      # done: what the plainer finish has saved up there already, but for the doors that stay
        u = q.bill["services"]; bat = lambda kwh, kw, s: K.battery(S["battery"], kwh, kw, lambda e: at(e, s)); G = N["grounds"]; G4 = V4["grounds"]
        small = lambda s: sum(q.old(s, k) for k in ("battery",)) - sum(x for k, x in bat(u["ess_kwh_essentials"], 15, s).items() if not k.startswith(("pad", "install"))) - at(X["battery_fixed"], s)
        base = ("basement",); Ba = q.fin["basement"]
        cellar = add([drop("theater: fabric walls", "theater: ceiling", "theater: platforms", "theater: seats", "theater: screen wall, doors, sealing", "reserve cellar: racks", "reserve cellar: insulation, door", "basement stone floor honed, sealed"), group("basement bar and wine room"), gone(A["floor_theater"]["basement"]["up"], R["soft_floor_ft2"]), gone(of(q.oak, base), FH["floor_ft2"]), gone(q.trim["basement"], FH["trim_ft2"]), gone(q.lin["basement"], R["lining_ft2"]),
                      gone(q.ceil["basement"], R["ceiling_ft2"]), gone(.85 * Ba, S["lighting_ft2"]), gone(.85 * Ba, S["low_voltage_ft2"]), gone(Ba, R["backing_ft2"]), less(gone(Ba, R["unfinished_ft2"])), done("basement"), gone(2 * q.part["basement"], 1.), swap(q.doors["basement"] + q.stone_doors["basement"], C["int_door"], O["int_door"])])
        return [("b", "v4's finish on main and second floors too", add(list(b.values())), "engineered oak, painted base, ordinary doors and lamps; porcelain, not granite, in the baths; shelves on brackets, not joinery; no walk-in cooler or freezer. Kitchen, stone walls and stone floors stay"),
                ("c", "attic left as a shell for later", c, "stairs, sprinklers, joists and capped pipes are there; two bedrooms, two baths, gym, studio, office and the finished rec room are not. Finishing it later costs more than now"),
                ("d", "battery for the essentials only", small, "in a long power cut lamps, pumps, refrigerators and fans run on the battery, everything else only while the generator does"),
                ("d", "plain spiral stairs", add([drop(*[k for k in rows if k.startswith("spiral stairs")]), less(gone(6, F3["loft_stair"]))]), "six flights in oak and brushed steel by a stair maker, not granite fins hung in curved glass"),
                ("d", "a plain masonry heater", lambda s: group("heater")(s) - at(V3["heater"], s), "v3's soapstone heater; no twisted column, no sunken sofas, no round stone room under it"),
                ("d", "meadow, not lawn; no garden walls or gate", lambda s: q.amount(rows["lawn"], s) - G["sod"]["n"] * at(G4["meadow_m2"], s) + sum(q.amount(rows[k], s) for k in ("dry-stone walls", "gate piers", "its steps, bench", "watering, weeding")) + .5 * (q.amount(rows["shrubs"], s) + q.amount(rows["ferns"], s)), "native grass and flowers up to the apron, half the shrubs; no gate piers, no low walls"),
                ("d", "thin stone floors on joists", lambda s: q.amount(rows["steel trays under the 3 in flags"], s) + q.amount(rows["3 in granite flags"], s) - q.flag["main"] * (at(R["joists_ft2"], s) + at(FH["floor_ft2"], s)), "honed granite tiles with joints, not 3 in slabs, in hall, entry and kitchen; they last like tiles, not like stone"),
                ("d", "basement rooms left as stores", cellar, "no theater, bar, wine rooms or lounge until later")]

    def founded(q):
        """Not plainer: the same work in v2's services at the prices v4's book found published (its lines marked `same`)."""
        S, W, u = C["services"], V4["water"], q.bill["services"]; d = lambda n, a, b: lambda s: n * (at(a, s) - at(b, s))
        return [d(u["fixtures"], S["plumbing_fixture"], W["plumbing_fixture"]), d(q.F, S["wiring_ft2"], V4["power"]["wiring_ft2"]), d(u["trunk_m"], S["trunk_m"], W["trunk_m"]), d(1, S["treatment"], W["treatment"]), d(u["sleeves"], S["sleeve"], W["sleeve"]), d(u["chases"], S["chase"], W["chase"]), d(1, S["air_test"], V4["air"]["air_test"]), d(u["well_m"], S["well_m"], V4["beside"]["well_m"])]

    def lime(q, s):
        """What v3's lime plaster would add to v2's drywall."""
        B = VH["fitout"]; R = N["rooms"]; w = sum(q.part.values()); l = sum(q.lin.values()); c = sum(q.ceil.values()) + A["gallery_deck_under"]["main"]["down"]
        return w * at(V3["fitout"]["partition_ft2"], s) + l * (at(B["plaster_ft2"], s) + at(B["studs_m2"], s) * F2) + c * at(B["ceiling_ft2"], s) - sum(q.amount(r, s) for r in q.rows if r[1] in ("inner walls, basement to second floor", "inner walls of the attic", "drywall on outer and cross walls", "ceilings, undersides of the galleries", "ceiling over hall and entry, 24 ft up"))


PARTS = dict(rooms="1  Rooms", missing="2  Not in v2's price until now", temporary="3  Scaffold and cranes", grounds="4  Grounds")


def show(q):
    k = lambda x: f"{x / 1e3:9,.1f}"; num = lambda x: f"{x:,.0f}" if x >= 100 or x == round(x) else f"{x:,.1f}"
    span = lambda e: "by the schedule" if isinstance(e, dict) and "v" not in e else f"{num(at(e, 'low'))} - {num(at(e, 'high'))}"; qty = lambda x: f"{at(x, 'low'):,.0f}-{at(x, 'high'):,.0f}" if isinstance(x, dict) else f"{x:,.1f}" if x != round(x) and x < 20 else f"{x:,.0f}"
    guess = lambda r: (r[4].get("src", "ASSUMED") if isinstance(r[4], dict) else "ASSUMED").startswith("ASSUMED"); mark = lambda r: r[5] + ", assumed" * guess(r)
    print("v2's flat allowances, counted item by item, the rooms at the finish they had until 2026-12-25. Thousands of Canadian dollars before HST and before the markups, unless it says otherwise.\nfrom: whose price it is. v2, v3, v4: that house's price book; new: kit/costs_v2_count.yaml; 'assumed': no published price for this very thing\n")
    for p, name in PARTS.items():
        print(f"{name:49s} {'quantity':>13s}  {'$ low - high':>19s} {'low':>9s} {'middle':>9s} {'high':>9s}  from")
        for r in q.rows:
            if r[0] == p: print(f"   {r[1]:46s} {qty(r[2]):>8s} {r[3]:6s} {span(r[4]):>17s} " + " ".join(k(q.amount(r, s)) for s in SC) + "  " + mark(r))
        print(f"   {'counted':79s} " + " ".join(k(q.sum(p, s)) for s in SC)); t = [q.today(p, s) for s in SC]; print(f"   {'today' + (', a flat allowance' if t[1] else ', nothing'):79s} " + " ".join(map(k, t))); print(f"   {'counted, with markups':79s} " + " ".join(k(marked(q.sum(p, s), s)) for s in SC)); print(f"   {'today, with markups':79s} " + " ".join(k(marked(x, s)) for x, s in zip(t, SC)) + "\n")
    print("Chosen on 2026-12-25, off the rows above"); [print(f"   {n:79s} " + " ".join(k(-f(s)) for s in SC)) for n, f in q.chosen()]; print(f"   {'with markups':79s} " + " ".join(k(-marked(sum(f(s) for _, f in q.chosen()), s)) for s in SC) + "\n")
    print(f"{'v2 in millions, with markups':49s} {'low':>8s} {'middle':>8s} {'high':>8s}"); M = lambda x: f"{x / 1e6:8.2f}"
    print(f"   {'with flat allowances (rockhouse.cost)':46s} " + " ".join(M(q.r[s]["total"]) for s in SC)); print(f"   {'counted':46s} " + " ".join(M(marked(q.counted(s), s)) for s in SC))
    print(f"      {'finish of basement and attic':43s} " + " ".join(f"{-marked(sum(f(s) for _, f in q.chosen()), s) / 1e6:+8.2f}" for s in SC))
    for p, name in PARTS.items(): print(f"      {name[3:]:43s} " + " ".join(f"{(marked(q.sum(p, s), s) - marked(q.today(p, s), s)) / 1e6:+8.2f}" for s in SC))
    print(f"   {'if the walls got v3s lime plaster, more':46s} " + " ".join(M(marked(q.lime(s), s)) for s in SC)); print(f"   {'pipes, wiring, tests at published prices, less':46s} " + " ".join(M(marked(sum(f(s) for f in q.founded()), s)) for s in SC))
    print("\nSaved against the counted price, with markups, thousands\n" + f"{'':50s} {'low':>8s} {'middle':>8s} {'high':>8s}   what you would see or miss")
    for g, n, f, see in q.plainer():
        print(f"{g:4s} {n:45s} " + " ".join(f"{marked(f(s), s) / 1e3:8,.0f}" for s in SC) + "   " + see)
        if g == "b": print(f"{'':80s}of it, in the middle: " + ", ".join(f"{k} {marked(f(s), s) / 1e3:,.0f}" for s in ("mid",) for k, f in sorted(q.whole.items(), key=lambda kv: -kv[1]("mid"))))
    print("\nWidest lines, from low to high with markups: " + "; ".join(f"{r[1]} {(marked(q.amount(r, 'high'), 'high') - marked(q.amount(r, 'low'), 'low')) / 1e3:,.0f}k" for r in sorted(q.rows, key=lambda r: marked(q.amount(r, "low"), "low") - marked(q.amount(r, "high"), "high"))[:10]))
    known = sum(q.amount(r, "mid") for r in q.rows if not guess(r)); print(f"Of the counted dollars in the middle, {known / sum(q.amount(r, 'mid') for r in q.rows):.0%} lean on a published price; the rest is estimated from its parts, in the price books or here")
    print("\nThe schedule (two crews, two cranes)"); line = lambda n, d, f=0: print(f"   {n:56s} " + " ".join(f"{d[s]:9,.{f}f}" for s in SC))
    line("crew hours to set the stone", q.H); line("working days, with 15% lost to weather", q.days); line("months of setting", q.months, 1); line("months on the calendar, none in January and February", q.calendar, 1); line("$ of the two cranes with operators, all months there", q.crane); line("$ the setting price already holds for them", q.paid)
    q.schedule(3); three = {s: sum(at(r[2], s) * at(r[4], s) for r in q.temporary()) - q.sum("temporary", s) for s in SC}; q.schedule(); print("   with a third crew and crane, part 3 changes by (thousands, with markups)  " + " ".join(f"{marked(three[s], s) / 1e3:9,.0f}" for s in SC))
    run = lambda l: sum(max(p.x1 - p.x0, p.y1 - p.y0) for p in q.h.partitions if p.level == l); area = lambda l: run(l) * 12 - sum(d.w * d.h for d in q.h.doors if d.level == l)
    print("\nChecks\n   inner walls, ft2 from the model against the plan's lengths x 12 ft less doors: " + ", ".join(f"{l} {q.part[l]:,.0f} / {area(l):,.0f}" for l in ("basement", "main", "second")))
    print("   floors, ft2 from the model against the plan's rooms: " + ", ".join(f"{l} {q.oak[l] + q.flag[l] + (A['floor_theater']['basement']['up'] if l == 'basement' else 0):,.0f} / {q.fin[l] + (q.unf if l == 'basement' else 0):,.0f}" for l in LV))
    stair = {s: sum(q.amount(r, s) for r in q.rows if r[1].startswith("spiral stairs")) for s in SC}; print(f"   rooms: ${q.sum('rooms', 'mid') / (q.F + q.unf):,.0f} a ft2 of floor; v3 counted the same way $223, v4 $112 (both small houses: one kitchen on 4,268 ft2, here on {q.F + q.unf:,.0f})")
    print(f"   the two spirals: ${stair['low'] / 6e3:,.0f}-{stair['high'] / 6e3:,.0f}k a floor; a British maker in 2019: GBP 20-30k a floor in concrete with curved glass, 40-60k in steel with stone treads and curved glass, floors of about 9 ft (here 14)")
    print(f"   scaffold {q.scaffold:,.0f} m2 (outer face {q.face:,.0f}, piers' flanks {q.flanks:,.0f}, half of them); concepts/transport/REPORT.md has about 2,000. Guards {q.guards:,.0f} ft besides the {q.bill['heater']['glass_guard_ft']} priced with the heater.")


if __name__ == "__main__": show(Count(json.loads(Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "out/v2/bill.json").read_text())))
