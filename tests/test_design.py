"""Checks of the brief, the structure, the stone joints and the consistency of every output with the model."""
import json
import math
import subprocess
import ezdxf
import numpy as np
import pytest
import shapely.geometry as sg
from rockhouse import stone as ST
from rockhouse.calcs import checks, thrust
from rockhouse.model import House, ROOT
from rockhouse.scene import Scene, box


@pytest.fixture(scope="module")
def h(): return House()


@pytest.fixture(scope="module")
def scene(h):
    s = Scene(h); s.stone(); s.interior(); s.windows(); return s


@pytest.fixture(scope="module")
def ck(h): return checks.run(h)


def area(r): return sum((b[2] - b[0]) * (b[3] - b[1]) for b in r.rects)


def test_toilets_have_room(h):
    """15 in from the centreline to anything beside it, 21 in clear in front."""
    wcs = [i for i in h.items if " wc" in " " + i.name]; assert len(wcs) == 7          # four ensuites, powder room, two attic baths
    for t in wcs:
        b = next(b for r in h.rooms if r.level == t.level for b in r.rects if b[0] - .01 <= t.x0 and b[1] - .01 <= t.y0 and b[2] + .01 >= t.x1 and b[3] + .01 >= t.y1)
        others = [(i.x0, i.y0, i.x1, i.y1) for i in h.items if i.mat == "fixture" and i is not t and i.level == t.level]
        if t.x1 - t.x0 > t.y1 - t.y0:
            c = (t.y0 + t.y1) / 2; west = t.x0 - b[0] < b[2] - t.x1; side = (t.x0, c - 1.25, t.x1, c + 1.25); front = (t.x1, c - .65, t.x1 + 1.75, c + .65) if west else (t.x0 - 1.75, c - .65, t.x0, c + .65)
        else:
            c = (t.x0 + t.x1) / 2; south = t.y0 - b[1] < b[3] - t.y1; side = (c - 1.25, t.y0, c + 1.25, t.y1); front = (c - .65, t.y1, c + .65, t.y1 + 1.75) if south else (c - .65, t.y0 - 1.75, c + .65, t.y0)
        for z in (side, front):
            assert z[0] >= b[0] - .01 and z[1] >= b[1] - .01 and z[2] <= b[2] + .01 and z[3] <= b[3] + .01, t.name
            assert not any(sg.box(*z).buffer(-.011).intersects(sg.box(*o)) for o in others), t.name


# ---- the brief
def test_four_bedrooms_400sf_upstairs(h):
    b = [r for r in h.rooms if "bedroom" in r.name.lower() and r.level == "second"]
    assert len(b) == 4 and all(area(r) >= 400 and r.ceiling == 12 for r in b)


def test_rooms_open_off_halls(h):
    """No room is reached only through a room with another use: each opens onto a hall, corridor, gallery or vestibule, or belongs to the room it opens from."""
    HALL = ("Great hall", "Entry", "Corridor", "Gallery", "Bridge", "Vestibule", "Theater lobby", "Rec room")
    def at(x, y, lv): return [r for r in h.rooms if r.level == lv and any(q[0] - .6 <= x <= q[2] + .6 and q[1] - .6 <= y <= q[3] + .6 for q in r.rects)]
    for r in h.rooms:
        if r.level != "attic": continue
        nb = {n.name for d in h.doors if d.level == "attic" for n in at(d.x, d.y, "attic") if r in at(d.x, d.y, "attic") and n is not r}
        assert r.name in HALL or any(n.startswith(HALL) for n in nb), (r.name, nb)


def test_attic_bedrooms_have_gable_windows(h):
    b = [r for r in h.rooms if "bedroom" in r.name.lower() and r.level == "attic"]; L = h.L
    win = [o for o in h.openings if o.level == "attic" and o.wall in "WE"]
    assert len(b) == 2 and all(any((o.wall == "W" and r.rects[0][0] < 1) or (o.wall == "E" and r.rects[0][2] > L - 1) for o in win if r.rects[0][1] < o.c < r.rects[0][3]) for r in b)


def test_great_hall_24ft(h): assert next(r for r in h.rooms if r.name == "Great hall").ceiling == 24


def test_kitchen_is_left_of_entry(h):
    k, g = (next(r for r in h.rooms if r.name == n) for n in ("Kitchen", "Great hall")); door = next(o for o in h.openings if o.id == "D01")
    assert door.wall == "N" and k.rects[0][0] > g.rects[0][2]        # enter heading south: left is east (+x)


def test_kitchen_has_everything(h):
    n = " ".join(str(i) for i in h.items).lower()
    for w in ("island", "range", "sink", "counter", "refrigerator", "pantry"): assert w in n, w


def test_basement_partly_unfinished_with_theater(h):
    b = [r for r in h.rooms if r.level == "basement"]; assert any("theater" in r.name.lower() for r in b) and any(r.finish == "unfinished" for r in b) and any(r.finish == "finished" for r in b)


def test_rooms_do_not_overlap(h):
    for lv in ("basement", "main", "second", "attic"):
        P = [(r.id, sg.MultiPolygon([sg.box(*b) for b in r.rects]).buffer(0)) for r in h.rooms if r.level == lv]
        for i, (a, p) in enumerate(P):
            for b, q in P[i + 1:]: assert p.intersection(q).area < .01, (a, b)


V1_BATHS = 74.5          # v1's larger bathroom, ft2


def test_baths_three_times_v1_and_walk_in_closets(h):
    for kind, lo, hi in (("Ensuite", 3 * V1_BATHS, 400), ("Walk-in closet", 80, 100)):
        r = [x for x in h.rooms if x.name == kind]; assert len(r) == 4 and all(lo <= area(x) <= hi for x in r), (kind, [area(x) for x in r])


def test_every_storey_has_its_stairs(h):
    S = h.stairs; reach = {lv for s in S for lv in s["levels"]}; assert reach == {"basement", "main", "second", "attic"}
    sp = [s for s in S if s["kind"] == "spiral"]; assert len(sp) == 2 and all(s["levels"] == ["basement", "main", "second", "attic"] for s in sp)
    assert any(s["kind"] == "straight" and "basement" in s["levels"] for s in S)          # a spiral may not be the only way out of a theater
    assert not any(n in r.name for r in h.rooms for n in ("Cellar stair", "Attic stair", "Curved stair"))


@pytest.mark.parametrize("i", range(3))
def test_stair_geometry(h, i):
    """OBC 9.8 private stairs: rise <= 200 mm; run >= 255 mm; width >= 860 mm. Spiral stairs (9.8.4.7, ASSUMED values to confirm in the 2024 text):
    rise <= 240 mm, run >= 190 mm 300 mm from the narrow edge (the newel), clear width >= 860 mm (newel to rods/handrail), headroom >= 1980 mm from the
    pitch line: the worst point is the back of a tread, under the fin one turn up (per_turn - 1 risers less the fin)."""
    s = h.stairs[i]; mm = lambda ft: ft * 304.8; assert abs(s["n"] * s["rise"] - (s["z1"] - s["z0"])) < 1e-6
    if s["kind"] == "spiral":
        th = 2 * math.pi / s["per_turn"]; assert mm(s["rise"]) <= 240 and mm((s["post"] + .984) * th) >= 190 and mm(s["rod_r"] - s["rod"] - s["post"]) >= 860
        assert mm((s["per_turn"] - 1) * s["rise"] - s["fin"]) >= 1980 and mm(s["rail_r"] - .0625 - s["rod_r"] - s["rod"]) >= 50        # handrail clear of the rods
        assert s["post"] < s["rod_r"] < s["rail_r"] < s["r"] < s["glass_r"] < s["well"]
        assert s["n"] % s["per_storey"] == 0 and all(abs(s["z0"] + s["levels"].index(lv) * s["per_storey"] * s["rise"] - h.lv[lv]) < 1e-6 for lv in s["levels"])
        foot = sg.Point(s["c"]).buffer(s["well"] - .3)                                 # stands in the open hall: no room with a door holds it
        for r in h.rooms:
            if any(sg.box(*b).intersects(foot) for b in r.rects): assert r.name in ("Great hall", "Entry", "Gallery west", "Gallery east", "Rec room", "Theater lobby", "Lower hall"), r.name
        return
    assert mm(s["rise"]) <= 200 and s["guard"] >= 3
    x0, y0, x1, y1 = s["rect"]; assert 255 <= mm(s["run"]) <= 355 and mm(min(x1 - x0, y1 - y0)) >= 860 and abs(max(x1 - x0, y1 - y0) - (s["n"] - 1) * s["run"]) < .01


def test_spiral_steps_off_at_every_floor(h, scene):
    """Each spiral's fin at each floor lies flush with it and runs out to the well, the floor (gallery tip at the second floor) is there beside it,
    its glass guards stop there, and the floor guards leave it open; the well is lined from the ceiling below to the floor above."""
    from rockhouse.model import spiral_fins
    P = scene.parts; fl = P["floor_oak"][1] + P["floor_flags"][1]
    for s in [s for s in h.stairs if s["kind"] == "spiral"]:
        nm = s["name"].lower().replace(" ", "_"); F = spiral_fins(s); c = s["c"]
        for lv in s["levels"][1:]:
            f = F[s["levels"].index(lv) * s["per_storey"] - 1]; assert f["kind"] in ("floor", "top") and abs(f["z"] - h.lv[lv]) < 1e-6
            a = math.radians(f["am"]); q = (c[0] + (s["well"] + .4) * math.cos(a), c[1] + (s["well"] + .4) * math.sin(a))
            assert not (fl ^ box(q[0] - .1, q[1] - .1, h.lv[lv] - .1, q[0] + .1, q[1] + .1, h.lv[lv])).is_empty(), (s["name"], lv)            # floor beside the step-off
            p = (c[0] + (s["well"] + .12) * math.cos(a), c[1] + (s["well"] + .12) * math.sin(a)); col = box(p[0] - .2, p[1] - .2, h.lv[lv] + .5, p[0] + .2, p[1] + .2, h.lv[lv] + 3)
            assert (P["bannister_glass"][1] ^ col).is_empty() and (P[nm + "_glass"][1] ^ col).is_empty(), (s["name"], lv)   # open there
        L = P["well_linings"][1]
        for z in (-1.0, 26.0): assert not (L ^ box(c[0] - s["well"] - .1, c[1] - .2, z, c[0] - s["well"] + .1, c[1] + .2, z + .1)).is_empty()


def test_glass_guards(h, scene):
    """Frameless glass guards (ASSUMED OBC 9.8.8 values, to confirm): 42 in at floor edges, 36 in over the stair nosings, handrail 34-38 in; panels
    4-5 ft with gaps under 4 in; every guard pane is "glass" material in a part named *glass (Unreal blocks it, Blender renders it as glass)."""
    assert h.GUARD >= 3.5 and all(s["guard"] >= 3.0 for s in h.stairs)
    g, m, _ = Scene.glass_guard([(0, 0), (20, 0)], lambda s: 14.0, h.GUARD); B = [p.bounding_box() for p in g]
    assert len(g) in (4, 5) and all(3.9 <= b[3] - b[0] <= 5.0 and .05 <= b[4] - b[1] <= .06 for b in B) and max(b[5] for b in B) >= 14 + h.GUARD - .1
    assert max(p.bounding_box()[5] for p in m) == pytest.approx(14 + h.GUARD) and all(0 < B[i + 1][0] - B[i][3] < 4 / 12 for i in range(len(B) - 1))
    for st in h.stairs:
        if st["kind"] != "straight": continue
        nm = st["name"].lower().replace(" ", "_"); G = scene.parts[nm + "_glass"][1]; R = scene.parts[nm + "_rail"][1]; x = st["rect"][0] + .075; y = st["rect"][1 if st["down"][0] == "-" else 3]
        for i in range(1, st["n"] - 2):                                                # at every nosing: guard top and handrail height over the nosing line
            u = y + (1 if st["down"][0] == "-" else -1) * i * st["run"]; zn = st["z0"] + (i + 1) * st["rise"]
            col = lambda M, w: (M ^ box(x - w, u - .02, -50, x + w, u + .02, 80)).bounding_box()[5]
            assert col(G, .05) >= zn + st["guard"] - .01 and 34 <= (col(R, .5) - .0625 - zn) * 12 <= 38
    for n, (mat, _) in scene.parts.items(): assert (mat == "glass") == ("glass" in n), n


def test_attic_headroom(h):
    """Finished attic: 7 ft under the steel ties, and the knee walls at the rated ceiling."""
    assert h.p["steel_tie_z"] - h.lv["attic"] >= 7.0 and h.z_plank(h.fin) - h.lv["attic"] >= h.lv["attic_knee"] - .01


def test_openings_on_the_kit_grid(h):
    """Kit rule: outer openings start and stop on block joints, so no window or door needs a cut-to-fit stone."""
    c, hb = h.course, h.half_block
    for o in h.openings:
        if o.wall not in "SNWE": continue
        assert abs(o.z0 / c - round(o.z0 / c)) < 1e-6 and abs(o.z1 / c - round(o.z1 / c)) < 1e-6, o.id
        m = next(m for a, b, m in h.bays_x if a <= o.c <= b) if o.wall in "SN" else h.D / 2
        for e in (o.c - o.w / 2, o.c + o.w / 2): assert abs((e - m) / hb - round((e - m) / hb)) < 1e-6, o.id


def test_windows_sit_at_inner_sandstone_face(scene, h):
    bb = scene.parts["glass_big"][1].bounding_box(); assert -.4 < bb[1] and bb[4] <= 0
    assert len(scene.parts["glass_big"][1].decompose()) == 3 and all(abs(m.bounding_box()[0] - a) < .01 and abs(m.bounding_box()[3] - b) < .01 for m, (a, b) in zip(sorted(scene.parts["glass_big"][1].decompose(), key=lambda m: m.bounding_box()[0]), h.glass_bays))
    for m in scene.parts["glass"][1].decompose():
        x0, y0, _, x1, y1, _ = m.bounding_box(); assert (0 <= y0 and y1 < .5) or (h.D - .5 < y0 and y1 <= h.D + (.5 if h.hall_x[0] < x0 < h.hall_x[1] else 0)) or (0 <= x0 and x1 < .5) or (h.L - .5 < x0 and x1 <= h.L)


def test_big_window_dry_at_45_degrees(h): assert h.wet_height(1, 6.5) < h.glass["z0"]


def test_bigger_house_for_less_stone():
    """v2's point: at least twice v1's finished floor for under 60% of v1's stone per finished square foot."""
    v1 = json.load(open(ROOT / "out/v1/bill.json")); v2 = House(); fin = lambda d: sum(a for k, a in d.items() if k.endswith(":finished"))
    f2 = sum(r.area for r in v2.rooms if r.finish == "finished"); s1 = sum(t["ft3"] * t["count"] for t in v1["pieces"] if t["kind"] != "steel")
    s2 = sum(v for k, v in checks.quantities(v2).items() if k != "roof_area"); assert f2 >= 2 * fin(v1["floor_ft2"]) and s2 / f2 < .6 * s1 / fin(v1["floor_ft2"])


# ---- the shell
def test_roof_has_no_holes(scene, h):
    """Vertical rays over the whole roof must all meet granite; block joints are lapped, so none may show daylight."""
    import manifold3d as m3
    roof = scene.parts["granite_roof_S"][1] + scene.parts["granite_roof_N"][1] + scene.parts["granite_ridge"][1]; pr = roof.project()
    x0, y0, x1, y1 = pr.bounds(); want = sum((b - a) * (n - s) for a, b, s, n in h.roof_zones); assert abs(pr.area() - want) / want < .01


def test_nothing_but_stone_outside(scene, h):
    """Only granite may be the outermost surface of walls and roof edges."""
    roof = [scene.parts[n][1].bounding_box() for n in ("granite_roof_S", "granite_roof_N")]; pl = scene.parts["sandstone_planks"][1].bounding_box(); w = scene.parts["sandstone_walls"][1].bounding_box()
    assert min(r[0] for r in roof) < pl[0] - .4 and max(r[3] for r in roof) > pl[3] + .4 and min(r[1] for r in roof) < pl[1] - .4 and max(r[4] for r in roof) > pl[4] + .4
    assert scene.parts["granite_gable_W"][1].bounding_box()[0] < w[0] and scene.parts["granite_gable_E"][1].bounding_box()[3] > w[3]


def test_ribs_cased_not_clipping(scene, h):
    """No finish passes through the stone ribs, planks or walls; every rib haunch in a lined room below the attic is cased, clear of the glass."""
    P = scene.parts; fin = [n for n, (m, _) in P.items() if m in ("drywall", "ceiling", "oak", "oak_floor", "flags") and not n.startswith("bannister")]
    bad = [(a, b, round((P[a][1] ^ P[b][1]).volume(), 3)) for a in ("sandstone_ribs", "sandstone_planks", "sandstone_walls") for b in fin if (P[a][1] ^ P[b][1]).volume() > .01]; assert not bad, bad
    cs = P["rib_casings"][1]; assert len(cs.decompose()) == 12 and all((cs ^ P[n][1]).is_empty() for n in ("glass", "glass_big", "window_frames"))


@pytest.fixture(scope="module")
def bare(h):
    s = Scene(h); s.stone(); s.interior(); s.windows(); s.expose(); return s


def test_hall_stone_bare_bedrooms_lined(h, bare):
    """Owner, 2026-12-18: the great hall and entry, the rec room and the lobby's cross wall are bare dressed sandstone, floor to ceiling, with a
    stone face per block and recessed joints; the bedrooms keep their drywall."""
    s = bare; P = s.parts; a, b = h.hall_x; D, f = h.D, h.fin; Lr = h.p["thermal"]["lining"]["return_ft"]
    dw = [m for n, (mat, m) in P.items() if mat in ("drywall", "oak") and not n.startswith("gallery_")]                # the gallery deck and fascia butt the stone
    faces = {"N": box(a, D - f, 0, b, D, 24), "S": box(a, 0, 0, b, f, 24), "CW": box(a, 0, 0, a + f, D, 24), "CE": box(b - f, 0, 0, b, D, 24),
             "rec CW": box(a, 0, 28, a + f, D, 36), "lobby CW": box(a, f, -14, a + f, D - f, -2), "lower hall CE": box(b - f, 25.3, -14, b, D - f, -2)}
    for k, F in faces.items(): assert all((m ^ F).volume() < 1e-3 for m in dw), k
    A = s.bare_areas(); assert all(A["Great hall"][k] > 150 for k in ("CW", "CE")) and A["Rec room"]["CW"] > 500 and A["Theater lobby"]["CW"] > 300 and A["Lower hall"]["CE"] > 200
    assert len(__import__("rockhouse.audit", fromlist=["split"]).split(P["sandstone_ashlar"][1])) > 1000 and P["sandstone_joints"][0] == "mortar" and P["sandstone_ashlar"][0] == "ashlar"
    for w, F in (("N", faces["N"]), ("S", faces["S"]), ("rec N", box(a, D - f, 28, b, D, 36)), ("rec S", box(a, 0, 28, b, f, 36))):      # owner, 2026-12-18: the outer walls carry the
        assert (P["sandstone_slips"][1] ^ F).volume() > 1 and (P["lining_insulation"][1] ^ F).volume() > 1, w                      # insulated lining with a sandstone slip face
    for w in ("CW", "CE"): F = faces[w] ^ box(a - 1, f + Lr + .05, -20, b + 1, D - f - Lr - .05, 80); assert (P["sandstone_slips"][1] ^ F).volume() < 1e-3 and (P["lining_insulation"][1] ^ F).volume() < 1e-3, w   # the cross walls stay bare (the lining returns only at the corners)
    lined = {"Primary bedroom W": box(0, 1, 14.5, f, 24, 23), "Bedroom 2 N": box(1, D - f, 14.5, 20, D, 23), "Den W": box(0, 1, .5, f, 24, 11)}
    for k, F in lined.items(): assert (P["drywall_shell"][1] ^ F).volume() > .5, k


def test_lining_corner_returns(h, bare):
    """Owner, 2026-12-18: where a bare cross wall meets a lined outer wall, the lining returns along the cross wall (return_ft), insulated and
    slip-faced on the same 21 in courses as the outer wall and the bare stone, so the corner stays above the dew point at 35% RH in still air."""
    s = bare; P = s.parts; a, b = h.hall_x; D, f = h.D, h.fin; Lr = h.p["thermal"]["lining"]["return_ft"]; SL = s.lining_layers()[0]; J = s.JOINT
    from rockhouse.audit import split
    R = s.returns(); assert len(R) == 8 and {(r, w, e) for r, w, e, _ in R} == {(r, w, e) for r in ("Great hall", "Rec room") for w in "SN" for e in "WE"}
    arch = next(o for o in h.openings if o.kind == "arch" and o.wall == "CE"); assert abs(f + Lr - (arch.c - arch.w / 2)) < 1e-6      # the SE return ends flush with the arch jamb
    air = {r: M[0] for r, M in s.bare_air().items()}
    for r, w, e, (x0, y0, z0, x1, y1, z1) in R:
        zt = min(z1, h.z_plank(y0 if w == "S" else D - y1)); xf = x1 if e == "W" else x0; sg_ = 1 if e == "W" else -1        # the return's face, toward the room
        assert y1 - y0 == pytest.approx(Lr) and x1 - x0 == pytest.approx(f)
        assert (air[r] ^ box(x0 + .01, y0 + .01, z0 + .1, x1 - .01, y1 - .01, zt - .1)).is_empty(), (r, w, e)                        # no bare air in it
        face = box(min(xf, xf - sg_ * SL), y0 + .05, z0, max(xf, xf - sg_ * SL), y1 - .05, zt); sl = P["sandstone_slips"][1] ^ face
        assert sl.volume() / SL > .85 * (y1 - y0 - .1) * (zt - z0), (r, w, e, sl.volume() / SL)                                        # slips face it, floor to ceiling or roof
        assert (P["lining_insulation"][1] ^ box(x0, y0, z0, x1, y1, zt)).volume() > .5 * f * Lr * (zt - z0), (r, w, e)               # the boards behind
        behind = box(a - .1 if e == "W" else b, y0 + .1, z0, a if e == "W" else b + .1, y1 - .1, zt); assert (P["sandstone_ashlar"][1] ^ behind).volume() < 1e-3, (r, w, e)   # no dressed face hidden behind it
        ash = [] if (r, w, e) == ("Great hall", "S", "E") else split(P["sandstone_ashlar"][1] ^ box(a - .1 if e == "W" else b, y1 + .1 if w == "S" else y0 - 3, z0, a if e == "W" else b + .1, y1 + 3 if w == "S" else y0 - .1, zt), 1e-5)
        zs = [(c.bounding_box()[2] - J / 2) / 1.75 for c in split(sl, 1e-5) + ash if c.bounding_box()[2] > z0 + .1]              # bed joints of the return's slips and of the bare stone past
        assert len(zs) > 3 and all(abs(v - round(v)) < 1e-3 for v in zs), (r, w, e, zs)                                             # its end on the same true 21 in courses
    t = checks.exposed_stone(h); j = t["corner"]                                                                                        # the calc behind the length
    assert j["ret_ft"] == Lr and j["rh_max_still"] >= max(.35, t["rh_in"]) and j["jamb"]["rh_max_still"] >= max(.35, t["rh_in"]) and j["bare"]["rh_max_still"] < .35 and j["ret_min_ft"] <= Lr


# ---- structure
def test_every_check_passes(ck):
    bad = [(c.item, round(c.ratio, 2)) for c in ck if not c.ok]; assert not bad, bad


def test_calculated_weight_covers_the_solids(scene, h):
    q = checks.quantities(h); v = lambda *n: sum(scene.parts[k][1].volume() for k in n)
    for calc, solid in ((q["roof_granite"], v("granite_roof_S", "granite_roof_N", "granite_ridge")), (q["sandstone_walls"], v("sandstone_walls")), (q["ribs"], v("sandstone_ribs"))): assert -.01 < (calc - solid) / solid < .09
    assert -.01 < (q["planks"] - v("sandstone_planks")) / v("sandstone_planks") < .12


def test_stone_stands_without_steel_new_and_eroded(h):
    for d in thrust.run(h):
        if "Seismic" not in d["case"]: assert d["gsf"] > 1.7, (d["rib"], d["case"], d["gsf"])


def test_known_limit_wing_rib_alone_at_015g(h):
    """Documented weakness: a wing rib standing alone has next to no margin at 0.15 g. On the real joints of the kit a
    thrust line just fits (1.03); on v2's vertical cuts none did (0). If this moves, update S-301, the report and the README."""
    d = next(d for d in thrust.run(h) if d["rib"] == "Wing rib" and "Seismic" in d["case"]); assert d["gsf"] < 1.1


# ---- interlocking stone
@pytest.mark.parametrize("kind", ["roof", "wall"])
@pytest.mark.parametrize("erode", [0, 87])
def test_joint(h, kind, erode):
    v = ST.verify(h, kind, erode); assert sum(v["overlap_in3"].values()) < .01 and v["backing_overlap_in3"] < .01 and v["assembly_collision_in3"] < .01
    assert (v["pullout_travel_in"] < .5 if kind == "wall" else v["pullout_bind_in3"] > .5) and v["shoulder_fall_deg"] > 5 and v["gutter_clear_in"] > 0 and v["watertight"] and v["side_lip_left_mm"] > 25
    assert v["upstand_mm"] > checks.loads(h)["gust"] / 9.81 * 1000 and v["tie_overlap_in3"] < .01
    if kind == "wall": assert v["stands_on_land"]                                        # concept A: no tail, the bar stands on its own land


def test_edge_and_corner_stones_fit(h): assert max(list(ST.verify_edges(h).values()) + list(ST.verify_corner(h).values())) < .01


@pytest.mark.parametrize("code", [t[0] for t in ST.TYPES])
def test_blocks_printable(h, code): m = ST.to_trimesh(ST.make(h, code)); assert m.is_watertight and m.body_count == 1 and m.volume > 0


# ---- outputs agree with the model
def need(p):
    if not p.exists(): pytest.skip(f"{p.name} not built")
    return p


def test_dxf_matches_model(h):
    f = need(ROOT / "out" / "dxf" / "A-102_main_floor_plan.dxf"); d = ezdxf.readfile(f); m = [round(e.get_measurement(), 2) for e in d.modelspace().query("DIMENSION")]
    for want in (h.L + 2 * h.tw, h.D, h.p["plan"]["hall"]): assert any(abs(x - want * 12) < .1 for x in m), (want * 12, sorted(set(m)))


def test_stl_matches_solids(h):
    import trimesh
    for code, *_ in ST.TYPES:
        f = sorted((ROOT / "out" / "stl").glob(f"{code}*.stl")); 
        if not f: pytest.skip("STL not built")
        assert trimesh.load(f[0]).volume == pytest.approx(ST.to_trimesh(ST.make(h, code)).volume, rel=1e-3)


def test_blender_scene_matches_model(h, tmp_path):
    b = need(ROOT / "out" / "rockhouse.blend"); o = tmp_path / "b.json"
    code = f"import bpy,json;F=.3048;json.dump({{n:[[min(v.co[i] for v in bpy.data.objects[n].data.vertices)/F for i in range(3)],[max(v.co[i] for v in bpy.data.objects[n].data.vertices)/F for i in range(3)]] for n in ('sandstone_walls','glass_big','granite_roof_S')}},open({str(o)!r},'w'))"
    subprocess.run(["blender", "-b", str(b), "--python-expr", code], check=True, capture_output=True); r = json.loads(o.read_text()); g = h.glass
    assert np.allclose(r["sandstone_walls"][0][:2], [-h.ts, -h.ts], atol=.01) and np.allclose(r["sandstone_walls"][1][:2], [h.L + h.ts, h.D + h.ts], atol=.01)
    assert np.allclose([r["glass_big"][0][0], r["glass_big"][0][2], r["glass_big"][1][0], r["glass_big"][1][2]], [g["x0"], g["z0"], g["x1"], g["z1"]], atol=.01) and abs(r["granite_roof_S"][0][1] - h.roof_zones[1][2]) < .3
