"""v4's price: v3's house, stone for stone, with a plainer inside and simpler equipment; v3's kitchen, honed stone in the main rooms and heated floors stay (owner, 2026-12-25).
Takes quant.py's quantities and v3's bill, puts the prices of kit/costs_v4.yaml in place of the lines it names, and prints the totals, every changed line with what changes, what a second house
would not pay again, what is not in the totals, and the roof of off-colour stone as an option.
python concepts/v3_house/price_v4.py [all]        all: also every line that stays as in v3"""
import sys
import yaml
from blocks import House, ROOT, F, M_
from quant import Quant, X3, XH
from rockhouse import cost as K
import plan as PL
V = yaml.safe_load((ROOT / "kit/costs_v4.yaml").read_text()); SC = ("low", "mid", "high"); F2 = F * F; PUBLISHED = 9977675      # v3's middle estimate as published
STONE = ("Great hall", "Foyer", "Kitchen", "Dining", "West hall"); TILE = ("Pantry", "Mudroom and laundry", "Powder", "Main bath", "Bath 2", "Bath 3", "Bath 4", "Bath 5")      # floors: honed stone as in v3, porcelain; the rest engineered oak
ONCE = ("programs and jigs", "trial mixes", "slabs loaded")      # lines a second house does not pay again


def at(e, s):
    """The price of an entry in a scenario; the middle one is the mean, as in rockhouse.cost."""
    a = e["v"]; return a if not isinstance(a, list) else dict(low=a[0], mid=sum(a) / 2, high=a[1])[s]


def marked(x, s, **over):
    """With general conditions, design and permits, contingency, one on the other."""
    for k, e in K.COST["markups"].items(): x *= 1 + at(over.get(k, e), s)
    return x


def areas(q):
    """ft2 of glass without the oak panels: the great hall's wall, the other windows, and the two attic windows in the gables, which quant.py cuts off at the eaves and so counts as nothing."""
    h = q.h; O = h.open; hall = sum((o[1] - o[0]) * M_ * (min(o[3], h.head) - o[2]) for o in O["S"][len(h.bays) // 2]); attic = sum((o[1] - o[0]) * M_ * (o[3] - o[2]) for i in (0, h.N - 1) for o in O["walls"][i] if o[2] > h.head - .01)
    return hall, q.glass - q.panel - hall, attic


def rows(q, s, old):
    """[(heading, v3's group, [(v3's lines it replaces, v4's line, dollars, what changes, entries of costs_v4.yaml behind it)])]"""
    I, A, W, P, O, B = (V[k] for k in ("inside", "air", "water", "power", "openings", "grounds")); v = lambda e: e.get("n", 1) * at(e, s); n = q.fixtures
    stone, tile = (sum(PL.area(r) for r in R) for R in (STONE, TILE)); oak = q.fin - stone - tile; lining = q.wall + q.roof * .8; studs = (q.wall + q.roof) * F2 + q.reveal; wardrobe = old["interior"]["wardrobes"] / at(X3["fitout"]["closet_ft"], s); hall, rest, attic = areas(q)
    one = lambda line, name, k, D, what, m=1: ([line], name, m * v(D[k]), what, [D[k]])
    return [("inside", "interior", [
        one("partitions", "inner walls", "partition_ft2", I, f"{q.partition:,.0f} ft2: painted drywall, not lime plaster; sound insulation stays", q.partition),
        (["studs and plaster"], "lining of the outer walls", lining * v(I["drywall_ft2"]) + studs * at(XH["fitout"]["studs_m2"], s), f"{lining:,.0f} ft2: painted drywall, not lime plaster; the same studs", [I["drywall_ft2"]]),
        one("ceilings", "ceilings", "ceiling_ft2", I, f"{q.upper * 2:,.0f} ft2: painted drywall between the beams, not lime plaster", q.upper * 2),
        (["floor finishes"], "floors", stone * at(XH["fitout"]["floor_ft2"], s) + tile * v(I["floor_tile_ft2"]) + oak * v(I["floor_oak_ft2"]), f"honed stone stays in the main rooms ({stone:.0f} ft2); porcelain in baths, laundry and pantry ({tile:.0f}); engineered oak elsewhere ({oak:,.0f}), not wide solid oak", [I["floor_tile_ft2"], I["floor_oak_ft2"]]),
        one("oak trim", "skirting, window boards, reveals", "trim_ft2", I, "painted, not oak; oak casings at the doors", q.fin), one("pantry", "pantry", "pantry", I, "open shelves and one counter, no cooler"), one("main bath", "main bath", "bath_primary", I, "large porcelain tile and a bought oak vanity, not stone slabs"),
        one("four baths", "four baths", "bath", I, "the same", 4), one("powder", "powder room", "powder", I, "the same"), one("wardrobes", "wardrobes", "closet_ft", I, f"{wardrobe:.0f} ft of open fitted system with oak faces, not a cabinetmaker's", wardrobe),
        one("laundry", "laundry and mudroom", "laundry_mud", I, "bought cupboards, bench and hooks; now with washer and dryer"), one("office", "office and library", "office", I, "shelves on standards and a bought desk"), one("loft", "loft", "loft", I, "low shelves and a bench")]),
      ("cooling and air", "services: heating", [
        one("DOAS", "fresh air", "erv", A, "an ordinary heat and moisture recovery unit; it brings fresh air and does not dry it"), one("concealed fan-coils", "cooling and drying", "air_handler", A, "one ducted air handler on the same heat pumps; it takes over the cooling from the floors, the three fan-coils and the drying"),
        (["ducts"], "ducts", v(A["ducts"]) + v(A["duct_openings"]), "bigger, for cool air to every room; four openings for the main duct through the inner stone walls", [A["ducts"], A["duct_openings"]]), one("floor slots", "registers", "registers", A, "ordinary ones, not slots in the floor"),
        one("controls", "thermostats", "controls", A, "zone thermostats and a humidistat, no dew-point control"), one("air barrier", "leak tests and sealing", "air_test", A, "the same; a test costs $300-450, the rest is closing leaks"), one("humidifier", "humidifier", "humidifier", A, "a bought steam unit"), one("intake", "air intake and radon outlet", "hoods", A, "steel hoods, not cut granite")]),
      ("water", "services: plumbing", [
        one("hot water", "hot water", "dhw", W, "two heat-pump water heaters, or one tank on the ground-source heat pumps"), one("rough-in", "pipes to the fixtures", "plumbing_fixture", W, "the same; plumbers publish about half of v3's price", n), one("fixtures", "taps, basins, tubs, toilets", "fixture", W, "good stock ones", n), one("trunk", "main pipes, gas, conduit", "trunk_m", W, "the same, built up pipe by pipe", q.services["trunk_m"]),
        one("water treatment", "water treatment", "treatment", W, "the same; published packages cost $3,000-12,000"), one("site trenches", "trenches to well, bed and tank", "site_trench", W, "the same, counted: about 120 m, part of it in rock"), (["sleeve"], "holes in stone and pipe chases", q.services["sleeves"] * v(W["sleeve"]) + q.services["chases"] * v(W["chase"]), "the same; cored holes, not sleeve stones made for them", [W["sleeve"], W["chase"]])]),
      ("power", "services: electrical", [one("service 200", "200 A service and panels", "elec_service", P, "the same, built up from its parts"), one("branch wiring", "wiring", "wiring_ft2", P, "the same; published $8-12/ft2 with the panel", q.fin), one("lighting", "lights", "lighting_ft2", P, "good stock lamps and dimmers", q.fin), one("network", "network and alarm", "network_ft2", P, "cables, access points, alarm; no built-in sound and picture", q.fin)]),
      ("windows and doors", "openings", [
        (["glazing", "laminated outer", ("stairs", "oak panels")], "windows", hall * at(K.COST["glazing_ft2"], s) + rest * v(O["glazing_ft2"]) + (hall + rest) * at(K.COST["glazing_hail_ft2"], s) + q.panel * at(XH["panel_ft2"], s), f"{rest:.0f} ft2 by a window maker, still triple glazed with the hail pane; the great hall's wall ({hall:.0f} ft2) and the oak panels as in v3", [O["glazing_ft2"]]),
        ([], "two attic windows", attic * (v(O["glazing_ft2"]) + at(K.COST["glazing_hail_ft2"], s) - v(I["drywall_ft2"]) - F2 * (at(XH["lining_m2"], s) + at(XH["fitout"]["studs_m2"], s))), f"{attic:.0f} ft2 that v3's count misses, less the lined wall it takes them for", [O["glazing_ft2"]]), one("exterior doors", "front door", "front_door", O, "a good maker's, oak-faced"), one("interior doors", "inner doors", "int_door", O, f"{q.int_doors} solid-core with oak faces, not made to measure", q.int_doors),
        one("side door", "side door", "side_door", O, "a bought one"), (["glazed doors"], "doors to the terrace", (q.glass_doors - O["terrace_door"]["n"]) * at(XH["glass_door"], s) + v(O["terrace_door"]), "two by the window maker; the great hall's as in v3", [O["terrace_door"]])]),
      ("grounds", "site", [(["site works"], "drive, yard, grading, planting, power line", sum(v(e) for e in B.values()), "counted item by item; gravel, meadow and native plants, no garden walls, watering or lamps", list(B.values()))])]


def house(q, s):
    """v4 in one scenario: its groups of lines, and the changed ones as (heading, name, v3's dollars, v4's, what changes, same thing at a better founded price, ASSUMED)."""
    G = {k: dict(d) for k, d in q.price(s, counted=True)["groups"].items() if k != "markups"}; T = []
    group = lambda g: next(k for k in G if k.startswith(g))
    for head, g, L in rows(q, s, G):
        for lines, name, x, what, E in L:
            was = 0.
            for a in lines:
                k, a = (group(a[0]), a[1]) if isinstance(a, tuple) else (group(g), a); hit = [l for l in G[k] if l.startswith(a)]; assert len(hit) == 1, (k, a, hit); was += G[k].pop(hit[0])
            G[group(g)]["v4: " + name] = x; T.append((head, name, was, x, what, all(e.get("same") for e in E), any(str(e["src"]).startswith("ASSUMED") for e in E)))
    return G, T


def roof(q, s):
    """Dollars saved on the raw blocks of slabs and ridge stones if they come from sound rejects."""
    S = K.STONES["stones"]; a, b = S["grey_granite"], S["grey_granite" + K.STONES["reject"]["suffix"]]; f = lambda x: at(dict(v=x), s); P = [p for p in q.P if p["name"] in ("slab", "ridge")]; vol = sum(p["count"] * p["ft3"] for p in P) * F ** 3; n = sum(p["count"] for p in P)
    return vol / f(a["yield"]) * f(a["price"]) - vol / f(b["yield"]) * f(b["price"]) * V["roof_rejects"]["price_factor"]["v"] - n * f(b["inspect"]), vol, n


def report(full=False):
    q = Quant(House()); m = lambda f: {s: f(s) for s in SC}; direct = lambda G: sum(sum(g.values()) for g in G.values()); mk = marked(1, "mid"); N, B, C, k = V["next_house"], V["beside"], K.COST["services"], q.services
    show = lambda n, t: print(f"  {n:58s}" + "".join(f"{t[s] / 1e6:8.2f}" for s in SC) + f"   ${t['mid']:,.0f} = ${t['mid'] / q.fin:,.0f}/ft2"); side = lambda n, x: print(f"  {n:58s}{x / 1e3:+7.0f}k")
    pub = m(lambda s: q.price(s)["total"]); cnt = m(lambda s: q.price(s, counted=True)["total"]); H = m(lambda s: house(q, s)); G = m(lambda s: H[s][0]); T = m(lambda s: H[s][1]); v4 = m(lambda s: marked(direct(G[s]), s))
    less = lambda which: m(lambda s: marked(sum(t[2] - t[3] for t in T[s] if which(t)), s)); same, site = less(lambda t: t[5]), less(lambda t: t[0] == "grounds"); fair = m(lambda s: cnt[s] - same[s] - site[s])

    print(f"{q.fin:,.0f} ft2 finished. Millions of dollars before HST, with general conditions, design and permits, contingency\n  {'':58s}" + "".join(f"{s:>8s}" for s in SC) + "   middle")
    show("v3 as published (inside at a flat rate)", pub); show("v3, its inside counted room by room", cnt); show("v4", v4)
    if round(pub["mid"]) != PUBLISHED: print(f"  NOTE: v3's published middle was ${PUBLISHED:,}")
    print(f"  From v3 counted to v4 ${(cnt['mid'] - v4['mid']) / 1e6:.2f}M: ${same['mid'] / 1e6:.2f}M is the same work at a better founded price and ${site['mid'] / 1e6:.2f}M the grounds counted, not allowed for; both would lower v3 too, to ${fair['mid'] / 1e6:.2f}M. Plainer: ${(fair['mid'] - v4['mid']) / 1e6:.2f}M")

    print(f"\nLine by line, thousands of dollars before the markups; 'change' is the middle's, with them (x{mk:.3f}). = the same work at a better founded price; A no published price for this very item\n    {'':44s}{'v3':>7s}{'v4':>7s}{'low':>7s}{'high':>7s}{'change':>8s}   what changes"); head = None
    for lo, x, hi in zip(*(T[s] for s in SC)):
        if x[0] != head: head = x[0]; print(f"  {head}: " + " -> ".join(f"{sum(t[i] for t in T['mid'] if t[0] == head) / 1e3:.0f}" for i in (2, 3)))
        print(f"   {'=' if x[5] else ' '}{'A' if x[6] else ' '} {x[1]:42s}" + "".join(f"{n / 1e3:7.1f}" for n in (x[2], x[3], lo[3], hi[3])) + f"{(x[3] - x[2]) * mk / 1e3:+8.0f}   {x[4]}")
    print("  the grounds, item by item, before the markups")
    for n, e in V["grounds"].items(): print(f"      {n:14s}{e['n']:6,.0f} x ${e['v'][0]:,.4g}-{e['v'][1]:,.4g} = {e['n'] * e['v'][0] / 1e3:.1f}-{e['n'] * e['v'][1] / 1e3:.1f}k   {e['unit']}")

    wide = sorted(((G["high"][g][l] - G["low"][g][l]) * mk / 1e3, l, g) for g in G["mid"] for l in G["mid"][g])[::-1]; say = lambda L: "; ".join(f"{l.removeprefix('v4: ')}{'' if l.startswith('v4') else ' [' + g.split('(')[-1].rstrip(')') + ']'} {x:,.0f}k" for x, l, g in L[:7])
    print(f"\nWidest prices, from low to high, with markups\n  the markups themselves: {direct(G['mid']) * (marked(1, 'high') - marked(1, 'low')) / 1e3:,.0f}k\n  of all lines: " + say(wide) + "\n  of the lines v4 changes: " + say([w for w in wide if w[1].startswith("v4")]))

    line = lambda s, w: sum(x for g in G[s].values() for l, x in g.items() if w in l); rest = m(lambda s: direct(G[s]) - sum(line(s, w) for w in ONCE)); print("\nSpent once: " + ", ".join(f"{w} {line('mid', w) / 1e3:.1f}k" for w in ONCE) + ", before the markups. A second house from the same drawings")
    show("without those", m(lambda s: marked(rest[s], s))); show("and design and permits at 3-5%, not 6-12%", m(lambda s: marked(rest[s], s, design_permits=N["design_permits"]))); show("and contingency at 7-13%, not 10-20%", m(lambda s: marked(rest[s], s, **N)))

    print("\nNot in the totals: what it would add to the middle, with markups"); stone, oak = at(XH["fitout"]["floor_ft2"], "mid"), at(V["inside"]["floor_oak_ft2"], "mid"); glass = at(K.COST["glazing_ft2"], "mid") + at(K.COST["glazing_hail_ft2"], "mid"); w = lambda key: at(B[key], "mid")
    side("well: drilling is dearer than v3 has it", k["well_m"] * (w("well_m") - at(C["well_m"], "mid")) * mk); side("septic: tanks, unit and bed are cheaper", (w("septic") - at(C["septic_unit"], "mid") - k["bed_fill_m2"] * at(C["bed_fill_m2"], "mid")) * mk); side("generator: cheaper", (w("generator") - at(X3["services"]["generator"], "mid")) * mk)
    side("air-to-water heat pumps, not ground-source and its bores", (w("air_source") - sum(x for g in G["mid"].values() for l, x in g.items() if l.startswith(("ground-source heat pumps", "bore field", "loop field", "hydronic plant")))) * mk)
    side("a line for the builder's own fee, 8-15%", v4["mid"] * w("builder_fee")); side("HST, 13%, before any rebate", v4["mid"] * .13); [side(n, w(e) * mk) for n, e in (("a dryer for damp weeks without cooling", "dehumidifier"), ("lightning protection", "lightning"), ("blinds", "blinds"))]
    side("stone, not oak, on the stair hall's floor", PL.area("Stair hall") * (stone - oak) * mk); side("in v3: the two attic windows its count misses", areas(q)[2] * (glass - F2 * at(XH["lining_m2"], "mid")) * mk)

    r = m(lambda s: roof(q, s)); print(f"\nOption, not in the totals: the roof's {r['mid'][2]:.0f} slabs and ridge stones ({r['mid'][1]:.0f} m3) from sound blocks refused for their colour, {-marked(r['mid'][0], 'mid') / 1e3:+.0f}k"); show("v4 with it", m(lambda s: marked(direct(G[s]) - r[s][0], s)))
    if full:
        print("\nEvery line of v4, middle, thousands of dollars before the markups")
        for g, L in G["mid"].items(): [print(f"  {g[:46]:46s}  {l:70s}{x / 1e3:8.1f}") for l, x in L.items() if x]


if __name__ == "__main__": report("all" in sys.argv[1:])
