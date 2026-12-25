"""The roof from off-colour rejects: sound granite that quarries set aside for its colour only. RH_ROOF empty: v3's chosen granite; mixed: the slabs as they come,
every one from another block; sorted: the same pile with the pink and rusty blocks left out, each course from one tone. Only the roof slabs and ridge stones
change (stones_roof). scene.house() applies it, so the game's materials can follow the same choice.
Pictures: blender -b out/v3_house/v3_summer.blend -P concepts/v3_house/roof.py -- OUTDIR [samples] [mode:shot ...]"""
import math, os, random, sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector

FT = .3048
MODE = os.environ.get("RH_ROOF", "")
HUES = dict(cool=(.965, .995, 1.035), neutral=(1.0, 1.0, 1.0), buff=(1.045, 1.0, .945), pink=(1.075, .965, .955))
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


def block_of_stone(rnd, i):
    """One reject: its colour (lightness as the eye sees it, hue). One in four has a vein, one in three knots, one in six a rusty bloom."""
    return dict(light=rnd.uniform(.83, 1.17), hue=rnd.choices(("cool", "neutral", "buff", "pink"), (.34, .22, .26, .18))[0])


def shares(rnd, n, f):
    k = set(rnd.sample(range(n), round(n * f))); return [i in k for i in range(n)]


def pile(rnd, n):
    P = [block_of_stone(rnd, i) for i in range(n)]
    for key, f in (("vein", .25), ("knot", 1 / 3), ("rust", 1 / 6)):
        for p, has in zip(P, shares(rnd, n, f)): p[key] = has
    for p in P: p["seed"] = rnd.random() * 1e6
    return P


def surface_point(rnd, me, F, weights):
    """A point on the stone's weather face (the faces that look up)."""
    Z = [me.vertices[v].co.z for i, w in zip(F, weights) if w for v in me.polygons[i].vertices]; reach = min(Z) + .55 * (max(Z) - min(Z))          # the lower part, which the slab above does not cover
    for _ in range(60):
        p = me.polygons[rnd.choices(F, weights)[0]]; V = [me.vertices[v].co for v in p.vertices]; t = rnd.randrange(1, len(V) - 1); a, b = rnd.random(), rnd.random()
        if a + b > 1: a, b = 1 - a, 1 - b
        q = V[0] + (V[t] - V[0]) * a + (V[t + 1] - V[0]) * b
        if q.z <= reach: break
    return q, p.normal.copy()


def features(rnd, me, F, block):
    """The block's marks, as numbers for the shader (metres)."""
    w = [me.polygons[i].area if me.polygons[i].normal.z > .45 else 0. for i in F]
    if not sum(w): w = [me.polygons[i].area for i in F]
    r = random.Random(block["seed"]); A = {k: (0., 0., 0.) for k in ATTRS}
    lin = block["light"] ** 2.2; h = HUES[block["hue"]]; A["rj_tone"] = tuple(lin * c for c in h)
    if block["vein"]:                                                    # a plane through the block: it shows as a line at one angle on the face and goes on over the edge
        p, n = surface_point(r, me, F, w); along = Vector((1, 0, 0)); slope = n.cross(along).normalized(); a = r.choice((-1, 1)) * r.uniform(.35, 1.2)
        line = along * math.cos(a) + slope * math.sin(a); vn = (n.cross(line).normalized() + n * r.uniform(-.35, .35)).normalized()
        half = r.uniform(1.0, 4.0) * .0254 / 2; kind = r.choice((1, 1, -1))
        A["rj_vn"] = tuple(vn); A["rj_vein"] = (vn.dot(p), half, float(kind))
    if block["knot"]:
        R = []
        for key in ("rj_k1", "rj_k2")[:r.choice((1, 1, 2))]:
            p, _ = surface_point(r, me, F, w); A[key] = tuple(p); R.append(r.uniform(2.0, 8.0) * .0254 / 2)
        A["rj_kr"] = (R[0], R[1] if len(R) > 1 else 0., 0.)
    if block["rust"]:
        p, _ = surface_point(r, me, F, w); A["rj_rust"] = tuple(p); A["rj_kr"] = (A["rj_kr"][0], A["rj_kr"][1], r.uniform(.3, .65))
    return A


def lay(me, mode, seed=17):
    """Which block of the pile goes where, written on the stones' points."""
    rnd = random.Random(seed); S = islands(me); n = len(S)
    box = []
    for F in S:
        z = [me.vertices[v].co.z for i in F for v in me.polygons[i].vertices]; y = [me.vertices[v].co.y for i in F for v in me.polygons[i].vertices]; x = [me.vertices[v].co.x for i in F for v in me.polygons[i].vertices]
        box.append((min(z), sum(y) / len(y), sum(x) / len(x), max(x) - min(x)))
    levels = []                                                          # courses, from the eaves to the ridge stones
    for z in sorted(b[0] for b in box):
        if not levels or z - levels[-1] > .35 * FT: levels.append(z)
    course = [max(k for k, z in enumerate(levels) if b[0] >= z - 1e-6) for b in box]
    P = pile(rnd, n)
    if mode == "sorted":
        more = P + pile(rnd, int(n * .7))                                # the yard holds more than one roof: the pink and the rusty stay behind
        keep = [p for p in more if p["hue"] != "pink" and not p["rust"]]
        rnd.shuffle(keep); keep = keep[:n]
        keep.sort(key=lambda p: p["light"] + .012 * ("cool", "neutral", "buff").index(p["hue"]))      # darkest at the eaves, palest at the ridge
        order = sorted(range(n), key=lambda i: (course[i], rnd.random())); P = [None] * n
        for i, p in zip(order, keep): P[i] = p
    print("roof", mode, ":", n, "stones,", len(levels), "courses;", sum(p["vein"] for p in P), "veined,", sum(p["knot"] for p in P), "knotted,", sum(p["rust"] for p in P), "rusty")
    data = {k: np.zeros((len(me.vertices), 3), "f4") for k in ATTRS}
    for i, F in enumerate(S):
        A = features(rnd, me, F, P[i]); V = sorted({v for f in F for v in me.polygons[f].vertices})
        for k in ATTRS: data[k][V] = A[k]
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
    if mode not in ("mixed", "sorted"): raise SystemExit("RH_ROOF: empty, mixed or sorted, not " + mode)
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
