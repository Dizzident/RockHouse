"""v3 house: the files the walk-through game reads, all from the v3 model.
  OMP_NUM_THREADS=2 .venv/bin/python concepts/v3_house/game.py          solids with plain stones, rule checks, then Blender (below)
  blender -b -P concepts/v3_house/game.py                                                          Blender only, from the solids already made
Writes into RH_MAIN/out/house_v3/: model.json, viewer/{layout.json, site.glb, house.glb}, textures/, rockhouse_v3.blend (for bake_light.py --house) and
v3_look.blend (v3's own materials, for check_rooms.py). Coordinates: feet, x east from the outer west face, y north from the lake face, z up from the main floor."""
import json, math, os, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]; MAIN = Path(os.environ.get("RH_MAIN", ROOT)); D = Path(os.environ.get("RH_OUT") or MAIN / "out/house_v3").resolve(); V = D / "viewer"; HERE = Path(__file__).resolve().parent
M_ = .36 / .3048; DX = 30 * M_; F = .3048                              # DX: the model's x (from the middle) -> the game's (from the west face)
FAILED = []                                                          # checks that end the run with an error
APRON = -1.52; STEP = .65                                              # the apron's top; the tallest riser allowed, ft (7.8 in)


# ================================================================== the solids (the project's python)
def solids():
    sys.path.insert(0, str(HERE))
    import numpy as np
    from manifold3d import Manifold
    import export as E, plan as PL
    from blocks import House

    def plain_split(g, axis, a, b, sides, seed, joint=E.JOINT):
        """The stone as a plain block: no split face (313,000 faces of relief would ruin the light-map unwrap)."""
        q = max(E.geoms(g.buffer(-joint, join_style=2)), key=lambda r: r.area); m = E.solid(q, axis, a, b).to_mesh(); return np.asarray(m.vert_properties)[:, :3].astype(float), np.asarray(m.tri_verts)

    def plain_block(b, sides, seed):
        b = [v + E.JOINT * (1 if a < 3 else -1) * ((a % 3, 1 if a > 2 else -1) not in sides) for a, v in enumerate(b)]; m = E.cube(*b).to_mesh(); return np.asarray(m.vert_properties)[:, :3].astype(float), np.asarray(m.tri_verts)

    E.split, E.block = plain_split, plain_block
    h = House(); M = {**E.stones(h), **E.windows(h), **E.inside(h), **E.outside(h), **E.firebox()}

    # the two outer doors stand open, so that one can walk in: each leaf turned about its west edge
    def turned(m, hx, hy, deg):
        a = math.radians(deg); c, s = math.cos(a), math.sin(a); return m.translate((-hx, -hy, 0)).transform(np.array([[c, -s, 0, 0], [s, c, 0, 0], [0, 0, 1, 0]], float)).translate((hx, hy, 0))
    mat, leaves = M["leaves"]; keep, hinges = [], {}
    for q in leaves.decompose():
        x0, y0, z0, x1, y1, z1 = q.bounding_box()
        name = "front" if z0 < .2 and x0 < 0 < x1 and x1 - x0 < 4 else "side" if z0 < .2 and x1 < -10 and 2.8 < x1 - x0 < 3.3 and y0 > h.D - 2 and x0 < -17 else None
        if name: assert name not in hinges, name; hinges[name] = (x0, y0, -88); keep.append(turned(q, x0, y0, -88))
        else: keep.append(q)
    assert set(hinges) == {"front", "side"}, hinges
    M["leaves"] = (mat, E.add(keep))
    a, b, y = E.LAKE                                                      # the lake door: both leaves outward, each about its outer edge
    hinges.update(lake_w=(a, y, -90), lake_e=(b, y, 90))
    for k in ("lake_door", "lake_door_out", "lake_glass"):
        mat, m = M[k]; P_ = [turned(q, *hinges["lake_w" if q.bounding_box()[0] + q.bounding_box()[3] < a + b else "lake_e"]) for q in m.decompose()]; assert len(P_) == 2, (k, len(P_)); M[k] = (mat, E.add(P_))

    Q = {}
    for n, (mat, m) in M.items():
        if not isinstance(m, tuple): q = m.to_mesh(); m = (np.asarray(q.vert_properties)[:, :3], np.asarray(q.tri_verts))
        Q[f"{n}|{mat}|v"], Q[f"{n}|{mat}|f"] = m[0].astype("f4"), m[1].astype("i4")
    D.mkdir(parents=True, exist_ok=True); np.savez_compressed(D / "scene.npz", **Q)

    # windows as zones nothing may stand in: 1.3 ft into the room from the lining's face (model feet but x from the west face)
    g = h.g; O = h.open; W = []; li = .85
    for i in range(5):
        for s, y0 in (("S", M_ + li), ("N", h.D - M_ - li - 1.3)):
            if s == "N" and i == 2: continue
            for o in O[s][i]: W.append((f"{s}{i}", (g[i] + 1 + o[0]) * M_, y0, o[2], (g[i] + 1 + o[1]) * M_, y0 + 1.3, min(o[3], h.head)))
    for i, x0 in ((0, M_ + li), (5, 59 * M_ - li - 1.3)):
        for k, o in enumerate(O["walls"][i]): W.append((f"gable{i}.{k}", x0, o[0] * M_, o[2], x0 + 1.3, o[1] * M_, o[3]))
    rooms = [dict(id=f"{l}{i:02d}", name=n, level=("main", "second", "attic")[l], rects=[[round(q * M_, 4) for q in b] for b in B],
                  ceiling=(round(10 * M_ - .95, 3), round(8 * M_ - .95, 3), 13.0)[l], finish="finished", lit=None, clear=None, area=round(PL.area(n), 1)) for i, (n, (l, B, u)) in enumerate(PL.ROOMS.items())]
    top = max(p["m"].bounding_box()[5] for p in h.S)
    json.dump(dict(openings=[[i, round(o[0] * M_, 4), round(o[1] * M_, 4), round(float(o[2]), 4), round(h.X[i] + DX, 4)] for i in (1, 2, 3, 4) for o in h.open["walls"][i]], joints=joint_points(h), D=h.D, L=h.X[-1] - h.X[0] + M_, flights=PL.FLIGHTS, land=PL.LAND, T=PL.T, top=top, second=h.second, head=h.head, X=list(h.X), M=M_, front="mirror", windows=W, rooms=rooms, wc=PL.WC, hinges=hinges), open(D / "scene.json", "w"))
    bad = PL.rules(); print("plan rules broken:", bad or "none")


def joint_points(h):
    """Points in the middle of every joint and gap of the walls' faces, with the way into the wall: Blender casts a ray at each (joints())."""
    import numpy as np, shapely
    from shapely.geometry import Polygon, box
    from shapely.ops import unary_union
    lo, hi = h.X[0] - M_ / 2, h.X[-1] + M_ / 2; S = [(p, p["m"].bounding_box()) for p in h.S if p["kind"] not in ("slab", "ridge") and not p.get("frame")]; out = []
    faces = [("y", 0., 1, [box(b[0], b[2], b[3], b[5]) for p, b in S if b[1] < .01]), ("y", h.D, -1, [box(b[0], b[2], b[3], b[5]) for p, b in S if b[4] > h.D - .01]),
             ("x", lo, 1, [box(b[1], b[2], b[4], b[5]) for p, b in S if b[0] < lo + .01]), ("x", hi, -1, [box(b[1], b[2], b[4], b[5]) for p, b in S if b[3] > hi - .01])]
    faces += [("x", h.X[i] + s * M_ / 2, -s, [p["poly"] for p, b in S if p["part"] == f"W{i}"]) for i in (1, 2, 3, 4) for s in (-1, 1)]
    for axis, at, sg, L in faces:
        U = unary_union([q.buffer(.03, join_style=2) for q in L]); parts = [q for q in getattr(U, "geoms", [U])]
        wall = unary_union([Polygon(q.exterior) for q in parts]).difference(unary_union([Polygon(r) for q in parts for r in q.interiors if Polygon(r).area > 1.] or [Polygon()])).buffer(-.06, join_style=2)
        pts = []
        for q in L:
            e = q.buffer(.008, join_style=2).exterior; n = int(e.length / .08) + 1; pts += [e.interpolate(k / n, normalized=True).coords[0] for k in range(n)]
        for r in (Polygon(r) for q in parts for r in q.interiors if Polygon(r).area <= 1.):          # the gaps: all over
            x0, y0, x1, y1 = r.bounds; pts += [(x, y) for x in np.arange(x0 - .1, x1 + .1, .04) for y in np.arange(y0 - .1, y1 + .1, .04) if r.buffer(.05).contains(shapely.Point(x, y))]
        P = np.array(pts); P = P[shapely.contains_xy(wall, P[:, 0], P[:, 1]) & (P[:, 1] > -1.4)]
        for u, z in P:
            out.append([round(float(u), 3), at, round(float(z), 3), 0, sg, 0] if axis == "y" else [at, round(float(u), 3), round(float(z), 3), sg, 0, 0])
    return out


# ================================================================== Blender
MATS = dict(sandstone_v3="ashlar", granite_in="granite_smooth", granite_rough="granite", granite_v3="granite", lime_joint="mortar", oak_light_x="oak_x", oak_light_y="oak_y", oak_light_z="oak_z", soapstone_v3="soapstone",
            floor="flags", plaster="drywall", frame_out="black_steel", board_lit="drywall", wool="rug", wool_dark="rug_grey", sofa_v3="fabric", chair_v3="fabric_dk", bed_linen="linen", throw="fabric_blue", steel_dark="black_steel", paper="drywall")
COLOURS = dict(rug=(.62, .59, .54), rug_grey=(.30, .32, .33), fabric=(.58, .54, .48), fabric_dk=(.40, .36, .305), fabric_blue=(.27, .33, .34), linen=(.80, .77, .71), linen_green=(.20, .27, .22), drywall=(.83, .81, .77), black_steel=(.10, .105, .11))
NAMES = dict(stones_out="granite_out", stones_roof="granite_roof", stones_frame="granite_frame", stones_in_recess="granite_recess", stones_in_granite="granite_in", stones_in_sandstone="sandstone_in", porch_chimneys="granite_chimney",
             sills="granite_sills", frames="oak_frames", frames_out="frames_out", leaves="leaves", boards="boards", fins="stair_fins")


def scene_module():
    """scene.py's functions without its command line."""
    p = HERE / "scene.py"; s = p.read_text(); g = {"__file__": str(p), "__name__": "v3scene"}; exec(compile(s[:s.rindex("\nif A and A[0]")], str(p), "exec"), g); g["D"] = D; g["A"] = []; return g


def exporter():
    """export_viewer.py's functions (the worktree's), its textures from out/house_v3."""
    p = ROOT / "blender/export_viewer.py"; s = p.read_text().rstrip(); g = {"__file__": str(p), "__name__": "export_viewer"}; exec(compile(s[:-len("main()")], str(p), "exec"), g); g["TEX"] = D / "textures"; g["V"] = V; return g


def parts(o, dg):
    """Bounding boxes (feet) of the connected parts of an object."""
    import bmesh, numpy as np
    me = o.evaluated_get(dg).to_mesh(); co = np.array([o.matrix_world @ v.co for v in me.vertices]) / F; p = list(range(len(co)))
    def find(a):
        while p[a] != a: p[a] = p[p[a]]; a = p[a]
        return a
    for e in me.edges:
        a, b = find(e.vertices[0]), find(e.vertices[1])
        if a != b: p[a] = b
    G = {}
    for i in range(len(co)): G.setdefault(find(i), []).append(i)
    out = [(co[I].min(0), co[I].max(0)) for I in G.values()]; o.evaluated_get(dg).to_mesh_clear(); return out


def clashes(I):
    """Furniture against the doors' swings and the windows."""
    import bpy
    sys.path.insert(0, str(HERE)); from rooms import swings, FLOOR
    dg = bpy.context.evaluated_depsgraph_get(); Z = [("door " + str(k), (x0 + DX, y0, FLOOR[l] + .12, x1 + DX, y1, FLOOR[l] + 6.8)) for k, (l, x0, y0, x1, y1) in enumerate(swings())]
    Z += [("window " + n, (x0, y0, z0 + .05, x1, y1, z1)) for n, x0, y0, z0, x1, y1, z1 in I["windows"]]; bad = {}
    fixed = ("door", "jamb", "casing", "screen_side", "screen_head", "pull", "tube", "guard", "area", "dl", "cord", "canopy", "shade", "glow", "globe", "bulb")
    for o in list(bpy.data.collections["furniture"].objects):
        base = o.name.split(".")[0]
        if base in fixed or o.type not in ("MESH", "CURVE"): continue
        for lo, hi in parts(o, dg):
            for n, (x0, y0, z0, x1, y1, z1) in Z:
                if lo[0] < x1 - .03 and hi[0] > x0 + .03 and lo[1] < y1 - .03 and hi[1] > y0 + .03 and lo[2] < z1 - .03 and hi[2] > z0 + .03: bad.setdefault((n, base), []).append([round(float(v), 1) for v in (*lo, *hi)])
    for k, v in sorted(bad.items()): print("CLASH", k, len(v), v[:2])
    print("furniture against door swings and windows:", len(bad), "kinds of overlap")


def doorways(I):
    """Every way through: a clear strip 2 ft wide through the opening and 2.5 ft beyond it on both sides, crossed by no open leaf and no furniture of that floor."""
    import bpy
    sys.path.insert(0, str(HERE)); from rooms import DOORS, POCKET, STONE, FLOOR
    dg = bpy.context.evaluated_depsgraph_get(); P = []
    for o in [*bpy.data.collections["furniture"].objects, *(bpy.data.objects[n] for n in ("leaves", "lake_door", "lake_door_out"))]:
        if o.type in ("MESH", "CURVE"): P += [(o.name.split(".")[0], lo, hi) for lo, hi in parts(o, dg)]
    W = []                                                             # name, level, the wall runs along, its middle plane, half its thickness, the clear width from, to
    for l, x, y, w, q, *_ in [*DOORS, (*POCKET, "x")]:
        t = M_ / 2 if (l, x, y) in STONE else .34 / 2 * M_; c, u = (y * M_, x * M_) if q == "x" else (x * M_, y * M_); a, b = u - w * M_ / 2 + .13, u + w * M_ / 2 - .13
        W.append((f"{'pocket ' if (l, x, y) == POCKET[:3] else ''}door {l} ({x}, {y})", l, q, c, t, a, b))
    W += [("front door", 0, "x", 29.7, .15, 30 * M_ - 1.85, 30 * M_ + 1.85), ("side door", 0, "x", 32.3, .15, 17.7, 21.3), ("lake door", 0, "x", .75, .15, 30 * M_ - 2.3, 30 * M_ + 2.3)]
    for i, y0, y1, sill, x in I["openings"]:
        l = min(range(3), key=lambda k: abs(FLOOR[k] - sill))
        if abs(FLOOR[l] - sill) > .3: continue
        if not any(k == l and abs(mx * M_ - x) < 1 and y0 - .1 < my * M_ < y1 + .1 for k, mx, my in STONE): W.append((f"stone opening {l} W{i} y {y0:.1f}-{y1:.1f}", l, "y", x, M_ / 2, y0, y1))
    bad = []
    for name, l, q, c, t, a, b in W:
        k = 0 if q == "x" else 1; z = FLOOR[l]; hit = None
        for u in sorted((a + 1. + .05 * n for n in range(int(max(0, b - a - 2.) / .05) + 1)), key=lambda u: abs(u - (a + b) / 2)):
            lo_, hi_ = [u - 1., c - t - 2.5], [u + 1., c + t + 2.5]
            if k == 1: lo_, hi_ = lo_[::-1], hi_[::-1]
            H = [n for n, lo, hi in P if lo[0] < hi_[0] - .02 and hi[0] > lo_[0] + .02 and lo[1] < hi_[1] - .02 and hi[1] > lo_[1] + .02 and lo[2] < z + 6.5 and hi[2] > z + .2]
            if not H: hit = None; break
            hit = sorted(set(H))
        if b - a < 2.: hit = ["only %.2f ft wide" % (b - a)]
        if hit: bad.append(name); print("DOORWAY BLOCKED", name, hit)
    print("doorways checked:", len(W), "blocked:", len(bad))


def joints(I):
    """Every joint of the stone walls shows stone or lime within 0.2 ft of the face: never a hole into the dark."""
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    V, T = [], []
    for o in bpy.data.collections["house"].objects:
        if not any(k in o.name for k in ("granite", "sandstone", "joint")): continue
        n = len(V); V += [o.matrix_world @ v.co for v in o.data.vertices]; T += [[n + i for i in p.vertices] for p in o.data.polygons]
    B = BVHTree.FromPolygons(V, T); bad = []
    for x, y, z, dx, dy, dz in I["joints"]:
        d = Vector((dx, dy, dz)); p = Vector((x + DX, y, z)) - d * .1
        if B.ray_cast(p * F, d, .3 * F)[0] is None: bad.append((round(x + DX, 2), round(y, 2), round(z, 2), dx, dy))
    print("joints looked at", len(I["joints"]), "open to the dark:", len(bad), bad[:12]); json_dump = __import__("os").environ.get("JOINTS_OUT"); json_dump and open(json_dump, "w").write(str(bad))


def sawn(o, name):
    """The part of a stone that stands in a room is sawn, with a calm grain: the stone is cut where it passes from outdoors to indoors and the faces inside take the
    calm granite, in an object of their own (name: granite_in_...), so that they are baked with the rooms and always shown. Indoors, in the game's feet: 1.30 < y < 31.77, in the middle bay (26.43 < x < 44.43) only as far as the set-back glass at y = 29.78; and in from
    the inner face of the gable walls (their outer faces are outdoors)."""
    import bpy, bmesh
    from mathutils import Vector
    me = o.data; bm = bmesh.new(); bm.from_mesh(me)
    for axis, v in ((0, 1.15), (0, 26.43), (0, 44.43), (0, 69.72), (1, 1.30), (1, 29.78), (1, 31.77)):
        co = Vector(); no = Vector(); co[axis] = (v - DX if axis == 0 else v) * F; no[axis] = 1
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, dist=1e-6)
    def inside(f):
        c = f.calc_center_median() / F; x, y = c.x + DX, c.y; return 1.15 < x < 69.72 and 1.30 < y < (29.78 if 26.43 < x < 44.43 else 31.77)
    keep = {f.index for f in bm.faces if inside(f)}
    if keep:
        q = bm.copy(); q.faces.ensure_lookup_table(); q.faces.index_update(); bm.faces.index_update(); keep = {f.index for f in bm.faces if inside(f)}
        bmesh.ops.delete(q, geom=[f for f in q.faces if f.index not in keep], context="FACES"); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index in keep], context="FACES")
        new = bpy.data.meshes.new(name); q.to_mesh(new); q.free(); new.materials.append(bpy.data.materials["granite_in"]); [setattr(p, "material_index", 0) for p in new.polygons]
        n = bpy.data.objects.new(name, new); n.matrix_world = o.matrix_world.copy(); o.users_collection[0].objects.link(n)
    bm.to_mesh(me); bm.free()


SAWN = dict(granite_out="granite_in_ends", granite_recess="granite_in_recess", granite_frame="granite_in_frame")   # the indoor faces of the outdoor stones


def site(S):
    """The stone apron, the walk to the road, and the porch: steps and landings up to both doors, the lake terrace with its steps."""
    b = S["B"]; bx, many = b["bx"], b["many"]
    bx("apron", "flags_out", -16, -27, -2.10, 87, 57, APRON, 0, c="site"); bx("walk", "flags_out", 28.4, 57, -2.10, 42.4, 150, -1.53, 0, c="site")
    D_ = 28 * M_; P = []
    def stair(x0, x1, y, top, step, depth=1.15):
        """Treads going away from the house from y, down from `top` to the apron in even risers."""
        n = math.ceil((top - APRON) / STEP); r = (top - APRON) / n
        for k in range(1, n): P.append((x0, *sorted((y + step * depth * (k - 1), y + step * depth * k)), APRON - .01, x1, top - r * k))
        return r
    bx("porch_base", "flags_out", 30 * M_ - 7 * M_ + .005, 25 * M_ + .32, APRON - .01, 30 * M_ + 7 * M_ - .005, D_ + .05, -.39, 0, c="site")      # solid under the recess's paving
    front = stair(30 * M_ - 7 * M_ + .005, 30 * M_ + 7 * M_ - .005, D_ + .05, -.06, 1)                              # outside the set-back door: the paving in the recess is the landing
    x0, x1 = 17.2, 21.9                                                       # the side door: a landing from inside the wall, then steps
    bx("side_landing", "flags_out", x0, D_ - M_ + .001, APRON - .01, x1, D_ + 3.2, -.02, .01, c="site"); side = stair(x0, x1, D_ + 3.2, -.02, 1)
    bx("terrace", "flags_out", .04, -11., APRON - .01, 70.83, -.002, -.06, .02, c="site"); lake = stair(21.43, 49.43, -11., -.06, -1)
    for q in P: bx("step", "flags_out", q[0], q[1], q[3], q[4], q[2], q[5], .02, c="site")
    print("risers, inches: front", round(front * 12, 1), "side", round(side * 12, 1), "lake", round(lake * 12, 1))


SPAWNS = {"Front door": [30 * M_, 41., APRON, 270], "Foyer": [30 * M_, 22.0 * M_, 0, 270], "Great hall": [24.6 * M_, 7.5 * M_, 0, 10], "Kitchen": [10.2 * M_, 12.0 * M_, 0, 250], "Library landing": [30 * M_, 19.5 * M_, 10 * M_, 270],
          "Main bedroom": [45.5 * M_, 7.5 * M_, 0, 5], "Office": [43.0 * M_, 7.0 * M_, 10 * M_, 10], "Loft": [32.0 * M_, 15.0 * M_, 18 * M_, 250], "Mudroom": [15.0 * M_, 22.5 * M_, 0, 75], "Lake terrace": [30 * M_, -6.0, -.06, 90]}


def standing(objs):
    """Each place a visitor is put has a floor under it and nothing within 0.9 ft up to head height."""
    import bpy
    from mathutils import Vector
    dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene; ok = True
    for n, (x, y, z, yaw) in SPAWNS.items():
        hit, p, *_ = sc.ray_cast(dg, Vector((x, y, z + 3)) * F, Vector((0, 0, -1)))
        floor = p.z / F if hit else None; near = []
        for h in (.6, 2.0, 3.5, 5.0, 6.0):
            for k in range(16):
                a = k * math.pi / 8; h2, p2, _, _, o, _ = sc.ray_cast(dg, Vector((x, y, z + h)) * F, Vector((math.cos(a), math.sin(a), 0)), distance=.9 * F)
                if h2: near.append(o.name)
        if floor is None or abs(floor - z) > .12 or near: ok = False
        print(f"spawn {n:16s} floor {floor if floor is None else round(floor, 2)} (z {round(z, 2)}) near {sorted(set(near))}")
    print("spawns free:", ok)


def roofed():
    """Seen from above, the house and its eaves are roof stone or chimney: rays straight down on a .25 ft grid over the roof's own rectangle.
    A ray that goes down the open joint between two slabs (.044 ft in the model) is not a fault: one .06 ft to each side must then meet the roof."""
    import bpy
    from mathutils import Vector
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene; o = bpy.data.objects["granite_roof"]; co = [o.matrix_world @ v.co / F for v in o.data.vertices]
    x0, x1 = min(v.x for v in co), max(v.x for v in co); y0, y1 = min(v.y for v in co), max(v.y for v in co); n = bad = joint = 0; who = {}
    def down(x, y): hit, p, _, _, q, _ = sc.ray_cast(dg, Vector((x, y, 80)) * F, Vector((0, 0, -1))); return hit, p, q, hit and q.name in ("granite_roof", "granite_chimney")
    for i in range(int((x1 - x0 - .1) / .25) + 1):
        for j in range(int((y1 - y0 - .1) / .25) + 1):
            x, y = x0 + .05 + .25 * i, y0 + .05 + .25 * j; hit, p, q, good = down(x, y); n += 1
            if not good and down(x - .06, y)[3] and down(x + .06, y)[3]: joint += 1
            elif not good: bad += 1; k = q.name if hit else "nothing"; who.setdefault(k, []).append((round(x, 2), round(y, 2), round(p.z / F, 2) if hit else None))
    print("rays down over the roof:", n, "| down an open joint between slabs:", joint, "| first hit not roof stone or chimney:", bad, {k: (len(v), v[:6]) for k, v in who.items()})
    if bad: FAILED.append(f"{bad} rays from above do not meet roof or chimney first")


def outward():
    """Every closed piece of every mesh in the house and its furniture is solid outwards (a positive signed volume); inside out it shows as a black hole.
    The two halves sawn() makes of a stone are joined first, so that they are judged as the whole stone. An open sheet is drawn from one side only in the game:
    a basin's, tub's or sink's faces must look up or in to the middle of the bowl; any other's outwards, as a solid with its openings capped (tubes' ends, the
    heater column's fire openings); a flat sheet's to the side where a ray from it gets further; flame cards are drawn from both. Open meshes are listed."""
    import bpy, bmesh
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get(); n = 0; bad = {}; P = []; V, T = [], []; G = {}
    halves = {v: k for k, v in SAWN.items()}
    for o in [*bpy.data.collections["house"].objects, *bpy.data.collections["furniture"].objects]:
        if o.type in ("MESH", "CURVE"): G.setdefault(halves.get(o.name, o.name), []).append(o)
    for key, objs in G.items():
        g = bmesh.new(); name = key.split(".")[0]
        for o in objs:
            e = o.evaluated_get(dg); me = bpy.data.meshes.new_from_object(e) if o.type == "CURVE" else o.data.copy(); me.transform(o.matrix_world)
            if o.matrix_world.to_3x3().determinant() < 0: me.flip_normals()
            g.from_mesh(me); bpy.data.meshes.remove(me)
        if len(objs) > 1: bmesh.ops.remove_doubles(g, verts=g.verts[:], dist=2e-5)
        g.verts.index_update(); g.faces.ensure_lookup_table()
        if not name.startswith("flame"): k = len(V); V += [v.co.copy() for v in g.verts]; T += [[k + v.index for v in f.verts] for f in g.faces]
        seen = set()
        for f0 in g.faces:
            if f0 in seen: continue
            seen.add(f0); todo = [f0]; isle = []
            while todo:
                f = todo.pop(); isle.append(f)
                for e in f.edges:
                    for q in e.link_faces:
                        if q not in seen: seen.add(q); todo.append(q)
            o0 = isle[0].verts[0].co; vol = sum((f.verts[0].co - o0).dot((a.co - o0).cross(b.co - o0)) for f in isle for a, b in zip(f.verts[1:], f.verts[2:])) / 6
            rim = [l for f in isle for l in f.loops if len(l.edge.link_faces) == 1]
            if not rim and all(len(e.link_faces) == 2 for f in isle for e in f.edges):
                n += 1
                if vol <= 0: bad[key] = bad.get(key, 0) + 1
                continue
            if rim:                                                     # the volume with a cone over each open edge: a closed surface again
                c = sum((l.vert.co for l in rim), Vector()) / len(rim)
                vol += sum((c - o0).dot((l.link_loop_next.vert.co - o0).cross(l.vert.co - o0)) for l in rim) / 6
            F_ = []
            for f in isle:
                p = [v.co.copy() for v in f.verts]; a = sum(((p[i] - p[0]).cross(p[i + 1] - p[0]) for i in range(1, len(p) - 1)), Vector()) * .5
                if a.length > 1e-10: F_.append((sum(p, Vector()) / len(p), a.normalized(), a.length))
            if F_: P.append((name, F_, vol))
        g.free()
    print("closed pieces:", n, "| inside out:", sum(bad.values()), bad)
    if bad: FAILED.append(f"inside out: {bad}")
    B = BVHTree.FromPolygons(V, T); R = {}
    def free(p, d): hit = B.ray_cast(p + d * 2e-4, d)[3]; return 1e9 if hit is None else hit
    for name, F_, vol in P:
        total = sum(a for *_, a in F_)
        if name.startswith("flame"): rule, q = "two-sided cards", 1.
        elif name in ("basin", "bath", "tub", "sink_bowl"):
            lo, hi = ([f(c[k] for c, *_ in F_) for k in range(3)] for f in (min, max)); mid = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, hi[2] + .1))
            rule, q = "a bowl: up or to its middle", sum(a for c, d, a in F_ if d.dot(mid - c) > 0) / total
        elif abs(vol) > 1e-3 * total ** 1.5: rule, q = "outwards, openings capped", 1. if vol > 0 else 0.
        else: rule, q = "flat: to the open side", sum(a for c, d, a in F_ if free(c, d) >= free(c, -d)) / total
        R.setdefault((name, rule), []).append(q)
    wrong = []
    for (name, rule), L in sorted(R.items()):
        no = sum(q < (.99 if rule.startswith("a bowl") else .5) for q in L)
        print(f"open sheets {name:18s} {len(L):4d} | {rule:28s} | right way, by area: {min(L):.2f} to {max(L):.2f} | wrong: {no}")
        if no: wrong.append(f"{no} open {name}")
    if wrong: FAILED.append(f"inside out: {wrong}")


def rails(I):
    """The stair's handrail, from its own line: over each flight's nosings and along each landing's edge its top stands 900 to 1,070 mm. A landing's edge is
    the run between the two corner bends. In the bend up to the next flight no rail can meet both figures (the first nosing stands one 200 mm riser above the
    landing, the two limits are 170 mm apart): its height over the landing is printed, not held to a limit."""
    import bpy
    Z = Y = lambda m: m * M_; T = Y(I["T"]); found = 0
    for o in bpy.data.objects:
        if "rail" not in o: continue
        k = o["rail"]; _, (xa, ya, xb, yb), zz = I["land"][k]; found += 1; R = o.data.bevel_depth / F
        Q = [o.matrix_world @ q.co.to_3d() / F for q in o.data.splines[0].points]
        P = [a.lerp(b, t / 40) for a, b in zip(Q, Q[1:]) for t in range(41)]
        x0_, x1_ = sorted((Q[0].x, Q[-1].x))
        L = [("landing", [p.z + R - Z(zz) for p in P if p.y >= Y(ya) and x0_ + .3 < p.x < x1_ - .3])]
        print(f"rail, bends at landing {k + 1}: up to {max(p.z + R - Z(zz) for p in P if p.y >= Y(ya)) * 304.8:.1f} mm over the landing, at the next flight's first nosing")
        for j in (2 * k, 2 * k + 1):
            _, x0, x1, yf, s, n, z0, z1 = I["flights"][j]; r = Z(z1 - z0) / (n + 1); lo, hi = sorted((Y(yf) + s * .1, Y(yf) + s * (T * n - (.1 if Y(yf) + s * T * n < Y(ya) - .01 else 0))))
            L.append((f"flight {j + 1}", [p.z + R - (Z(z0) + r + (p.y - Y(yf)) * s * r / T) for p in P if lo <= p.y <= hi and (p.x - DX > (38 + 48) / 2 * M_ - 30 * M_) == (x0 > 40)]))
        for n, h in L:
            a, b = min(h) * 304.8, max(h) * 304.8; print(f"rail over {n} {k + 1 if n == 'landing' else ''}: {a:.1f} to {b:.1f} mm")
            if a < 900 or b > 1070: FAILED.append(f"rail over {n}: {a:.1f} to {b:.1f} mm, wanted 900 to 1070")
    if found != len(I["land"]): FAILED.append(f"{found} stair rails found")


def buried():
    """No lamp stands inside a solid, and no downlight, shade's glow or canopy is wholly inside one (what a buried lamp lights bleeds out through the light map).
    A point is inside when two or more of six skew rays from it hit the back of a face first."""
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get(); V, T = [], []
    for o in [*bpy.data.collections["house"].objects, *bpy.data.collections["furniture"].objects]:
        if o.type != "MESH" or o.name.startswith("flame"): continue
        e = o.evaluated_get(dg); me = e.to_mesh(); n = len(V); flip = o.matrix_world.to_3x3().determinant() < 0
        V += [o.matrix_world @ v.co for v in me.vertices]; T += [[n + i for i in (reversed(p.vertices) if flip else p.vertices)] for p in me.polygons]; e.to_mesh_clear()
    B = BVHTree.FromPolygons(V, T); D_ = [Vector(d).normalized() for d in ((.91, .33, .25), (-.87, .41, .28), (.23, -.93, .29), (-.31, -.26, .91), (.37, .22, -.90), (-.57, -.64, -.51))]
    def inside(p):
        back = 0
        for d in D_:
            _, n, *_ = B.ray_cast(p, d)
            back += n is not None and n.dot(d) > 0
        return back >= 2
    lamps = bad = 0; fit = whole = 0
    for o in bpy.data.collections["lights"].objects:
        p = o.matrix_world.translation
        if o.type == "LIGHT" and o.data.type != "SUN":
            lamps += 1
            if inside(p): bad += 1; print("LAMP INSIDE A SOLID", o.name, [round(v / F, 2) for v in p])
        elif o.type == "MESH" and o.name.split(".")[0] in ("dl", "glow", "canopy"):
            fit += 1
            if all(inside(o.matrix_world @ v.co) for v in o.data.vertices): whole += 1; print("FITTING INSIDE A SOLID", o.name, [round(v / F, 2) for v in o.matrix_world @ o.data.vertices[0].co])
    print("lamps:", lamps, "inside a solid:", bad, "| fittings:", fit, "wholly inside one:", whole)
    if bad or whole: FAILED.append(f"{bad} lamps and {whole} fittings inside a solid")


def build():
    import bpy, numpy as np
    from mathutils import Matrix, Vector
    bpy.context.preferences.filepaths.save_version = 0
    I = json.loads((D / "scene.json").read_text()); (D / "textures").mkdir(exist_ok=True); V.mkdir(exist_ok=True)
    for p in (MAIN / "out/textures").iterdir():
        if p.suffix in (".jpg", ".png"): shutil.copy2(p, D / "textures" / p.name)
    S = scene_module(); b = S["v2"]("blender/build_scene.py", "\nmain()"); S["B"] = b; S["materials"](b); sc = bpy.context.scene
    S["house"](b); S["furnish"](b, I); __import__("rooms").balance(b, I["rooms"])
    H, Fur, L = (b["col"](n) for n in ("house", "furniture", "lights"))
    for o in list(H.objects):                                                           # the lime cores are no stone: they stay when the loose stones take the granite's place
        if o.name in NAMES: o.name = NAMES[o.name]
        elif o.name.startswith("core_"): o.name = "joint_" + o.name
    for o in list(H.objects):
        if o.name in SAWN: sawn(o, SAWN[o.name])
    HT = __import__("rockhouse.heater", fromlist=["x"]); col_ = bpy.data.objects["heater_column"]; col_["grid_nt"] = int(HT.Column().sk.rho.shape[1])
    Vh = HT.Column().mesh()[0]; zf = float(-(Vh[:, 2].min()) + HT.FB["zf"]); hx, hy = (37 - 30) * M_ - 2.9 + DX, 7.5 * M_
    bpy.data.objects.remove(bpy.data.objects["fire"])                                   # the fire's light is live in the game
    site(S)
    for o in Fur.objects:                                                # the outer doors' pulls go with their open leaves
        n = o.name.split(".")[0]
        if not (n == "pull_out" or n.startswith("pull_lake")): continue
        co = [o.matrix_world @ v.co for v in o.data.vertices]; x = sum(v.x for v in co) / len(co) / F
        key = "lake_" + n[-1] if n.startswith("pull_lake") else "side" if x < -10 else "front"; hx_, hy_, deg = I["hinges"][key]; h_ = Vector((hx_ * F, hy_ * F, 0))
        o.matrix_world = Matrix.Translation(h_) @ Matrix.Rotation(math.radians(deg), 4, "Z") @ Matrix.Translation(-h_) @ o.matrix_world
    # everything into the game's feet
    bpy.context.view_layer.update()
    for c in (H, Fur, L):
        for o in c.objects: o.location.x += DX * F
    bpy.context.view_layer.update()
    clashes(I); doorways(I); standing(SPAWNS); joints(I); roofed(); outward(); rails(I); buried()
    w = bpy.data.worlds.new("sky"); sc.world = w
    d = bpy.data.lights.new("sun", "SUN"); d.energy = 4.2; d.angle = math.radians(.6); d.color = (1, .92, .81); sun = bpy.data.objects.new("sun", d); L.objects.link(sun); sun.rotation_euler = (math.radians(58), 0, math.radians(-35))
    bpy.ops.wm.save_as_mainfile(filepath=str(D / "v3_look.blend"), compress=True)

    # ------------------------------------------------------------ the game's materials
    MAT = b["MAT"]
    for n, c in COLOURS.items():
        m = bpy.data.materials[n]; next(q for q in m.node_tree.nodes if q.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (*c, 1)
    for n in ("glass_bath", "glass_door"): m = bpy.data.materials["glass"].copy(); m.name = n
    m = bpy.data.materials["frosted"].copy(); m.name = "glass_frost"
    special = dict(granite_sills="granite_smooth", granite_roof="granite_roof", granite_chimney="granite_roof", deck1="oak_floor", deck2="oak_floor")
    for c in (H, Fur, L):
        for o in c.objects:
            if o.type not in ("MESH", "CURVE"): continue
            for k, m in enumerate(o.data.materials):
                if m is None: continue
                n = special.get(o.name) if c == H and o.name in special else MATS.get(m.name)
                if o.name in ("glass_bath", "glass_door") and m.name == "glass": n = o.name
                if o.name == "glass_frost" and m.name == "frosted": n = "glass_frost"
                if n: o.data.materials[k] = bpy.data.materials[n]
    # every other pane (guards, shower screens) joins H_glass: the game knows four glass objects
    extra = [o for o in [*Fur.objects, *H.objects] if o.type == "MESH" and o.name not in ("glass", "glass_bath", "glass_door", "glass_frost") and o.data.materials and o.data.materials[0].name == "glass"]
    dg = bpy.context.evaluated_depsgraph_get(); g = bpy.data.objects["glass"]
    meshes = []
    for o in extra: me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(o.matrix_world); meshes.append(me)
    for o in extra: bpy.data.objects.remove(o)
    import bmesh
    bm = bmesh.new(); bm.from_mesh(g.data); inv = g.matrix_world.inverted()
    for me in meshes: me.transform(inv); bm.from_mesh(me)
    bm.to_mesh(g.data); bm.free(); g.data.materials.clear(); g.data.materials.append(bpy.data.materials["glass"])
    fl = [o for o in H.objects if o.name.startswith("flame")]                             # the four flame cards as one object
    bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in fl]; bpy.context.view_layer.objects.active = fl[0]; bpy.ops.object.join(); fl[0].name = "fire_cards"
    # one porch object for the light bake (the apron, walk, steps: bounce light only)
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); site_ = list(b["col"]("site").objects)
    bm = bmesh.new()
    for o in site_: me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(o.matrix_world); me.materials.clear(); bm.from_mesh(me)
    me = bpy.data.meshes.new("porch"); bm.to_mesh(me); bm.free(); me.materials.append(bpy.data.materials["flags_out"]); porch = bpy.data.objects.new("porch", me); b["col"]("site").objects.link(porch)
    for m in bpy.data.materials: m.use_fake_user = True
    bpy.ops.wm.save_as_mainfile(filepath=str(D / "rockhouse_v3.blend"), compress=True)

    # ------------------------------------------------------------ model.json, layout.json, site.glb, house.glb
    model = dict(version="v3", p=dict(plan=dict(length=round(60 * M_, 4), depth=round(28 * M_, 4)),
                                      levels=dict(grade=APRON, rock=-2 * M_, main=0.0, second=round(10 * M_, 4), attic=round(18 * M_, 4), floor_depth=.95, ceiling=round(10 * M_ - .95, 3), hall_ceiling=round(18 * M_ - .95, 3))),
                 ridge=round(I["top"], 4), rooms=I["rooms"], heater=dict(c=[round(hx, 4), round(hy, 4)], firebox=dict(HT.FB, zf=round(zf, 3))), roof_zones=[[-1.0, round(60 * M_ + 1, 2), -1.0, round(28 * M_ + 1, 2)]])
    (D / "model.json").write_text(json.dumps(model, indent=1))
    ev = exporter(); site_ = [o for o in b["col"]("site").objects if o.name != "porch"]
    groups = dict(S_apron=[o for o in site_ if o.name == "apron"], S_walk=[o for o in site_ if o.name == "walk"], S_porch=[o for o in site_ if o.name not in ("apron", "walk")])
    S_ = [ev["join"](n, [ev["process"](o) for o in os_]) for n, os_ in groups.items()]; ev["export"](V / "site.glb", S_)
    for o in S_: bpy.data.objects.remove(o)
    lights = [dict(p=[round(x / F, 2) for x in o.location], w=round(o.data.energy, 1), size=round(o.data.size, 2)) for o in L.objects if o.type == "LIGHT" and o.data.type == "AREA"]
    bpy.context.view_layer.update(); sd = sun.matrix_world.to_3x3() @ Vector((0, 0, -1))
    json.dump(dict(units="feet, x east, y north, z up", trees=[], lights=lights, sun_dir=list(sd), spawns={k: [round(q, 2) for q in v] for k, v in SPAWNS.items()}), open(V / "layout.json", "w"))
    print("lights", len(lights))
    house, rooms_ = [], {}
    for o in list(H.objects): house.append(ev["join"]("H_" + o.name, [ev["process"](o)]))
    for o in list(Fur.objects) + [o for o in L.objects if o.type in ("MESH", "CURVE")]:
        m = ev["process"](o)
        if not len(m.polygons): continue
        co = np.array([v.co for v in m.vertices]) / F; x, z = co[:, 0].mean(), co[:, 2].min(); lv = "3" if z > 18 * M_ - 1.5 else "2" if z > 10 * M_ - 1.5 else "1"; rooms_.setdefault(f"F_{lv}_{'W' if x < 26 else 'H' if x < 45 else 'E'}", []).append(m)
    fur = [ev["join"](k, ms) for k, ms in sorted(rooms_.items())]; ev["export"](V / "house.glb", house + fur)
    print("VIEWER house objects", len(house), "furniture", len(fur), "tris", sum(len(p.vertices) - 2 for o in house + fur for p in o.data.polygons))
    print([o.name for o in house + fur])
    if FAILED: print("CHECK FAILED:", FAILED); raise AssertionError(FAILED)


if __name__ == "__main__":
    if sys.argv[1:] == ["flicker"]: sys.path.insert(0, str(HERE)); import flicker; raise SystemExit(flicker.main(D))
    try: import bpy  # noqa: F401
    except ImportError:
        solids(); r = subprocess.run(["blender", "-b", "--python-exit-code", "1", "-P", __file__]).returncode
        if r: raise SystemExit(r)
        subprocess.run([sys.executable, str(HERE / "pieces.py")], check=True, env={**os.environ, "RH_MAIN": str(MAIN)})       # the check below reads the loose stones too
        sys.path.insert(0, str(HERE)); import flicker; raise SystemExit(flicker.main(D))
    build()
