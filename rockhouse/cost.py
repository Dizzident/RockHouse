"""Cost of a house from its bill of quantities (rockhouse.bill), in 2025 Canadian dollars, low and high.

  uv run python -m rockhouse.cost out/v1/bill.json [skin=basalt backing=dolostone]

Prices: kit/costs.yaml. Stones and what each slot needs: kit/stones.yaml. A swap re-runs the structural and
durability checks with the new stone; a stone that fails any check is reported and not priced as usable.

Cutting is priced in three lines. `sawing` is the area of every face. `through passes` charges each pass of the saw
through the whole piece beyond the six of a plain block, by the length of the run (`run_ft`): the profile of a bar, made once along a run of pieces.
`positioned faces` charges each face that stops inside the piece, where the tool is set on that piece alone. A bill
written before the kit does not say which faces are which: all its faces beyond six are priced as positioned."""
import copy
import json
import sys
from collections import defaultdict
import yaml
from .model import House, ROOT, FT

M3 = FT ** 3
COST = yaml.safe_load((ROOT / "kit/costs.yaml").read_text())
STONES = yaml.safe_load((ROOT / "kit/stones.yaml").read_text())
SC = {"low": 0, "mid": 0, "high": 1}


def mean(x):
    """Every [low, high] pair becomes [mid, mid]: the mid case."""
    if isinstance(x, dict): return {k: mean(v) for k, v in x.items()}
    if isinstance(x, list) and len(x) == 2 and all(isinstance(a, (int, float)) for a in x): return [(x[0] + x[1]) / 2] * 2
    return x


def slot_of(kind):
    for s, d in STONES["slots"].items():
        if kind in d["kinds"]: return s
    return None


def price(bill, scenario="low", choice=None, C=COST):
    """Breakdown {group: {line: $}} and totals for one scenario."""
    i = SC[scenario]; S = STONES
    if scenario == "mid": C, S = mean(C), mean(STONES)
    v = lambda e: e["v"][i] if isinstance(e["v"], list) else e["v"]
    choice = {s: d["default"] for s, d in STONES["slots"].items()} | (choice or {})
    sh = C["stone_handling"]; out = defaultdict(lambda: defaultdict(float)); stone_ft3 = defaultdict(float)
    for t in bill["pieces"]:
        if t["kind"] == "steel": continue
        s = slot_of(t["kind"]); key = choice.get(t["kind"], choice[s]); rk = key + (S["reject"]["colour"] if t.get("reject") == "colour" else S["reject"])["suffix"]; key = rk if t.get("reject") and rk in S["stones"] else key; st = S["stones"][key]; cls = st["class"]; n = t["count"]   # a kind may override its slot
        vol = t["ft3"] * M3 * n; area = t["ft2"] * FT ** 2 * n; tonnes_each = t["ft3"] * M3 * st["gamma"] / 9.81
        g = out[f"stone: {s} ({key})"]; stone_ft3[s] += t["ft3"] * n
        if "inspect" in st: g["inspection"] += n * st["inspect"][i]                      # reclaimed stone: every piece is sounded for cracks
        g["raw block"] += vol / st["yield"][i] * st["price"][i]
        g["freight"] += tonnes_each * n * v(sh["freight_t"])
        split = t.get("split_ft2", 0) * FT ** 2 * n; g["sawing"] += (area - split) * sh["sawn_m2"]["v"][cls][i]
        if split: g["splitting"] += split * sh["split_m2"]["v"][cls][i]
        g["through passes"] += max(t.get("passes", 6) - 6, 0) * n * t.get("run_ft", 3) / 3 * sh["pass"]["v"][cls][i]
        g["positioned faces"] += t.get("positioned", max(t["faces"] - 6, 0)) * n * sh["feature"]["v"][cls][i]
        if s == "skin": g["honed face"] += area * v(sh["exposed"]) * sh["finish_m2"]["v"][cls][i]
        hand = tonnes_each * 1000 <= sh["setting"].get("hand_kg", 0)                          # a strip one mason places by hand
        g["setting"] += n * sh["setting"]["crew_h"][i] * (sh["setting"]["h_hand"][i] if hand else sh["setting"]["h_piece"][i] + sh["setting"]["h_tonne"][i] * tonnes_each)
        g["programs and jigs"] += (0 if "shape_of" in t else 2 if t["chiral"] else 1) * v(sh["per_type"])
    if bill.get("lime_bed_m2"): out["stone: lime beds"]["wall and rib beds"] = bill["lime_bed_m2"] * v(C["lime_bed_m2"]); out["stone: lime beds"]["trial mixes, frost and healing tests"] = v(C["bedding_tests"])
    if bill.get("plate_bed_m2"): out["stone: lime beds"]["under the feet of the roof plates"] = bill["plate_bed_m2"] * v(C["lime_bed_m2"])
    if bill.get("footing_pad_m3"): out["stone: lime beds"]["levelling layer under the footings"] = bill["footing_pad_m3"] * v(C["footing_pad_m3"])
    stone_work = sum(sum(g.values()) for k, g in out.items())
    out["stone: temporary works"]["scaffold, cranes"] = stone_work * v(sh["temporary"])
    fl = bill.get("steel_floor_ft3", 0); out["steel"]["duplex 2205"] = (bill["steel_ft3"] - fl) * M3 * 7.8 * v(C["steel_t"])
    if fl: out["steel"]["galvanized floor steel"] = fl * M3 * 7.8 * v(C["steel_floor_t"])
    if bill.get("stair_extra_t"): out["steel"]["spiral stairs: deeper spokes and fin seats"] = bill["stair_extra_t"] * v(C["steel_t"])      # the spirals themselves are not priced yet (README, Known limits)
    if bill.get("stone_roof"): out["stone: temporary works"]["rolling support frame for the ribs"] = bill["stone_roof"]["frame"] * v(C["support_frame"]); out["steel"]["gable to floor ties"] = bill["stone_roof"]["gable_ties"] * v(C["gable_tie"])
    for k, f3 in bill.get("cg_ft3", {}).items(): out["insulation"][f"cellular glass, {k}"] = f3 * M3 * v(C["cellular_glass_m3"])
    if bill.get("basement_floor_ft3"): out["stone: basement floor"]["sandstone slabs, 12 in, on the glass"] = bill["basement_floor_ft3"] * M3 * v(C["basement_floor_m3"]); out["stone: basement floor"]["drained gravel under the glass"] = bill["basement_gravel_ft3"] * M3 * v(C["gravel_m3"])
    out["excavation"]["soil"] = bill["soil_ft3"] * M3 * v(C["excavation"]["soil_m3"]); out["excavation"]["rock"] = bill["rock_ft3"] * M3 * v(C["excavation"]["rock_m3"])
    fin = sum(a for k, a in bill["floor_ft2"].items() if k.endswith(":finished")); unf = sum(a for k, a in bill["floor_ft2"].items() if k.endswith(":unfinished"))
    out["interior"]["finished rooms"] = fin * v(C["interior"]["finished_ft2"]); out["interior"]["unfinished rooms"] = unf * v(C["interior"]["unfinished_ft2"])
    if bill.get("kitchen") and "kitchen" in C:
        b, c = bill["kitchen"], C["kitchen"]; out["interior"]["kitchen: uppers to the ceiling, ladder, hood, range slab, lights"] = b["upper_ft"] * v(c["upper_ft"]) + b["slab_ft2"] * v(c["slab_ft2"]) + v(c["ladder"]) + v(c["hood"]) + v(c["fittings"])
    if "services" in bill and "services" in C: services(out, bill["services"], C["services"], v, fin)
    else: out["interior"]["mechanical, electrical"] = fin * v(C["interior"]["mep_ft2"])
    if "outlet_drain_m" in bill: out["openings"]["laminated outer panes (hail)"] = bill["glazing_ft2"] * v(C["glazing_hail_ft2"]); out["site"]["perimeter and outlet drains"] = bill["outlet_drain_m"] * v(C["outlet_drain_m"])
    tall, side = bill.get("glazing_tall_ft2", bill["glazing_ft2"]), bill.get("side_doors", 0)      # what a maker's range does not give: the great hall's three tall windows, the front door (owner, 2026-12-25)
    out["openings"]["glazing"] = tall * v(C["glazing_ft2"]); out["openings"]["exterior doors"] = (bill["ext_doors"] - side) * v(C["ext_door"])
    if side: out["openings"]["windows from a maker's range"] = (bill["glazing_ft2"] - tall) * v(C["glazing_maker_ft2"]); out["openings"]["side doors, bought"] = side * v(C["side_door"])
    out["openings"]["interior doors"] = bill["int_doors"] * v(C["int_door"]); out["site"]["site works"] = v(C["site"])
    if "heater" in bill and "heater" in C:                                                     # the masonry heater (its stack is priced with the skin stone, its steel with the steel)
        b, c = bill["heater"], C["heater"]; g = out["heater"]
        g["soapstone column"] = b["soapstone_ft3"] * M3 * v(c["soapstone_m3"]); g["firebox, doors, channels"] = v(c["core"])
        g["sandstone: piers, basin, pit, core, flue shell, yoke"] = (b["sandstone_ft3"] + b["sandstone_pit_ft3"]) * M3 * v(c["sandstone_m3"])
        g["black granite: hearth, toes, oculus ring"] = b["black_granite_ft3"] * M3 * v(c["black_granite_m3"]); g["pit sofas"] = b["sofa_quadrants"] * v(c["sofas"])
        g["landing and oculus guards"] = b["glass_guard_ft"] * v(c["glass_guard_ft"]); g["roof stones trimmed round the stack"] = b["roof_trims"] * v(c["roof_trim"])
    if "fitout" in bill and "fitout" in C and "heater" in C:                                     # the basement wine room and bar (owner 2026-12-20, A-403)
        b, c, ch = bill["fitout"], C["fitout"], C["heater"]; g = out["basement bar and wine room"]
        g["soapstone: bar, back bar, sink, table"] = b["soapstone_ft3"] * M3 * v(ch["soapstone_m3"]) * v(c["soapstone_factor"])
        g["black granite: bar top and ends, shelves, plinth top"] = b["black_granite_ft3"] * M3 * v(ch["black_granite_m3"]); g["sandstone: vault frames"] = b["sandstone_ft3"] * M3 * v(ch["sandstone_m3"])
        g["wine vaults: glass doors, racking, LED"] = b["vault_ft"] * v(c["vault_ft"]); g[f"wine cooling ({b['cellar_units']} cellar units, condensing unit)"] = v(c["cooling"])
        g["bar equipment, onyx, lighting"] = v(c["bar_equipment"]); g[f"arcade ({b['arcade']}) and popcorn cart"] = b["arcade"] * v(c["arcade"]) + b["popcorn"] * v(c["popcorn"])
    direct = sum(sum(g.values()) for g in out.values()); tot = direct
    for k, e in C["markups"].items(): out["markups"][k] = tot * v(e); tot += out["markups"][k]
    types = sum(1 for t in bill["pieces"] if t["kind"] != "steel"); progs = sum(0 if "shape_of" in t else 2 if t["chiral"] else 1 for t in bill["pieces"] if t["kind"] != "steel")
    return dict(scenario=scenario, choice=choice, groups={k: dict(g) for k, g in out.items()}, direct=direct, total=tot, finished_ft2=fin,
                per_ft2=tot / fin, stone_ft3=dict(stone_ft3), stone_per_ft2=sum(stone_ft3.values()) / fin, types=types, programs=progs,
                pieces=sum(t["count"] for t in bill["pieces"] if t["kind"] != "steel"))


def battery(c, kwh, pcs_kw, v):
    """A listed ESS built on CATL-priced LFP cells: cells (USD, FX, duty), the listed system round them, the PCS, pad and install. $ by line."""
    cells = kwh * v(c["cells_usd_kwh"]) * v(c["usd_cad"]) * (1 + v(c["duty"]))
    return {"cells (CATL LFP, imported)": cells, "listed ESS: racks, BMS, thermal, enclosure": kwh * v(c["listed_kwh"]), "inverter / PCS": pcs_kw * v(c["pcs_kw"]),
            "pad, fire separation": v(c["pad_fire"]), "install, ESA permit": v(c["install"])}


def services(out, q, c, v, fin):
    """Itemized building services (rockhouse.bill.services x kit/costs.yaml services). Fit-out allowances are named as such."""
    m = out["services: heating, cooling, air"]; m["ground-source heat pumps"] = q["gshp_kw"] * v(c["gshp_kw"]); m[f"bore field ({q['bores']} bores, {q['bore_m']} m)"] = q["bore_m"] * v(c["bore_m"])
    m["loop field header and trenches"] = v(c["loop_field"]); m["hydronic plant"] = v(c["hydronic_plant"]); m["radiant floors (heat and cool)"] = q["radiant_m2"] * v(c["radiant_m2"])
    m["DOAS unit"] = v(c["doas"]); m["ducts, risers, branches"] = q["duct_m"] * v(c["duct_m"]); m["floor slots"] = q["slot_m"] * v(c["slot_m"])
    m[f"concealed fan-coils ({q['fancoils']})"] = q["fancoils"] * v(c["fancoil"]); m["controls"] = v(c["controls"])
    if "makeup_ls" in q:                                                                        # 2026-12-23: the review's services findings
        m["air barrier: joints pointed from outside, blower-door tests"] = q["air_barrier_m2"] * v(c["air_barrier_m2"]) + v(c["air_test"]); m[f"humidifier {q['humidifier_kg_h']} kg/h"] = v(c["humidifier"]); m["kitchen make-up air unit, interlocked"] = v(c["makeup_unit"])
        m["buffer tank's back-up element"] = v(c["backup_element"]); m["heater's outdoor air: damper, channel, lids"] = v(c["comb_air"]); m[f"flue liner, insulated ({q['liner_m']} m)"] = q["liner_m"] * v(c["liner_m"]); m["radon: membrane, collars, fan"] = q["radon_m2"] * v(c["radon_m2"]) + v(c["radon_fan"])
        m["intake and radon snorkels"] = v(c["snorkels"])
    p_ = out["services: plumbing, water, septic"]; p_["hot water"] = v(c["dhw"]); p_[f"rough-in ({q['fixtures']} fixtures)"] = q["fixtures"] * v(c["plumbing_fixture"])
    p_["fixtures (fit-out allowance)"] = q["fixtures"] * v(c["fixture_fitout"]); p_["trunk pipe, gas, conduit"] = q["trunk_m"] * v(c["trunk_m"])
    p_["well"] = q["well_m"] * v(c["well_m"]) + v(c["well_kit"]); p_["water treatment"] = v(c["treatment"]); p_["septic tanks and treatment unit"] = v(c["septic_unit"])
    if q.get("septic_eca"): p_["septic: ministry approval (ECA), studies"] = v(c["septic_eca"])
    p_["raised dispersal bed on rock"] = q["bed_fill_m2"] * v(c["bed_fill_m2"]); p_["site trenches in rock"] = v(c["site_trench"])
    p_[f"sleeve stones ({q['sleeves']}) and chases ({q['chases']})"] = q["sleeves"] * v(c["sleeve"]) + q["chases"] * v(c["chase"])
    e = out["services: electrical, power"]; e[f"service {q['service_a']} A, transfer, panels"] = v(c["elec_service"]); e["branch wiring"] = fin * v(c["wiring_ft2"])
    e["lighting (fit-out allowance)"] = fin * v(c["lighting_ft2"]); e["network, AV, security (fit-out allowance)"] = fin * v(c["low_voltage_ft2"])
    e[f"generator {q['gen_kw']} kW"] = v(c["generator"]); e[f"propane {q['propane_usg']} USWG"] = v(c["propane"])
    if "vaporizer_kg_h" in q: e[f"propane vaporizer {q['vaporizer_kg_h']} kg/h"] = v(c["vaporizer"]); e["carbon monoxide alarms, cabinet heater"] = v(c["co_cabinet"])
    for k, x in battery(c["battery"], q["ess_kwh"], q["pcs_kw"], v).items(): e[f"battery {q['ess_kwh']} kWh: {k}"] = x


def check_stone(choice, h=None):
    """Re-run every check with the chosen stones in place of granite (skin) and sandstone (backing). Returns failing checks."""
    from .calcs.checks import run
    h = h or House(); p = copy.deepcopy(h.p); S = STONES["stones"]; bad = []
    for slot, key in (("skin", "granite"), ("backing", "sandstone")):
        st = S[choice.get(slot, STONES["slots"][slot]["default"])]
        if st["freeze"] not in STONES["freeze_ok"][slot]: bad.append(f"{slot}: freeze-thaw class {st['freeze']} not allowed")
        p["materials"][key].update({k: st[k] for k in ("gamma", "fc", "mor", "E", "alpha")})
        if slot == "skin": p["weathering"]["design"] = st["weather"]; p["weathering"]["upper"] = st["weather"] * 25 / 8.7
    return bad + [f"{c.group}: {c.item} ({c.ratio:.2f})" for c in run(House(p=p)) if not c.ok]


def swing(bill, choice=None):
    """How far the total moves when one cost group alone goes from low to high, everything else at low."""
    base = price(bill, "low", choice)["total"]; res = {}
    for key in [k for k in COST if k not in ("usd_cad", "markups")] + ["markups"]:
        C = copy.deepcopy(COST)
        def hi(e):
            if isinstance(e, dict):
                if "v" in e:
                    vv = e["v"]; e["v"] = [vv[1], vv[1]] if isinstance(vv, list) else {k: [x[1], x[1]] for k, x in vv.items()} if isinstance(vv, dict) else vv
                for k, x in e.items():
                    if k == "setting": e[k] = {a: [b[1], b[1]] if isinstance(b, list) else b for a, b in x.items()}
                    elif isinstance(x, dict): hi(x)
        hi(C[key]) if isinstance(C[key], dict) else None
        res[key] = price(bill, "low", choice, C)["total"] - base
    return dict(sorted(res.items(), key=lambda kv: -kv[1]))


def show(r):
    print(f"\n== {r['scenario']}: ${r['total'] / 1e6:.1f}M total, ${r['per_ft2']:,.0f}/ft2 finished ({r['finished_ft2']:,.0f} ft2), "
          f"{r['stone_per_ft2']:.1f} ft3 stone/ft2, {r['pieces']} pieces, {r['types']} types, {r['programs']} programs")
    for k, g in r["groups"].items(): print(f"  {k:42s} ${sum(g.values()) / 1e6:6.2f}M  " + ", ".join(f"{a} {b / 1e6:.2f}" for a, b in g.items()))


if __name__ == "__main__":
    a = sys.argv[1:]; bill = json.loads((ROOT / (a[0] if a else "out/v1/bill.json")).read_text()); choice = dict(x.split("=") for x in a[1:])
    for s in SC: show(price(bill, s, choice))
    print("\nOne group from low to high, the rest low ($M):", {k: round(x / 1e6, 2) for k, x in swing(bill, choice).items()})
    if choice: print("Checks that fail with this stone:", check_stone(choice) or "none")
