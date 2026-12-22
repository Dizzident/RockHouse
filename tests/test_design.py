"""Checks of the brief, the structure, the stone joints and the consistency of every output with the model."""
import json
import math
import subprocess
import ezdxf
import numpy as np
import pytest
import shapely.geometry as sg
from manifold3d import Manifold
from rockhouse import stone as ST
from rockhouse.calcs import checks, thrust
from rockhouse.calcs.envelope import envelope, tradeoff
from rockhouse.model import House, ROOT
from rockhouse.scene import Scene, box
from rockhouse.audit import split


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


def test_attic_showers_built_in(h, scene):
    """Owner, 2026-12-20: the attic showers stood free in the room ("looks very bad"; "built into the wall"). Each now has granite-lined walls on
    three sides, right at the edges of its tray (wall to wall between the rib leaves, the back wall across the north end), lined to one datum that
    meets the roof planks at the back and the rib soffit at the front, with the lining and its backing nowhere in stone."""
    P = scene.parts; W = P["attic_shower_lining"][1] + P["attic_shower_backing"][1]; A = h.lv["attic"]; e = .03
    solid = lambda x, y, z: not (W ^ box(x - .01, y - .01, z - .01, x + .01, y + .01, z + .01)).is_empty()
    S = [i for i in h.items if i.name.startswith("attic shower")]; assert len(S) == 2
    for i in S:
        b = next(b for b in h.attic_baths if b["name"] == i.name); T = b["top"]; xl, xr = b["leaves"]
        for z in (A + .5, A + 2.5, A + 6.0, A + T - .1):
            for f in (.1, .3, .5, .7, .9):
                y = i.y0 + f * (i.y1 - i.y0); x = i.x0 + f * (i.x1 - i.x0) * .6 + (i.x1 - i.x0) * (.4 if b["east"] else 0)   # the back wall clear of its niche
                assert solid(i.x0 - e, y, z) and solid(i.x1 + e, y, z) and solid(x, i.y1 + e, z), (i.name, x, y, z)      # walls W, E and N at the tray's edges
                assert not (solid(i.x0 + e, y, z) or solid(i.x1 - e, y, z) or solid(x, i.y1 - e, z)), (i.name, x, y, z)
        assert xl < i.x0 < xl + .2 and xr - .2 < i.x1 < xr and i.x1 - i.x0 > 5.5 and i.y1 - i.y0 > 5.5                  # wall to wall between the leaves
        assert abs(h.z_plank(i.y1) - A - T) < .01 and abs(h.rib_intrados(b["yf"]) - A - T - .06) < .01                     # the datum: planks at the back, soffit at the front
        assert not solid((xl + i.x0) / 2, (i.y0 + i.y1) / 2, A + T + .1) and not solid((xr + i.x1) / 2, (i.y0 + i.y1) / 2, A + T + .1)   # nothing over the datum on the sides
        assert h.z_plank(i.y1) - A > 7.5 and b["rain"][2] + .1 < h.z_plank(b["yb"] - b["rain"][3])                         # headroom at the back wall; the rain head under the planks
    for n in ("sandstone_ribs", "sandstone_planks", "sandstone_walls", "floor_flags", "partitions_attic"): assert (W ^ P[n][1]).volume() < 1e-3, n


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


def test_pantry_open_with_walk_in_freezer(h):
    """Owner, 2026-12-20: an open walk-in pantry with a large walk-in freezer, reached from the kitchen. Aisles at least 4 ft with nothing standing
    in them; the walk-ins' doors open onto an aisle; the freezer is at least 50 sq ft inside, with its condensing unit, power, drain and clearance."""
    from rockhouse import services as SV
    from rockhouse.calcs import mep as MEP
    P = h.pantry; r = next(r for r in h.rooms if r.name == "Pantry"); RP = sg.MultiPolygon([sg.box(*q) for q in r.rects]).buffer(0); k = next(r for r in h.rooms if r.name == "Kitchen")
    d = next(d for d in h.doors if d.level == "main" and RP.buffer(.6).contains(sg.Point(d.x, d.y)) and any(sg.box(*q).buffer(.6).contains(sg.Point(d.x, d.y)) for q in k.rects))
    assert d.w >= 3.5 and d.cased                                                                # off the kitchen, a cased opening
    for n, a in P["aisles"].items():
        A = sg.box(*a); assert min(a[2] - a[0], a[3] - a[1]) >= h.AISLE - 1e-6 and RP.buffer(.01).contains(A), n
        hit = [i.name for i in h.items if i.level == "main" and i.z1 - i.z0 > .1 and sg.box(i.x0, i.y0, i.x1, i.y1).intersection(A).area > .01]; assert not hit, (n, hit)
        hit = [p for p in h.partitions if p.level == "main" and sg.box(p.x0, p.y0, p.x1, p.y1).intersection(A).area > .01]; assert not hit, (n, hit)
    W = P["walkins"]; f = W["walk-in freezer"]; c = W["walk-in cooler"]; it = {i.name: i for i in h.items}
    assert f["area"] >= 50 and f["temp"] <= -18 and 0 < c["temp"] <= 4 and all(n in it for n in W)
    for n, q in W.items():
        b = q["box"]; y, w = q["door"]; ais = sg.box(*P["aisles"]["aisle"])
        assert b[1] + .5 <= y - w / 2 and y + w / 2 <= b[3] - .5 and ais.intersects(sg.LineString([(b[0], y - w / 2), (b[0], y + w / 2)])), n      # door on the aisle
        assert RP.buffer(.01).contains(sg.box(*b)) and q["h"] <= r.ceiling - 3, n                                    # in the room, 3 ft over it for the unit coolers' service
    RR = MEP.run(h); R = RR["walkins"]["boxes"]; cu = next(p for p in SV.PLANT if p["id"] == "CU")
    assert all(w["cu_kw"] >= w["cap_kw"] for w in R.values()) and ("walk-in cooler and freezer", RR["walkins"]["elec_w"]) in RR["elec"]["other_loads"]       # sized, and in the service
    ids = {r_["id"] for r_ in SV.RUNS}; assert {"R-F", "R-C", "C-F", "C-C", "G-CU"} <= ids
    for rid in ("R-F", "R-C", "G-CU"): p_ = next(r_ for r_ in SV.RUNS if r_["id"] == rid)["pts"][-1]; x0, y0, x1, y1 = SV.plan(cu); assert x0 <= p_[0] <= x1 and y0 <= p_[1] <= y1, rid
    ej = next(p for p in SV.PLANT if p["id"] == "EJ")
    for rid in ("C-F", "C-C"): p_ = next(r_ for r_ in SV.RUNS if r_["id"] == rid)["pts"][-1]; x0, y0, x1, y1 = SV.plan(ej); assert x0 <= p_[0] <= x1 and y0 <= p_[1] <= y1, rid


def test_pantry_windows_have_nothing_in_front(h):
    """Owner, 2026-12-20: "the pantry window should have nothing in front of it". Over the whole width of each pantry window's reveal, from the room
    face 4 ft into the room, nothing stands above the sill: no item, partition, walk-in box or chase (a counter under it keeps its top below the sill)."""
    from rockhouse import services as SV
    rooms = [r for r in h.rooms if r.name == "Pantry"]; f = h.fin; n = 0
    for o in h.openings:
        if o.level != "main" or o.kind not in ("window", "door"): continue
        Z = {"S": sg.box(o.c - o.w / 2, 0, o.c + o.w / 2, f + 4), "N": sg.box(o.c - o.w / 2, h.D - f - 4, o.c + o.w / 2, h.D), "W": sg.box(0, o.c - o.w / 2, f + 4, o.c + o.w / 2),
             "E": sg.box(h.L - f - 4, o.c - o.w / 2, h.L, o.c + o.w / 2)}.get(o.wall)
        if Z is None or not any(sg.box(*q).intersection(Z).area > 1 for r in rooms for q in r.rects): continue
        n += 1; sill = o.z0 - h.lv[o.level]
        bad = [i.name for i in h.items if i.level == "main" and sg.box(i.x0, i.y0, i.x1, i.y1).intersection(Z).area > 1e-3 and i.z1 > sill - .01]
        bad += [p for p in h.partitions if p.level == "main" and sg.box(p.x0, p.y0, p.x1, p.y1).intersection(Z).area > 1e-3]
        bad += [k for k, c in SV.CHASES.items() if any(z0 < o.z1 and z1 > sill for z0, z1 in c["z"]) and sg.box(*c["box"]).intersection(Z).area > 1e-3]
        bad += [q["id"] for q in SV.PANELS if q["level"] == "main" and sg.box(q["box"][0], q["box"][1], q["box"][3], q["box"][4]).intersection(Z).area > 1e-3]
        assert not bad, (o.id, bad)
    assert n >= 1 and h.pantry["window"] in {o.id for o in h.openings}


def test_plant_room_door_and_equipment_route(h):
    """With the service stair gone: the plant room opens off the lower hall (D14 in the east cross wall), and heavy plant comes in by the areaway:
    a stair to grade (OBC 9.8 private stair values) and a 6 ft door straight onto the plant room's floor, then clear aisles to every unit's working space."""
    from rockhouse import services as SV
    d14 = next(o for o in h.openings if o.id == "D14"); assert d14.wall == "CE" and d14.level == "basement" and d14.w >= 3
    b = h.hall_x[1]; at = lambda x, y: next((r for r in h.rooms if r.level == "basement" and any(q[0] <= x <= q[2] and q[1] <= y <= q[3] for q in r.rects)), None)
    w_, e_ = at(b - h.fin_x - .3, d14.c), at(b + 2 + h.fin_x + .3, d14.c); assert w_ and w_.finish == "finished" and e_ and e_.id == "0E1", (w_, e_)     # from the finished basement
    A = h.areaway; d = next(o for o in h.openings if o.id == A["door"]); S = A["stair"]; mm = lambda ft: ft * 304.8
    assert d.w >= 6 and d.z1 - d.z0 >= 8 and A["landing"][1] <= d.c - d.w / 2 and d.c + d.w / 2 <= A["landing"][3] and A["landing"][2] - A["landing"][0] >= 8
    assert max(S["treads"][9][2] - A["z"], S["z1"] - S["treads"][9][2]) * 304.8 <= 3700 and S["treads"][9][1] - S["treads"][9][0] >= 2.99       # no flight over 3.7 m: a landing half way
    assert mm(S["rise"]) <= 200 and 255 <= mm(S["run"]) <= 355 and mm(S["rect"][2] - S["rect"][0]) >= 860 and A["rail"] - A["grade"] >= h.GUARD - 1e-6
    R = {k: sg.box(*v) for k, v in SV.ROUTE.items()}; plant = [(p["id"], sg.box(*SV.plan(p)), sg.box(*SV.svc_box(p))) for p in SV.PLANT]
    assert all(min(v[2] - v[0], v[3] - v[1]) >= SV.ROUTE_W for v in SV.ROUTE.values())
    for k, band in R.items():
        assert not [n for n, pb, _ in plant if pb.intersection(band).area > 1e-6], k                                          # nothing standing in it
        low = [r["id"] for r in SV.RUNS for s in SV.segments(r) if s[2] < -14 + 7 and sg.box(s[0], s[1], s[3], s[4]).intersection(band).area > 1e-6]; assert not low, (k, low)
        for z, f in SV.FANCOIL_SPOTS.items(): assert f["box"][2] >= -14 + 7 or sg.box(f["box"][0], f["box"][1], f["box"][3], f["box"][4]).intersection(band).area < 1e-6
    U = sg.MultiPolygon(list(R.values())).buffer(.02); assert U.geom_type == "Polygon"                     # one connected route
    assert [n for n, _, sv in plant if sv.distance(U) > .03] == []                                                          # every unit's working space on it
    L = h.L; assert U.intersects(sg.LineString([(L, d.c - d.w / 2 + .1), (L, d.c + d.w / 2 - .1)])) and U.intersects(sg.LineString([(b + 2, d14.c - 1), (b + 2, d14.c + 1)]))


def test_basement_partly_unfinished_with_theater(h):
    b = [r for r in h.rooms if r.level == "basement"]; assert any("theater" in r.name.lower() for r in b) and any(r.finish == "unfinished" for r in b) and any(r.finish == "finished" for r in b)


def test_lounge_bar_and_wine_wall(h):
    """H walkway (owner, 2026-12-20): the basement's north half is one open lounge. The spirals land in its north corners, their wells clear of its
    edges; the bar stands on the east cross wall (back bar against it, counter facing west, three stools), glass wine walls on the north wall between
    the stairs and on the west wall; a seating group between the stairs. No partition between it and the lobby; the reserve cellar stays."""
    R = {r.name: r for r in h.rooms if r.level == "basement"}; I = [i for i in h.items if i.level == "basement"]; Lg = House.LOUNGE
    has = lambda r, *ks: [i for i in I if all(k in i.name for k in ks) and sg.MultiPolygon([sg.box(*q) for q in R[r].rects]).buffer(.02).contains(sg.box(i.x0, i.y0, i.x1, i.y1))]
    P = sg.MultiPolygon([sg.box(*q) for q in R[Lg].rects]).buffer(0); hx0, hx1 = h.hall_x[0] + h.fin_x, h.hall_x[1] - h.fin_x; y1 = h.D - h.fin
    for s_ in (s for s in h.stairs if s["kind"] == "spiral"):
        assert P.contains(sg.Point(s_["c"])) and P.boundary.distance(sg.Point(s_["c"])) >= s_["glass_r"] and s_["c"][1] > h.D / 2 + 10, s_["name"]   # a north corner
    V = has(Lg, "wine vault"); assert any(v.y1 >= y1 - .01 for v in V) and any(v.x0 <= hx0 + .01 for v in V) and all(v.z1 >= h.lv["basement"] + 11.9 for v in V)
    bb = has(Lg, "back bar"); assert bb and bb[0].x1 >= hx1 - .01 and has(Lg, "bar counter")[0].x1 <= bb[0].x0 - 2.0   # on the east wall; a 2 ft+ aisle behind the counter
    for k in ("bar sink, integral soapstone", "under-counter refrigerator", "ice maker", "lounge sofa", "lounge chair", "soapstone coffee table"): assert has(Lg, k), k
    assert len(has(Lg, "bar stool")) >= 3 and len(has("Theater lobby", "arcade cabinet")) >= 3 and has("Theater lobby", "popcorn machine")
    assert {"Wine cellar", "Theater lobby", Lg} <= set(R) and has("Wine cellar", "wine racks") and not {"Wine room", "Bar"} & set(R)
    parts = [sg.box(p.x0, p.y0, p.x1, p.y1) for p in h.partitions if p.level == "basement"]                       # open between the lobby and the lounge
    A_, B_ = (sg.MultiPolygon([sg.box(*q) for q in R[n].rects]).buffer(.3, join_style=2) for n in ("Theater lobby", Lg)); edge = A_.intersection(B_)
    assert edge.length > 8 and not any(edge.intersection(p).area > .2 * edge.area for p in parts)
    assert not [p for p in h.partitions if p.level == "basement" and sg.box(p.x0, p.y0, p.x1, p.y1).intersection(P).area > .01]


def test_lounge_paths_3ft(h):
    """A 3 ft wide clear path joins the lounge's seating, the plant room's door D14 and the fronts of the round room's two arches (its wall: r 8.35 to
    10.35 round the heater's centre, arches north and west; the round room's own branch): nothing standing in it but rugs, not the stairs' glass."""
    from rockhouse import heater as HT
    import shapely.ops as so
    B = [r for r in h.rooms if r.level == "basement"]; fl = so.unary_union([sg.box(*q) for r in B if r.name in ("Theater lobby", House.LOUNGE) for q in r.rects])
    ob = [sg.box(i.x0, i.y0, i.x1, i.y1) for i in h.items if i.level == "basement" and "rug" not in i.name] + [sg.Point(s["c"]).buffer(s["glass_r"]) for s in h.stairs if s["kind"] == "spiral"]
    cx, cy = HT.C; wall = sg.Point(cx, cy).buffer(10.35).difference(sg.Point(cx, cy).buffer(8.35))
    arches = [sg.box(cx - 2.2, cy + 7.5, cx + 2.2, cy + 11), sg.box(cx - 11, cy - 2.2, cx - 7.5, cy + 2.2)]; ob.append(wall.difference(so.unary_union(arches)))
    E = fl.difference(so.unary_union(ob)).buffer(-1.5); d14 = next(o for o in h.openings if o.id == "D14"); hx1 = h.hall_x[1] - h.fin_x
    pts = [(hx1 - 1.51, d14.c), (cx, cy + 10.35 + 1.6), (cx - 10.35 - 1.6, cy), (cx, h.D - h.fin - 3.6)]
    G = [g for g in getattr(E, "geoms", [E]) if g.distance(sg.Point(pts[0])) < .05]; assert G, "D14"
    assert all(G[0].distance(sg.Point(p)) < .05 for p in pts), [p for p in pts if G[0].distance(sg.Point(p)) >= .05]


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
    assert not any(s["kind"] == "straight" for s in S) and not any("Service stair" in r.name for r in h.rooms)          # the service stair came out (owner, 2026-12-20)
    A = h.areaway; d = next(o for o in h.openings if o.id == A["door"])                    # a spiral may not be the only way out of a theater: the areaway is the second
    assert d.wall == "E" and d.level == "basement" and d.kind == "door" and abs(A["stair"]["n"] * A["stair"]["rise"] - (A["stair"]["z1"] - A["z"])) < 1e-6 and .4 < A["stair"]["z1"] - A["grade"] < .65      # a sill over grade keeps surface water out
    assert not any(n in r.name for r in h.rooms for n in ("Cellar stair", "Attic stair", "Curved stair"))


@pytest.mark.parametrize("i", range(2))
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
            if any(sg.box(*b).intersects(foot) for b in r.rects): assert r.name in ("Great hall", "Entry", "Gallery west", "Gallery east", "Rec room", House.LOUNGE), r.name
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


def hall_rib_z(h, x, y):
    """Underside of the roof over the hall at (x, y): the stone rib's intrados where a hall frame's rib stands, else the planks."""
    rb = h.p["rib"]; sl, lf = rb["slot_in"] / 24, rb["leaf_in"] / 12
    on = any(g - sl - lf <= x <= g - sl or g + sl <= x <= g + sl + lf for g in h.frames if h.hall_x[0] < g < h.hall_x[1])
    return min(h.rib_intrados(y), h.z_plank(y)) if on else h.z_plank(y)


def test_spirals_clear_the_hall_ribs(h):
    """H walkway (2026-12-20): the spirals moved north toward the front corners only as far as the hall's rib leaves allow over the top flight: full
    headroom (1980 mm) over every tread of it, newel to fin tip, to the rib intrados or the planks; the crown ring that hangs the fin tips, the attic
    well's rim and curb ring, and the guard round it all stand below the rib leaves (at x 48.5-49.5 and 62.5-63.5 the west and east ones reach)."""
    from rockhouse.model import spiral_fins
    rf = lambda s, r, a: (s["c"][0] + r * math.cos(math.radians(a)), s["c"][1] + r * math.sin(math.radians(a)))
    for s in (s for s in h.stairs if s["kind"] == "spiral"):
        F = [f for f in spiral_fins(s) if f["z"] > h.lv["second"]]
        head = min(hall_rib_z(h, *rf(s, r, a)) - f["z"] for f in F for r in np.linspace(s["post"], s["r"], 16) for a in np.linspace(f["a0"], f["a1"], 7))
        assert head * 304.8 >= 1980, (s["name"], head)
        ring = min(hall_rib_z(h, *rf(s, r, a)) for a in np.arange(0, 360, 1.0) for r in (s["rod_r"] - .1, s["rod_r"] + .1)) - s["ring_z"]
        rim = min(hall_rib_z(h, *rf(s, r, a)) for a in np.arange(0, 360, 1.0) for r in (s["well"], s["well"] + .6)) - h.lv["attic"]
        G = [p for g in h.floor_guards["attic"] for p in g if math.dist(p, s["c"]) < s["well"] + 1]; assert G
        guard = min(hall_rib_z(h, *p) for p in G) - (h.lv["attic"] + h.GUARD)
        assert ring > .25 and rim > 3.0 and guard > .5, (s["name"], ring, rim, guard)
    assert any(s["c"][1] > h.D / 2 + 15 for s in h.stairs if s["kind"] == "spiral")                                     # toward the front corners


def spiral_landing(h, s, lv, a, depth, w=860 / 304.8):
    """Plan of the floor you step onto from a spiral at a level: a rectangle 860 mm wide, depth ft deep, out from the well's edge along the plan angle a."""
    u = (math.cos(math.radians(a)), math.sin(math.radians(a))); v = (-u[1], u[0]); c = s["c"]; r0 = s["well"]
    P = lambda r, t: (c[0] + r * u[0] + t * v[0], c[1] + r * u[1] + t * v[1])
    return sg.Polygon([P(r0, -w / 2), P(r0 + depth, -w / 2), P(r0 + depth, w / 2), P(r0, w / 2)])


def test_spiral_landings_3ft_onto_open_floor(h):
    """At every level you step on and off a spiral facing open floor: inside the open arc of its well guard (the basement: within 30 deg of the
    step-on) a landing 860 mm wide and 3 ft deep lies on that level's floor, in the open hall rooms, clear of furniture, partitions, guards and
    both wells (the second floor: on the stair landing at the end of the H's leg)."""
    import shapely.ops as so
    SP = [s for s in h.stairs if s["kind"] == "spiral"]; open_rooms = ("Entry", "Great hall", "Gallery west", "Gallery east", "Rec room", House.LOUNGE)
    for s in SP:
        for lv in s["levels"]:
            z = h.lv[lv]; fl = so.unary_union([sg.box(*q) for r in h.rooms if r.level == lv and r.name in open_rooms for q in r.rects]).buffer(1e-6)
            fl = fl.difference(so.unary_union([sg.Point(t["c"]).buffer(t["glass_r"] if lv == "basement" else t["well"]) for t in SP if t is not s or lv == "basement"]))
            ob = [sg.box(i.x0, i.y0, i.x1, i.y1) for i in h.items if i.level == lv and "rug" not in i.name and i.z0 < z + 7] + [sg.LineString(g) for g in h.floor_guards.get(lv, [])]
            ob += [sg.box(p.x0, p.y0, p.x1, p.y1) for p in h.partitions if p.level == lv]
            lo, hi = s["gaps"][lv] if lv in s["gaps"] else (s["exits"][lv] - 30, s["exits"][lv] + 30)
            ok = [a for a in np.arange(lo, hi + .01, 1.0) if fl.contains(L_ := spiral_landing(h, s, lv, a, 3.0)) and not any(o.intersects(L_.buffer(-.01)) for o in ob)]
            assert ok, (s["name"], lv)
    W, E = SP; assert all(abs(W["exits"][lv] + E["exits"][lv] - 180) % 360 < 1e-6 or abs((W["exits"][lv] + E["exits"][lv]) % 360 - 180) < 1e-6 for lv in W["levels"])   # mirror images


def test_doors_clear_of_the_spirals(h):
    """No door within 3 ft of a spiral's glass (D16 and D14 moved for the H walkway, 2026-12-20): cross-wall doors measured from the wall's hall face,
    the rooms' doors from their centre less half the leaf."""
    SP = [s for s in h.stairs if s["kind"] == "spiral"]
    for o in h.openings:
        if o.kind not in ("door", "xdoor", "arch"): continue
        for s in SP:
            if o.level not in s["levels"]: continue
            cx, cy = s["c"]; y0, y1 = o.c - o.w / 2, o.c + o.w / 2
            if o.wall in ("CW", "CE"): seg = sg.LineString([(h.hall_x[0] if o.wall == "CW" else h.hall_x[1], y0), (h.hall_x[0] if o.wall == "CW" else h.hall_x[1], y1)])
            elif o.wall in ("N", "S"): yw = h.D if o.wall == "N" else 0.0; seg = sg.LineString([(y0, yw), (y1, yw)])
            else: continue
            assert seg.distance(sg.Point(cx, cy)) - s["glass_r"] >= 3.0, (o.id, s["name"])
    for d in h.doors:
        for s in SP:
            if d.level in s["levels"]: assert math.hypot(d.x - s["c"][0], d.y - s["c"][1]) - d.w / 2 - s["glass_r"] >= 3.0, (d.id, s["name"])


def test_front_door_sees_the_fire(h, scene):
    """Owner, 2026-12-20: "they walk in and the stairs are off to the side and the fire place is front and center is what they see, with the walkway
    overhead". From the front door D01 to the heater's column, a 2 ft band at eye height (3-6 ft over the main floor) holds nothing: no stair, glass,
    guard, post, furniture or partition; the stairs stand off to the sides and the gallery's bridge crosses overhead (its underside above 8 ft)."""
    from rockhouse import heater as HT
    d = next(o for o in h.openings if o.id == "D01"); assert d.wall == "N" and abs(d.c - HT.C[0]) < .5
    z = h.lv["main"]; band = box(HT.C[0] - 1, HT.C[1] + HT.LANDING["r"] + 3, z + 3, HT.C[0] + 1, h.D - .1, z + 6)
    hit = [n for n, (mat, m) in scene.parts.items() if not n.startswith("heater_") and not (m ^ band).is_empty() and (m ^ band).volume() > 1e-4]
    assert not hit, hit
    for s in (s for s in h.stairs if s["kind"] == "spiral"): assert abs(s["c"][0] - HT.C[0]) - s["glass_r"] >= 5.0
    bb = [i.name for i in h.items if i.level == "main" and i.x0 < HT.C[0] + 1 and i.x1 > HT.C[0] - 1 and i.y0 < h.D and i.y1 > HT.C[1] + HT.LANDING["r"] + 3 and i.z0 < z + 6 and i.z1 > z + 3]
    assert not bb, bb


def test_no_service_in_a_spiral_well(h):
    """Services (rockhouse.services): no run, sleeve, slot, chase, cellar unit or fan-coil inside a spiral's well, its lining or the steel curb ring
    round it (r well + 0.6 ft), at any height from the basement floor to the attic."""
    from rockhouse import services as SV
    SP = [s for s in h.stairs if s["kind"] == "spiral"]
    B = [(r["id"], b[:6]) for r in SV.RUNS for b in SV.segments(r)] + [(q["id"], q["box"]) for q in SV.SLEEVES] + [(f"slot {k}", (q[0], q[1], q[4] - .25, q[2], q[3], q[4])) for k, q in enumerate(SV.SLOTS)]
    B += [(k, (c["box"][0], c["box"][1], z0, c["box"][2], c["box"][3], z1)) for k, c in SV.CHASES.items() for z0, z1 in c["z"]] + [(k, u["box"]) for k, u in SV.CELLAR["units"].items()]
    B += [(z, f["box"]) for z, f in SV.FANCOIL_SPOTS.items()]
    bad = [(n, s["name"]) for n, b in B for s in SP if b[5] > h.lv["basement"] and sg.box(b[0], b[1], b[3], b[4]).distance(sg.Point(s["c"])) < s["well"] + .6]
    assert not bad, bad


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


def test_window_landings_reach_the_rib(h, scene):
    """Owner, 2026-12-20 ("widen the south end only"): at the south end of each gallery leg the walkway widens across its glass bay to the face of
    the stone pier the hall rib springs from, and lines up with it: the floor, the fascia and the guard stop in the plane of that face, from the
    glass to the landing's north edge, and the floor runs through the reveal to the spandrel panel. The rest of the leg stays 6 ft wide."""
    from rockhouse.calcs import checks
    from rockhouse import heater as HT
    P = scene.parts; S = P["sandstone_walls"][1]; F = P["floor_oak"][1]; K = P["gallery_fascia"][1]; z = h.lv["second"]; WL = h.window_landings
    assert [l["side"] for l in WL] == [0, 1] and WL[0]["rib"] + WL[1]["rib"] == pytest.approx(h.L)                  # one a leg, mirror images
    for l in WL:
        s = 1 if l["side"] == 0 else -1; rib, d, (a, b) = l["rib"], l["depth"], l["bay"]; yr = l["reveal"][1]
        assert rib == (b if s > 0 else a) and any(p[1] == "S" and p[0] in h.frames and min(abs(p[2] - rib), abs(p[3] - rib)) < .01 for p in h.piers)   # the bay's far jamb is a rib pier
        X = lambda u, v, y0, y1, z0, z1: box(min(u, v), y0, z0, max(u, v), y1, z1)
        assert 5 <= d <= 8 and (S ^ X(rib + s * .02, rib + s * .5, -1.9, -.1, z + .1, z + 3)).volume() > .5          # stone at the glass just past the edge's plane...
        assert (S ^ X(rib - s * .5, rib - s * .02, -1.9, -.1, z + .1, z + 3)).is_empty()                              # ...and none before it: its face is the plane
        lo, hi = sorted((l["leg"], rib)); col = lambda M, x0, x1, y0, y1, z0=z - .1, z1=z + .01: M ^ box(x0, y0, z0, x1, y1, z1)
        assert col(F, lo, hi, 0, d).volume() == pytest.approx((hi - lo) * d * .1, rel=.01)                              # the landing floor, whole
        assert col(F, a, b, yr, 0).volume() == pytest.approx((b - a) * -yr * .1, rel=.01)                                # and through the reveal, jamb to jamb
        assert col(F, *sorted((rib + s * .02, rib + s * 3)), yr, d + 2).is_empty() and col(F, lo - 1, hi + 1, yr - .5, yr - .01).is_empty()   # stops on the plane; at the glass
        fb = col(K, *sorted((rib - s * .05, rib + s * .25)), -.5, d - .3, 11.8, 14.1).bounding_box()
        assert fb[1] == pytest.approx(0, abs=.01) and abs((fb[0] if s > 0 else fb[3]) - rib) < .01 and col(K, *sorted((rib, rib + s * .2)), d - .3, d, 11.8, 14.1).volume() > 0   # fascia on the edge, from the pier face
        G = h.floor_guards["second"]; run = lambda p, q: any(len(g) == 2 and math.dist(g[0], p) < .01 and math.dist(g[1], q) < .01 for g in G)
        assert run((rib, 0), (rib, d)) and run((rib, d), (l["leg"], d)) and any(math.dist(g[0], (l["leg"], d)) < .01 and g[1][0] == l["leg"] for g in G)   # guard up the rib face's plane, round the landing, on along the leg
        sp = next(q for q in h.spandrels if (q[1], q[2]) == (a, b)); assert sp[4] == pytest.approx(z + h.KICK) and z - 2.5 < sp[3] < z - 1.9
        bb = (P["spandrels"][1] ^ box(a, -5, z - 3, b, 5, z + 1)).bounding_box(); assert bb[4] == pytest.approx(yr, abs=.005)         # the panel's room face meets the reveal floor
        assert math.hypot(*(np.clip(HT.C, [lo, 0], [hi, d]) - np.array(HT.C))) > HT.LANDING["r"] + 5                   # far from the heater's pit and bridge landing
    for r in (r for r in h.rooms if r.name.startswith("Gallery")): assert r.rects[0][2] - r.rects[0][0] == pytest.approx(6.0)   # the rest of each leg: 6 ft
    St = [p for p in scene._shell.P if p.kind == "steel"]; stone = S + P["granite_piers"][1]
    for l in WL:                                                                                                    # the header spans the bay on seats at both jambs
        hd = [p.m.bounding_box() for p in St if abs((p.m.bounding_box()[1] + p.m.bounding_box()[4]) / 2 - l["header"]) < .01 and p.m.bounding_box()[3] - p.m.bounding_box()[0] > 8 and l["bay"][0] - 1 < p.m.bounding_box()[0] < l["bay"][1]]
        assert len(hd) == 1 and hd[0][0] - l["bay"][0] == pytest.approx(1 / 12, abs=.01) and l["bay"][1] - hd[0][3] == pytest.approx(1 / 12, abs=.01)   # 1 in clear, on seat angles
    assert all((p.m ^ stone).volume() < 1e-4 for p in St if p.key[1] in (91, 97, 98, 99))                          # it bears on the stone, never in it
    assert all(c.ok for c in checks.run(h) if "Window landing" in c.item) and len([c for c in checks.run(h) if "Window landing" in c.item]) >= 8


def test_attic_headroom(h):
    """Finished attic: 7 ft under the steel ties, and the knee walls at the rated ceiling."""
    assert h.z_plank(h.fin) - h.lv["attic"] >= h.lv["attic_knee"] - .01


def test_openings_on_the_kit_grid(h):
    """Kit rule: outer openings start and stop on block joints, so no window or door needs a cut-to-fit stone. An inset window (the 5 ft wing
    windows on the second floor) stands its inset in from joints on the grid: the 6 in jamb stubs (WB6, WJ6) fill the rest."""
    c, hb = h.course, h.half_block
    for o in h.openings:
        if o.wall not in "SNWE": continue
        assert abs(o.z0 / c - round(o.z0 / c)) < 1e-6 and abs(o.z1 / c - round(o.z1 / c)) < 1e-6, o.id
        m = next(m for a, b, m in h.bays_x if a <= o.c <= b) if o.wall in "SN" else h.D / 2
        for e in (o.c - o.w / 2 - o.inset, o.c + o.w / 2 + o.inset): assert abs((e - m) / hb - round((e - m) / hb)) < 1e-6, o.id


def test_windows_in_the_insulation_plane(scene, h):
    """Owner, 2026-12-18 (concept A): every window and outer door sits in the plane of the cellular glass, between the sandstone's outer face and the
    drained gap, so the frame is wrapped by the glass (psi 0.01 W/mK, jamb 19 C at -35 C); the sandstone inside it is a deep, bare reveal."""
    from rockhouse.audit import split
    i0, i1 = h.ins; L, D = h.L, h.D
    G = split(scene.parts["glass_big"][1], 1e-4); assert len(G) == 3 and all(abs(m.bounding_box()[0] - a) < .01 and abs(m.bounding_box()[3] - b) < .01 for m, (a, b) in zip(sorted(G, key=lambda m: m.bounding_box()[0]), h.glass_bays))
    for m in G + split(scene.parts["glass"][1], 1e-4):
        x0, y0, _, x1, y1, _ = m.bounding_box()
        assert any(lo - .01 <= v0 and v1 <= hi + .01 for v0, v1, lo, hi in ((y0, y1, -i1, -i0), (y0, y1, D + i0, D + i1), (x0, x1, -i1, -i0), (x0, x1, L + i0, L + i1))), (x0, y0, x1, y1)
    R = scene.reveals(); assert len(R) == sum(1 for o in h.openings if o.wall in "SNWE")                   # the reveal: bare sandstone from the room face out to the frame
    assert all(abs(m.bounding_box()[1] + h.ts) < .01 or abs(m.bounding_box()[4] - h.D - h.ts) < .01 or abs(m.bounding_box()[0] + h.ts) < .01 or abs(m.bounding_box()[3] - h.L - h.ts) < .01 for m in R)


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
    roof = scene.parts["granite_roof_S"][1] + scene.parts["granite_roof_N"][1] + scene.parts["granite_ridge"][1] + scene.parts["granite_stack"][1]; pr = roof.project()      # the heater's stack closes its opening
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
    cs = P["rib_casings"][1]; assert len(split(cs)) == 12 and all((cs ^ P[n][1]).is_empty() for n in ("glass", "glass_big", "window_frames"))


def test_rib_casings_stand_clear_of_the_wing_windows(scene, h):
    """Owner, 2026-12-20: the drywall casings round the wing rib haunches stood in front of the second-floor windows. Now every casing stands
    beside every second-floor window on the long walls, like a pilaster: in plan it overlaps neither the glass nor the reveal, with at least
    4 in of bare stone between them, over the window's full height."""
    P = scene.parts; C = split(P["rib_casings"][1]); assert len(C) == 12
    W = [o for o in h.openings if o.level == "second" and o.wall in "SN" and o.kind == "window"]; assert len(W) == 19      # 16 wing windows and the gallery's 3
    D, f, ts = h.D, h.fin, h.ts; near = 0
    for o in W:
        a, b = o.c - o.w / 2, o.c + o.w / 2; y0, y1 = (-ts, f) if o.wall == "S" else (D - f, D + ts)
        R = box(a, y0, o.z0, b, y1, o.z1); G = P["glass"][1] ^ box(a, y0 - 2, o.z0, b, y1 + 2, o.z1)
        for c in C:
            bb = c.bounding_box()
            if (bb[1] < D / 2) != (o.wall == "S"): continue
            assert (c ^ R).is_empty() and (c ^ G).is_empty(), o.id
            gap = max(bb[0] - b, a - bb[3]); assert gap >= 4 / 12, (o.id, gap)            # in plan: 4 in of stone or more between casing and reveal
            near += gap < 2 and bb[2] < o.z1 and bb[5] > o.z0                              # a casing beside the window, alongside its height
    assert near == 24                                                                      # each casing has a wing window either side


@pytest.fixture(scope="module")
def bare(h):
    s = Scene(h); s.stone(); s.interior(); s.windows(); s.expose(); return s


def test_hall_and_rec_room_bare_on_every_wall(h, bare):
    """Owner, 2026-12-18: the great hall and entry, the rec room and the lobby's cross wall are bare dressed sandstone, floor to ceiling, with a stone
    face per block and recessed joints. With the insulation outside the stone (concept A) that holds on every wall, the outer walls included: no
    lining, no slips. The bedrooms keep their drywall, on a slim service layer."""
    s = bare; P = s.parts; a, b = h.hall_x; D, f = h.D, h.fin
    dw = [m for n, (mat, m) in P.items() if mat in ("drywall", "oak") and not n.startswith("gallery_")]                # the gallery deck and fascia butt the stone
    faces = {"N": box(a, D - f, 0, b, D, 24), "S": box(a, 0, 0, b, f, 24), "CW": box(a, 0, 0, a + f, D, 24), "CE": box(b - f, 0, 0, b, D, 24),
             "rec N": box(a, D - f, 28, b, D, 36), "rec S": box(a, 0, 28, b, f, 36), "rec CW": box(a, 0, 28, a + f, D, 36), "rec CE": box(b - f, 0, 28, b, D, 36),
             "lobby and wine room CW": box(a, f, -14, a + f, D - f, -2), "bar CE": box(b - f, 25.3, -14, b, D - f, -2)}
    for k, F in faces.items(): assert all((m ^ F).volume() < 1e-3 for m in dw), k
    assert not any(n in P for n in ("sandstone_slips", "slip_joints", "lining_insulation"))
    A = s.bare_areas()
    for r in ("Great hall", "Rec room"): assert all(A[r].get(k, 0) > 150 for k in ("N", "S", "CW", "CE")), (r, A[r])
    assert A["Lobby and lounge"]["CW"] > 300 and A["Lounge east"]["CE"] > 200
    assert len(__import__("rockhouse.audit", fromlist=["split"]).split(P["sandstone_ashlar"][1])) > 1000 and P["sandstone_joints"][0] == "mortar" and P["sandstone_ashlar"][0] == "ashlar"
    lined = {"Primary bedroom W": box(0, 1, 14.5, f, 24, 23), "Bedroom 2 N": box(1, D - f, 14.5, 20, D, 23), "Den W": box(0, 1, .5, f, 24, 11)}
    for k, F in lined.items(): assert (P["drywall_shell"][1] ^ F).volume() > .5, k
    assert f < .25 and h.fin_x <= .7                                                                                   # 2 1/2 in on the outer walls (was 8 1/2 in)


@pytest.fixture(scope="module")
def env(h):
    s = Scene(h); s.stone(); s.interior(); s.windows(); s.envelope(); return s


def test_no_stone_path_through_the_insulation(h, env):
    """Concept A: no stone crosses the cellular glass but the granite ties, the pier struts and the roof struts. A slab inside the glass, between the
    piers' backs and the sandstone, all round the house from the rock to 18 in under the planks, and one inside the roof's glass, may hold no other
    stone. (The planks run out over the wall heads to the eaves and verges, and the end bays' ridge plank over the gable apex: that bridge is an
    open item, calc report section 8.)"""
    P = env.parts; i0, i1 = h.ins; L, D = h.L, h.D; zr = h.lv["rock"]; a, b = i0 + .05, h.pier_back - .03
    assert b > a + .1
    U = env.under.translate((0, 0, -1.5)); slabs = [M ^ U for M in (box(-b, -b, zr, L + b, -a, 80), box(-b, D + a, zr, L + b, D + b, 80), box(-b, -b, zr, -a, D + b, 80), box(L + a, -b, zr, L + b, D + b, 80))]    # under the planks
    allowed = ("granite_ties", "granite_struts", "granite_stack")                     # and the heater's stack: one stone bridge through the roof's glass (README, risks)
    stone = [(n, m) for n, (mat, m) in P.items() if mat.startswith(("granite", "sandstone")) and n not in allowed]
    bad = [(n, round((m ^ S).volume(), 3)) for n, m in stone for S in slabs if (m ^ S).volume() > 1e-3]; assert not bad, bad
    T = P["granite_ties"][1]; assert all((T ^ S).volume() > 1 for S in slabs)                                          # the ties are there, in every wall
    r = h.p["roof"]; c = math.cos(h.pitch); t0, t1 = (r["plank_in"] + .25) / 12 / c, (r["plank_in"] + r["cg_in"] - .25) / 12 / c
    from rockhouse.scene import prism_x
    for x0, x1, ys, yn in h.roof_zones:
        Y = [ys + h.LEG + 1, D / 2 - 1]; R = prism_x([(y, h.z_plank(y) + t0) for y in Y] + [(y, h.z_plank(y) + t1) for y in Y[::-1]], x0 + 1, x1 - 1)
        bad = [(n, round((m ^ R).volume(), 3)) for n, m in stone if (m ^ R).volume() > 1e-3]; assert not bad, (x0, bad)
        assert (P["granite_struts"][1] ^ R).volume() > .5


def test_insulation_in_walls_and_roof(h, env):
    """The cellular glass is there: in the walls round the house (less the openings and the stone that crosses it) and on the roof planks."""
    P = env.parts; i0, i1 = h.ins; r = h.p["roof"]
    from rockhouse.bill import rest
    cg = rest(h)["cg_ft3"]; wall = P["cavity_insulation"][1].volume(); ring = cg["wall"] + cg.get("basement", 0); assert .8 * ring < wall < 1.1 * ring, (wall, ring)   # footing to wall head, thicker below the rock bench
    if "floor" in cg: assert .9 * cg["floor"] < P["floor_insulation"][1].volume() <= cg["floor"] and P["eave_break_insulation"][1].volume() > .5 * cg["eave_break"]
    roof = P["roof_insulation"][1].volume(); want = sum((x1 - x0) * (yn - ys - 2 * h.LEG) for x0, x1, ys, yn in h.roof_zones) / math.cos(h.pitch) * r["cg_in"] / 12; assert .85 * want < roof < 1.05 * want, (roof, want)
    assert P["cavity_insulation"][0] == P["roof_insulation"][0] == "insulation"


def test_two_ties_a_wall_bar(h):
    """Every full skin bar is held by two loose granite ties (WT) in the kerf along its back, a quarter of its length in from each end."""
    from rockhouse.pieces import Shell
    P = Shell(h).P; T = [p.m.bounding_box() for p in P if p.code == "WT"]; c = h.course; n = bad = 0
    for p in P:
        if p.code not in ("WB36", "WB36c"): continue
        b = p.m.bounding_box(); u = 0 if b[3] - b[0] > b[4] - b[1] else 1; m = (b[1 - u] + b[4 - u]) / 2
        q = sorted(((t[u] + t[3 + u]) / 2 - b[u]) / (b[3 + u] - b[u]) for t in T if abs(t[2] - b[2] - c) < .1 and b[u] < (t[u] + t[3 + u]) / 2 < b[3 + u] and abs((t[1 - u] + t[4 - u]) / 2 - m) < 2)
        n += 1; bad += not (len(q) == 2 and abs(q[0] - .25) < .02 and abs(q[1] - .75) < .02)
    assert n > 800 and bad == 0, (n, bad)


def test_every_check_passes(ck):
    """Every check passes (the wall lip's shortfall was closed on 2026-12-19 by the 11 1/8 in bar)."""
    bad = [(c.item, round(c.ratio, 2)) for c in ck if not c.ok]; assert not bad, bad


def test_heat_loss_tradeoff_is_honest(h):
    """The heat-loss package (2026-12-19): the roof meets the prescriptive U outright, the house beats the prescriptive reference (bare floor, no
    bridges) with every bridge counted, the footings included, and is about a fifth below the 1,190 W/K before it (0.80; the wider roof struts of the all-stone roof cost 15 W/K, 2026-12-22); labelled a design-stage estimate."""
    E = envelope(h); T = E["tradeoff"]; assert T["UA_prop"] <= T["UA_ref"], (T["UA_prop"], T["UA_ref"])
    assert E["roof"]["U"] <= E["roof"]["U_nbc"] and E["roof_hall"]["U"] <= E["roof"]["U_nbc"] and T["UA_bridges"] >= E["struts"]["total"] and all(v > 0 for v in T["bridges"].values())
    assert abs(T["UA_prop"] - sum(T["proposed"].values()) - T["UA_bridges"]) < 1e-6 and T["fdwr"] < .4 and T["UA_prop"] < .81 * 1190
    assert "basement floor" in T["proposed"] and T["U_slab"] < .5 * T["U_slab_bare"] and any("footing" in k for k in T["bridges"])
    assert 30e3 < T["load"]["total"] < 90e3 and T["load"]["t_heat"] == h.p["climate"]["t_heat"]
    assert "design-stage estimate" in tradeoff.__doc__.lower()


def test_eave_break_and_footings(h):
    """The eave bridge is broken by cutting back the warm plank row at the wall glass (stone only), and the footings, stone on rock through the
    floor's glass, are modest bridges that keep the floor edge warm."""
    E = envelope(h); ev, b = E["eave"], E["base"]
    assert ev["psi"] < .2 * ev["psi_run_on"] and ev["t_min"] > ev["t_min_run_on"] and b["t_floor_edge"] > 18 and 0 < b["psi_outer"] < .15 and 0 < b["psi_cross"] < .2
    from rockhouse.pieces import Shell
    P = Shell(h).P; c = [p for p in P if p.kind == "sandstone_plank" and p.code.endswith("c")]; assert c and len({round(p.m.bounding_box()[1], 1) for p in c}) >= 2


def test_climbing_struts_bond_the_leaves(h):
    """Hooked climbing struts carry tension, and the wing rib still stands at the demand with every hook lost (compression only)."""
    from rockhouse.stone import zstrut_tension, Joint
    zt = zstrut_tension(Joint(h, "wall"), h.p["materials"]); assert 5 < zt["T"] <= min(zt["neck"], zt["nib"], zt["foot"]) + 1e-9
    a = thrust.Arch(h, h.bay("wing"), h.p["pier"]["depth"], h.p["pier"]["depth"], win=.35, ah=h.p["climate"]["Sa02"], hooked=False); assert a.solve(1.0).status == 0
    assert all(lo == -2 * zt["T"] for (k, kind), lo in zip(a.struts, thrust.Arch(h, h.bay("wing"), 7.5, 7.5, win=.35).lo) if kind == "PZ")


def test_calculated_weight_covers_the_solids(scene, h):
    q = checks.quantities(h); v = lambda *n: sum(scene.parts[k][1].volume() for k in n)
    for calc, solid in ((q["roof_granite"], v("granite_roof_S", "granite_roof_N", "granite_ridge")), (q["sandstone_walls"], v("sandstone_walls")), (q["ribs"], v("sandstone_ribs"))): assert -.01 < (calc - solid) / solid < .09
    assert -.01 < (q["planks"] - v("sandstone_planks")) / v("sandstone_planks") < .12


def test_stone_stands_without_steel_new_and_eroded(h):
    for d in thrust.run(h):
        if "Seismic" not in d["case"]: assert d["gsf"] > 1.7, (d["rib"], d["case"], d["gsf"])


def test_known_limit_wing_rib_alone_at_015g(h):
    """Documented weakness: a wing rib standing alone has little reserve at 0.15 g. With the cellular glass between the sandstone and the pier
    (concept A) and the leaves bonded by hooked climbing struts on 14 courses (2026-12-19) it holds to about 0.152 g (1.02 at 0.15 g); fully
    composite (v2, no glass) about 0.19 g. If this moves, update S-301, the report and the README."""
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


def test_winter_walk_reaches_the_mudroom_door_clear_of_the_snow(h):
    """The walk meets the apron at D02 and stays clear of what slides off the north slope, and the landscape has the same one."""
    import re; o = next(q for q in h.openings if q.id == "D02"); a, b = h.winter_walk; assert a[1] <= o.c - o.w / 2 and o.c + o.w / 2 <= a[3] and a[2] == -16 and b[0] <= a[2] and a[1] <= b[1] < a[3]
    drop = sg.box(h.roof_zones[0][0], h.roof_zones[0][3], h.roof_zones[-1][1], h.roof_zones[0][3] + 20); assert all(not sg.box(*r).intersects(drop) or r[1] >= 82 for r in h.winter_walk)
    w = re.search(r"^WALK = .*$", (ROOT / "landscape/world.py").read_text(), re.M).group(0); assert all(str(tuple(r))[1:-1].replace(".0", ".") in w for r in h.winter_walk)


def test_water_flood_and_snow_changes(h):
    """Owner, 2026-12-22: what the water, snow and flood studies and their reviews changed."""
    from rockhouse import services as SV
    from rockhouse.stone import Joint, roof_bar
    J = Joint(h, "roof"); m = roof_bar(J); u = J.width + J.side_lap / 2 + J.gap + 1 - J.tip_w / 2                       # the drip kerf runs under the lip, over its neighbour's gutter
    dot = lambda x, n, s: (m ^ Manifold.cube((.1, .1, .1), True).translate((x, n, s))).volume()
    assert dot(u, J.side_lip - .1, 15) == 0 and dot(u, J.side_lip - J.tip_d - .2, 15) > 0 and J.side_lip + J.gap + J.groove_d < J.lip
    assert next(o for o in h.openings if o.id == "D02").wall == "W"                                                                    # a way out that no snow slides on to
    b = h.p["thermal"]["base"]; assert len(h.relief) >= 6 and b["slab_cg_in"] + b["gravel_in"] <= 14 and b["lid_in"] <= 2
    rooms = [r for r in h.rooms if r.level == "basement"]; its = [sg.box(i.x0, i.y0, i.x1, i.y1) for i in h.items if i.level == "basement"] + [sg.box(*SV.plan(p)) for p in SV.PLANT]
    for x, y in h.relief:
        q = sg.box(x - .5, y - .5, x + .5, y + .5); r = [r for r in rooms if sg.MultiPolygon([sg.box(*k) for k in r.rects]).buffer(.01).contains(q)]; assert len(r) == 1 and (r[0].finish == "unfinished" or r[0].id == "0H5"), (x, y); assert not any(q.intersects(i) for i in its), (x, y)
    s = Scene(h); s.ground(); A = h.areaway; W = A["walls"]["W"]["box"]                                                                    # paved right up to the outside stair: no open strip between its wall and the house
    assert (s.parts["apron"][1] ^ box(h.L + h.tw + .1, W[1] + .1, A["grade"] - .3, W[0] - .1, W[3], A["grade"] - .1)).volume() > .19 * (W[0] - h.L - h.tw - .2) * (W[3] - W[1] - .1)
    assert SV.SITE["service"]["box"][0] > h.L + h.tw                                                                                   # the main panel stands outdoors


def test_kitchen_works(h):
    """Owner, 2026-12-22: 4 1/2 ft from the island to the range, a dishwasher beside each sink, a waste pull-out, a hood wider and as deep as the range,
    upper cabinets to the ceiling, none of it in front of a window; the island's drain clear of the floor beam; the arch wall bare on the kitchen side."""
    from rockhouse import services as SV
    it = {i.name: i for i in h.items if i.level == "main"}; R, H, I = it["double-wide gas range"], it["range hood"], it["island granite top"]
    assert 4.4 <= R.x0 - I.x1 <= 4.75 and H.y0 <= R.y0 - .4 and H.y1 >= R.y1 + .4 and H.x0 <= R.x0 + .05
    for d, s, ax in (("dishwasher (island)", "integral granite sink (island)", "y"), ("dishwasher (main)", "integral granite sink (main)", "x")):
        assert 0 <= getattr(it[d], ax + "0") - getattr(it[s], ax + "1") < 1, d
    assert "waste pull-out (island)" in it and [f["type"] for f in SV.fixtures(h)].count("dishwasher") == 2 and [f["type"] for f in SV.fixtures(h)].count("washer") == 1
    up = [i for n, i in it.items() if n.startswith("upper")]; assert max(i.z1 for i in up) > 11.9 and all(i.y0 >= H.y1 or i.y1 <= H.y0 for i in up)
    wins = [o for o in h.openings if o.level == "main" and o.wall == "S" and o.c > 95]; assert not [i.name for i in up for o in wins if i.y0 < 1 and i.x0 < o.c + o.w / 2 and i.x1 > o.c - o.w / 2]
    drop = next(r for r in SV.RUNS if r["id"] == "S-KI")["pts"]; assert all(abs(a[0] - f) > .6 for a, b in zip(drop, drop[1:]) if a[2] != b[2] and min(a[2], b[2]) < -.3 for f in h.grid)
