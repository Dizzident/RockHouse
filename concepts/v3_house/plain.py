"""v4's plainer finishes (RH_FINISH=plain): the pieces that stand in place of v3's. The stone, the plan, the windows, the furniture's places and the lamps' watts
stay as in v3. The floors, ceilings and base boards are laid as solids in export.py; here: materials, kitchen, baths, wardrobes and wall shelves."""
import math, os

PLAIN = os.environ.get("RH_FINISH", "") == "plain"
KITCHEN = PLAIN and os.environ.get("RH_KITCHEN", "") == "plain"    # the approved v4 keeps v3's kitchen; RH_KITCHEN=plain shows the plainer one
M_ = .36 / .3048
X = lambda m: (m - 30) * M_
Y = lambda m: m * M_
SILVER = (.36, .365, .375)                                          # satin brushed silver: a soft mid-grey
JOINT = .0104                                                       # 1/8 in


def materials(b):
    N, M = b["N"], b["MAT"]

    def flat(name, rgb, rough, metal=0.):
        N(name).set(rgb, rough, metal)

    def recolour(name, rgb, rough=None):
        p = next(n for n in M[name].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        for k, v in (("Base Color", (*rgb, 1)), ("Roughness", rough)):
            if v is None: continue
            for l in list(p.inputs[k].links): M[name].node_tree.links.remove(l)
            p.inputs[k].default_value = v

    recolour("plaster", (.74, .722, .685), .85)                      # painted drywall: the same white, no trowel marks
    p = next(n for n in M["plaster"].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    for l in list(p.inputs["Normal"].links): M["plaster"].node_tree.links.remove(l)
    flat("trim", (.76, .742, .705), .45)
    flat("porc_floor", (.47, .448, .415), .38); flat("porc_wall", (.66, .642, .61), .2); flat("porc_grout", (.33, .315, .29), .8); flat("oak_gap", (.16, .115, .07), .7)
    flat("tile_splash", (.70, .685, .65), .12)
    recolour("brushed_steel", SILVER, .34); recolour("stainless", SILVER, .34); recolour("chrome", SILVER, .26)


def tiles(many, name, mat, origin, u, v, n, W, H, tw, th, bond=0., t=.012):
    """Tiles on a flat face, set out from the corner `origin`: u, v unit vectors along the face, n out of it; the cut tiles fall at the far edges."""
    out = []; j = 0
    while j * th < H - .02:
        v0, v1 = j * th, min(H, (j + 1) * th - JOINT); s = -(bond * j % 1.) * tw
        while s < W - .02:
            u0, u1 = max(0., s), min(W, s + tw - JOINT); s += tw
            if u1 - u0 < .02: continue
            a = [origin[k] + u[k] * u0 + v[k] * v0 for k in range(3)]; c = [origin[k] + u[k] * u1 + v[k] * v1 + n[k] * t for k in range(3)]
            out.append((*[min(p) for p in zip(a, c)], *[max(p) for p in zip(a, c)]))
        j += 1
    many(name, mat, out)


# ------------------------------------------------------------ baths
def shower(b, fx, x0, y0, x1, y1, z, back, side, top=8.0):
    """v3's shower with its two walls in 24 x 48 in porcelain, set out from the corner where they meet."""
    bx, many, mesh = b["bx"], b["many"], b["mesh"]; before = set(o.name for o in b["col"]("furniture").objects)
    fx.shower(x0, y0, x1, y1, z, back, side, top)
    import bpy
    old = [o for o in b["col"]("furniture").objects if o.name not in before and o.name.split(".")[0] in ("shower_back", "shower_side")]
    for o in old:
        P = [o.matrix_world @ v.co for v in o.data.vertices]; lo = [min(p[k] for p in P) / .3048 for k in range(3)]; hi = [max(p[k] for p in P) / .3048 for k in range(3)]
        ax = 0 if hi[0] - lo[0] < hi[1] - lo[1] else 1; al = 1 - ax                       # the thin axis, and the one along the wall
        inward = 1 if (x0 + x1, y0 + y1)[ax] / 2 > (lo[ax] + hi[ax]) / 2 else -1
        other = (x0, x1, y0, y1); wall = side if o.name.startswith("shower_back") else back  # the tiles start at the corner
        start_hi = wall in ("E", "N")
        org = [0, 0, lo[2]]; org[ax] = lo[ax] if inward > 0 else hi[ax]; org[al] = hi[al] if start_hi else lo[al]
        u = [0, 0, 0]; u[al] = -1 if start_hi else 1; n = [0, 0, 0]; n[ax] = inward
        face = [list(lo), list(hi)]; face[1 if inward > 0 else 0][ax] += -.008 * inward
        name = o.name.split(".")[0]; bpy.data.objects.remove(o)
        bx(name + "_grout", "porc_grout", *face[0], *face[1], 0)
        org[ax] = (face[1][ax] if inward > 0 else face[0][ax])
        tiles(many, name, "porc_wall", org, u, (0, 0, 1), n, hi[al] - lo[al], hi[2] - lo[2], 4.0, 2.0, t=.008)


def basin(b, cx, cy, top, w, d, depth=.38):
    """A moulded basin filling an opening of w x d in a top: a flat rim out to the square cut, one smooth bowl inside it, a waste."""
    mesh = b["mesh"]; n = 64; a, c = w / 2, d / 2
    def ring(a_, c_, z):
        q = []
        for i in range(n):
            t = 2 * math.pi * i / n; co, si = math.cos(t), math.sin(t)
            q.append((cx + math.copysign(abs(co) ** .4, co) * a_, cy + math.copysign(abs(si) ** .4, si) * c_, z))      # one superellipse for every ring, so no quad twists
        return q
    m = min(a, c); s = min(1., (m - .1) / .27); r = min(.1, .9 * (m - .03 - .27 * s))         # a narrow one (the wash room's) draws its sides in less, or the rings cross over
    lip = ring(a - .03, c - .03, top)
    edge = [(cx + (x - cx) / max(abs(x - cx) / a, abs(y - cy) / c), cy + (y - cy) / max(abs(x - cx) / a, abs(y - cy) / c), top) for x, y, _ in lip]      # the same directions, carried out to the square cut
    for u, v in ((a, c), (-a, c), (-a, -c), (a, -c)): edge[min(range(n), key=lambda i: (edge[i][0] - cx - u) ** 2 + (edge[i][1] - cy - v) ** 2)] = (cx + u, cy + v, top)      # and out into its corners: they were cut off, a dark tick beside every basin
    R = [edge, lip] + [ring(a - .03 - i * (s if a < c else 1), c - .03 - j * (s if c <= a else 1), top - k) for i, j, k in ((.012, .012, .012), (.035, .033, .06), (.065, .058, .15), (.11, .095, depth * .68), (.17, .14, depth * .9), (.27, .21, depth))]
    R.append([(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n), top - depth - .012) for i in range(n)])
    V = [p for r in R for p in r]; F = [[k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i] for k in range(len(R) - 1) for i in range(n)]          # wound so that they look up and into the bowl: the sheet is open, seen from above only
    F.append([(len(R) - 1) * n + i for i in range(n)])
    o = mesh("basin", V, F, "white_ceramic", "furniture")
    for f in o.data.polygons: f.use_smooth = n <= f.index < len(o.data.polygons) - 1
    for e in o.data.edges: e.use_edge_sharp = all(n <= v < 2 * n for v in e.vertices)                                    # the rim stays flat
    b["cyl"]("basin_waste", "brushed_steel", cx, cy, top - depth - .013, top - depth + .006, .95 * r, n=20)


def vanity(b, fx, x, y, z, out, width, depth, basins=1, mirror=True):
    """A stock vanity: flat oak fronts on a toe kick, a one-piece white ceramic top with its basins moulded in, a plain mirror. x, y: middle of the back, on the wall (feet)."""
    w = fx.Wall(x, y, z, out); a = width / 2; d = depth; T0, T = 2.62, 2.76
    w.box("vanity_toe", "black", -a + .04, 0, 0, a - .04, d - .28, .33, 0)
    w.box("vanity", "cabinet", -a, 0, .33, a, d - .08, T0 - .42, .004); [w.box("vanity", "cabinet", u - .03, 0, T0 - .42, u + .03, d - .08, T0, 0) for u in (-a + .03, a - .03)]; w.box("vanity", "cabinet", -a, 0, T0 - .42, a, .04, T0, 0)
    n = max(1, round(width / 1.4)); s = width / n
    for i in range(n):
        u0, u1 = -a + i * s + .012, -a + (i + 1) * s - .012; w.box("vanity_drawer", "cabinet", u0, d - .08, T0 - .58, u1, d - .02, T0 - .02, .004); w.box("vanity_door", "cabinet", u0, d - .08, .35, u1, d - .02, T0 - .61, .004)
        um = (u0 + u1) / 2; w.box("pull", "brushed_steel", um - .2, d - .02, T0 - .32, um + .2, d + .04, T0 - .29, .005); e = u1 - .14 if i % 2 == 0 else u0 + .1; w.box("pull", "brushed_steel", e, d - .02, 1.3, e + .035, d + .04, 1.8, .005)
    v0 = min(.42, d * .3); bw, bd = min(1.5, width / basins - .5), d - v0 - .18; U = -a - .03
    D1 = d + .05
    for k in range(basins):
        u = (k + .5) * width / basins - a
        w.box("vanity_top", "white_ceramic", U, 0, T0, u - bw / 2, D1, T, 0); w.box("vanity_top", "white_ceramic", u - bw / 2, 0, T0, u + bw / 2, v0, T, 0); w.box("vanity_top", "white_ceramic", u - bw / 2, v0 + bd, T0, u + bw / 2, D1, T, 0); U = u + bw / 2
        p = w.p(u, v0 + bd / 2, T); along = out in "NS"; basin(b, p[0], p[1], p[2], bw if along else bd, bd if along else bw)
        fx.tap(w, u, v0 * .5, T, .62, .42)
    w.box("vanity_top", "white_ceramic", U, 0, T0, a + .03, D1, T, 0); w.box("vanity_back", "white_ceramic", -a - .03, 0, T, a + .03, .06, T + .25, .006)
    if mirror: h = 3.35; m = min(a - .1, 2.7); w.box("mirror_back", "brushed_steel", -m, 0, h, m, .035, h + 3.0, 0); w.box("mirror", "mirror", -m + .025, .035, h + .025, m - .025, .05, h + 2.975, 0)


# ------------------------------------------------------------ storage
def fitted(b, rnd, x0, y0, x1, y1, z, h, face):
    """An open fitted wardrobe: oak ends and dividers, rails with clothes, shelves, drawers. x0..y1 in feet; face: the open side (N or S)."""
    bx, tube = b["bx"], b["tube"]; n = max(2, round((x1 - x0) / 2.4)); w = (x1 - x0) / n; h = min(h, 7.2)
    front = y1 if face == "N" else y0; back = y0 if face == "N" else y1; s = 1 if face == "N" else -1; dm = (y0 + y1) / 2
    for i in range(n + 1):
        u = x0 + i * w; u = min(max(u - .03, x0), x1 - .06); bx("fit_end", "oak_z", u, y0, z, u + .06, y1, z + h, .004)
    cloth = ["linen", "fabric", "fabric_dk", "wool", "wool_dark", "throw", "bed_linen"]
    def shelf(u0, u1, q): bx("fit_shelf", "oak_x", u0, y0, q, u1, y1, q + .065, .003)
    def hang(u0, u1, rz, lo, hi):
        tube([(u0, dm, rz), (u1, dm, rz)], .028, "brushed_steel"); u = u0 + .15
        while u < u1 - .25:
            t = rnd.uniform(.09, .17); m = rnd.choice(cloth); q = rz - rnd.uniform(lo, hi); e = rnd.uniform(.2, .32)
            bx("garment", m, u, y0 + e, q, u + t, y1 - e, rz - .26, .07, seg=3); bx("shoulder", m, u + .01, y0 + e + .2, rz - .32, u + t - .01, y1 - e - .2, rz - .12, .06, seg=3)
            tube([(u + t / 2, dm, rz - .14), (u + t / 2, dm, rz + .04)], .012, "brushed_steel"); u += t + rnd.uniform(.07, .18)
    for i in range(n):
        u0, u1 = x0 + i * w + .03, x0 + (i + 1) * w - .03; shelf(u0, u1, z + h - 1.2); shelf(u0, u1, z + h - .065)
        kind = ("hang", "drawers", "double")[i % 3]
        if kind == "hang": hang(u0, u1, z + h - 1.45, 3.0, 4.4); shelf(u0, u1, z + .3)
        elif kind == "double": hang(u0, u1, z + h - 1.45, 2.2, 2.55); shelf(u0, u1, z + 2.95); hang(u0, u1, z + 2.75, 2.0, 2.4)
        else:
            for k in range(4):
                q = z + .25 + .68 * k; bx("fit_drawer", "oak_x", u0 + .015, front - .07 if s > 0 else front, q, u1 - .015, front if s > 0 else front + .07, q + .65, .004)
                um = (u0 + u1) / 2; bx("pull", "brushed_steel", um - .22, front if s > 0 else front - .05, q + .46, um + .22, front + .05 if s > 0 else front, q + .49, .004)
            bx("fit_box", "oak_x", u0, y0 + .07 * (s < 0), z + .2, u1, y1 - .07 * (s > 0), z + 2.96, 0); shelf(u0, u1, z + 2.97); shelf(u0, u1, z + 4.6)
            for q in (z + 3.04, z + 4.67):
                u = u0 + .15
                while u < u1 - .9:
                    t = rnd.uniform(.65, .85); m = rnd.choice(["linen", "bed_linen", "wool", "fabric_dk"])
                    for k in range(rnd.randint(2, 4)): bx("stock", m, u, y0 + .25, q + .17 * k, u + t, y1 - .25, q + .17 * k + .15, .05)
                    u += t + rnd.uniform(.12, .25)


def standards(b, x0, y0, y1, z, H, top):
    """Oak shelves on steel wall standards, on the face x0, looking east (feet). H: the shelves' heights."""
    many = b["many"]; n = max(2, int(math.ceil((y1 - y0 - 1.0) / 2.7))); Ys = [y0 + .5 + k * (y1 - y0 - 1.0) / n for k in range(n + 1)]
    many("standard", "brushed_steel", [(x0 - .02, y - .035, H[0] - .25, x0 + .045, y + .035, top) for y in Ys])
    many("bracket", "brushed_steel", [(x0 + .04, y - .012, q - .11, x0 + .7, y + .012, q) for y in Ys for q in H] )
    many("shelf", "oak_y", [(x0 + .045, y0, q, x0 + .9, y1, q + .08) for q in H])


# ------------------------------------------------------------ kitchen
def kitchen(b, f1):
    """Standard 24/30/36 in boxes with flat oak fronts, 3/4 in granite, a ceramic tile splash, a free-standing 36 in range with a plain hood, a standard fridge."""
    bx, cyl, tube, light, many, stool, MAT = (b[k] for k in ("bx", "cyl", "tube", "light", "many", "stool", "MAT")); warm = (1, .90, .78)
    xw, yn = X(1.72), Y(14.8); d = 2.1; TOP = 3.0; TH = .0625; Z1 = TOP - TH

    def boxes(L):
        """Standard widths filling up to L ft, and what is left over (a filler panel)."""
        best = (L, [])
        for i in range(int(L / 2) + 1):
            for j in range(int(L / 2.5) + 1):
                for k in range(int(L / 3) + 1):
                    r = L - 2 * i - 2.5 * j - 3 * k
                    if -1e-6 <= r < best[0] - 1e-6 or (abs(r - best[0]) < 1e-6 and i + j + k < len(best[1])): best = (r, [3.] * k + [2.5] * j + [2.] * i)
        return best[1], best[0]

    def run(ax, a, b_, z0=.33, z1=Z1, tall=False, fill_at_start=False):
        def put(n_, m, u0, u1, v0, v1, q0, q1, bev):
            """u along the wall, v out from the wall."""
            if ax == "y": bx(n_, m, xw + v0, u0, q0, xw + v1, u1, q1, bev)
            else: bx(n_, m, u0, yn - v1, q0, u1, yn - v0, q1, bev)
        W, rest = boxes(b_ - a); u = a
        if fill_at_start and rest > .01: put("front", "oak_z", a, a + rest - .01, d - .09, d - .02, z0, z1, .002); u = a + rest
        for w in W:
            put("carcass", "oak_z", u + .004, u + w - .004, .02, d - .09, z0, z1, 0); put("toe", "black", u, u + w, .02, d - .3, 0, z0, 0)
            leaves = 1 if w <= 2.0 else 2
            for k in range(leaves):
                p, q = u + k * w / leaves + .008, u + (k + 1) * w / leaves - .008
                L = [(z0 + .01, z1 - .01)] if tall else [(z0 + .01, z1 - .55), (z1 - .53, z1 - .01)]
                for q0, q1 in L: put("front", "oak_z", p, q, d - .09, d - .02, q0, q1, .004)
                m = (p + q) / 2
                if tall: e = q - .14 if k == 0 else p + .1; put("pull", "brushed_steel", e, e + .04, d - .02, d + .05, 3.0, 4.2, .005)
                else:
                    put("pull", "brushed_steel", m - .25, m + .25, d - .02, d + .05, z1 - .29, z1 - .25, .005)
                    e = q - .14 if (k == 0 and leaves == 2) else p + .1; put("pull", "brushed_steel", e, e + .035, d - .02, d + .05, z1 - 1.25, z1 - .7, .005)
            u += w
        if u < b_ - .01: put("front", "oak_z", u + .005, b_, d - .09, d - .02, z0, z1, .002); put("toe", "black", u, b_, .02, d - .3, 0, z0, 0)

    xm = (X(4.3) + X(7.7)) / 2; r0, r1 = xm - 1.5, xm + 1.5
    # west run, fridge, tall cupboard
    run("y", Y(1.9), Y(10.2)); bx("counter", "counter", xw, Y(1.85), Z1, xw + d + .06, Y(10.2), TOP, .004)
    fy0 = Y(10.25); fy1 = fy0 + 3.0; bx("fridge", "stainless", xw + .05, fy0 + .02, .12, xw + 2.2, fy1 - .02, 5.85, .03); bx("fridge_foot", "black", xw + .1, fy0 + .05, 0, xw + 2.1, fy1 - .05, .12, 0)
    bx("fridge_door", "stainless", xw + 2.21, fy0 + .02, 2.15, xw + 2.4, fy1 - .02, 5.85, .025); bx("fridge_door", "stainless", xw + 2.21, fy0 + .02, .14, xw + 2.4, fy1 - .02, 2.12, .025)
    tube([(xw + 2.52, fy0 + .22, 2.6), (xw + 2.52, fy0 + .22, 5.0)], .035, "brushed_steel"); tube([(xw + 2.52, fy0 + .35, 1.95), (xw + 2.52, fy1 - .35, 1.95)], .035, "brushed_steel")
    [bx("fridge_post", "brushed_steel", xw + 2.38, fy0 + .2, q, xw + 2.52, fy0 + .24, q + .04, 0) for q in (2.75, 4.8)]; [bx("fridge_post", "brushed_steel", xw + 2.38, q, 1.93, xw + 2.52, q + .04, 1.97, 0) for q in (fy0 + .5, fy1 - .54)]
    run("y", fy1 + .03, Y(14.75), z1=7.0, tall=True)
    # north run and range
    run("x", X(3.55), r0 - .02, fill_at_start=True); run("x", r1 + .02, X(8.2))
    for a, c in ((X(3.55), r0 - .01), (r1 + .01, X(8.2))): bx("counter", "counter", a, yn - d - .06, Z1, c, yn - .02, TOP, .004)
    bx("range", "stainless", r0 + .01, yn - d + .02, .35, r1 - .01, yn - .08, 2.96, .015); [bx("range_leg", "stainless", x, y, 0, x + .12, y + .12, .35, .01) for x in (r0 + .08, r1 - .2) for y in (yn - d + .12, yn - .3)]
    bx("range_door", "stainless", r0 + .08, yn - d - .03, .7, r1 - .08, yn - d + .02, 2.3, .012); bx("oven", "black", r0 + .45, yn - d - .045, 1.05, r1 - .45, yn - d - .025, 1.9, .008)
    tube([(r0 + .25, yn - d - .16, 2.15), (r1 - .25, yn - d - .16, 2.15)], .032, "brushed_steel"); [bx("range_post", "brushed_steel", x, yn - d - .16, 2.13, x + .05, yn - d - .02, 2.17, 0) for x in (r0 + .32, r1 - .37)]
    [cyl("knob", "brushed_steel", r0 + .4 + .44 * i, 2.66, yn - d - .08, yn - d + .02, .065, axis="y", n=14) for i in range(6)]
    bx("range_top", "black", r0 + .06, yn - d + .08, 2.96, r1 - .06, yn - .2, 3.0, .006); bx("range_guard", "stainless", r0 + .01, yn - .2, 2.96, r1 - .01, yn - .08, 3.28, .01)
    for gx in (r0 + .55, xm, r1 - .55):
        for gy in (yn - d + .55, yn - .75): [bx("grate", "black", gx - .3, gy - .02 + q, 3.0, gx + .3, gy + .02 + q, 3.07, .005) for q in (-.2, .2)]; [bx("grate", "black", gx - .02 + q, gy - .3, 3.0, gx + .02 + q, gy + .3, 3.07, .005) for q in (-.2, .2)]
    bx("hood", "stainless", r0, yn - 1.65, 5.5, r1, yn - .01, 5.72, .01); bx("hood", "stainless", r0 + .35, yn - 1.3, 5.72, r1 - .35, yn - .01, 5.98, .01); bx("hood", "stainless", xm - .5, yn - .95, 5.98, xm + .5, yn - .01, f1 - .95, .008)
    light(xm, yn - 1., 5.45, 2.4, .5, 8, warm)
    # splash: 4 x 12 in ceramic, running bond
    bx("splash_grout", "porc_grout", xw, Y(1.85), TOP, xw + .03, Y(10.2), 4.5, 0); tiles(many, "splash", "tile_splash", (xw + .03, Y(10.2), TOP), (0, -1, 0), (0, 0, 1), (1, 0, 0), Y(10.2) - Y(1.85), 1.5, 1.0, .3333, bond=.5)
    bx("splash_grout", "porc_grout", xw + .03, yn - .03, TOP, X(8.2), yn - .005, 4.5, 0); tiles(many, "splash", "tile_splash", (xw + .045, yn - .03, TOP), (1, 0, 0), (0, 0, 1), (0, -1, 0), X(8.2) - xw - .045, 1.5, 1.0, .3333, bond=.5)
    bx("splash_grout", "porc_grout", r0, yn - .03, 4.5, r1, yn - .005, 5.5, 0); tiles(many, "splash", "tile_splash", (r0, yn - .03, 4.5), (1, 0, 0), (0, 0, 1), (0, -1, 0), 3.0, 1.0, 1.0, .3333, bond=.5)
    # island
    ix0, ix1, iy0, iy1 = X(6.0), X(8.9), Y(3.2), Y(9.9); bx("island", "oak_z", ix0 + .1, iy0 + .15, .3, ix1 - 1.1, iy1 - .15, Z1, .006); bx("island_toe", "black", ix0 + .3, iy0 + .3, 0, ix1 - 1.3, iy1 - .3, .3, 0); bx("island_top", "counter", ix0, iy0, Z1, ix1, iy1, TOP, .006)
    [bx("island_end", "oak_z", ix0 + .05, y, 0, ix1 - .05, y + .07, Z1, .004) for y in (iy0 + .08, iy1 - .15)]
    W, rest = boxes(iy1 - iy0 - .3); u = iy0 + .15 + rest / 2
    for w in W:
        for k in range(1 if w <= 2 else 2):
            n_ = 1 if w <= 2 else 2; p, q = u + k * w / n_ + .008, u + (k + 1) * w / n_ - .008
            for q0, q1 in ((.31, Z1 - .55), (Z1 - .53, Z1 - .01)): bx("ifront", "oak_z", ix0 + .03, p, q0, ix0 + .1, q, q1, .004)
            bx("pull", "brushed_steel", ix0 - .02, (p + q) / 2 - .25, Z1 - .29, ix0 + .03, (p + q) / 2 + .25, Z1 - .25, .005)
        u += w
    bx("sink", "black", ix0 + .5, Y(5.6), TOP - .01, ix0 + 1.8, Y(7.4), TOP + .005, 0); cyl("tap", "brushed_steel", ix0 + 2.0, Y(6.5), TOP, 4.3, .045); tube([(ix0 + 2.0, Y(6.5), 4.3), (ix0 + 1.8, Y(6.5), 4.5), (ix0 + 1.4, Y(6.5), 4.5), (ix0 + 1.25, Y(6.5), 4.25)], .04, "brushed_steel")
    [stool(ix1 + .15, Y(4.1 + 1.6 * i), 0, "E", 2.2, "chair_v3") for i in range(4)]; cyl("bowl", "white_ceramic", X(7.9), Y(8.6), TOP, 3.35, .35, .65, n=36)
