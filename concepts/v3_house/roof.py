"""The roof from off-colour rejects: sound granite that quarries set aside for its colour only. mixed: the slabs as they come, every one from another block;
sorted (v4's): the same pile with the pink and rusty blocks left out, each course from one tone. Only the roof slabs and ridge stones change (stones_roof).
Which block goes where is in rejects.py, shared with the game's stones; here the Blender material. scene.house() applies it when rejects.MODE says so.
Pictures: blender -b out/v3_house/v3_summer.blend -P concepts/v3_house/roof.py -- OUTDIR [samples] [mode:shot ...]"""
import os, sys
from pathlib import Path
import bpy
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent)); import rejects as R

ATTRS = ("rj_tone", "rj_vn", "rj_vein", "rj_k1", "rj_k2", "rj_kr", "rj_rust")


def islands(me):
    """The stones of a merged mesh: a list of face indices each."""
    up = list(range(len(me.vertices)))
    def top(i):
        while up[i] != i: up[i] = up[up[i]]; i = up[i]
        return i
    for p in me.polygons:
        a = top(p.vertices[0])
        for v in p.vertices[1:]: up[top(v)] = a
    out = {}
    for p in me.polygons: out.setdefault(top(p.vertices[0]), []).append(p.index)
    return list(out.values())


def lay(me, mode):
    """rejects.py's choice, written on the stones' points."""
    co = np.empty(len(me.vertices) * 3, "f4"); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3).astype("f8"); S = []; used = []
    for F in islands(me):
        tri = [(q[0], q[k], q[k + 1]) for q in (me.polygons[i].vertices for i in F) for k in range(1, len(q) - 1)]
        use, T = np.unique(np.array(tri), return_inverse=True); used.append(use); S.append((co[use], T.reshape(-1, 3)))
    data = {k: np.zeros((len(me.vertices), 3), "f4") for k in ATTRS}
    for V, A in zip(used, R.lay(S, mode)[2]):
        vn, off, half, kind = A["vein"]; (k1, r1), (k2, r2) = A["knots"]; rust, rr = A["rust"]
        for k, v in zip(ATTRS, (A["tone"], vn, (off, half, float(kind)), k1, k2, (r1, r2, rr), rust)): data[k][V] = v
    for k in ATTRS:
        a = me.attributes.get(k) or me.attributes.new(k, "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", data[k].ravel())


def material(b):
    """v3's roof granite (the same photo, grain and roughness) with the block's tone, vein, knots and bloom over it."""
    g = b["photo"](b, "granite_rejects", "P_granite_a", 1.9, None, 1.1, .2, warm=(1.05, 1.0, .96), gain=1.13)
    T = g.b.id_data; sock = g.b.inputs["Base Color"]; base = sock.links[0].from_socket; N, L = T.nodes.new, T.links.new
    def attr(k): a = N("ShaderNodeAttribute"); a.attribute_name = k; return a.outputs["Vector"]
    def M(op, a, b_=None, clamp=False):
        n = N("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
        for i, q in enumerate((a, b_)):
            if q is None: continue
            if isinstance(q, (int, float)): n.inputs[i].default_value = q
            else: L(q, n.inputs[i])
        return n.outputs[0]
    def V(op, a, b_): n = N("ShaderNodeVectorMath"); n.operation = op; L(a, n.inputs[0]); L(b_, n.inputs[1]); return n.outputs["Value" if op in ("DOT_PRODUCT", "DISTANCE") else "Vector"]
    def part(v, i): s = N("ShaderNodeSeparateXYZ"); L(v, s.inputs[0]); return s.outputs[i]
    def noise(scale, detail=6., rough=.6):
        n = N("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = detail; n.inputs["Roughness"].default_value = rough; L(pos, n.inputs["Vector"]); return n.outputs["Fac"]
    def step(x, lo, hi):
        n = N("ShaderNodeMapRange"); n.interpolation_type = "SMOOTHSTEP"; L(x, n.inputs[0]); n.inputs[1].default_value = lo; n.inputs[2].default_value = hi; return n.outputs[0]
    def mix(a, colour, f):
        n = N("ShaderNodeMix"); n.data_type = "RGBA"; L(a, n.inputs["A"]); n.inputs["B"].default_value = (*colour, 1); L(f, n.inputs["Factor"]); return n.outputs["Result"]
    pos = N("ShaderNodeTexCoord").outputs["Object"]
    mul = N("ShaderNodeVectorMath"); mul.operation = "MULTIPLY"; L(base, mul.inputs[0]); L(attr("rj_tone"), mul.inputs[1]); c = mul.outputs[0]
    grain = step(noise(38., 3.), .35, .68)                               # the marks are crystals too, not paint
    # vein: distance from its plane, the plane bent a little; it swells, thins and breaks
    vein = attr("rj_vein"); half = part(vein, 1); kind = part(vein, 2)
    d = M("SUBTRACT", V("DOT_PRODUCT", pos, attr("rj_vn")), part(vein, 0)); d = M("ADD", d, M("MULTIPLY", M("SUBTRACT", noise(1.6, 4.), .5), .16)); d = M("ADD", d, M("MULTIPLY", M("SUBTRACT", noise(14., 3.), .5), .025))
    wide = M("MULTIPLY", half, M("ADD", M("MULTIPLY", noise(2.7, 2.), 1.9), .1))
    m = M("SUBTRACT", 1., M("DIVIDE", M("ABSOLUTE", d), M("ADD", wide, .0001)), True); m = M("MULTIPLY", M("POWER", m, .55), M("ADD", M("MULTIPLY", grain, .55), .5), True)
    m = M("MULTIPLY", m, M("ADD", M("MULTIPLY", step(noise(3.3, 3.), .3, .6), .5), .5))
    c = mix(c, (.86, .84, .80), M("MULTIPLY", m, M("MULTIPLY", M("GREATER_THAN", kind, .5), .92)))
    c = mix(c, (.075, .077, .083), M("MULTIPLY", m, M("MULTIPLY", M("LESS_THAN", kind, -.5), .9)))
    # knots: dark clots of mica, ragged at the edge
    radii = attr("rj_kr")
    ragged = M("MULTIPLY", M("SUBTRACT", noise(17., 5., .65), .5), 1.1)
    for i, k in enumerate(("rj_k1", "rj_k2")):
        r = part(radii, i); d = V("DISTANCE", pos, attr(k)); q = M("ADD", M("DIVIDE", d, M("ADD", r, .0001)), ragged)
        m = M("MULTIPLY", M("SUBTRACT", 1., step(q, .65, 1.15)), M("GREATER_THAN", r, .001)); m = M("MULTIPLY", m, M("ADD", M("MULTIPLY", grain, .4), .58))
        c = mix(c, (.045, .046, .05), m)
    # rusty bloom: a thin brown stain soaked in from an iron grain, uneven, fading out
    r = part(radii, 2); d = V("DISTANCE", pos, attr("rj_rust")); q = M("ADD", M("DIVIDE", d, M("ADD", r, .0001)), M("MULTIPLY", M("SUBTRACT", noise(5., 7., .7), .5), 1.7))
    m = M("MULTIPLY", M("SUBTRACT", 1., step(q, .15, 1.15)), M("GREATER_THAN", r, .001)); m = M("MULTIPLY", m, M("ADD", M("MULTIPLY", step(noise(11., 5.), .3, .7), .6), .4))
    mulr = N("ShaderNodeVectorMath"); mulr.operation = "MULTIPLY"; L(c, mulr.inputs[0]); mulr.inputs[1].default_value = (.80, .52, .38)
    mx = N("ShaderNodeMix"); mx.data_type = "RGBA"; L(c, mx.inputs["A"]); L(mulr.outputs[0], mx.inputs["B"]); L(M("MULTIPLY", m, .95), mx.inputs["Factor"]); c = mx.outputs["Result"]
    L(c, sock)
    return g.b.id_data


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
