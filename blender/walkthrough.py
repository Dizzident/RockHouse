"""blender -b out/rockhouse.blend -P blender/walkthrough.py -- [--shots a,b] [--scale 100] [--spp 64] [--step 1] [--out DIR] [--range A B]
Renders each shot to <DIR>/<shot>/NNNN.png. Resumable: existing frames are skipped."""
import argparse
import math
import sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent)); from stills import aim, gpu, look, F
ROOT = Path(__file__).resolve().parent.parent; FPS = 24
# shot: seconds, lens, [(t 0..1, eye, look-at, exposure)], feet
S = {
    "01_approach": (11, 24, [(0, (-75, -200, 52), (56, 10, 24), 0), (.5, (-20, -135, 24), (54, 5, 20), 0), (1, (24, -88, 8), (56, 0, 16), 0)]),
    "02_porch": (8, 20, [(0, (34, -52, 5), (56, 0, 13), .1), (.6, (51, -29, 5), (58, 0, 11), .35), (1, (56, -12, 5.8), (60, 4, 10), .9)]),
    "03_entry_hall": (19, 19, [(0, (56, 98, 4.6), (56, 30, 13), .5), (.3, (56, 58, 4.9), (56, 30, 8), .6), (.47, (56, 41, 5.6), (56, 10, 7), 1.0), (.6, (56, 32, 5.6), (56, 0, 9), 1.2), (.78, (57.5, 24.5, 5.6), (53, 0, 12), 1.2), (1, (61, 22.6, 5.6), (80, 12, 7), 1.2)]),
    "04_kitchen": (17, 19, [(0, (61, 22.6, 5.6), (80, 12, 7), 1.2), (.3, (74, 20.8, 5.6), (100, 11, 4.8), 1.35), (.55, (90, 22.0, 5.6), (107, 10, 4), 1.5), (.75, (95.2, 20, 5.6), (110, 11, 4.2), 1.5), (1, (95.6, 12.5, 5.6), (110, 14.5, 4), 1.5)]),
    "05_pantry": (7, 18, [(0, (98.5, 23.2, 5.6), (108, 23.5, 5), 1.5), (.45, (104.9, 22.9, 5.6), (105.4, 32, 5), 1.5), (1, (105.7, 28.2, 5.6), (106.6, 36, 4.6), 1.5)]),
    "06_stairs_balcony": (19, 18, [(0, (47.5, 3.6, 5.6), (40, 9, 6.5), 1.2), (.14, (41.2, 3.6, 5.6), (40.7, 14, 8.6), 1.2), (.34, (40.7, 17.6, 12.7), (41.2, 30, 17.5), 1.2), (.52, (40.8, 31.6, 19.5), (47, 33, 19), 1.2), (.64, (46, 30.4, 19.6), (62, 14, 13.5), 1.2), (.82, (58, 29.6, 19.6), (56, 2, 11), 1.2), (1, (69, 29.8, 19.6), (50, 6, 9), 1.2)]),
    "07_bedroom": (11, 18, [(0, (85, 33.1, 19.5), (96, 33, 19), 1.4), (.3, (95.6, 33.4, 19.5), (99, 30.5, 19), 1.45), (.45, (98.0, 32.0, 19.5), (97, 24, 18.8), 1.45), (.6, (96.9, 27.5, 19.5), (98.5, 12, 18), 1.5), (.75, (97.2, 21.5, 19.5), (106, 10, 16.8), 1.5), (1, (97.8, 18.2, 19.5), (108, 4, 17.5), 1.5)]),
    "08_theater": (10, 18, [(0, (50, 7.5, -8.4), (41, 3, -8.7), 1.6), (.35, (41.5, 3.1, -8.4), (30, 3.2, -8.6), 1.9), (.6, (33.8, 3.0, -8.4), (14, 8, -8.8), 2.9), (1, (30.2, 2.9, -7.6), (1, 12.5, -6.8), 3.1)]),
    "09_interlock": (18, 35, None),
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


def doors(t):
    """Front doors swing inward as the camera arrives."""
    a = ease(min(1, max(0, (t - .30) / .14))) * math.radians(88)
    for n, hx, s in (("door_front_L", 53.0, -1), ("door_front_R", 59.0, 1)):
        o = bpy.data.objects[n]; c = Vector((hx * F, 35.55 * F, 0)); o.matrix_world = Matrix.Translation(c) @ Matrix.Rotation(s * a, 4, "Z") @ Matrix.Translation(-c)


class Interlock:
    """Wall panel going together, then the roof panel, from the same solids as the shop drawings."""
    def __init__(s):
        vl = bpy.context.view_layer.layer_collection.children
        for c in ("house", "site", "furniture", "lights"): vl[c].exclude = True
        vl["detail"].exclude = False; sc = bpy.context.scene; w = bpy.data.worlds.new("plain"); sc.world = w; w.use_nodes = True; b = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); b.inputs[0].default_value = (.80, .84, .90, 1); b.inputs[1].default_value = .42
        d = bpy.data.lights.new("key", "SUN"); d.energy = 2.2; d.angle = .12; k = bpy.data.objects.new("key", d); k.rotation_euler = (math.radians(52), 0, math.radians(-48)); sc.collection.objects.link(k); s.items = []; T = {n: bpy.data.objects[n] for n in ("detail_wall_block", "detail_wall_backing", "detail_roof_block", "detail_roof_backing")}
        for o in T.values(): o.hide_render = True
        perm = Matrix(((-1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))                                   # (u, s, n) -> (-x, z, y), right-handed
        for kind, org, tilt, crs in (("wall", 0, 0, 2.0), ("roof", 40, -40, 2.5)):
            base = Matrix.Translation((org * F, 0, 0)) @ Matrix.Rotation(math.radians(tilt), 4, "X") @ perm; i = 0
            for r in range(3):
                for part, w_ in (("backing", 4.5), ("block", 4.5)):
                    for c in range(3):
                        o = T[f"detail_{kind}_{part}"].copy(); o.data = o.data.copy(); o.hide_render = False; sc.collection.objects.link(o)
                        if part == "backing": o.data.materials.clear(); o.data.materials.append(bpy.data.materials["sandstone"])
                        u = c * w_ + (2.25 if r % 2 else 0); s.items.append((kind, o, base, r * crs, u, i)); i += 1
    def set(s, t):
        kind = "wall" if t < .52 else "roof"; q = t / .52 if kind == "wall" else (t - .52) / .48
        for k, o, base, r, u, i in s.items:
            o.hide_render = k != kind; a = ease(min(1, max(0, (q * 1.28 + .07 - i * .05) / .11))); o.matrix_world = base @ Matrix.Translation((u * F, (r + (1 - a) * 9) * F, 0))
        ang = .95 - .5 * q; R = 19.5 if kind == "wall" else 23; cx, cy, cz = (-7.6, .8, 3.2) if kind == "wall" else (32.4, 2.6, 2.6)
        return (cx + R * math.sin(ang), cy - R * math.cos(ang), cz + (7 if kind == "wall" else 8)), (cx, cy, cz), 32, .2


def main():
    a = argparse.ArgumentParser(); a.add_argument("--shots", default=",".join(S)); a.add_argument("--scale", type=int, default=100); a.add_argument("--spp", type=int, default=64); a.add_argument("--step", type=int, default=1); a.add_argument("--out", default=str(ROOT / "out" / "frames")); a = a.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    gpu(); sc = bpy.context.scene; look(sc); sc.cycles.samples = a.spp; sc.render.resolution_percentage = a.scale; sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.compression = 10; il = None
    for nm in a.shots.split(","):
        n = int(S[nm][0] * FPS); d = Path(a.out) / nm; d.mkdir(parents=True, exist_ok=True)
        if nm == "09_interlock": il = Interlock()
        for k in range(0, n, a.step):
            fp = d / f"{k:04d}.png"
            if fp.exists(): continue
            if il: e, t, l, x = il.set(k / (n - 1))
            else: e, t, l, x = pose(nm, k, n); doors(k / (n - 1)) if nm.startswith("03") else (doors(1) if nm == "04_kitchen" else doors(0))
            aim(sc.camera, e, t, l); sc.view_settings.exposure = x - (.45 if x > 1.1 and not il else 0) * min(1, (x - .6) / .6); sc.cycles.seed = k; sc.render.filepath = str(fp) + ".tmp.png"; bpy.ops.render.render(write_still=True); Path(str(fp) + ".tmp.png").rename(fp)
        print("DONE", nm, n, flush=True)


if __name__ == "__main__": main()
