"""Building services (owner, 2026-12-19): sizing (rockhouse.calcs.mep), layout (rockhouse.services), the scene parts and the audit's check j."""
import pytest
from rockhouse import services as SV
from rockhouse.calcs import mep as MEP
from rockhouse.model import House


@pytest.fixture(scope="module")
def h(): return House()


@pytest.fixture(scope="module")
def R(h): return MEP.run(h)


def test_room_loads_add_up_to_the_envelope(R):
    """The room split is by exposure; the total is the envelope calc's design load, and the design flow and the target sit round it."""
    hd = R["heat"]; assert hd["check"] == pytest.approx(hd["tradeoff"], rel=.02)
    assert hd["dry"] < hd["design"] < hd["fallback"] < hd["as_drawn"] and hd["ach50"] < hd["ach50_fallback"]


def test_air_leakage_follows_the_stack(h):
    """More air leaks in as it gets colder; the in and out flows balance; 1.5 ACH50 with no air barrier is far over the plant (review 2026-12-22, S3)."""
    from rockhouse.calcs.envelope import leakage
    a, b = leakage(h, .6, -30), leakage(h, .6, 0); assert a["kg_s"] > 1.5 * b["kg_s"] and h.lv["grade"] < a["z_n"] < h.z_plank(25) and a["suction"] > 20
    assert leakage(h, 1.5, -30)["ls"] == pytest.approx(2.5 * a["ls"], rel=.01) and a["ls"] > 1.5 * .6 / 20 * a["volume_m3"] / 3.6      # well over the ACH50 / 20 average


def test_bores_chill_each_other_for_the_whole_life(R, h):
    """Every other bore counts, those of the same column too (S1); the finite line source falls under the infinite one after decades."""
    import math
    g, P = R["gshp"], h.p["mep"]["ground"]; k, al = P["k"], P["k"] / P["rho_c"]; yr = 365 * 86400
    a10, a30 = (MEP.fls(k, al, P["depth"], P["top"], n * yr, 8.0) for n in (10, 30)); assert 0 < a10 < a30 < MEP.E1(64 / (4 * al * 30 * yr)) / (4 * math.pi * k)
    assert g["years"] >= 25 and g["dhw_a"] > 0 and g["t_fluid"] >= P["t_f_min"] - 1e-6 and g["tp"] > 3


def test_life_safety_air(R, h):
    """One module lost, the hood with its own air, radon under the house's pull, propane vapour, nothing buried under a pad (S6-S8, S10, S11)."""
    P = h.p["mep"]; assert R["outage"]["t_hold"] >= P["outage"]["t_min"] and P["outage"]["backup_kw"] <= R["outage"]["freed_kw"]
    assert R["hood"]["makeup"] >= R["hood"]["exhaust"] and R["hood"]["depress"] > P["hood"]["depress_max"]                       # without the make-up air it would be too much
    assert R["radon"]["fan"] > R["radon"]["house"] + P["radon"]["margin_pa"] > R["radon"]["passive"]
    assert R["propane"]["natural_design"] + R["propane"]["vaporizer"] >= R["propane"]["need_kg"] and not SV.pads_crossed() and P["co_alarms"] >= R["doas"]["beds"] + 4
    q = [r for r in SV.RUNS if r.get("serves") == "heater"]; assert len(q) == 2 and q[0]["pts"][-1] == q[1]["pts"][0] and q[0]["pts"][0][0] > h.L       # outdoors to the pedestal, unbroken
    S = SV.SLEEVES; assert not [(a["id"], b["id"]) for i, a in enumerate(S) for b in S[i + 1:] if all(a["box"][j] < b["box"][j + 3] and b["box"][j] < a["box"][j + 3] for j in range(3))]


def test_plant_sizes(R, h):
    g = R["gshp"]; P = h.p["mep"]
    assert g["cap_design"] >= R["heat"]["design"] / 1000 and g["modules"] == 2                                    # no heater counted
    assert g["n"] * g["depth"] >= g["L"] and g["n"] == len(g["bores"])
    assert R["doas"]["Q"] >= max(R["doas"]["Q_obc"], R["doas"]["Q_622"]) and R["cool"]["sup_dp"] >= P["doas"]["coil_min_dp"]
    assert R["cool"]["tf_min"] >= R["cool"]["dp_in"] + P["radiant"]["dew_margin"]


def test_every_zone_is_held(R, h):
    """Each zone: the floor (and the DOAS air in summer) carries it, or a concealed fan-coil takes the shortfall."""
    lim = h.p["mep"]["radiant"]["fc_min_w"]
    for z in R["zones"]:
        if z["fancoil_kw"]: assert z["fancoil_n"] * z["fancoil_size"] * 1000 >= max(z["need_h"], z["need_c"]), z["name"]
        else: assert z["need_h"] <= lim and z["need_c"] <= lim, z["name"]
    fit = {z["zone"] for z in R["fancoils"]}; assert fit <= set(SV.FANCOIL_SPOTS), fit - set(SV.FANCOIL_SPOTS)        # every fan-coil the calcs ask for has a place


def test_power_and_backup(R, h):
    el, b, gn, P = R["elec"], R["battery"], R["generator"], h.p["mep"]
    assert el["service"] >= el["amps"] * P["elec"]["growth"] and gn["kw"] >= gn["need"]
    k = P["battery"]["dod"] * P["battery"]["eta"] * P["battery"]["eol"]
    assert b["whole_nominal"] * k >= b["whole_usable"] and b["ess_nominal"] * k >= b["ess_usable"] and b["ess_nominal"] < b["whole_nominal"] / 5
    assert gn["tank_usg"] * 3.785 * P["generator"]["fill"] >= gn["lpd"] * gn["days"] * .99


def test_water_and_septic(R, h):
    s = R["septic"]; assert (s["Q"] <= s["limit"] or s["route"] == "ECA") and s["tank"] >= 2 * s["Q"]
    gal = [r for r in h.rooms if r.level != "basement" and r.finish == "finished"]; assert s["net_m2"] == pytest.approx(sum(r.area for r in gal) * .3048 ** 2)      # the galleries and the bridge are floor (S2)
    x = SV.SITE["bed"]["box"]; assert (x[2] - x[0]) * (x[3] - x[1]) * .3048 ** 2 >= s["fill"]
    assert R["well"]["ok"] and all(v >= 4 for v in R["stacks"].values()) and R["building_drain"] >= 4


def test_layout_rules(h):
    """No roof penetration; separations met; every chase in a finished room; sleeves only in stone walls; runs one axis a leg."""
    assert max(b[5] for r in SV.RUNS for b in SV.segments(r)) < h.z_plank(0) - .5
    assert all(d >= req for a, b, d, req in SV.separations(h)), [x for x in SV.separations(h) if x[2] < x[3]]
    for r in SV.RUNS:
        for a, b in zip(r["pts"], r["pts"][1:]): assert sum(abs(a[i] - b[i]) > 1e-9 for i in range(3)) == 1, (r["id"], a, b)
    for k, c in SV.CHASES.items():
        for z0, z1 in c["z"]:
            lv = next(l for l, z in (("attic", 28), ("second", 14), ("main", 0), ("basement", -14)) if z0 >= z - .1)
            r = next((r for r in h.rooms if r.level == lv and any(q[0] <= c["box"][0] and c["box"][2] <= q[2] and q[1] <= c["box"][1] and c["box"][3] <= q[3] for q in r.rects)), None)
            assert r is not None and r.finish == "finished" and r.name not in ("Great hall", "Entry", "Rec room"), (k, lv)


def test_services_in_the_scene_and_audit():
    """The scene carries the services; the audit's check j finds no error (stone only in sleeves, heater clear, bare stone clear, headroom, clashes)."""
    from rockhouse.audit import Audit
    A = Audit(); P = A.s.parts
    for n in ("services_plant", "services_ducts", "services_pipes", "services_chases", "services_slots", "site_equipment"): assert n in P, n
    assert P["services_ducts"][0] == "duct" and P["services_plant"][0] == "painted_steel"
    A.j_services(); E = [f for f in A.f if f.check == "j" and f.sev == "error"]; assert not E, [f.msg for f in E][:5]
    assert any("no roof penetration" in f.msg for f in A.f if f.check == "j")


def test_basement_floor_is_billed(h):
    """The 12 in stone of the basement floor (missing until 2026-12-23) is in the bill and has a price."""
    from rockhouse import bill
    from rockhouse.cost import price
    b = bill.rest(h); t = b["basement_floor_ft3"] * .0283168 * h.p["materials"]["sandstone"]["gamma"] / 9.81; assert 250 < t < 450, t
    x = price(dict(b, pieces=[], steel_ft3=0), "mid"); assert x["groups"]["stone: basement floor"]["sandstone slabs, 12 in, on the glass"] > 1e5
