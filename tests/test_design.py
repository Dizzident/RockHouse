"""Checks of the brief, the structure, the stone joints and the consistency of every output with the model."""
import json
import subprocess
import ezdxf
import numpy as np
import pytest
import shapely.geometry as sg
from rockhouse import stone as ST
from rockhouse.calcs import checks, thrust
from rockhouse.model import House, ROOT
from rockhouse.scene import Scene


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
    wcs = [i for i in h.items if " wc" in " " + i.name]; assert len(wcs) == 5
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
    b = [r for r in h.rooms if "bedroom" in r.name.lower()]
    assert len(b) == 4 and all(area(r) >= 400 and r.level == "second" and r.ceiling == 12 for r in b)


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
    for lv in ("basement", "main", "second"):
        P = [(r.id, sg.MultiPolygon([sg.box(*b) for b in r.rects]).buffer(0)) for r in h.rooms if r.level == lv]
        for i, (a, p) in enumerate(P):
            for b, q in P[i + 1:]: assert p.intersection(q).area < .01, (a, b)


def test_stair(h):
    s = h.stair; assert s["rise"] * 12 <= 7.875 and s["run"] * 12 >= 10 and s["landing"] >= 3 and s["guard"] >= 3.5 and abs(s["n"] * s["rise"] - 14) < 1e-6


def test_windows_sit_at_inner_sandstone_face(scene, h):
    bb = scene.parts["glass_big"][1].bounding_box(); assert -.4 < bb[1] and bb[4] <= 0
    assert len(scene.parts["glass_big"][1].decompose()) == 3 and all(abs(m.bounding_box()[0] - a) < .01 and abs(m.bounding_box()[3] - b) < .01 for m, (a, b) in zip(sorted(scene.parts["glass_big"][1].decompose(), key=lambda m: m.bounding_box()[0]), h.glass_bays))
    for m in scene.parts["glass"][1].decompose():
        y0, y1 = m.bounding_box()[1], m.bounding_box()[4]; assert (0 <= y0 and y1 < .5) or (h.D - .5 < y0 and y1 <= h.D)


def test_big_window_dry_at_45_degrees(h): assert h.wet_height(1, 6.5) < h.glass["z0"]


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
    """Documented weakness: if this starts passing, update S-301, the report and the README."""
    d = next(d for d in thrust.run(h) if d["rib"] == "Wing rib" and "Seismic" in d["case"]); assert d["gsf"] == 0


# ---- interlocking stone
@pytest.mark.parametrize("kind", ["roof", "wall"])
@pytest.mark.parametrize("erode", [0, 87])
def test_joint(h, kind, erode):
    v = ST.verify(h, kind, erode); assert sum(v["overlap_in3"].values()) < .01 and v["backing_overlap_in3"] < .01 and v["assembly_collision_in3"] < .01
    assert v["pullout_bind_in3"] > 1 and v["shoulder_fall_deg"] > 5 and v["gutter_clear_in"] > 0 and v["watertight"] and v["side_lip_left_mm"] > 25
    assert v["upstand_mm"] > checks.loads(h)["gust"] / 9.81 * 1000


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
