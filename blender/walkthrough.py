"""blender -b out/rockhouse.blend -P blender/walkthrough.py -- [--shots a,b] [--scale 100] [--spp 64] [--step 1] [--out DIR] [--range A B]
Renders each shot to <DIR>/<shot>/NNNN.png. Resumable: existing frames are skipped. The stair climbs follow the stairs in out/model.json."""
import argparse
import json
import math
import sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent; FPS = 24; EYE = 5.6
M = json.loads((ROOT / "out" / "model.json").read_text()); D = M["p"]["plan"]["depth"]; LV = {k: M["p"]["levels"][k] for k in ("basement", "main", "second", "attic")}
STAIR = {s["name"]: s for s in M["stairs"]}; DOOR = next(o for o in M["openings"] if o["id"] == "D01"); X0 = DOOR["c"]          # front door centre line


def curved(name, t0, t1, up=True, k=6, r=None):
    """Keys on the walking line of a curved stair, t0..t1 of the shot; looks along the way and a little down the inside."""
    s = STAIR[name]; (cx, cy), r = s["c"], r or (s["r0"] + s["r1"]) / 2; a0, a1 = s["a0"], s["a1"]; zb, zt = s["z0"], s["z1"]
    lo = a0 if s["turn"] == "ccw" else a1                                 # angle at the foot
    hi = a1 if s["turn"] == "ccw" else a0; K = []
    for j in range(k):
        f = j / (k - 1); f = f if up else 1 - f; a = math.radians(lo + (hi - lo) * f); z = zb + (zt - zb) * f
        d = math.copysign(1, hi - lo) * (1 if up else -1); tx, ty = -math.sin(a) * d, math.cos(a) * d          # walking direction
        K.append((t0 + (t1 - t0) * j / (k - 1), (cx + r * math.cos(a), cy + r * math.sin(a), z + EYE), (cx + r * math.cos(a) + 12 * tx - 4 * math.cos(a), cy + r * math.sin(a) + 12 * ty - 4 * math.sin(a), z + EYE + (2 if up else -3.5))))
    return K


def straight(name, t0, t1, up=True, x=None, k=4):
    s = STAIR[name]; x0, y0, x1, y1 = s["rect"]; x = (x0 + x1) / 2 if x is None else x; lo, hi = (y0, y1) if s["down"] == "-y" else (y1, y0); K = []      # lo: foot of the flight
    for j in range(k):
        f = j / (k - 1); f = f if up else 1 - f; y = lo + (hi - lo) * f; z = s["z0"] + (s["z1"] - s["z0"]) * f; d = math.copysign(1, hi - lo) * (1 if up else -1)
        K.append((t0 + (t1 - t0) * j / (k - 1), (x, y, z + EYE), (x, y + 14 * d, z + EYE + (3 if up else -4))))
    return K


def spiral(name, t0, t1, k=10, r=2.55):
    """Down a spiral stair from the landing beside its top tread to the floor beyond its bottom one. Which way it turns and where it
    starts are read off the treads in out/scene."""
    s = STAIR[name]; (cx, cy) = s["c"]; n = s["n"]; tr = np.load(ROOT / "out" / "scene" / (name.lower().replace(" ", "_") + "_treads.npz")); v, f_ = tr["v"], tr["f"]
    P = v[f_]; flat = np.ptp(P[:, :, 2], 1) < 1e-3; c = P[flat].mean(1); zs = np.round(c[:, 2], 2); lv = sorted(set(zs))[::-1]            # horizontal faces: tread tops and undersides
    ang = [math.atan2(*np.sum([[math.sin(math.atan2(p[1] - cy, p[0] - cx)), math.cos(math.atan2(p[1] - cy, p[0] - cx))] for p in c[zs == z]], 0)) for z in (lv[0], lv[2])]      # the top two treads
    step = math.copysign(2 * math.pi / s["per_turn"], (ang[0] - ang[1] + math.pi) % (2 * math.pi) - math.pi); top = ang[0] + step; K = []                                   # step: one tread, in the up direction
    for j in range(k):
        f = j / (k - 1); a = top - f * n * step; z = s["z1"] - (s["z1"] - s["z0"]) * f; dd = -math.copysign(1, step); tx, ty = -math.sin(a) * dd, math.cos(a) * dd
        K.append((t0 + (t1 - t0) * f, (cx + r * math.cos(a), cy + r * math.sin(a), z + EYE), (cx + r * math.cos(a) + 8 * tx - 2.5 * math.cos(a), cy + r * math.sin(a) + 8 * ty - 2.5 * math.sin(a), z + EYE - 2.5)))
    return K


def keys(*parts):
    """[(t, eye, look-at, exposure)] from parts: plain keys (t, eye, look, x) and stair key lists [(t, eye, look)] with an exposure."""
    out = []
    for p in parts:
        if not isinstance(p[0], list): out.append(p)
        else: L_, x = p; out += [(t, e, l, x) for t, e, l in L_]
    out.sort(key=lambda q: q[0]); return [q for i, q in enumerate(out) if i == 0 or q[0] > out[i - 1][0] + 1e-6]


OP = {o["id"]: o for o in M["openings"]}; Y12, Y21 = OP["D12"]["c"], OP["D21"]["c"]                 # lobby -> theater, wine cellar -> lobby
S2, B_ = LV["second"], LV["basement"]; W, E = STAIR["Curved stair west"], STAIR["Curved stair east"]
# shot: seconds, lens, [(t 0..1, eye, look-at, exposure)], feet
S = {
    "01_approach": (12, 24, [(0, (X0, D + 185, 34), (X0, D - 6, 16), .2), (.55, (X0 + 6, D + 105, 11), (X0, D, 12), .25), (1, (X0, D + 40, 4.4), (X0, D, 8), .3)]),
    "02_front_door": (10, 20, [(0, (X0, D + 40, 4.4), (X0, D, 8), .3), (.4, (X0, D + 13, 4.4), (X0, D - 10, 7.5), .5), (.62, (X0, D + 4, 5.4), (X0, D - 20, 7), .8), (.82, (X0, D - 3, 5.6), (X0, D - 26, 8), 1.0), (1, (X0, D - 8.5, 5.6), (X0, 20, 9), 1.1)]),
    "03_entry_stairs": (17, 18, keys((0, (X0, D - 8.5, 5.6), (X0, 20, 9), 1.1), (.12, (X0 - 1.5, D - 9.5, 5.6), (X0 - 10, D - 9, 8), 1.1), (curved(W["name"], .2, .9, k=7), 1.15), (1, (41.7, 24.5, S2 + EYE), (X0, 10, S2 - 1), 1.2))),
    "04_gallery": (16, 17, [(0, (41.7, 24.5, S2 + EYE), (X0, 10, S2 - 1), 1.2), (.28, (45.5, 25, S2 + EYE), (62, 22, S2 + 3), 1.2), (.52, (X0, 25, S2 + EYE), (X0, 4, S2 - 4), 1.2), (.78, (66.5, 25, S2 + EYE), (70.3, 15, S2 + 4), 1.2), (1, (70.3, 17.5, S2 + EYE), (85, 16.55, S2 + 5), 1.25)]),
    "05_suite": (13, 18, [(0, (70.3, 17.5, S2 + EYE), (85, 16.55, S2 + 5), 1.25), (.25, (78, 16.6, S2 + EYE), (93, 16.55, S2 + 5), 1.35), (.5, (91.3, 16.6, S2 + EYE), (100, 17, S2 + 4.5), 1.4), (.72, (98.5, 16.4, S2 + EYE), (103, 22, S2 + 2.5), 1.45), (1, (102.5, 7.5, S2 + EYE), (103, 22, S2 + 3), 1.5)]),
    "06_attic": (15, 18, keys((0, (X0, 23.2, S2 + EYE), (X0, 40, S2 + 9), 1.2), (straight("Attic stair", .18, .78, k=4), 1.25), (.88, (X0, 48.0, LV["attic"] + EYE), (X0 - 6, 40, LV["attic"] + 4), 1.3), (1, (60.5, 45, LV["attic"] + EYE), (47, 22, LV["attic"] + 2), 1.35))),
    "07_down": (12, 18, keys((0, (70.5, 26.5, S2 + EYE), (70.5, 34, S2 + 3), 1.2), (curved(E["name"], .1, .78, up=False, k=6), 1.15), (1, (X0 - 2, 37, EYE), (40, 28, 6), 1.1))),
    "08_cellar": (18, 17, keys((0, (X0 - 2, 37, EYE), (40, 28, 6), 1.1), (.15, (42.5, 27.3, EYE), (30, 27.25, 5.6), 1.15), (.23, (37, 27.25, EYE), (28, 27.5, 5.6), 1.2), (.32, (31.5, 27.3, EYE), (30, 34, 5), 1.3), (.4, (30.0, 31.5, EYE), (30.5, 40, 2), 1.4), (spiral("Cellar stair", .48, .88, k=9), 1.6), (1, (32.0, 35.5, B_ + EYE), (25, 27, B_ + 4.5), 1.9))),
    "09_theater": (15, 17, [(0, (32.0, 35.5, B_ + EYE), (25, 27, B_ + 4.5), 1.9), (.22, (33.0, Y21, B_ + EYE), (45, Y21, B_ + 5), 1.9), (.4, (45.0, 29.5, B_ + EYE), (45, 10, B_ + 5), 1.8), (.62, (45.0, Y12, B_ + EYE), (30, Y12, B_ + 5), 2.0), (.82, (33.5, Y12, B_ + EYE), (14, 8, B_ + 4.5), 2.6), (1, (30.2, Y12, B_ + 6.4), (1, 12.5, B_ + 7), 3.0)]),
    "10_great_hall": (16, 19, [(0, (X0, 44, EYE), (X0, 0, 9), 1.1), (.25, (52, 30, EYE), (47, 10, 7), 1.15), (.5, (46, 19, EYE), (52, 0, 8), 1.2), (.75, (47, 6.5, EYE), (60, -20, 7), 1.1), (1, (X0, 2.4, EYE), (X0, -120, 2), .8)]),
    "11_interlock": (18, 35, None),
}


def ease(t): return t * t * (3 - 2 * t)


def spline(T, P, t):
    """Monotone-safe cubic Hermite through keys."""
    P = np.array(P, float); T = np.array(T, float); d = np.gradient(P, T, axis=0) if len(T) > 2 else np.repeat((P[1:] - P[:1]) / (T[1] - T[0]), 2, 0)
    i = min(max(np.searchsorted(T, t, side="right") - 1, 0), len(T) - 2); h = T[i + 1] - T[i]; u = (t - T[i]) / h
    return (2 * u ** 3 - 3 * u ** 2 + 1) * P[i] + (u ** 3 - 2 * u ** 2 + u) * h * d[i] + (-2 * u ** 3 + 3 * u ** 2) * P[i + 1] + (u ** 3 - u ** 2) * h * d[i + 1]


def pose(name, k, n):
    sec, lens, K = S[name]; t = k / max(1, n - 1); t = .5 * t + .5 * ease(t); T = [q[0] for q in K]
    return tuple(spline(T, [q[1] for q in K], t)), tuple(spline(T, [q[2] for q in K], t)), lens, float(np.interp(t, T, [q[3] for q in K]))


def front_doors():
    """(object, hinge x, hinge y, sign) for the two leaves; they open inward (-y)."""
    import bpy
    out = []
    for nm, s in (("door_front_L", -1), ("door_front_R", 1)):
        o = bpy.data.objects.get(nm)
        if o is None: continue
        V = np.array([v.co for v in o.data.vertices]) / F; x = V[:, 0].min() if s < 0 else V[:, 0].max(); out.append((o, x, (V[:, 1].min() + V[:, 1].max()) / 2, s))
    return out


def doors(t):
    """Front doors swing inward as the camera arrives (t: 0 shut .. 1 open)."""
    from mathutils import Matrix, Vector
    a = ease(min(1, max(0, t))) * math.radians(88)
    for o, hx, hy, s in front_doors(): c = Vector((hx * F, hy * F, 0)); o.matrix_world = Matrix.Translation(c) @ Matrix.Rotation(s * a, 4, "Z") @ Matrix.Translation(-c)


class Interlock:
    """Wall panel going together, then the roof panel, from the same solids as the shop drawings (out/scene/detail_*, drawing
    axes u along, s up, n inward, feet). Wall: sandstone courses, granite bars in running bond with their tails in the
    sandstone bed joint, a loose baffle dropped into the two kerfs of every vertical joint. Roof: planks, then bars lapping
    sideways and up the slope."""
    def __init__(s):
        import bpy
        from mathutils import Matrix
        vl = bpy.context.view_layer.layer_collection.children
        for c in ("house", "site", "furniture", "lights"): vl[c].exclude = True
        vl["detail"].exclude = False; sc = bpy.context.scene; w = bpy.data.worlds.new("plain"); sc.world = w; w.use_nodes = True; b = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); b.inputs[0].default_value = (.80, .84, .90, 1); b.inputs[1].default_value = .42
        d = bpy.data.lights.new("key", "SUN"); d.energy = 2.2; d.angle = .12; k = bpy.data.objects.new("key", d); k.rotation_euler = (math.radians(52), 0, math.radians(-48)); sc.collection.objects.link(k); s.items = []; T = {n: bpy.data.objects[n] for n in ("detail_wall_block", "detail_wall_backing", "detail_roof_block", "detail_roof_backing")}
        for o in T.values(): o.hide_render = True
        U = M["p"]["stone_unit"]; pitch = M["p"]["roof"]["pitch_deg"]; s.cam = {}
        perm = Matrix(((-1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))                                   # (u, s, n) -> (-x, z, y), right-handed
        for kind, org, tilt in (("wall", 0, 0), ("roof", 40, pitch - 90)):
            J = U[kind]; wd, crs = J["width"] / 12, J["course"] / 12; base = Matrix.Translation((org * F, 0, 0)) @ Matrix.Rotation(math.radians(tilt), 4, "X") @ perm; L = []
            def put(o, r, u, mat=None):
                o = o.copy(); o.data = o.data.copy(); o.hide_render = False; sc.collection.objects.link(o)
                if mat: o.data.materials.clear(); o.data.materials.append(bpy.data.materials[mat])
                L.append((kind, o, base, r * crs, u))
            for r in range(4):
                if r % 2 == 0:                          # a backing holds two courses. Wall: the course behind the bar and the one over its tail; roof: the plank under the heel and the one below
                    for c in range(3): put(T[f"detail_{kind}_backing"], r + (1 if kind == "roof" else 0), c * wd, "sandstone")
                us = [c * wd + (wd / 2 if r % 2 else 0) for c in range(3)]
                for u in us: put(T[f"detail_{kind}_block"], r, u)
                if kind == "wall":
                    for u in us[1:]: put(s.baffle(bpy, J, T["detail_wall_block"]), r, u)
            s.items += [q + (i, len(L)) for i, q in enumerate(L)]
            m = 2 * crs; s.cam[kind] = (-1.75 * wd, 1.0, m + .6) if kind == "wall" else (org - 1.75 * wd, 1.4 + m * math.cos(math.radians(pitch)), .6 + m * math.sin(math.radians(pitch)))

    @staticmethod
    def baffle(bpy, J, like):
        """The loose granite strip (rockhouse/stone.py baffle()) standing in the kerfs of a vertical joint at u = 0, leaning inward with them."""
        a = (J["groove_d"] - .125) / 12; t = .1875 / 12; n0 = (J["side_lip"] - J["rib"] - J["gap"] + J["groove_w"] / 2) / 12; k = math.tan(math.radians(J["fall_deg"])); z0, z1 = .125 / 12, (J["course"] + J["lap"] - .25) / 12
        V = [(u * F, z * F, (n0 + dn + z * k) * F) for z in (z0, z1) for u, dn in ((-a, -t), (a, -t), (a, t), (-a, t))]
        me = bpy.data.meshes.new("detail_baffle"); me.from_pydata(V, [], [[3, 2, 1, 0], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]); me.materials.append(like.data.materials[0]); me.update()
        o = bpy.data.objects.new("detail_baffle", me); o.hide_render = True; return o

    def set(s, t):
        from mathutils import Matrix
        kind = "wall" if t < .52 else "roof"; q = t / .52 if kind == "wall" else (t - .52) / .48
        for k, o, base, r, u, i, n in s.items:
            st = 1.2 / max(1, n - 1); a = ease(min(1, max(0, (q * 1.4 - i * st) / .14))); o.hide_render = k != kind or a <= 0; o.matrix_world = base @ Matrix.Translation((u * F, (r + (1 - a) * 7) * F, 0))
        ang = .95 - .5 * q; R = 17.5 if kind == "wall" else 22; cx, cy, cz = s.cam[kind]
        return (cx + R * math.sin(ang), cy - R * math.cos(ang), cz + (4.5 if kind == "wall" else 7)), (cx, cy, cz - .4), 32, .2

F = .3048


def main():
    import bpy
    sys.path.insert(0, str(Path(__file__).resolve().parent)); from stills import aim, gpu, look
    a = argparse.ArgumentParser(); a.add_argument("--shots", default=",".join(S)); a.add_argument("--scale", type=int, default=100); a.add_argument("--spp", type=int, default=64); a.add_argument("--step", type=int, default=1); a.add_argument("--out", default=str(ROOT / "out" / "frames")); a.add_argument("--range", type=float, nargs=2, default=(0, 1)); a = a.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    gpu(); sc = bpy.context.scene; look(sc); sc.cycles.samples = a.spp; sc.render.resolution_percentage = a.scale; sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.compression = 10; il = None
    for nm in a.shots.split(","):
        n = int(S[nm][0] * FPS); d = Path(a.out) / nm; d.mkdir(parents=True, exist_ok=True)
        if S[nm][2] is None: il = Interlock()
        for k in range(int(a.range[0] * (n - 1)), int(a.range[1] * (n - 1)) + 1, a.step):
            fp = d / f"{k:04d}.png"
            if fp.exists(): continue
            if il: e, t, l, x = il.set(k / (n - 1))
            else: e, t, l, x = pose(nm, k, n); doors((k / (n - 1) - .3) / .25 if nm == "02_front_door" else (0 if nm == "01_approach" else 1))
            aim(sc.camera, e, t, l); sc.view_settings.exposure = x - (.45 if x > 1.1 and not il else 0) * min(1, (x - .6) / .6); sc.cycles.seed = k; sc.render.filepath = str(fp) + ".tmp.png"; bpy.ops.render.render(write_still=True); Path(str(fp) + ".tmp.png").rename(fp)
        print("DONE", nm, n, flush=True)


if __name__ == "__main__": main()
