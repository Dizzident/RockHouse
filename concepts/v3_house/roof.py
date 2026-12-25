"""The roof from off-colour rejects: sound granite that quarries set aside for its colour only. mixed: the slabs as they come, every one from another block;
sorted (v4's): the same pile with the pink and rusty blocks left out, each course from one tone. Only the roof slabs and ridge stones change (stones_roof).
Which block goes where is in rejects.py, shared with the game's stones; here the Blender material. scene.house() applies it when rejects.MODE says so.
Pictures: blender -b out/v3_house/v3_summer.blend -P concepts/v3_house/roof.py -- OUTDIR [samples] [mode:shot ...]"""
import os, sys
from pathlib import Path
import bpy
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.path.append(str(Path(__file__).resolve().parents[2] / "blender")); from roof_rejects import ATTRS, draw, islands, lay

def material(b):
    """v3's roof granite (the same photo, grain and roughness) with the block's tone, vein, knots and bloom over it."""
    g = b["photo"](b, "granite_rejects", "P_granite_a", 1.9, None, 1.1, .2, warm=(1.05, 1.0, .96), gain=1.13)
    T = g.b.id_data; sock = g.b.inputs["Base Color"]; base = sock.links[0].from_socket
    a = T.nodes.new("ShaderNodeAttribute"); a.attribute_name = "rj_tone"
    mul = T.nodes.new("ShaderNodeVectorMath"); mul.operation = "MULTIPLY"; T.links.new(base, mul.inputs[0]); T.links.new(a.outputs["Vector"], mul.inputs[1])
    T.links.new(draw(T, mul.outputs[0]), sock)
    return T


def apply(b, o, mode):
    """o: the roof's object. b: scene.py's names (photo, N, MAT)."""
    if mode not in ("mixed", "sorted"): raise SystemExit("roof.py: mixed or sorted, not " + repr(mode))
    lay(o.data, mode)
    if "granite_rejects" not in b["MAT"]: material(b)
    o.data.materials[0] = b["MAT"]["granite_rejects"]


# ------------------------------------------------------------ the pictures
def pictures(out, spp, only):
    here = Path(__file__).resolve().parent; bpy_file = bpy.data.filepath; sys.argv = [a for a in sys.argv[:sys.argv.index("--")]]; sys.path.insert(0, str(here))
    g = {"__file__": str(here / "scene.py"), "__name__": "v3scene"}; exec(compile((here / "scene.py").read_text(), str(here / "scene.py"), "exec"), g)
    S = g["v2"]("blender/stills.py", '\nif __name__ == "__main__"'); b = g["v2"]("blender/build_scene.py", "\nmain()"); b["photo"] = g["photo"]
    bpy.ops.wm.open_mainfile(filepath=bpy_file, load_ui=False)                          # v2's scripts empty the file they are loaded in
    b["MAT"].clear(); b["MAT"].update({m.name: m for m in bpy.data.materials}); sc = bpy.context.scene; o = bpy.data.objects["stones_roof"]; first = o.data.materials[0]
    # name: eye, target (ft, x east from the middle), lens mm, exposure, sun (height, bearing)
    shots = dict(lake=g["SHOTS"]["lake"], entrance=((0, 128, 5.6), (0, 33, 15.5), 30, .7, (34, 300)), roof=((-47, -34, 39), (-6, 12, 26), 32, -.15, (40, 222)), close=((-20, -9, 36), (-14, 7, 28), 30, -.15, (40, 222)))      # close: 15 ft off the slabs, to check the stone (not made unless asked)
    S["gpu"](); S["look"](sc); sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1600, 900, 100; c = sc.cycles; c.samples = spp; c.adaptive_threshold = .008
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    for mode in ("chosen", "mixed", "sorted"):
        names = [n for n in shots if f"{mode}:{n}" in only or (not only and n != "close")]
        if not names: continue
        if mode == "chosen": o.data.materials[0] = first
        else: apply(b, o, mode)
        for n in names:
            e, t, l, x, s = shots[n]; S["aim"](sc.camera, e, t, l); g["sun"](sc, *s); sc.view_settings.exposure = x
            for q in sc.objects:                                         # the flames are cards: only those that face the camera
                if q.name.startswith("flame"): p = q.matrix_world @ q.data.polygons[0].center; d = sc.camera.location - p; d.z = 0; q.hide_render = abs(q.data.polygons[0].normal.dot(d.normalized())) < .8
            sc.render.filepath = str(out / f"{n}_{mode}.png"); bpy.ops.render.render(write_still=True); print("shot", mode, n)


if __name__ == "__main__" and "--" in sys.argv:
    A = sys.argv[sys.argv.index("--") + 1:]; pictures(A[0], int(A[1]) if len(A) > 1 else 384, A[2:])
