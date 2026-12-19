"""Round 3: the hearth at the centre of a sunken ring of four quadrant sofas (the "Simon" ring), its lofted stone body flowing from a
rectangle round the fire into a rounded-square column that rises through the bridge's round landing to the ceiling. One script, four
variants (form.py).

    blender -b out/rockhouse.blend --python-exit-code 1 -P concepts/heater3/build.py -- --variant 1 [--quick] [--view entry|seated|upstairs|ceiling]
"""
import bisect
import math
import sys
from math import cos, sin, pi, radians, degrees, asin
from pathlib import Path

HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent / "heater2")); sys.path.insert(0, str(HERE))
import common2 as K                                                         # noqa: E402
import form as FM                                                           # noqa: E402
C = K.C; bpy = C.bpy; F = C.F
C.OUT = Path("/games/Projects/RockHouse/out/heater_concepts3")
V = FM.variant(int(C.arg("--variant", 1))); NAME = V["name"]; CX, CY = V["c"]; P = V["pit"]; FB = FM.FB


# ---------------------------------------------------------------- materials, cutting
def mats():
    K.setup_hall()
    C.photo("pit_flags", "flags", 1.2, (1.0, .97, .93), .6, bump=.05)
    C.plain("joint_light", (.58, .48, .36), .9); C.plain("joint_dark", (.16, .13, .11), .6)
    up = {1: ("boucle", (.46, .39, .31), .95), 2: ("cognac", (.34, .15, .07), .5), 3: ("sage", (.30, .33, .26), .92), 4: ("boucle", (.46, .39, .31), .95)}[V["k"]]
    C.plain(up[0], up[1], up[2]); C.plain(up[0] + "_dk", tuple(c * .8 for c in up[1]), up[2]); V["up"] = up[0]
    C.emit("cove", (1.0, .80, .58), 5.0); C.emit("halo", (1.0, .84, .64), 6.0)


def carve_cyl(c, r, z0, z1, only=None, skip=("sandstone", "slip", "granite", "lining", "window", "glass", "glass_big", "spiral", "bannister", "ceil"), n=96):
    """Boolean a vertical cylinder out of the house meshes it touches (a round hole in the floor, or a coffer in the ceiling)."""
    me = bpy.data.meshes.new("cyl_cut"); V_ = [((c[0] + r * cos(2 * pi * i / n)) * F, (c[1] + r * sin(2 * pi * i / n)) * F, z * F) for z in (z0, z1) for i in range(n)]
    me.from_pydata(V_, [], [list(range(n))[::-1], list(range(n, 2 * n))] + [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]); ct = bpy.data.objects.new("cyl_cut", me)
    bpy.context.scene.collection.objects.link(ct); ct.hide_render = ct.hide_viewport = True; hit = []
    for o in bpy.data.collections["house"].all_objects:
        if o.type != "MESH" or (only and o.name not in only) or (not only and o.name.startswith(skip)): continue
        if not C._hit(C._bb(o), (c[0] - r, c[1] - r, z0, c[0] + r, c[1] + r, z1)): continue
        m = o.modifiers.new("cyl", "BOOLEAN"); m.operation = "DIFFERENCE"; m.object = ct; m.solver = "EXACT"; hit.append(o.name)
    return hit


def smooth_objs(objs, angle=35):
    for o in objs:
        if o.type == "MESH": o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=radians(angle))


# ---------------------------------------------------------------- the lofted hearth
def loft():
    """One continuous surface: rows (heights) x columns (parameter u); door openings left out; materials per face."""
    zb, zt = FB["zf"] + FB["dz"], FB["zf"] + FB["dz"] + FB["door"][1]; dw = FB["door"][0] / 2; sw = V["surround"]; s_top = zt + .9
    courses = FM.course_z(V) if V["joints"] else []; jz = .0125
    # columns: an even sweep, plus the door and surround edges on both faces, plus the vertical joints (each a hairline pair)
    U = [2 * pi * i / 320 for i in range(320)]
    for x in [dw, -dw] + ([sw, -sw] if sw else []):
        for s in (1, -1): U.append(FM.u_of_x(V, x, s) % (2 * pi))
    JU = sorted({radians(22.5 * m) for m in range(16)}); dj = radians(.28)
    arr = V.get("arris"); da = radians(1.1)
    if arr: U += [(radians(45 + 90 * q) + e) % (2 * pi) for q in range(4) for e in (-da, da)]
    U = sorted(set(round(u, 7) for u in U))
    # rows: dense through the flare, sparse where the section is constant; door rows; bed joints (hairline pairs)
    top = V["cap"]["z"] if V["cap"] else V["top"]
    Z = [FM.FL + .25 * i for i in range(int((V["zr"] - FM.FL) / .25) + 1)] + [V["zr"] + (V["zc"] - V["zr"]) * i / 140 for i in range(141)]
    Z += [V["zc"] + (top - V["zc"]) * i / 40 for i in range(41)] + [zb, zt] + ([s_top] if sw else []) + [z + e for z in courses for e in (-jz, jz)]
    seam = V["seam"]; lo_, hi_, NL, NH = 6.0, 14.2, 60, 60
    if seam: Z = [z for z in Z if not lo_ < z < hi_]
    Z = sorted(set(round(z, 5) for z in Z))
    rows = [("z", z) for z in Z if not seam or z <= lo_]
    if seam: rows += [("lo", i / NL) for i in range(1, NL + 1)] + [("hi", i / NH) for i in range(1, NH)] + [("z", z) for z in Z if z >= hi_]
    s_idx = next((i for i, r in enumerate(rows) if r == ("lo", 1.0)), -1)          # the row on the seam

    def rz(row, u):
        k, f = row
        if k == "z": return f
        sz = FM.seam_z(V, u); return lo_ + (sz - lo_) * f if k == "lo" else sz + (hi_ - sz) * f
    capT = [i / 90 for i in range(1, 91)] if V["cap"] else []
    verts, zrow = [], []
    for row in rows:
        for u in U:
            z = rz(row, u); verts.append(FM.point(V, u, z))
        zrow.append([rz(row, u) for u in U])
    for t in capT:
        z, a, n = FM.capital(V, t); verts += [FM.point(V, u, sec=(a, a, n, V["phi"], z)) for u in U]; zrow.append([z] * len(U))
    nU, nR = len(U), len(zrow); faces, fmat = [], []
    cx0, cy0 = CX, CY
    for r in range(nR - 1):
        for j in range(nU):
            j2 = (j + 1) % nU; ids = [r * nU + j, r * nU + j2, (r + 1) * nU + j2, (r + 1) * nU + j]
            xm = sum(verts[i][0] for i in ids) / 4 - cx0; ym = sum(verts[i][1] for i in ids) / 4 - cy0; zm = sum(verts[i][2] for i in ids) / 4
            um = (U[j] + ((U[j2] - U[j]) % (2 * pi)) / 2) % (2 * pi)
            if abs(xm) < dw and zb < zm < zt and abs(ym) > V["b0"] - .3: continue                     # the glass doors, north and south
            m = V["mat_lo"] if (seam and r < s_idx) else V["mat_hi"]
            if sw and abs(xm) < sw and zm < s_top and abs(ym) > V["b0"] - .3: m = "black_honed"
            elif courses and m == "ashlar" and not (seam and lo_ - .1 < zm < hi_ + .1):
                ci = bisect.bisect_left(courses, zm); near = min((abs(zm - courses[q]) for q in (ci - 1, ci) if 0 <= q < len(courses)), default=9)
                if near < jz: m = "joint_light"
            if arr and m == "ashlar" and zm > V["zr"] - 2.0 and any(abs(((degrees(um) - 45 - 90 * q + 180) % 360) - 180) < degrees(da) for q in range(4)): m = "joint_dark"
            faces.append(ids); fmat.append(m)
    me = bpy.data.meshes.new("hearth_loft"); me.from_pydata([(x * F, y * F, z * F) for x, y, z in verts], [], faces)
    names = sorted(set(fmat)); [me.materials.append(C.MAT[n]) for n in names]
    for p, n in zip(me.polygons, fmat): p.material_index = names.index(n)
    me.validate(); me.shade_smooth(); ob = bpy.data.objects.new("hearth_loft", me)
    c = bpy.data.collections.get("heater") or bpy.data.collections.new("heater")
    if c.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(c)
    c.objects.link(ob); print("LOFT", len(verts), "verts", len(faces), "faces", names); return ob


# ---------------------------------------------------------------- the pit
def piece(c, r0, r1, ai0, ai1, ao0, ao1, n=16):
    return FM.arc(*c, r1, ao0, ao1, n) + FM.arc(*c, r0, ai1, ai0, n)


def quad_pieces(r0, r1, k, parts, gap):
    """The k-th quadrant between r0 and r1 in `parts` stones (or cushions), its ends cut square to the aisle of width gap."""
    G = FM.gap_angles(V); a0 = G[k]; a1 = G[(k + 1) % 4] + (360 if k == 3 else 0); g = gap / 2
    ei, eo = degrees(asin(g / r0)), degrees(asin(g / r1)); out = []
    for i in range(parts):
        f0, f1 = i / parts, (i + 1) / parts; ai = (a0 + ei, a1 - ei); ao = (a0 + eo, a1 - eo)
        I0 = ai[0] + (ai[1] - ai[0]) * f0; I1 = ai[0] + (ai[1] - ai[0]) * f1; O0 = ao[0] + (ao[1] - ao[0]) * f0; O1 = ao[0] + (ao[1] - ao[0]) * f1
        if 0 < i: I0 = O0 = (I0 + O0) / 2
        if i < parts - 1: I1 = O1 = (I1 + O1) / 2
        out.append(piece(V["c"], r0, r1, I0, I1, O0, O1, max(8, int(64 / parts))))
    return out


def pit(acc, up):
    rf, rb, rr = P["r_front"], P["r_back"], P["r_rim"]; seat, bt, rt = P["seat"], P["back_top"], P["rim_top"]; FL = FM.FL; c = V["c"]
    print("floor cut", carve_cyl(c, rr, -2.7, .06))
    for i in range(8): acc.prism("black_flamed", piece(c, .3, P["hearth_r"], 45 * i, 45 * i + 45, 45 * i, 45 * i + 45, 12), FL - .25, FL, "z", j=.012)      # hearth ring
    for i in range(16): acc.prism("pit_flags", piece(c, P["hearth_r"], rb, 22.5 * i + 11.25, 22.5 * i + 33.75, 22.5 * i + 11.25, 22.5 * i + 33.75, 10), FL - .25, FL, "z", j=.012)
    for k in range(4):
        for q in quad_pieces(rb, rr, k, 4, P["gap"]): acc.prism("ashlar", q, -2.6, rt - .3, "z", j=.02)                           # pit wall
        for q in quad_pieces(rb - .06, rr + .06, k, 3, P["gap"]): acc.prism("ashlar", q, rt - .3, rt, "z", j=.02)                 # its cap, the curb round the ring
        # the sofa: a recessed stone toe, an upholstered base, three seat cushions, a high back and three back cushions, soft ends at the aisles
        for q in quad_pieces(rf + .35, rb, k, 1, P["gap"] + .3): acc.prism("black_honed", q, FL, FL + .3, "z", j=0)
        for q in quad_pieces(rf, rb, k, 1, P["gap"] + .2): acc.prism(up + "_dk", q, FL + .3, seat - .45, "z", j=0)
        for q in quad_pieces(rf, rb - .8, k, 3, P["gap"] + .2): acc.prism(up, q, seat - .45, seat, "z", j=.05)
        for q in quad_pieces(rb - .8, rb, k, 1, P["gap"] + .2): acc.prism(up + "_dk", q, seat - .45, bt, "z", j=0)
        for q in quad_pieces(rb - 1.25, rb - .8, k, 3, P["gap"] + .2): acc.prism(up, q, seat, bt - .12, "z", j=.05)
        for side in (0, 1):                                                  # the low rounded arms that end each sofa at an aisle
            G = FM.gap_angles(V); ga = G[k] if side == 0 else G[(k + 1) % 4]; s = 1 if side == 0 else -1; g = P["gap"] / 2 + .1
            d = radians(ga); tx, ty = -sin(d) * s, cos(d) * s; rx, ry = cos(d), sin(d)                   # tangent toward the sofa, radial
            Q = [(c[0] + rx * r + tx * (g + w), c[1] + ry * r + ty * (g + w)) for r, w in ((rf, 0), (rb - .8, 0), (rb - .8, .6), (rf, .6))]
            acc.prism(up, Q, seat - .45, seat + .45, "z", j=.05)
    for G in FM.gap_angles(V):                                               # one tread half way down each aisle
        d = radians(G); g = P["gap"] / 2; rx, ry = cos(d), sin(d); tx, ty = -sin(d), cos(d); yt = rb - 1.3; yo = (rr ** 2 - g * g) ** .5
        Q = [(c[0] + rx * yt + tx * w, c[1] + ry * yt + ty * w) for w in (-g, g)] + [(c[0] + rx * yo + tx * g, c[1] + ry * yo + ty * g), (c[0] + rx * yo - tx * g, c[1] + ry * yo - ty * g)]
        acc.prism("ashlar", Q, FL - .2, -.875 - .17, "z", j=.02); acc.prism("black_flamed", Q, -.875 - .17, -.875, "z", j=.012)


def landing(acc):
    """The bridge opens into a round landing about the column: two half-decks round an oculus, glass guards on the outer arc and round
    the oculus, a black stone collar on its edge."""
    rr, wr = FM.LANDING_R, FM.WELL_R; x0, x1 = CX - rr - .4, CX + rr + .4; e = CY - 22.0; xc = (rr * rr - (22.0 - CY) ** 2) ** .5; a = degrees(asin((22.0 - CY) / rr))
    print("carved", C.carve((x0, 21.5, 11.5, x1, 28.5, 18.2))); C.clear([(x0, 21.0, 11.0, x1, 29.0, 18.5)]); C.clear([(CX - rr, CY - rr, 11.0, CX + rr, 29.0, 18.5)])
    b0, b1 = 180 - a, 360 + a                                                # the outer arc below the bridge's south edge (y 22): from west round the south to east
    for s in (-1, 1):                                                        # west and east halves, split on the axis
        if s < 0: Pl = [(CX, 28.0), (x0, 28.0), (x0, 22.0), (CX - xc, 22.0)] + FM.arc(CX, CY, rr, b0, 270, 32)[1:] + FM.arc(CX, CY, wr, 270, 90, 32)
        else: Pl = [(CX, CY - rr)] + FM.arc(CX, CY, rr, 270, b1, 32)[1:-1] + [(CX + xc, 22.0), (x1, 22.0), (x1, 28.0), (CX, 28.0)] + FM.arc(CX, CY, wr, 90, -90, 32)
        acc.prism("drywall", Pl, 12.1, 13.83, "z", j=0); acc.prism("oak_x", Pl, 13.83, 14.0, "z", j=0)
    acc.prism("oak_x", FM.arc(CX, CY, rr + .04, b0, b1, 64) + FM.arc(CX, CY, rr - .06, b1, b0, 64), 11.9, 14.02, "z", j=0); K.guard_arc(acc, (CX, CY), rr - .02, b0, b1, n=16)
    K.ring(acc, "black_honed", (CX, CY), wr - .02, wr + .5, 11.95, 14.04, n=8, j=.012); K.guard_arc(acc, (CX, CY), wr + .62, 0, 360, n=16)
    for xa, xb in ((x0, CX - xc), (CX + xc, x1)):
        acc.box("oak_x", (xa, 21.9, 11.9, xb, 22.0, 14.02), j=0, holes=[]); acc.box("glass", (xa, 22.07, 14.03, xb, 22.12, 17.43), j=0, holes=[]); acc.box("brushed_steel", (xa, 22.0, 17.4, xb, 22.16, 17.5), j=0, holes=[])
    acc.box("oak_x", (x0, 28.0, 11.9, x1, 28.1, 14.02), j=0, holes=[]); acc.box("glass", (x0, 27.88, 14.03, x1, 27.93, 17.43), j=0, holes=[]); acc.box("brushed_steel", (x0, 27.84, 17.4, x1, 28.0, 17.5), j=0, holes=[])


def torus(acc, mat, c, R, r, z, n=128, m=10):
    Vt = [(c[0] + (R + r * cos(2 * pi * j / m)) * cos(2 * pi * i / n), c[1] + (R + r * cos(2 * pi * j / m)) * sin(2 * pi * i / n), z + r * sin(2 * pi * j / m)) for i in range(n) for j in range(m)]
    acc.raw(mat, Vt, [[i * m + j, i * m + (j + 1) % m, ((i + 1) % n) * m + (j + 1) % m, ((i + 1) % n) * m + j] for i in range(n) for j in range(m)])


def ceiling(acc):
    """The column meets the ceiling: a round coffer with a cove of light (variants 1-3), or the capital with a halo slot (variant 4)."""
    C.clear([(CX - 6.5, CY - 6.5, 22.0, CX + 6.5, CY + 6.5, 26.0)], colls=("lights", "furniture"))
    if V["coffer"]:
        r = V["coffer"]; print("coffer cut", carve_cyl((CX, CY), r, 23.8, 25.6, only=("ceilings", "drywall_shell")))
        acc.prism("drywall", FM.arc(CX, CY, r + .12, 0, 360, 96) + FM.arc(CX, CY, r, 360, 0, 96), 23.9, 25.1, "z", j=0)                 # coffer wall
        acc.prism("drywall", FM.circle(CX, CY, r + .12, 96), 25.1, 25.2, "z", j=0)                                                   # coffer top
        acc.prism("cove", FM.arc(CX, CY, r + .005, 0, 360, 96) + FM.arc(CX, CY, r - .02, 360, 0, 96), 24.88, 25.08, "z", j=0)       # the cove light: a glowing line round the top of the coffer
        acc.prism("drywall", FM.arc(CX, CY, r, 0, 360, 96) + FM.arc(CX, CY, r - .3, 360, 0, 96), 24.6, 24.68, "z", j=0)             # its lip, which hides the strip from the hall
    else:
        a = V["cap"]["a"]; n = V["cap"]["n"]; Ou = [FM.point(V, 2 * pi * i / 160, sec=(a + .25, a + .25, n, V["phi"], 0))[:2] for i in range(160)]
        In = [FM.point(V, 2 * pi * i / 160, sec=(a + .42, a + .42, n, V["phi"], 0))[:2] for i in range(160)]
        acc.raw("halo", [(x, y, 23.985) for x, y in Ou] + [(x, y, 23.985) for x, y in In], [[i, (i + 1) % 160, 160 + (i + 1) % 160, 160 + i] for i in range(160)])
    if V["halo"]:                                                            # the ring light, moved from over the old sofas to float round the column above the oculus
        torus(acc, "halo", (CX, CY), 2.35, .055, 19.0); torus(acc, "brushed_steel", (CX, CY), 2.35, .075, 18.93, m=8)
        for i in range(3): a_ = radians(90 + 120 * i); x, y = CX + 2.35 * cos(a_), CY + 2.35 * sin(a_); acc.box("brushed_steel", (x - .012, y - .012, 19.0, x + .012, y + .012, 25.1), j=0, holes=[])


def main():
    mats(); acc = C.Acc(); up = V["up"]
    C.clear([(CX - 10, CY - 10, -3, CX + 10, CY + 10, 11.5)]); C.clear([(52.0, 7.5, 15.0, 60.0, 15.5, 24.5)], colls=("furniture",))     # the old ring light goes
    fbz = FB["zf"]; K.firebox_y(acc, CX, CY, fbz, FB["w"], FB["d"], FB["h"], {1: CY + V["b0"], -1: CY - V["b0"]}, FB["door"], dz=FB["dz"], spill=26, glow=5, nlogs=4)
    pit(acc, up); landing(acc); ceiling(acc)
    hl = loft()
    for i in range(4):
        a_ = radians(45 + 90 * i); C.spot(f"up{i}", (CX + 2.6 * cos(a_), CY + 2.6 * sin(a_), 14.25), (CX + .4 * cos(a_), CY + .4 * sin(a_), 24.0), 45, 18, .5)
    C.spot("hearth_n", (CX, CY + 9.0, 23.7), (CX, CY + 1.0, 0.0), 150, 22); C.spot("hearth_s", (CX, CY - 9.0, 23.7), (CX, CY - 1.0, 0.0), 150, 22)
    C.spot("ring_w", (CX - 7.0, CY, 23.7), (CX - 7.0, CY, -1.0), 120, 50); C.spot("ring_e", (CX + 7.0, CY, 23.7), (CX + 7.0, CY, -1.0), 120, 50)
    objs = acc.build(bevel={up: .035, up + "_dk": .02, "ashlar": .008, "black_honed": .004})
    for o in objs:
        if o.name.split(".", 1)[1] in (up, up + "_dk"): o.modifiers["bev"].segments = 5
    smooth_objs([o for o in objs if o.name.split(".", 1)[1] in (up, up + "_dk", "ashlar", "pit_flags", "black_flamed", "black_honed", "drywall", "oak_x", "halo", "brushed_steel", "glass")])
    C.setup()
    k = V["k"]; sa = -68 if FM.gap_angles(V)[0] == 0 else -75; ex, ey = CX + 6.7 * cos(radians(sa)), CY + 6.7 * sin(radians(sa))
    C.render(NAME, "entry", (56.0, 47.0, 5.5), (56.0, 10.0, 5.5), 18, .12, .55)
    C.render(NAME, "seated", (ex, ey, 2.0), (CX, CY, 3.6), 16, .0, .45, level=False)
    C.render(NAME, "upstairs", (67.95, 12.5, 19.8), (CX, CY + .5, 19.8), 12, -.18, .55)
    C.render(NAME, "ceiling", (CX + 4.0, CY - 3.6, 19.3), (CX, CY, 24.3), 14, .0, .55, level=False)
    C.save(NAME)


if __name__ == "__main__":
    main()
