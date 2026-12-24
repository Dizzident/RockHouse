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
    for n in ("heater_column", "heater_firebox", "heater_core", "heater_rec_shell", "heater_yoke", "heater_basin", "heater_ring_beam", "heater_round_wall", "heater_round_arches", "heater_hearth_pier", "heater_table_base", "heater_table_top", "heater_landing_floor", "heater_oculus_ring"):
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
    kN = sum(p.m.volume() for p in st) * h.p["materials"]["granite"]["gamma"] * .3048 ** 3; assert CH.run(h)["weight_kN"]["stack"] == pytest.approx(kN, rel=.01)      # the calcs carry the stones that are really there, laps and all
    assert all(p.m.volume() * .0765 < 3.4 for p in st)                      # no stone of the stack heavier than the heaviest of the roof (t)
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
    """Owner 2026-12-20: the sofas 1 ft farther from the heater (about 12 -> 15 seats at 24 in); a 3 ft walk to each spiral well; the ring beam
    and the hall beams grew with the pit; the round wall under the ring beam (it replaced the piers) keeps out of the basement's furniture,
    doorways, stairs and partitions."""
    import shapely.geometry as sg
    P = HT.PIT; assert (P["r_front"], P["r_back"], P["r_rim"]) == (6.6, 9.6, 10.1) and HT.seats()["seats"] >= 15
    for s in [s for s in h.stairs if s["kind"] == "spiral"]: assert math.dist(s["c"], HT.C) - s["well"] - P["r_rim"] - P["curb_over"] >= 3.0 - 1e-6, s["name"]
    B = HT.BASIN; assert B["ring"][1] == P["r_rim"] and B["ring"][0] < HT.rm() < B["ring"][1] and B["ledge"][0] == B["ring"][1]
    wall = HT.ring_plan(h.lv["basement"] + 4.0)
    keep = [sg.box(i.x0, i.y0, i.x1, i.y1) for i in h.items if i.level == "basement" and not i.name.startswith("round room stool")] + [sg.Point(s["c"]).buffer(s["well"], 64) for s in h.stairs if s["kind"] == "spiral"]
    keep += [sg.box(d.x - 2.8, d.y - d.w / 2, d.x + 2.8, d.y + d.w / 2) if d.axis == "y" else sg.box(d.x - d.w / 2, d.y - 2.8, d.x + d.w / 2, d.y + 2.8) for d in h.doors if d.level == "basement"]
    for k in keep: assert wall.intersection(k).area < 1e-6, k.bounds
    mid = sg.Point(HT.C).buffer(HT.ROUND["r0"] + .25, 256)                                                      # partitions stop in the wall, about its middle (the scene cuts them to its face)
    for p in [p for p in h.partitions if p.level == "basement"]: assert mid.intersection(sg.box(p.x0, p.y0, p.x1, p.y1)).area < 1e-6, (p.x0, p.y0, p.x1, p.y1)
    for g in h.hall_lines: st = HT.beam_stops(g); assert st and math.hypot(g - HT.C[0], st[0] - HT.C[1]) < B["ledge"][1] and HT.under_ring(g, h.D / 2)
    R = CH.run(h); assert R["ring_beam"]["stress_MPa"] < R["ring_beam"]["limit_MPa"] and R["bearing"]["round_wall_kPa"] < R["bearing"]["rock_kPa"]
    assert min(c["upholstery_ft"] for c in R["clearances"].values()) >= 4.0


# ------------------------------------------------------------ the round room under the pit (owner 2026-12-20, concepts/walkway option D)
def test_the_round_wall_is_continuous_but_for_the_arches(scene):
    """One sandstone wall from the rock to the ring beam: cut at the floor it is a whole ring (the footing runs on under the arches as their
    thresholds); cut 3 ft up (under the niches) it is in exactly two pieces, broken only at the arches (90 and 180 deg); stone up to the beam over them."""
    import shapely.geometry as sg
    from rockhouse.audit import split
    from rockhouse.drawings.kitdraw import geom
    R = HT.ROUND; P = scene.parts; W = P["heater_round_wall"][1] + P["heater_round_arches"][1] + P["heater_round_joints"][1]
    b = W.bounding_box(); assert b[2] == pytest.approx(R["foot"], abs=.02) and b[5] == pytest.approx(R["top"], abs=.02) and R["top"] == HT.BASIN["ring_z"][0]
    ring = sg.Point(HT.C).buffer(R["r1"], 256).difference(sg.Point(HT.C).buffer(R["r0"], 256))
    g = geom(W.slice(R["floor"] - 1.0)); assert g.area > .97 * ring.area                                      # footing course: whole
    g = geom(W.slice(R["floor"] + 3.0)); parts = list(getattr(g.buffer(.05), "geoms", [g.buffer(.05)])); assert len(parts) == 2
    gaps = ring.difference(g.buffer(.05)); big = [q for q in getattr(gaps, "geoms", [gaps]) if q.area > 1.0]; assert len(big) == 2
    for q in big:
        c = q.centroid; a = math.degrees(math.atan2(c.y - HT.C[1], c.x - HT.C[0])) % 360; assert min(abs(a - x) for x in R["arches"]) < 1.0, a
    g = geom(W.slice(R["top"] - .1)); assert g.area > .97 * ring.area                                          # the head course and keystones: whole under the beam
    assert len(split(P["heater_round_arches"][1])) == 2 * R["n"]                                               # nine voussoirs an arch, each one stone


def test_each_arch_is_wide_and_high_enough(scene):
    """Each arch: 4 ft wide at the wall's middle (wider outside), at least 7 ft clear over its middle 3 ft, measured in the built stone."""
    import shapely.geometry as sg
    from rockhouse.drawings.kitdraw import geom
    R = HT.ROUND; W = scene.parts["heater_round_wall"][1] + scene.parts["heater_round_arches"][1]
    assert 2 * R["R"] >= 4.0 and R["spring"] + R["R"] - R["floor"] >= 7.0
    for a in R["arches"]:
        c, s_ = math.cos(math.radians(a)), math.sin(math.radians(a)); t = (-s_, c)
        for z in np.arange(R["floor"] + .1, R["floor"] + 7.0, .25):                                              # a 3 ft x 7 ft door through the wall, every 3 in up
            g = geom(W.slice(z)); r0, r1 = R["r0"] - .1, R["r1"] + .1; hw = 1.5
            door = sg.Polygon([(HT.C[0] + r * c + w * t[0], HT.C[1] + r * s_ + w * t[1]) for r, w in ((r0, -hw), (r1, -hw), (r1, hw), (r0, hw))])
            assert g.intersection(door).area < 1e-3, (a, z)
        g = geom(W.slice(R["floor"] + 1.0)); hw = R["R"] - .05; m = HT.rm()
        door = sg.Polygon([(HT.C[0] + m * c + w * t[0] + d * c, HT.C[1] + m * s_ + w * t[1] + d * s_) for d, w in ((-.02, -hw), (.02, -hw), (.02, hw), (-.02, hw))]); assert g.intersection(door).area < 1e-4, a


def test_the_arches_stand_in_stone_alone(h):
    """Heyman: a thrust line inside the ring with no sliding on any joint, balanced and with one half unloaded; geometric safety at least 2. The
    wall, the springers and the rock bear it; the shorter wall between the arches keeps the thrust in its kern."""
    R = CH.run(h); A, W = R["round_arches"], R["round_wall"]
    for k in ("balanced", "unbalanced"): assert A[k]["gsf"] >= 2.0 and A[k]["shear_ratio"] <= CH.MU + 1e-9, (k, A[k])
    assert W["min_course_MPa"] < W["limit_MPa"] and W["springer_MPa"] < W["limit_MPa"] and W["foot_kPa"] < R["bearing"]["rock_kPa"] and W["jamb_e_ft"] < W["jamb_kern_ft"]
    assert R["ring_beam"]["clear_ft"] == pytest.approx(2 * HT.ROUND["R"]) and R["ring_beam"]["stress_MPa"] < R["ring_beam"]["limit_MPa"]
    from rockhouse.calcs.checks import run as checks
    bad = [c for c in checks(h) if not c.ok and ("ound" in c.item or "ring beam" in c.item)]; assert not bad, bad


def test_the_round_room_is_reached_through_an_arch_from_a_hall(h):
    """0H5 is round (about 194 sq ft clear), reached through the west arch from the theater lobby (a hall) with a 3 ft path each side of the
    arch, and through the north arch from the lounge."""
    import shapely.geometry as sg
    from shapely.ops import unary_union
    from rockhouse.audit import CIRC
    r = next(r for r in h.rooms if r.id == "0H5"); assert r.name == "Tasting room" and 185 <= r.area <= 200 and abs(r.area - HT.round_room_area()) < 1
    def at(p): return next((q for q in h.rooms if q.level == "basement" and any(x0 - .01 <= p[0] <= x1 + .01 and y0 - .01 <= p[1] <= y1 + .01 for x0, y0, x1, y1 in q.rects)), None)
    seen = {}
    for a in HT.ROUND["arches"]:
        p_in, p_out = HT.arch_points(a); assert at(p_in) is r; seen[a] = at(p_out)
        for P in HT.arch_zone(a):                                                                                  # the 3 ft path each side: in its room's rectangles, clear of items
            Z = sg.Polygon(P); owner = at(Z.centroid.coords[0]); assert owner is not None
            assert unary_union([sg.box(*q) for q in owner.rects]).buffer(.05).contains(Z.buffer(-.4)) and max(Z.bounds[2] - Z.bounds[0], Z.bounds[3] - Z.bounds[1]) >= 4.0 - 1e-6   # the arch's width, 2.5 ft deep
            for i in [i for i in h.items if i.level == "basement"]: assert sg.box(i.x0, i.y0, i.x1, i.y1).intersection(Z).area < 1e-6, (a, i.name)
    assert seen[180.0] is not None and seen[180.0].name.startswith(CIRC), seen[180.0]
    assert seen[90.0] is not None and seen[90.0] is not r


def test_the_round_table_and_stools_leave_room(h):
    """The round table (about 10.8 ft) wraps the hearth pier; 3 ft from its edge to the wall all round; nine stools, none on an arch's axis, and
    3 ft clear between the stools either side of each arch; every stool inside the room."""
    T, R = HT.ROUND_TABLE, HT.ROUND; hp = HT.HEARTH_PIER
    assert 10.5 <= 2 * T["r"] <= 11.0 and math.hypot((hp[2] - hp[0]) / 2, (hp[3] - hp[1]) / 2) < T["r"] - 1.5 and R["r0"] - T["r"] >= 3.0 - 1e-9
    S = [i for i in h.items if i.name.startswith("round room stool")]; assert len(S) == 9
    ang = sorted(math.degrees(math.atan2((i.y0 + i.y1) / 2 - HT.C[1], (i.x0 + i.x1) / 2 - HT.C[0])) % 360 for i in S)
    for i in S:
        for x, y in ((i.x0, i.y0), (i.x1, i.y0), (i.x0, i.y1), (i.x1, i.y1)): assert math.hypot(x - HT.C[0], y - HT.C[1]) < R["r0"] - 1.0
    for a in R["arches"]:
        lo = max(b for b in ang + [x - 360 for x in ang] if b < a); hi = min(b for b in ang + [x + 360 for x in ang] if b > a)
        for b in (lo, hi):                                                                                          # the stool's near edge off the arch's axis, at the table's rim
            assert T["stool_r"] * math.sin(math.radians(abs(a - b))) - T["seat"] >= 1.5, (a, b)


def test_flue_stays_dry_and_draws_on_outdoor_air():
    """Review 2026-12-22 S7, S9: the lined flue is over the smoke's dew point to its top, fits the stone flue, and draws with its own air duct; the bare one is wet."""
    from rockhouse.calcs import heater as CH
    from rockhouse.model import House
    h = House(); f = CH.run(h)["flue"]
    assert f["t_wall"] > f["dew"] + h.p["mep"]["flue_liner"]["dew_margin"] and f["t_bare"] < f["dew"] and f["od_in"] < min(HT.STACK["flue"]) and f["draft"] > f["loss"] and f["start"] > 0


def test_column_flue_and_stack_stand_without_steel(h):
    """2026-12-23: the raked flue with the stack on its head keeps its line of force inside the stone, at rest and in the design earthquake; the old knee did not."""
    from rockhouse.calcs import heater as CH
    R = CH.run(h); assert max(R["flue_line"]["need"].values()) <= 1 and R["yoke"]["stress_MPa"] < R["yoke"]["limit_MPa"]
    assert CH.flue_line(R["weight_kN"], shell=(45.0, 30.0), yoke=56.0)[0] > 1.3                              # what the review found
    wood = HT.REC["a"] + HT.FLUE_BORDER; assert wood - HT.REC["a"] >= 4 / 12 - 1e-9
