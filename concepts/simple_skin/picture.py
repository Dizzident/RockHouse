"""v2 as it is, and with the lapped slabs of this study, from the same three cameras. Nothing is saved over the scene.
blender -b /games/Projects/RockHouse/out/rockhouse.blend -P concepts/simple_skin/picture.py -- render [scale %] [samples]   ->  out/simple_skin/NAME_now.png, NAME_after.png
python concepts/simple_skin/picture.py strips [scale %]                                                                      ->  out/simple_skin/NAME.png, the two side by side"""
import math, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]; OUT = ROOT / "out/simple_skin"; MAIN = Path("/games/Projects/RockHouse"); CAMS = ("aerial", "exterior_south", "exterior_north")
F = .3048; P = math.radians(49.398705355); C, S = math.cos(P), math.sin(P); RIDGE = 25.          # feet; the roof's pitch, and y of its ridge
T, W, E = 1.0, 5.36, 2 * 27.6586 / 12                                       # slabs: thickness, width up the slope, how much of it shows (two of v2's courses)
EH = 7.5 / C / 3                                                            # the hall's deeper eave: three rows, each showing a little less
NOUT, PLANK, GAP = 26.75, 24.04, .044                                       # ft out of the roof's plane through y = 0, z = 0: the slabs' lower edges (the bars' outer face, 26.83 at most), the planks' face
UNDER = 22.75                                                               # under the planks: the barge stones go down to here and cover their ends
LINES = [-4.75, 9, 18, 27, 37, 50, 62, 75, 85, 94, 103, 116.75]; HALL = (34.25, 77.75); STACK = (53., 59.)                    # x of the chimney: the slabs run into it, the ridge ends inside its saddle stones
# A point up the slope: u along it, n out of it (south frame). The north slope is its mirror in y = RIDGE.
yz = lambda u, n: (u * C - n * S, u * S + n * C)
U = lambda y, n=NOUT: (y + n * S) / C


def clip(q, a, b, c):
    """The part of the polygon q with a*y + b*z <= c."""
    out = []
    for p, r in zip(q, q[1:] + q[:1]):
        u, v = a * p[0] + b * p[1] - c, a * r[0] + b * r[1] - c
        if u <= 0: out.append(p)
        if u * v < 0: out.append(tuple(np.add(p, np.subtract(r, p) * (u / (u - v)))))
    return out


class Stones:
    """Prisms along x, each a piece of its own, so that the granite's small differences of tone fall stone by stone as on the bars."""
    def __init__(s): s.v, s.f = [], []

    def prism(s, q, x0, x1):
        if len(q) < 3 or x1 - x0 < .05: return
        n, k = len(q), len(s.v); s.v += [(x * F, y * F, z * F) for x in (x0, x1) for y, z in q]
        s.f += [[k + i for i in range(n)], [k + n + i for i in range(n)][::-1]] + [[k + i, k + n + i, k + n + (i + 1) % n, k + (i + 1) % n] for i in range(n)]

    def put(s, q, x0, x1, north):
        """A stone of one slope, cut back at the ridge."""
        q = clip(q, 1, 0, RIDGE); s.prism([(2 * RIDGE - y, z) for y, z in q] if north else q, x0, x1)


def profile(u, e):
    """A slab whose lower edge is at u, lying on the row below, which shows e: corners (u, n); and the underside's lower corner and its angle to the roof."""
    d = math.atan(T / e); Q = np.array([u, NOUT]); a = np.array([math.cos(d), -math.sin(d)]); m = np.array([math.sin(d), math.cos(d)])
    return [Q, Q + W * a, Q + W * a - T * m, Q - T * m], Q - T * m, d


def build():
    st = Stones(); u0 = U(-12.5); uh = U(-20.); wing = [(u0 + k * E, E) for k in range(int((U(RIDGE) - u0) / E) + 1)]; hall = [(uh + j * EH, EH) for j in range(3)]
    for north in (False, True):
        for rows, lo, hi in [(wing, -4.75, 116.75)] + ([] if north else [(hall, *HALL)]):
            for u, e in rows:
                q = [yz(*p) for p in profile(u, e)[0]]
                for a, b in zip(LINES, LINES[1:]):
                    a, b = max(a, lo), min(b, hi)
                    if b - a > .5: st.put(q, a + (GAP / 2 if a > lo else 0), b - (GAP / 2 if b < hi else 0), north)
        # barge stones at the gables and at the sides of the hall's deeper eave, one to a row, from the planks to the slabs; and strips that close the eaves
        sides = [(wing, U(RIDGE) + 2, [(-4.68, -3.45), (115.45, 116.68)])] + ([] if north else [(hall, profile(*wing[0])[1][0], [(HALL[0] - .04, HALL[0] + 1.15), (HALL[1] - 1.15, HALL[1] + .04)])])
        for rows, end, X in sides:
            for i, (u, e) in enumerate(rows):
                _, B, d = profile(u, e); a = B[0] + (.2 if i == 0 else GAP / 2); b = profile(*rows[i + 1])[1][0] if i + 1 < len(rows) else min(end, B[0] + W * math.cos(d))
                if i + 1 == len(rows) and end < U(RIDGE) + 1: b = end
                under = lambda v: B[1] - (v - B[0]) * math.tan(d) - .004
                q = [yz(a, UNDER), yz(b - GAP / 2, UNDER), yz(b - GAP / 2, under(b - GAP / 2)), yz(a, under(a))]
                for x0, x1 in X: st.put(q, x0, x1, north)
        for (u, e), spans in [(wing[0], [(-3.6, HALL[0]), (HALL[1], 115.6)] if not north else [(-3.6, 115.6)])] + ([] if north else [(hall[0], [(HALL[0] + 1.15, HALL[1] - 1.15)])]):
            _, B, d = profile(u, e); a, b = B[0] + .2, B[0] + 1.2; under = lambda v: B[1] - (v - B[0]) * math.tan(d) - .004; q = [yz(a, PLANK), yz(b, PLANK), yz(b, under(b)), yz(a, under(a))]
            for lo, hi in spans:
                cut = [lo, *[x for x in LINES if lo + 2 < x < hi - 2], hi]
                for x0, x1 in zip(cut, cut[1:]): st.put(q, x0 + GAP / 2, x1 - GAP / 2, north)
    # ridge stones, like v3's, on the heads of the top slabs
    u, e = wing[-1]; d = math.atan(T / e); beta = P - d; yQ, zQ = yz(u, NOUT); tb = math.tan(beta); za = zQ + (RIDGE - yQ) * tb + .005; r, t = 1.95, .75
    q = [(RIDGE - r, za - r * tb), (RIDGE, za), (RIDGE + r, za - r * tb), (RIDGE + r, za - r * tb + t), (RIDGE + .25, za + t + .1), (RIDGE - .25, za + t + .1), (RIDGE - r, za - r * tb + t)]
    X = np.linspace(-4.75, 116.75, 12)
    for a, b in zip(X, X[1:]):
        for x0, x1 in [(a + GAP / 2, b - GAP / 2)] if b <= STACK[0] or a >= STACK[1] else [(a + GAP / 2, STACK[0] + .9), (STACK[1] - .9, b - GAP / 2)]: st.prism(q, x0, x1)
    return st


def after():
    """Take v2's skin off (its granite planks, which share the meshes, stay) and lay the new one."""
    import bpy, bmesh
    mat = bpy.data.materials["granite_roof"]; house = bpy.data.collections["house"]
    for name in ("granite_roof_S", "granite_roof_N", "granite_ridge"):
        o = bpy.data.objects[name]; o.hide_render = True
        if name == "granite_ridge": continue
        me = o.data.copy(); bm = bmesh.new(); bm.from_mesh(me); M = o.matrix_world
        def out(v): p = (M @ v.co) / F; y = 2 * RIDGE - p.y if name.endswith("N") else p.y; return -y * S + p.z * C
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if out(v) > PLANK + .03], context="VERTS"); print(name, "kept", len(bm.verts), "vertices of granite planks"); bm.to_mesh(me); bm.free()
        k = bpy.data.objects.new(name + "_planks", me); k.matrix_world = M; house.objects.link(k)
    # the chimney's saddle stones are notched for v2's taller ridge: the new ridge is lower, so the notch over it is filled
    plug = Stones()
    for x0, x1 in ((STACK[0] + .02, STACK[0] + .9), (STACK[1] - .9, STACK[1] - .02)): plug.prism([(23.6, 69.2), (26.4, 69.2), (26.05, 70.35), (RIDGE, 71.6), (23.95, 70.35)], x0, x1)
    pm = bpy.data.meshes.new("chimney_saddle"); pm.from_pydata(plug.v, [], plug.f); bm = bmesh.new(); bm.from_mesh(pm); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(pm); bm.free(); pm.materials.append(bpy.data.materials["granite"]); house.objects.link(bpy.data.objects.new("chimney_saddle", pm))
    st = build(); me = bpy.data.meshes.new("slab_roof"); me.from_pydata(st.v, [], st.f); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    house.objects.link(bpy.data.objects.new("slab_roof", me)); print("new roof:", len(st.f), "faces")


def render(scale, spp):
    import bpy
    sys.dont_write_bytecode = True; sys.path.insert(0, str(MAIN / "blender")); import stills as V
    V.gpu(); s = bpy.context.scene; V.look(s); s.render.resolution_x, s.render.resolution_y = 1600, 900; s.render.resolution_percentage = scale; s.cycles.samples = spp
    def shoot(tag):
        for n in CAMS:
            e, t, l, x = V.SHOTS[n]; V.aim(s.camera, e, t, l); s.view_settings.exposure = x - (.4 if x > 1.1 else 0); s.render.filepath = str(OUT / f"{'' if scale == 100 else 'preview_'}{n}_{tag}.png"); bpy.ops.render.render(write_still=True)
    shoot("now"); after(); shoot("after")


def strips(scale):
    from PIL import Image, ImageDraw, ImageFont
    import matplotlib.font_manager as fm
    font = ImageFont.truetype(fm.findfont(fm.FontProperties(family="DejaVu Sans", weight="bold")), 46 * scale // 100); pre = "" if scale == 100 else "preview_"; gap, head = 24 * scale // 100, 90 * scale // 100
    for n in CAMS:
        A, B = (Image.open(OUT / f"{pre}{n}_{t}.png").convert("RGB") for t in ("now", "after")); w, h = A.size; page = Image.new("RGB", (2 * w + 3 * gap, h + head + gap), "white"); D = ImageDraw.Draw(page)
        for i, (im, text) in enumerate(((A, "v2 now"), (B, "simpler roof: lapped slabs"))): x = gap + i * (w + gap); D.text((x + 8, head // 5), text, font=font, fill="#24282b"); page.paste(im, (x, head))
        page.save(OUT / f"{pre}{n}.png"); print(n, page.size)


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    if a[0] == "strips": strips(int(a[1]) if len(a) > 1 else 100)
    else: render(int(a[1]) if len(a) > 1 else 100, int(a[2]) if len(a) > 2 else 192)
