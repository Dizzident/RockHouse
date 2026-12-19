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
    assert P["heater_column"][0] == "soapstone" and P["heater_door_glass"][0] == "glass"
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
    """Four quadrant sofas round the hearth, 3 ft aisles on the axes, the doors' 4 ft clear of upholstery."""
    P = HT.PIT; assert P["gap"] >= 3.0 and P["r_front"] - max(HT.FORM["a0"], HT.FORM["b0"]) >= 3.0
    for mat, poly, z0, z1, bev in HT.sofa_parts():
        for x, y in poly: assert math.hypot(x - HT.C[0], y - HT.C[1]) >= P["r_front"] - .05 and math.hypot(x - HT.C[0], y - HT.C[1]) <= P["r_back"] + .05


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
    assert o["fuel_kg"] <= o["fuel_max_kg"] and o["path_m"] >= o["path_min_m"] and 5.5 <= o["kw_12h"] <= 8 and o["t_hot"] <= 80 and o["t_body"] < o["t_hot"]
    assert R["column_stone_only"]["capacity_g"] > R["column_stone_only"]["demand_g"] and R["stack"]["capacity_g"] > R["stack"]["demand_g"]
    assert R["yoke"]["stress_MPa"] < R["yoke"]["limit_MPa"] and R["bearing"]["hearth_pier_kPa"] < R["bearing"]["rock_kPa"] and R["basin"]["stress_MPa"] < R["basin"]["limit_MPa"]
    assert 12 < R["soapstone_t"] < 19


def test_blender_reads_the_heater_without_manifold():
    """Blender's Python imports rockhouse.heater: it must not need manifold3d at import time."""
    src = open(HT.__file__).read().split("def solids")[0]; assert "manifold3d" not in src.split('"""', 2)[-1]
