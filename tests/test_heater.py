"""The masonry heater in the great hall (rockhouse.heater): the owner's choice of 2026-12-19 (S1, twisting flutes), built into the house."""
import math
import numpy as np
import pytest
from rockhouse import heater as HT
from rockhouse.calcs import heater as CH
from rockhouse.model import House
from rockhouse.scene import Scene, box


@pytest.fixture(scope="module")
def h(): return House()


@pytest.fixture(scope="module")
def scene(h):
    s = Scene(h); s.stone(); s.interior(); s.windows(); return s


def test_the_form_as_rendered():
    """Kept from round 5: soapstone, 24 flutes 0.6 in deep, 7 deg a foot, smooth below 4.25 ft, 1 ft courses; the collar shallow and flat."""
    assert HT.FLUTES == dict(n=24, depth=.05, stop=4.25) and HT.TWIST == 7.0 and HT.COURSE == 1.0
    assert HT.COLLAR["rise"] + HT.COLLAR["nose"] <= .8 and HT.COLLAR["R"] + HT.COLLAR["nose"] <= 2.3            # 9 in deep, 4.5 ft across: no bottle neck
    assert HT.ZT + HT.COLLAR["rise"] + HT.COLLAR["nose"] == pytest.approx(HT.CEIL)
    A = HT.Column(nth=120, dz=.12).tool_angle(); assert max(A.values()) < 90                                    # every face machinable from its block's axis


def test_heater_parts_in_the_scene(scene):
    P = scene.parts
    for n in ("heater_column", "heater_firebox", "heater_core", "heater_rec_shell", "heater_yoke", "heater_basin", "heater_ring_beam", "heater_piers", "heater_hearth_pier", "heater_landing_floor", "heater_oculus_ring"):
        assert n in P and P[n][1].volume() > .5, n
    assert P["heater_column"][0] == "soapstone" and P["heater_door_glass"][0] == "glass" and P["heater_riser"][0] == "firebrick"
    g = P["heater_door_glass"][1].bounding_box(); assert g[3] - g[0] > 4.0 and g[4] - g[1] > 4.0                    # glass E and W as well as N and S
    b = P["heater_column"][1].bounding_box(); assert b[2] == pytest.approx(HT.FL, abs=.01) and b[5] == pytest.approx(HT.CEIL, abs=.01)


def test_the_bridge_never_touches_the_column(scene):
    col = scene.parts["heater_column"][1]
    for n in ("heater_landing_deck", "heater_landing_floor", "heater_oculus_ring", "floor_oak", "gallery_deck_under", "gallery_fascia"):
        if n in scene.parts: assert (scene.parts[n][1] ^ col).volume() < 1e-6, n
    for z in (12.0, 13.9):                                                         # 1 ft clear at the deck, all round
        s = col.slice(z).to_polygons(); r = max(math.hypot(x - HT.C[0], y - HT.C[1]) for p in s for x, y in p); assert HT.LANDING["well"] - r >= 1.0


def test_no_finish_or_floor_in_the_heater(scene):
    """The pit, the ceiling's shadow gap, the attic floor's opening: nothing else passes through the heater's stone."""
    from rockhouse.scene import union
    H = union([m for n, (mat, m) in scene.parts.items() if n.startswith("heater_") and mat in ("soapstone", "sandstone", "ashlar", "firebrick")]); hb = H.bounding_box()
    ov = lambda b: all(b[i] < hb[i + 3] and hb[i] < b[i + 3] for i in range(3))
    bad = [(n, round((m ^ H).volume(), 3)) for n, (mat, m) in scene.parts.items() if not n.startswith("heater_") and ov(m.bounding_box()) and (m ^ H).volume() > 2e-3]
    assert not bad, bad


def test_guards_round_the_oculus_and_the_landing(h):
    G = h.floor_guards["second"]; L = HT.LANDING
    near = lambda r: [p for g in G for p in g if abs(math.hypot(p[0] - HT.C[0], p[1] - HT.C[1]) - r) < .3]
    assert len(near(L["guard"])) > 60 and len(near(L["r"] - .2)) > 30 and h.GUARD >= 3.5


def test_pit_layout():
    """Four quadrant sofas round the hearth, 3 ft aisles on the axes, a light looking down each aisle."""
    P = HT.PIT; assert P["gap"] >= 3.0 and P["r_front"] - max(HT.FORM["a0"], HT.FORM["b0"]) >= 3.0
    for mat, poly, z0, z1, bev in HT.sofa_parts():
        for x, y in poly: assert math.hypot(x - HT.C[0], y - HT.C[1]) >= P["r_front"] - .05 and math.hypot(x - HT.C[0], y - HT.C[1]) <= P["r_back"] + .05
    assert {math.degrees(math.atan2(n[1], n[0])) % 360 for n in HT.FACES.values()} == set(map(float, HT.GAPS))


def test_four_lights():
    """Owner 2026-12-20: the fire seen from all four sides, the lights as wide as the code and the stone allow."""
    O = HT.openings(); assert len(O) == 4 and {o["face"] for o in O} == {"N", "S", "E", "W"}
    for o in O:
        assert o["glass_hw"] * 2 >= 2.2 and o["z"][1] - o["z"][0] >= 2.0                                           # was 1.4 x 1.5 ft, N and S only
        assert o["hw"] < HT.FB["w"] / 2 and o["hw"] < HT.FB["d"] / 2                                               # each light inside the firebox's width: the posts stand clear
        assert np.isclose(HT.JOINTS, o["z"][0]).any() and np.isclose(HT.JOINTS, o["z"][1]).any()                    # sill and head on bed joints: posts and a lintel course
    assert set(HT.DOORS) <= set(HT.FACES) and len(HT.DOORS) >= 1
    assert HT.FORM["a0"] == HT.FORM["b0"]                                                                          # a soft square: the same light every way


def test_hearth_and_clearances():
    """The hearth in front of and beside every light, the 48 in zone in front of the glass and 36 in from it in any direction."""
    import shapely.geometry as sg
    x = HT.hearth_ext(); assert x["front_mm"] >= 575 and x["side_mm"] >= 300 and x["obc_front_mm"] == 575          # 400 mm + 175 mm: the fire chamber floor 21 in above the hearth
    ring = sg.Point(HT.C).buffer(HT.PIT["hearth_r"], 256); S = CH.sofas()
    for f in HT.FACES:
        assert ring.contains(sg.box(*HT.hearth_need(f))), f
        assert sg.box(*HT.view_zone(f)).intersection(S).area < 1e-6, f
        assert sg.LineString(HT.glass_line(f)).distance(S) >= HT.CODE["any"], f
    c = CH.clearances()
    for f, r in c.items(): assert r["front_ft"] >= r["front_req_ft"] and r["side_ft"] >= r["side_req_ft"] and r["covered"] and r["zone_clear"] and r["upholstery_ft"] >= 3.0


def test_the_lights_in_the_skin():
    """The fluted skin has a hole for each light and its head joints fall in the openings beside them, on the posts over them."""
    cl = HT.Column(nth=120, dz=.12); P = cl.sk.P(); X, Y = P[..., 0] - HT.C[0], P[..., 1] - HT.C[1]
    for f, (nx, ny) in HT.FACES.items(): assert (cl.cut & (X * nx + Y * ny > 1.5)).sum() > 20, f
    zb, zt = HT.FB["zf"] + HT.FB["dz"], HT.FB["zf"] + HT.FB["dz"] + HT.FB["door"][1]
    i = int(np.argmin(np.abs(cl.Z - (zb + zt) / 2))); j = int(np.argmin(np.abs(cl.Z - (zt + .5)))); assert cl.splits(i)[0] == 0.0 and cl.splits(j)[0] == .125


def test_the_pool_table_moved_and_the_chandelier_came_down(h):
    pt = next(i for i in h.items if i.name == "pool table" and i.level == "attic")
    R = HT.REC; cue = (pt.x0 - 4.5, pt.y0 - 4.5, pt.x1 + 4.5, pt.y1 + 4.5); sh = (HT.C[0] - R["a"], HT.C[1] - R["a"], HT.C[0] + R["a"], R["ridge_y"] + R["a"])   # 4.5 ft cue room clear of the flue
    assert not (cue[0] < sh[2] and sh[0] < cue[2] and cue[1] < sh[3] and sh[1] < cue[3])
    assert not any(i.name.startswith(("sofa", "coffee table", "rug")) and i.level == "main" and 38 < i.x0 < 74 and i.y1 < 30 for i in h.items)
    src = open(__import__("pathlib").Path(__file__).parents[1] / "blender" / "build_scene.py").read(); assert "chandelier: rings" not in src


def test_stack_is_stone_and_clears_the_ridge(h):
    from rockhouse.pieces import Shell
    S = Shell(h); st = [p for p in S.P if p.part == "granite_stack"]; assert st and all(p.mat == "granite" for p in st)
    assert S.stack_top >= h.ridge_top + 3.0 - 1e-6 and S.trimmed > 0
    assert not any(p.kind == "steel" and (p.m ^ q.m).volume() > 1e-4 for p in S.P for q in st if p.kind == "steel")


def test_heater_calcs(h):
    R = CH.run(h); o = R["output"]
    assert o["fuel_kg"] <= o["fuel_max_kg"] and o["eta"] >= CH.ETA and o["t_flue"] >= CH.T_MIN and 5.5 <= o["kw_12h"] <= 8 and o["t_hot"] <= 80 and o["t_body"] < o["t_hot"]
    assert R["column_stone_only"]["capacity_g"] > R["column_stone_only"]["demand_g"] and R["stack"]["capacity_g"] > R["stack"]["demand_g"]
    assert R["yoke"]["stress_MPa"] < R["yoke"]["limit_MPa"] and R["bearing"]["hearth_pier_kPa"] < R["bearing"]["rock_kPa"] and R["basin"]["stress_MPa"] < R["basin"]["limit_MPa"]
    assert R["posts"]["stress_MPa"] < R["posts"]["limit_MPa"] and R["posts"]["rocking_g"] > R["posts"]["demand_g"]
    assert R["lintel"]["arching_MPa"] < R["lintel"]["limit_MPa"] and R["lintel"]["stress_MPa"] < R["lintel"]["short_MPa"]
    assert R["air"]["duct_m2"] >= R["air"]["min_m2"] and 12 < R["soapstone_t"] < 19


def test_blender_reads_the_heater_without_manifold():
    """Blender's Python imports rockhouse.heater: it must not need manifold3d at import time."""
    src = open(HT.__file__).read().split("def solids")[0]; assert "manifold3d" not in src.split('"""', 2)[-1]


def test_the_pit_grew_for_more_seats(h):
    """Owner 2026-12-20: the sofas 1 ft farther from the heater (about 12 -> 15 seats at 24 in); a 3 ft walk to each spiral well; the ring beam,
    its piers and the hall beams grew with the pit, and the piers keep out of the basement's furniture, doorways and stairs."""
    import shapely.geometry as sg
    P = HT.PIT; assert (P["r_front"], P["r_back"], P["r_rim"]) == (6.6, 9.6, 10.1) and HT.seats()["seats"] >= 15
    for s in [s for s in h.stairs if s["kind"] == "spiral"]: assert math.dist(s["c"], HT.C) - s["well"] - P["r_rim"] - P["curb_over"] >= 3.0 - 1e-6, s["name"]
    B = HT.BASIN; assert B["ring"][1] == P["r_rim"] and B["ring"][0] < HT.PIERS["r"] < B["ring"][1] and B["ledge"][0] == B["ring"][1]
    A = sorted(HT.PIERS["angles"]); assert max((b - a) % 360 for a, b in zip(A, A[1:] + A[:1])) <= 60
    keep = [sg.box(i.x0, i.y0, i.x1, i.y1) for i in h.items if i.level == "basement"] + [sg.Point(s["c"]).buffer(s["well"], 64) for s in h.stairs if s["kind"] == "spiral"]
    keep += [sg.box(d.x - 2.8, d.y - d.w / 2, d.x + 2.8, d.y + d.w / 2) if d.axis == "y" else sg.box(d.x - d.w / 2, d.y - 2.8, d.x + d.w / 2, d.y + 2.8) for d in h.doors if d.level == "basement"]
    keep += [sg.box(p.x0, p.y0, p.x1, p.y1) for p in h.partitions if p.level == "basement"]
    for q in HT.piers(): assert all(sg.box(*q).distance(k) > 0 for k in keep), q
    for g in h.hall_lines: st = HT.beam_stops(g); assert st and math.hypot(g - HT.C[0], st[0] - HT.C[1]) < B["ledge"][1] and HT.under_ring(g, h.D / 2)
    R = CH.run(h); assert R["ring_beam"]["stress_MPa"] < R["ring_beam"]["limit_MPa"] and R["bearing"]["ring_pier_kPa"] < R["bearing"]["rock_kPa"]
    assert min(c["upholstery_ft"] for c in R["clearances"].values()) >= 4.0
