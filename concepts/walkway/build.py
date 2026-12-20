"""Walkway concept: the gallery made a full H and the two spirals moved to the front corners of the entry, so that from the door the heater
stands front and centre with the walkway overhead. Opens the built house, moves the stairs (and their rim guards and well linings), fills the
old wells, cuts the new ones, extends the gallery legs north to the stairs, rearranges the basement bay, and renders the six shared views.

    blender -b out/rockhouse.blend --python-exit-code 1 -P concepts/walkway/build.py -- --option A|B|C|D [--quick] [--view entry|...] [--spp 64] [--check]

A today (unchanged). B corner stairs, H walkway, north windows kept. C as B, the four corner north windows filled with ashlar. D as B, the
basement pier ring replaced by a round sandstone room with two arched openings. Dimensions: walk.py. Output: out/walkway_concepts/<opt>_<view>.png
"""
import math
import sys
from math import cos, sin, radians, degrees, pi
from pathlib import Path

import bmesh
import numpy as np
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parent / "heater")]
import walk as W                                                            # noqa: E402
import common as C                                                          # noqa: E402  (concepts/heater/common.py: materials, Acc, carve, render)
bpy = C.bpy; F = C.F
OPT = C.arg("--option", "A"); C.OUT = Path(W.OUT)
HOUSE_SKIP = ("sandstone", "granite", "glass", "window", "spiral", "bannister", "well_linings", "heater", "gallery", "terrain", "site", "apron", "walkway")


# ---------------------------------------------------------------- mesh islands of the house's merged objects
def _islands(o):
    """World coordinates (ft) and an island id per vertex."""
    me = o.data; n = len(me.vertices); co = np.empty(n * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    M = np.array(o.matrix_world); co = (co @ M[:3, :3].T + M[:3, 3]) / F
    ed = np.empty(len(me.edges) * 2, np.int64); me.edges.foreach_get("vertices", ed); ed = ed.reshape(-1, 2); par = np.arange(n)
    def find(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    for a, b in ed:
        ra, rb = find(a), find(b)
        if ra != rb: par[ra] = rb
    return co, np.array([find(i) for i in range(n)])


def pick(name, pred):
    """Vertex mask of the islands of object `name` for which pred(co_of_island) is true."""
    o = bpy.data.objects[name]; co, rt = _islands(o); m = np.zeros(len(co), bool)
    for r in np.unique(rt):
        s = rt == r
        if pred(co[s]): m |= s
    return o, m


def in_box(b): return lambda c: (c.min(0) >= np.array(b[:3])).all() and (c.max(0) <= np.array(b[3:])).all()


def in_ring(cx, cy, r0, r1, z0, z1):
    def f(c):
        d = np.hypot(c[:, 0] - cx, c[:, 1] - cy); return d.min() >= r0 and d.max() <= r1 and c[:, 2].min() >= z0 and c[:, 2].max() <= z1
    return f


def move_islands(name, pred, dx, dy):
    o, m = pick(name, pred); me = o.data; co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    co[m, 0] += dx * F; co[m, 1] += dy * F; me.vertices.foreach_set("co", co.ravel()); me.update(); print("MOVED", name, int(m.sum()), "verts"); return int(m.sum())


def delete_islands(name, pred):
    o, m = pick(name, pred); bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.nonzero(m)[0]], context="VERTS"); bm.to_mesh(o.data); bm.free(); o.data.update()
    print("DELETED", name, int(m.sum()), "verts")


def hole_poly(name, c, z0, z1, r0=4.8, r1=6.4):
    """The rim of a round hole in a slab object: its vertices near the old well, sorted round (plan), and the slab's z range there."""
    o = bpy.data.objects[name]; co, _ = _islands(o); d = np.hypot(co[:, 0] - c[0], co[:, 1] - c[1])
    s = (d > r0) & (d < r1) & (co[:, 2] > z0) & (co[:, 2] < z1); P = co[s]
    if not len(P): print("NO HOLE", name, c, z0, z1); return None, None, None
    a = np.round(np.degrees(np.arctan2(P[:, 1] - c[1], P[:, 0] - c[0])), 4); u, i = np.unique(a, return_index=True)
    poly = [(float(P[k, 0]), float(P[k, 1])) for k in i]; r = float(np.hypot(P[:, 0] - c[0], P[:, 1] - c[1]).mean())
    print("HOLE", name, len(poly), "pts r", round(r, 3), "+-", round(float(np.hypot(P[:, 0] - c[0], P[:, 1] - c[1]).std()), 4), "z", round(float(P[:, 2].min()), 3), round(float(P[:, 2].max()), 3))
    return poly, (float(P[:, 2].min()), float(P[:, 2].max())), r


# ---------------------------------------------------------------- cutting, clearing and moving whole objects
def cutter(kind, c, r, z0, z1, n=144):
    me = bpy.data.meshes.new("wcut")
    if kind == "cyl":
        V = [((c[0] + r * cos(2 * pi * i / n)) * F, (c[1] + r * sin(2 * pi * i / n)) * F, z * F) for z in (z0, z1) for i in range(n)]
        me.from_pydata(V, [], [list(range(n))[::-1], list(range(n, 2 * n))] + [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)])
    ct = bpy.data.objects.new("wcut", me); bpy.context.scene.collection.objects.link(ct); ct.hide_render = ct.hide_viewport = True; return ct


def cut(objs, ct, tag="cut"):
    for o in objs:
        m = o.modifiers.new(tag, "BOOLEAN"); m.operation = "DIFFERENCE"; m.object = ct; m.solver = "EXACT"
    print("CUT", tag, [o.name for o in objs])


def house_hits(box, skip=HOUSE_SKIP, extra=()):
    out = []
    for o in list(bpy.data.collections["house"].all_objects) + [bpy.data.objects[n] for n in extra if n in bpy.data.objects]:
        if o.type != "MESH" or (o.name.startswith(skip) and o.name not in extra): continue
        if C._hit(C._bb(o), box) and o not in out: out.append(o)
    return out


def objs_where(pred, colls=("furniture", "lights")):
    out = []
    for cn in colls:
        cc = bpy.data.collections.get(cn)
        for o in (cc.all_objects if cc else []):
            b = C._bb(o); m = [(b[i] + b[i + 3]) / 2 for i in range(3)]
            if pred(o, b, m) and o not in out: out.append(o)
    return out


def remove(objs, why):
    print("REMOVE", why, sorted(o.name for o in objs))
    for o in objs: bpy.data.objects.remove(o, do_unlink=True)


def xform(objs, M, why):
    """Apply a rigid move given in feet (4x4 Matrix) to whole objects."""
    S = Matrix.Scale(F, 4); Si = Matrix.Scale(1 / F, 4); Mm = S @ M @ Si
    for o in objs: o.matrix_world = Mm @ o.matrix_world
    print("XFORM", why, sorted(o.name for o in objs))


def about(p, deg, to):
    return Matrix.Translation(Vector((to[0], to[1], 0))) @ Matrix.Rotation(radians(deg), 4, "Z") @ Matrix.Translation(Vector((-p[0], -p[1], 0)))


# ---------------------------------------------------------------- materials
def mats():
    C.materials()
    for n in ("ceiling", "downlight", "honed_black", "oak_floor", "flags", "black_steel", "leather", "ashlar", "sandstone", "mortar", "drywall", "oak_x", "brushed_steel", "glass"):
        if bpy.data.materials.get(n): C.MAT[n] = bpy.data.materials[n]
    C.emit("cove", (1.0, .80, .58), 4.0)


# ---------------------------------------------------------------- guards in the house style: glass on a brushed steel shoe, steel cap rail
def guard_x(acc, x, y0, y1, z=14.0, panel=4.0):
    """Guard along the line x = const (glass 2 in thick about x), from y0 to y1."""
    n = max(1, math.ceil((y1 - y0) / panel - 1e-6)); L_ = (y1 - y0) / n
    for i in range(n): acc.box("glass", (x - .027, y0 + i * L_ + .015, z + .03, x + .028, y0 + (i + 1) * L_ - .015, z + 3.43), j=0, holes=[])
    acc.box("brushed_steel", (x - .063, y0, z, x + .117, y1, z + .3), j=0, holes=[]); acc.box("brushed_steel", (x - .028, y0, z + 3.4, x + .082, y1, z + 3.5), j=0, holes=[])


def guard_y(acc, y, x0, x1, z=14.0):
    acc.box("glass", (x0 + .03, y - .028, z + .03, x1 - .03, y + .028, z + 3.43), j=0, holes=[])
    acc.box("brushed_steel", (x0, y - .09, z, x1, y + .09, z + .3), j=0, holes=[]); acc.box("brushed_steel", (x0, y - .055, z + 3.4, x1, y + .055, z + 3.5), j=0, holes=[])


def downlight(acc, x, y, z, power=60, deg=60, down=True):
    acc.prism("downlight", W.circle(x, y, .2, 24), z - .02 if down else z, z if down else z + .02, "z", j=0)
    C.spot(f"wdl_{x:.0f}_{y:.0f}_{z:.0f}", (x, y, z - .05 if down else z + .05), (x, y, z - 10 if down else z + 10), power, deg, .7)


# ---------------------------------------------------------------- B: the stairs to the corners, wells moved, the H legs
def move_stairs():
    for side in "WE":
        nm = "west" if side == "W" else "east"
        for part in ("treads", "structure", "rail", "glass", "fixings", "antislip", "grit"):
            o = bpy.data.objects.get(f"spiral_stair_{nm}_{part}")
            if o: o.location.y += W.DY * F
        cx, cy = W.OLD[side]
        for name in ("bannister_glass", "bannister_metal"):                 # the rim guards at the main floor and the attic go with the stair
            for z0, z1 in ((-.5, 3.8), (27.5, 31.8)): move_islands(name, in_ring(cx, cy, 4.6, 6.3, z0, z1), 0, W.DY)
        move_islands("well_linings", in_ring(cx, cy, 5.0, 6.2, -2.5, 28.5), 0, W.DY)
        # lights or furniture standing in the old well (none expected: it was a void)
        objs = objs_where(lambda o, b, m: math.hypot(m[0] - cx, m[1] - cy) < 5.0 and -13.0 < m[2] < 36.0)
        if objs: xform(objs, Matrix.Translation(Vector((0, W.DY, 0))), f"with the {side} stair")


def fill_old_wells(accF):
    """Close the old holes in the main floor, the basement ceiling, the hall ceiling and the attic floor with the slab's own material,
    exactly to the hole's rim (the flags and oak textures are procedural in object space, so the patch is seamless)."""
    radii = {}
    for side in "WE":
        c = W.OLD[side]
        for name, z0, z1, mat in (("floor_flags", -.3, .1, "flags"), ("ceilings", -2.1, -1.8, "ceiling"), ("ceilings", 23.9, 24.2, "ceiling"), ("floor_oak", 27.7, 28.1, "oak_floor")):
            P, zz, r = hole_poly(name, c, z0, z1)
            if P is None: continue
            accF.prism(mat, P, zz[0], zz[1], "z", j=0); radii[(name, z0)] = r
    return radii


def cut_new_wells(fill_objs, radii):
    for side in "WE":
        c = W.NEW[side]
        for (z0, z1), slabs in (((-2.3, .3), (("floor_flags", -.3), ("ceilings", -2.1))), ((23.8, 28.3), (("ceilings", 23.9), ("floor_oak", 27.7)))):
            box = (c[0] - 6, c[1] - 6, z0, c[0] + 6, c[1] + 6, z1); done = set()
            for name, zk in slabs:                                          # the slabs: the same radius as their old hole
                r = radii.get((name, zk), W.WELL); o = bpy.data.objects[name]
                cut([o], cutter("cyl", c, r, zk - .1, zk + .45), f"well_{side}_{name}_{zk}"); done.add(name)
            fills = [o for o in fill_objs if C._hit(C._bb(o), box)]
            if fills: cut(fills, cutter("cyl", c, W.WELL, z0, z1), f"well_{side}_fill_{z0}")
            rest = [o for o in house_hits(box) if o.name not in done and not o.name.startswith(("drywall_shell", "partitions", "floor_", "ceilings", "thresholds"))]
            if rest: cut(rest, cutter("cyl", c, W.WELL + .5, z0, z1), f"well_{side}_services_{z0}")


def clear_new_wells():
    for side in "WE":
        cx, cy = W.NEW[side]
        remove(objs_where(lambda o, b, m: math.hypot(m[0] - cx, m[1] - cy) < 5.6 and -2.6 < m[2] < 45.0), f"in the new {side} well")


def old_tips():
    """Take out today's gallery tips (y 28-32.25, the old wells cut from them), their fascias and guards."""
    for side in "WE":
        x0, x1 = (37.9, 44.95) if side == "W" else (67.05, 74.1)
        tip = (x0, 28.04, 11.5, x1, 33.0, 17.7)
        for name in ("gallery_well_fascia", "gallery_fascia", "bannister_glass", "bannister_metal"): delete_islands(name, in_box(tip))
        ct = cutter("box", (0, 0), 0, 0, 0); me = ct.data; bx = (x0 - .1 if side == "W" else 67.25, 28.0, 11.5, 44.75 if side == "W" else x1 + .1, 33.0, 14.1)
        V = [(x * F, y * F, z * F) for z in (bx[2], bx[5]) for y in (bx[1], bx[4]) for x in (bx[0], bx[3])]
        me.from_pydata(V, [], [[0, 2, 3, 1], [4, 5, 7, 6], [0, 1, 5, 4], [2, 6, 7, 3], [0, 4, 6, 2], [1, 3, 7, 5]])
        cut([bpy.data.objects["gallery_deck_under"], bpy.data.objects["floor_oak"]], ct, f"tip_{side}")


def legs(acc):
    """The H: each leg runs on north from the bridge to its stair, 6 ft wide, cut round the well; the stair steps off onto it."""
    a1, a2 = W.leg_angles(); ye = W.leg_end(); s0, s1 = W.DECK[0], W.DECK[1]
    for side in "WE":
        P = W.leg_poly(side); cx, cy = W.NEW[side]; mx = (lambda x: x) if side == "W" else (lambda x: 112.0 - x)
        acc.prism("drywall", P, s0, s1, "z", j=0); acc.prism("oak_floor", P, s1, W.DECK[2], "z", j=0)
        b0, b1 = (a2, a1) if side == "W" else (180 - a1, 180 - a2)
        acc.prism("oak_x", W.ring_sector(cx, cy, W.FASCIA[0], W.FASCIA[1], b0, b1, 40), 11.9, 14.02, "z", j=0)       # fascia round the cut
        xe = W.NEW["W"][0] - math.sqrt(W.FASCIA[0] ** 2 - (cy - ye) ** 2)                                           # the tip's end, at the well (west; mirrored)
        xa, xb = sorted((mx(W.WALL_W), mx(xe))); acc.box("oak_x", (xa, ye, 11.9, xb, ye + .2, 14.02), j=0, holes=[])
        ym = cy - math.sqrt(W.FASCIA[1] ** 2 - .2 ** 2) + .05                                                       # inner fascia meets the round one
        xa, xb = sorted((mx(44.7), mx(44.9))); acc.box("oak_x", (xa, 29.249, 11.9, xb, ym, 14.02), j=0, holes=[])
        # guards: the inner edge (from the bridge's corner post to the stair's step-off), the tip's end between the well and the wall
        gx = mx(44.7); yg = cy - math.sqrt((W.WELL + .12) ** 2 - .1 ** 2) - .15
        n = max(1, math.ceil((yg - 28.03) / 4.0)); Lp = (yg - 28.03) / n
        for i in range(n): acc.box("glass", (gx - .027, 28.03 + i * Lp + .015, 14.03, gx + .028, 28.03 + (i + 1) * Lp - .015, 17.43), j=0, holes=[])
        acc.box("brushed_steel", (gx - .063, 29.141, 14.0, gx + .117, yg, 14.3), j=0, holes=[]); acc.box("brushed_steel", (gx - .028, 29.141, 17.4, gx + .082, yg, 17.5), j=0, holes=[])
        xa, xb = sorted((mx(38.7), mx(xe - .03))); guard_y(acc, ye, xa, xb)
        for y in (32.0, 36.5): downlight(acc, mx(41.35), y, W.DECK[0], power=45)                                    # downlights in the new soffit


def basement(opt):
    """The stairs land in the north corners; the bar goes to the east side, the wine wall to the middle of the north wall and its return
    south along the west wall; the lounge stays (D: 2.5 ft north, clear of the round wall)."""
    bx = W.BAR["region"]
    inbar = lambda b: bx[0] < (b[0] + b[3]) / 2 < bx[2] and bx[1] < (b[1] + b[4]) / 2 < bx[3] and -14.5 < (b[2] + b[5]) / 2 < -1.5
    bar = objs_where(lambda o, b, m: inbar(b))
    bar += [o for o in bpy.data.objects if o.name.startswith(("bar_", "bb_", "bglass", "fridge_", "ice_", "sink_")) and o not in bar and inbar(C._bb(o))]
    xform(bar, about(W.BAR["pivot"], W.BAR["rot"], W.BAR["to"]), "bar to the east wall")
    vn = [o for o in bpy.data.objects if o.name.startswith("vault_") and (lambda b: (b[1] + b[4]) / 2 > 47.0 and (b[0] + b[3]) / 2 < 53.0)(C._bb(o))]
    vn += [o for o in objs_where(lambda o, b, m: 38.5 < m[0] < 53 and 46.5 < m[1] < 50.2 and -14.5 < m[2] < -1.5, ("lights",)) if o not in vn]
    xform(vn, Matrix.Translation(Vector((W.VAULT_N["dx"], 0, 0))), "north wine wall to the middle")
    vw = [o for o in bpy.data.objects if o.name.startswith("vault_") and (lambda b: (b[0] + b[3]) / 2 < 41.5 and 41.5 < (b[1] + b[4]) / 2 < 48.2)(C._bb(o))]
    vw += [o for o in objs_where(lambda o, b, m: 38.5 < m[0] < 41.5 and 41.5 < m[1] < 48.2 and -14.5 < m[2] < -1.5, ("lights",)) if o not in vw]
    xform(vw, Matrix.Translation(Vector((0, W.VAULT_W["dy"], 0))), "west wine wall south")
    if opt == "D":
        lr = W.LOUNGE["region"]
        xform(objs_where(lambda o, b, m: lr[0] < m[0] < lr[2] and lr[1] < m[1] < lr[3] and -14.5 < m[2] < -9.0, ("furniture",)), Matrix.Translation(Vector((0, W.LOUNGE["dy_D"], 0))), "lounge north")
    for side in "WE":
        cx, cy = W.NEW[side]
        remove(objs_where(lambda o, b, m: math.hypot(m[0] - cx, m[1] - cy) < 5.3 and -14.5 < m[2] < -1.5), f"basement, under the {side} stair")


def lights_old_wells(acc):
    for side in "WE":
        cx, cy = W.OLD[side]
        downlight(acc, cx, cy, 24.0, power=120, deg=50)                    # the hall ceiling, closed over the old well
        if side == "W":
            for y in (31.5, 37.5): downlight(acc, cx, y, -2.0, power=50)   # the basement ceiling (the bar side has its pendants)


# ---------------------------------------------------------------- C: the corner north windows filled with the hall's ashlar
def fill_windows(acc):
    for w in W.FILLED:
        c, z0, z1 = W.WINDOWS[w]; x0, x1 = c - W.WIN_W / 2, c + W.WIN_W / 2; y0, y1 = W.REVEAL
        print("carved", w, C.carve((x0 - .15, 49.9, z0 - .08, x1 + .15, 54.0, z1 + .08), only=("glass", "window_frames", "granite_sills")))
        for za, zb in C.courses(z0, z1, W.COURSE, 0.0):
            k = int(round(za / W.COURSE)); cuts = [x0, x0 + 3, x0 + 6, x1] if k % 2 else [x0, x0 + 1.5, x0 + 4.5, x0 + 7.5, x1]
            for a, b in zip(cuts, cuts[1:]): acc.box("ashlar", (a, y0, za, b, y1, zb), holes=[])
        acc.box("mortar", (x0, y0 + .04, z0, x1, y1, z1), j=0, holes=[]); acc.box("sandstone", (x0 - .3, y1, z0 - .1, x1 + .3, y1 + .7, z1 + .1), j=0, holes=[])


# ---------------------------------------------------------------- D: a round sandstone room on the pier ring
def sectors(a0, a1, gaps):
    out = [(a0, a1)]
    for c, h in gaps:
        nxt = []
        for b0, b1 in out:
            for k in (-360, 0, 360):
                g0, g1 = c - h + k, c + h + k
                if g1 <= b0 or g0 >= b1: continue
                nxt += [q for q in ((b0, g0), (g1, b1)) if q[1] - q[0] > .5]; break
            else: nxt.append((b0, b1))
        out = nxt
    return out


def bend(t, acc, phi, R):
    """Wrap geometry built flat (x out of the wall face at the outer radius, y along the wall, z up) round the ring at angle phi."""
    for mat, (V, Fc) in t.d.items():
        bm = bmesh.new(); vs = [bm.verts.new(v) for v in V]
        for f in Fc:
            try: bm.faces.new([vs[i] for i in f])
            except ValueError: pass
        for k in range(-30, 31):
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-6, plane_co=(0, k * .2, 0), plane_no=(0, 1, 0))
        bm.verts.index_update(); Vo = []
        for v in bm.verts:
            x, u, z = v.co
            if mat == "mortar": x = min(max(x, -(R["r1"] - R["r0"]) + .04), -.04)
            r = R["r1"] + x; a = radians(phi) + u / R["rm"]; Vo.append((W.HC[0] + r * cos(a), W.HC[1] + r * sin(a), z))
        acc.raw(mat, Vo, [[v.index for v in f.verts] for f in bm.faces]); bm.free()


def round_room(acc):
    R = W.ROUND; cx, cy = W.HC; rm, r0, r1 = R["rm"], R["r0"], R["r1"]; zs, zt = R["spring"], R["z1"]
    bpy.data.objects["heater_piers"].hide_render = True
    ta = W.TASTING
    remove(objs_where(lambda o, b, m: (math.hypot(m[0] - cx, m[1] - cy) < r1 + .3 or (ta[0] - .3 < m[0] < ta[2] + .3 and ta[1] - .5 < m[1] < 25.0)) and -14.5 < m[2] < -4.8), "in the round room's footprint")
    hits = house_hits((cx - r1, cy - r1, -14.2, cx + r1, cy + r1, -4.8), skip=HOUSE_SKIP + ("ceilings", "floor"))
    if hits: cut(hits, cutter("cyl", (cx, cy), r1 + .02, -14.3, -4.76), "round_room")
    yout = R["R"] + R["t"] + R["key"][0] + .35; hs = degrees(yout / rm)
    ho = {phi: degrees((w / 2) / rm) for phi, w in R["open"]}
    zz = sorted({z for z in (R["z0"] + k * W.COURSE for k in range(20)) if R["z0"] <= z < zt} | {zs, zt})
    for k, (za, zb) in enumerate(zip(zz, zz[1:])):
        gaps = [(phi, ho[phi]) for phi, _ in R["open"]] if zb <= zs + 1e-6 else [(phi, hs) for phi, _ in R["open"]]
        for a0, a1 in sectors(R["open"][0][0] + 180.0 - 360.0, R["open"][0][0] + 180.0, gaps):
            for ua, ub in C.runs(radians(a0) * rm, radians(a1) * rm, k, (3.0, 2.5, 3.5, 2.75)):
                m = max(3, int((ub - ua) / .2)); acc.prism("ashlar", W.ring_sector(cx, cy, r0, r1, degrees(ua / rm), degrees(ub / rm), m), za, zb, "z", j=C.J)
            acc.prism("mortar", W.ring_sector(cx, cy, r0 + .04, r1 - .04, a0, a1, max(4, int((a1 - a0) * 1.5))), za, zb, "z", j=0)
    for phi, w in R["open"]:
        t = C.Acc(); C.arch(t, "ashlar", 0.0, r1 - r0, 0.0, zs, R["R"], R["t"], n=R["n"], key=R["key"])
        C.spandrels(t, "ashlar", 0.0, r1 - r0, 0.0, zs, R["R"] + R["t"], zt, c=W.COURSE, base=R["z0"], key=R["key"][0], n=R["n"], y_out=(-yout, yout))
        bend(t, acc, phi, R)
    # the hearth pier wrapped in a round table: honed black top on an ashlar pedestal, both cut square round the pier; stools round it
    T = W.TABLE; hp = W.HEARTH_PIER; h = (hp[2] - hp[0]) / 2 + .05
    for q in range(4):
        a = 90 * q; corner = lambda s: (cx + h * (cos(radians(a)) - s * sin(radians(a))) * 1, cy + h * (sin(radians(a)) + s * cos(radians(a))))
        for r, z0, z1, mat, jj in ((T["r"], T["z"] - .15, T["z"], "honed_black", .012), (T["ped"], R["z0"], T["z"] - .15, "ashlar", C.J)):
            P = W.arc(cx, cy, r, a - 45, a + 45, 24) + [corner(1), corner(-1)]
            acc.prism(mat, P, z0, z1, "z", j=jj)
    for a in (0, 36, 60, 120, 144, 216, 252, 288, 324):
        x, y = cx + T["stool_r"] * cos(radians(a)), cy + T["stool_r"] * sin(radians(a))
        acc.prism("leather", W.circle(x, y, .55, 24), -12.05, -11.85, "z", j=0); acc.prism("black_steel", W.circle(x, y, .07, 12), -13.95, -12.05, "z", j=0)
        acc.prism("black_steel", W.circle(x, y, .45, 24), -14.0, -13.95, "z", j=0)
    for q in range(4): acc.prism("cove", W.ring_sector(cx, cy, r0 - .02, r0 - .005, 90 * q, 90 * q + 90, 48), zt - .45, zt - .3, "z", j=0)   # a light line under the beam
    for i in range(6):
        a = radians(30 + 60 * i); C.spot(f"rr_{i}", (cx + 6.6 * cos(a), cy + 6.6 * sin(a), zt - .1), (cx + 4.2 * cos(a), cy + 4.2 * sin(a), T["z"]), 45, 40, .6)
    for i in range(4):
        a = radians(45 + 90 * i); C.spot(f"rp_{i}", (cx + 3.9 * cos(a), cy + 3.9 * sin(a), T["z"] + .05), (cx + 2.6 * cos(a), cy + 2.6 * sin(a), zt), 12, 30, .6)
    L_ = bpy.data.lights.new("rr_fill", "POINT"); L_.energy = 25; L_.color = (1, .85, .7); o = bpy.data.objects.new("rr_fill", L_); o.location = Vector((cx, cy, -7.0)) * F; bpy.context.scene.collection.objects.link(o)


# ---------------------------------------------------------------- checks: clearance from each stair axis to the house round it
def clearance():
    hide = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(("spiral_stair", "bannister", "well_linings", "walkway", "wcut", "terrain"))]
    for o in hide: o.hide_viewport = True
    dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene; St = W.stairs(OPT)
    for side in "WE":
        cx, cy = St[side]
        for z in (-12.0, -8.0, -3.0, 2.0, 6.0, 10.0, 16.0, 20.0, 23.0, 30.0, 33.0, 35.5):
            best = (99, None, None)
            for i in range(72):
                a = 2 * pi * i / 72; d = Vector((cos(a), sin(a), 0)); hit, loc, n, k, ob, m = sc.ray_cast(dg, Vector((cx, cy, z)) * F, d, distance=12 * F)
                if hit:
                    r = (loc - Vector((cx, cy, z)) * F).length / F
                    if r < best[0]: best = (r, ob.name, round(degrees(a)))
            print(f"CLEAR {OPT} {side} z {z:6.1f}: nearest {best[0]:.2f} ft ({best[1]}, at {best[2]} deg); rim gap {best[0] - W.WELL:+.2f}")
    for o in hide: o.hide_viewport = False


# ---------------------------------------------------------------- main
def main():
    mats(); acc = C.Acc(); accF = C.Acc()
    if OPT in "BCD":
        radii = fill_old_wells(accF); clear_new_wells()
        move_stairs(); old_tips(); legs(acc)
        fills = accF.build(coll="walkway_fill"); cut_new_wells(fills, radii)
        basement(OPT); lights_old_wells(acc)
    if OPT == "C": fill_windows(acc)
    if OPT == "D": round_room(acc)
    objs = acc.build(coll="walkway")
    for o in objs:
        if o.name.split(".", 1)[1] in ("ashlar", "honed_black", "leather"): o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=radians(35))
    if "--check" in C.ARGS or C.arg("--view", "all") == "all": clearance()
    if "--check" in C.ARGS: return
    C.setup()
    for view, (eye, tgt, lens, shift, exp) in W.CAMERAS.items():
        C.render(OPT, view, eye, tgt, lens, shift, exp, level=(view != "basement_stairs"))


if __name__ == "__main__":
    main()
