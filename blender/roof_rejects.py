"""The refused granite of a roof in Blender: the choice of rockhouse/rejects.py written on the stones' points, and the nodes that draw each stone's vein, knots and
rusty bloom over its granite. v4 (concepts/v3_house/roof.py) and v2 (build_scene.py)."""
import importlib.util
from pathlib import Path
import bpy
import numpy as np
spec = importlib.util.spec_from_file_location("rejects_shared", Path(__file__).resolve().parent.parent / "rockhouse/rejects.py"); R = importlib.util.module_from_spec(spec); spec.loader.exec_module(R)

ATTRS = R.ATTRS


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


def write(me, data):
    """data: (points, len(ATTRS), 3)."""
    for i, k in enumerate(ATTRS):
        a = me.attributes.get(k) or me.attributes.new(k, "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", np.ascontiguousarray(data[:, i], "f4").ravel())


def lay(me, mode):
    """rejects.py's choice, written on the stones' points."""
    co = np.empty(len(me.vertices) * 3, "f4"); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3).astype("f8"); S = []; used = []
    for F in islands(me):
        tri = [(q[0], q[k], q[k + 1]) for q in (me.polygons[i].vertices for i in F) for k in range(1, len(q) - 1)]
        use, T = np.unique(np.array(tri), return_inverse=True); used.append(use); S.append((co[use], T.reshape(-1, 3)))
    data = np.zeros((len(me.vertices), len(ATTRS), 3), "f4")
    for V, A in zip(used, R.lay(S, mode)[2]): data[V] = R.values(A)
    write(me, data)


def draw(T, base):
    """T: a material's node tree; base: the socket with the stone's colour, its tone already in it -> the colour with the marks over it."""
    N, L = T.nodes.new, T.links.new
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
    c = base; grain = step(noise(38., 3.), .35, .68)                     # the marks are crystals too, not paint
    # vein: distance from its plane, the plane bent a little; it swells, thins and breaks
    vein = attr("rj_vein"); half = part(vein, 1); kind = part(vein, 2)
    d = M("SUBTRACT", V("DOT_PRODUCT", pos, attr("rj_vn")), part(vein, 0)); d = M("ADD", d, M("MULTIPLY", M("SUBTRACT", noise(1.6, 4.), .5), .16)); d = M("ADD", d, M("MULTIPLY", M("SUBTRACT", noise(14., 3.), .5), .025))
    wide = M("MULTIPLY", half, M("ADD", M("MULTIPLY", noise(2.7, 2.), 1.9), .1))
    m = M("SUBTRACT", 1., M("DIVIDE", M("ABSOLUTE", d), M("ADD", wide, .0001)), True); m = M("MULTIPLY", M("POWER", m, .55), M("ADD", M("MULTIPLY", grain, .55), .5), True)
    m = M("MULTIPLY", m, M("ADD", M("MULTIPLY", step(noise(3.3, 3.), .3, .6), .5), .5))
    c = mix(c, (.86, .84, .80), M("MULTIPLY", m, M("MULTIPLY", M("MAXIMUM", kind, 0.), .92)))
    c = mix(c, (.075, .077, .083), M("MULTIPLY", m, M("MULTIPLY", M("MAXIMUM", M("SUBTRACT", 0., kind), 0.), .9)))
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
    return c
