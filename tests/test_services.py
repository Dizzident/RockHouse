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
    assert hd["target"] < hd["tradeoff"] < hd["design"] < 1.1 * hd["tradeoff"] and hd["ach50_target"] < hd["ach50"]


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
    s = R["septic"]; assert s["Q"] <= s["limit"] and s["tank"] >= 2 * s["Q"]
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
