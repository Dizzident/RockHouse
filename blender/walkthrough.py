"""blender -b out/rockhouse.blend -P blender/walkthrough.py -- [--shots a,b] [--scale 100] [--spp 64] [--step 1] [--out DIR] [--range A B]
Renders each shot to <DIR>/<shot>/NNNN.png. Resumable: existing frames are skipped. The stair climbs follow the spiral stairs' helix in out/model.json."""
import argparse
import json
import math
import sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent; FPS = 24; EYE = 5.6
M = json.loads((ROOT / "out" / "model.json").read_text()); D = M["p"]["plan"]["depth"]; LV = {k: M["p"]["levels"][k] for k in ("basement", "main", "second", "attic")}
STAIR = {s["name"]: s for s in M["stairs"]}; DOOR = next(o for o in M["openings"] if o["id"] == "D01"); X0 = DOOR["c"]          # front door centre line


def helix(name, t0, t1, za, zb, k=12, r=2.6):
    """Keys on the walking line of a spiral stair from floor za to floor zb (up or down), t0..t1 of the shot; looks along the way, up or down the helix.
    The angle at a height follows the fins (model.stairs: a1st, turn, per_turn, rise)."""
    s = STAIR[name]; (cx, cy) = s["c"]; t_ = 1 if s["turn"] == "ccw" else -1; th = math.radians(360 / s["per_turn"]); up = zb > za
    ang = lambda z: math.radians(s["a1st"]) + t_ * th * ((z - s["z0"]) / s["rise"] - 1)          # over the fin whose top is at z
    K = []
    for j in range(k):
        f = j / (k - 1); z = za + (zb - za) * f; a = ang(z); a2 = a + t_ * (1 if up else -1) * 1.2                 # look ~70 degrees on round the newel, across the fins
        e = (cx + r * math.cos(a), cy + r * math.sin(a), z + EYE); K.append((t0 + (t1 - t0) * f, e, (cx + 4.2 * math.cos(a2), cy + 4.2 * math.sin(a2), z + EYE + (1.0 if up else -3.2))))
    return K


def step_off(name, lv, out=6.5, z=None):
    """Plan point out on the floor beyond a spiral's fin at level lv (where you step off or on)."""
    s = STAIR[name]; a = math.radians(s["exits"][lv]); return (s["c"][0] + out * math.cos(a), s["c"][1] + out * math.sin(a), (LV[lv] if z is None else z) + EYE)


def keys(*parts):
    """[(t, eye, look-at, exposure)] from parts: plain keys (t, eye, look, x) and stair key lists [(t, eye, look)] with an exposure."""
    out = []
    for p in parts:
        if not isinstance(p[0], list): out.append(p)
        else: L_, x = p; out += [(t, e, l, x) for t, e, l in L_]
    out.sort(key=lambda q: q[0]); return [q for i, q in enumerate(out) if i == 0 or q[0] > out[i - 1][0] + 1e-6]


OP = {o["id"]: o for o in M["openings"]}; Y12, Y21 = OP["D12"]["c"], OP["D21"]["c"]                 # lobby -> theater, wine cellar -> lobby
S2, A_, B_ = LV["second"], LV["attic"], LV["basement"]; W, E = "Spiral stair west", "Spiral stair east"
WC, EC = STAIR[W]["c"], STAIR[E]["c"]                                              # the spirals' centres (front corners of the entry, H walkway 2026-12-20)
# shot: seconds, lens, [(t 0..1, eye, look-at, exposure)], feet
S = {
    "01_approach": (12, 24, [(0, (X0, D + 185, 34), (X0, D - 6, 16), .2), (.55, (X0 + 6, D + 105, 11), (X0, D, 12), .25), (1, (X0, D + 40, 4.4), (X0, D, 8), .3)]),
    "02_front_door": (10, 20, [(0, (X0, D + 40, 4.4), (X0, D, 8), .3), (.4, (X0, D + 13, 4.4), (X0, D - 10, 7.5), .5), (.62, (X0, D + 4, 5.4), (X0, D - 20, 7), .8), (.82, (X0, D - 3, 5.6), (X0, D - 26, 8), 1.0), (1, (X0, D - 8.5, 5.6), (X0, 20, 9), 1.1)]),
    "03_entry_stairs": (17, 18, keys((0, (X0, D - 8.5, 5.6), (X0, 20, 9), 1.1), (.12, (X0 - 2, D - 10, 5.6), (*WC, 14), 1.1), (.2, step_off(W, "main", 5.0), (*WC, 9), 1.1),
                                     (helix(W, .27, .86, 0, S2, k=12), 1.15), (.93, step_off(W, "second", 7.0), (X0, 12, S2), 1.2), (1, (41.7, 24.5, S2 + EYE), (X0, 10, S2 - 1), 1.2))),
    "04_gallery": (16, 17, [(0, (41.7, 24.5, S2 + EYE), (X0, 10, S2 - 1), 1.2), (.28, (45.5, 25, S2 + EYE), (62, 22, S2 + 3), 1.2), (.52, (X0, 25, S2 + EYE), (X0, 4, S2 - 4), 1.2), (.78, (66.5, 25, S2 + EYE), (70.3, 15, S2 + 4), 1.2), (1, (70.3, 17.5, S2 + EYE), (85, 16.55, S2 + 5), 1.25)]),
    "05_suite": (13, 18, [(0, (70.3, 17.5, S2 + EYE), (85, 16.55, S2 + 5), 1.25), (.25, (78, 16.6, S2 + EYE), (93, 16.55, S2 + 5), 1.35), (.5, (91.3, 16.6, S2 + EYE), (100, 17, S2 + 4.5), 1.4), (.72, (98.5, 16.4, S2 + EYE), (103, 22, S2 + 2.5), 1.45), (1, (102.5, 7.5, S2 + EYE), (103, 22, S2 + 3), 1.5)]),
    "06_attic": (15, 18, keys((0, (X0, 23.2, S2 + EYE), (70, 30, S2 + 4), 1.2), (.14, (69.0, 26.4, S2 + EYE), (*EC, S2 + 3), 1.2), (.2, step_off(E, "second", 4.2), (*EC, S2 + 6), 1.2),
                              (helix(E, .26, .8, S2, A_, k=12), 1.25), (.88, step_off(E, "attic", 6.0), (56, 40, A_ + 4), 1.3), (1, (56.0, 45, A_ + EYE), (47, 22, A_ + 2), 1.35))),
    "07_down": (12, 18, keys((0, (WC[0] + 2.5, WC[1] - 8.5, A_ + EYE), (*WC, A_ + 1), 1.3), (.1, step_off(W, "attic", 4.4), (*WC, A_ - 2), 1.3), (helix(W, .16, .86, A_, LV["main"], k=24), 1.2),
                             (.93, step_off(W, "main", 6.0), (X0, 40, 6), 1.1), (1, (X0 - 2, 37, EYE), (40, 28, 6), 1.1))),
    "08_cellar": (18, 17, keys((0, (X0 - 2, 37, EYE), (40, 28, 6), 1.1), (.1, step_off(W, "main", 4.6), (*WC, -4), 1.15), (helix(W, .16, .55, LV["main"], B_, k=12), 1.4),         # off at its foot in the lounge, past the round room to the wine cellar door
                               (.61, step_off(W, "basement", 6.5), (52, 36, B_ + 5), 1.6), (.69, (50.8, 37.0, B_ + EYE), (49, 26, B_ + 5), 1.6), (.77, (47.0, 28.5, B_ + EYE), (38, Y21, B_ + 5), 1.7),
                               (.85, (40.2, Y21, B_ + EYE), (30, Y21, B_ + 5), 1.7), (.92, (36.6, Y21, B_ + EYE), (28, 36, B_ + 5), 1.8), (1, (32.0, 35.5, B_ + EYE), (25, 27, B_ + 4.5), 1.9))),
    "09_theater": (15, 17, [(0, (32.0, 35.5, B_ + EYE), (25, 27, B_ + 4.5), 1.9), (.22, (33.0, Y21, B_ + EYE), (45, Y21, B_ + 5), 1.9), (.4, (45.0, 25.5, B_ + EYE), (45, 10, B_ + 5), 1.8), (.62, (45.0, Y12, B_ + EYE), (30, Y12, B_ + 5), 2.0), (.82, (33.5, Y12, B_ + EYE), (14, 8, B_ + 4.5), 2.6), (1, (30.2, Y12, B_ + 6.4), (1, 12.5, B_ + 7), 3.0)]),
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
