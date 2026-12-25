"""v3 house: the furniture, interior doors and light fittings of every room that scene.furnish() does not hold itself. Run inside Blender.
Positions are plan.FURN's, in modules of 360 mm from the outer south-west corner; heights in feet over the room's floor. Where a piece stands a little inside its
plan box, a door leaf or a window asked for it."""
import importlib.util, math, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); import plain as PF

M_ = .36 / .3048
X = lambda m: (m - 30) * M_                                          # modules from the west corner -> feet from the middle of the house
Y = lambda m: m * M_
F0, F1, F2 = 0., 10 * M_, 18 * M_; FLOOR = (F0, F1, F2)
BATH_FLOOR = .025                                                # the upper baths' stone finish (export.py lays it): what stands there stands on it
C0, C1 = F1 - .95, F2 - .95                                          # the undersides of the two decks
warm = (1, .90, .78)
slope = lambda ym: F2 + (min(ym, 28 - ym) - 1) * M_                   # the attic's ceiling over the line ym


def rooms(b, I, main):
    bx0, cyl, tube0, light, many, sofa, chair, lamp, mesh0, MAT = (b[k] for k in ("bx", "cyl", "tube", "light", "many", "sofa", "chair", "lamp", "mesh", "MAT"))
    rnd = random.Random(11)
    swap = lambda m: {"cabinet": "oak", "chrome": "brushed_steel", "black_steel": "brushed_steel", **({"flags": "porc_wall"} if PF.PLAIN else {})}.get(m, m)
    spec = importlib.util.spec_from_file_location("fixtures", Path(main) / "blender/fixtures.py"); fx = importlib.util.module_from_spec(spec); spec.loader.exec_module(fx)
    fx.G.update(bx=lambda n, m, *a, **k: bx0(n, swap(m), *a, **k), tube=lambda P, r, m: tube0(P, r, swap(m)), mesh=lambda n, v, f, m, *a: mesh0(n, v, f, swap(m), *a), MAT=MAT)

    def box(n, mat, x0, y0, x1, y1, z0, z1, bev=.02, **k):
        """x, y in modules; z in feet (absolute)."""
        return bx0(n, mat, X(x0), Y(y0), z0, X(x1), Y(y1), z1, bev, **k)

    def legs(x0, y0, x1, y1, z0, z1, t=.14, mat="oak_z", inset=.08):
        """Four legs under a piece; x, y in feet."""
        many("leg", mat, [(x, y, z0, x + t, y + t, z1) for x in (x0 + inset, x1 - inset - t) for y in (y0 + inset, y1 - inset - t)])

    # ------------------------------------------------------------ pieces
    def bed(x0, y0, x1, y1, z, head, throw="throw"):
        """Oak frame on legs, mattress, linen duvet turned down under a wool throw, two pillows. head: N S E W."""
        a0, b0, a1, b1 = X(x0), Y(y0), X(x1), Y(y1); along = head in "NS"; W = (a1 - a0) if along else (b1 - b0); L = (b1 - b0) if along else (a1 - a0)
        def R(n, m, u0, v0, z0, u1, v1, z1, bev=.03, seg=2):
            """u across the bed from its middle, v from the head end."""
            if head == "N": q = ((a0 + a1) / 2 + u0, b1 - v1, (a0 + a1) / 2 + u1, b1 - v0)
            elif head == "S": q = ((a0 + a1) / 2 + u0, b0 + v0, (a0 + a1) / 2 + u1, b0 + v1)
            elif head == "E": q = (a1 - v1, (b0 + b1) / 2 + u0, a1 - v0, (b0 + b1) / 2 + u1)
            else: q = (a0 + v0, (b0 + b1) / 2 + u0, a0 + v1, (b0 + b1) / 2 + u1)
            bx0(n, m, q[0], q[1], z + z0, q[2], q[3], z + z1, bev, seg=seg)
        h = W / 2
        R("headboard", "oak", -h, 0, 0, h, .16, 3.5)
        for u in (-h + .06, h - .24): [R("bedleg", "oak_z", u, v, 0, u + .18, v + .18, .55, .01) for v in (.2, L - .24)]
        R("bedframe", "oak", -h, .16, .5, h, L, .95)
        R("mattress", "bed_linen", -h + .1, .2, .95, h - .1, L - .08, 1.55, .16, 4)
        R("duvet", "bed_linen", -h + .02, 1.9, 1.3, h - .02, L - .02, 1.76, .18, 5)
        R("turndown", "linen", -h + .01, 1.85, 1.62, h - .01, 2.45, 1.86, .1, 4)
        R("throw", throw, -h - .01, L - 2.1, 1.5, h + .01, L - .75, 1.82, .1, 4)
        pw = h - .42
        for s in (-1, 1): u = .14 if s > 0 else -.14 - pw; R("pillow", "bed_linen", u, .32, 1.5, u + pw, 1.55, 2.0, .24, 5)

    def night(x0, y0, x1, y1, z, face):
        """Bedside table on legs with a drawer, and a lamp on it. face: the side its drawer looks to."""
        a0, b0, a1, b1 = X(x0), Y(y0), X(x1), Y(y1); legs(a0, b0, a1, b1, z, z + .9, .1, inset=.04); bx0("night", "oak_x", a0, b0, z + .9, a1, b1, z + 1.75, .02)
        cx, cy = (a0 + a1) / 2, (b0 + b1) / 2
        d = {"E": (a1, cy - .3, a1 + .04, cy + .3), "W": (a0 - .04, cy - .3, a0, cy + .3), "N": (cx - .3, b1, cx + .3, b1 + .04), "S": (cx - .3, b0 - .04, cx + .3, b0)}[face]
        bx0("pull", "brushed_steel", d[0], d[1], z + 1.45, d[2], d[3], z + 1.5, .005); lamp(cx, cy, z + 1.75, 1.6)

    def cupboard(x0, y0, x1, y1, z, h, face, leaf=1.8):
        """A built-in of oak with doors and brushed pulls on its face side."""
        if PF.PLAIN and h > 5: PF.fitted(b, rnd, X(x0), Y(y0), X(x1), Y(y1), z, h, face); return
        a0, b0, a1, b1 = X(x0), Y(y0), X(x1), Y(y1); t = .07; along = face in "NS"
        c = {"N": (a0, b0, a1, b1 - t), "S": (a0, b0 + t, a1, b1), "E": (a0, b0, a1 - t, b1), "W": (a0 + t, b0, a1, b1)}[face]
        k = {"N": (a0, b0, a1, b1 - .3), "S": (a0, b0 + .3, a1, b1), "E": (a0, b0, a1 - .3, b1), "W": (a0 + .3, b0, a1, b1)}[face]
        bx0("toe", "black", k[0] + .03, k[1] + .03, z, k[2] - .03, k[3] - .03, z + .3, 0); bx0("carcass", "oak_z", c[0], c[1], z + .3, c[2], c[3], z + h, .008)
        u0, u1 = (a0, a1) if along else (b0, b1); n = max(1, round((u1 - u0) / leaf)); w = (u1 - u0) / n
        for i in range(n):
            p, q = u0 + i * w + .012, u0 + (i + 1) * w - .012; s = u0 + (i + (1 if i % 2 == 0 else 0)) * w; s = s - .16 if i % 2 == 0 else s + .12
            d = {"N": (p, b1 - t, q, b1), "S": (p, b0, q, b0 + t), "E": (a1 - t, p, a1, q), "W": (a0, p, a0 + t, q)}[face]
            bx0("front", "oak_z", d[0], d[1], z + .32, d[2], d[3], z + h - .02, .008)
            g = {"N": (s, b1, s + .04, b1 + .07), "S": (s, b0 - .07, s + .04, b0), "E": (a1, s, a1 + .07, s + .04), "W": (a0 - .07, s, a0, s + .04)}[face]
            bx0("pull", "brushed_steel", g[0], g[1], z + min(3.0, h - 1.3), g[2], g[3], z + min(4.2, h - .3), .008)

    def shelves(x0, y0, x1, y1, z, h, along, what, step=1.25, bay=2.4):
        """Open oak shelving. along: the axis its front runs along; what: jars, linen or clothes."""
        a0, b0, a1, b1 = X(x0), Y(y0), X(x1), Y(y1); u0, u1 = (a0, a1) if along == "x" else (b0, b1); d0, d1 = (b0, b1) if along == "x" else (a0, a1)
        P = lambda u, d, zz, uu, dd, zzz: (u, d, zz, uu, dd, zzz) if along == "x" else (d, u, zz, dd, uu, zzz)
        n = max(1, round((u1 - u0) / bay)); w = (u1 - u0 - .08) / n
        many("upright", "oak_z", [P(u0 + i * w, d0, z, u0 + i * w + .08, d1, z + h) for i in range(n + 1)])
        H = [zz for zz in [.25 + step * k for k in range(9)] if zz < h - .5] if what != "clothes" else [.25, h - 1.1]
        many("shelf", "oak_x" if along == "x" else "oak_y", [P(u0 + .08, d0, z + zz, u1 - .08, d1, z + zz + .08) for zz in H + [h - .08]])
        S = {}
        dm = (d0 + d1) / 2; depth = d1 - d0
        for i in range(n):
            for zz in H:
                u = u0 + i * w + .2; top = z + zz + .08
                while u < u0 + (i + 1) * w - .35:
                    if what == "jars":
                        r = rnd.uniform(.13, .24); ht = rnd.uniform(.35, .85)
                        if u + 2 * r > u0 + (i + 1) * w - .05: break
                        m = rnd.choice(["white_ceramic", "white_ceramic", "linen", "paper", "stainless"]); cx, cy = (u + r, dm) if along == "x" else (dm, u + r); cyl("jar", m, cx, cy, top, top + min(ht, step - .2), r, n=14); u += 2 * r + rnd.uniform(.05, .3)
                    elif what == "linen":
                        t = rnd.uniform(.6, .95)
                        if u + t > u0 + (i + 1) * w - .05: break
                        m = rnd.choice(["linen", "bed_linen", "wool", "fabric_dk"]); S.setdefault(m, []).extend(P(u, d0 + .15, top + .16 * k, u + t, d1 - .12, top + .16 * k + .14) for k in range(rnd.randint(2, 4))); u += t + rnd.uniform(.12, .3)
                    else:
                        t = rnd.uniform(.55, .9)
                        if u + t > u0 + (i + 1) * w - .05: break
                        if zz > 1: S.setdefault(rnd.choice(["linen", "fabric_dk", "wool"]), []).append(P(u, d0 + .15, top, u + t, d1 - .15, top + rnd.uniform(.4, .75)))
                        else: S.setdefault("black", []).extend(P(u + q, d0 + .2, top, u + q + .28, d1 - .3, top + .3) for q in (0, .34))
                        u += t + rnd.uniform(.1, .35)
            if what == "clothes":
                rz = z + h - 1.35; p, q = u0 + i * w + .08, u0 + (i + 1) * w; tube0([(p, dm, rz), (q, dm, rz)] if along == "x" else [(dm, p, rz), (dm, q, rz)], .03, "brushed_steel"); u = p + .25
                while u < q - .3:                                       # garments on hangers: rounded, each its own length and depth
                    t = rnd.uniform(.1, .2); m = rnd.choice(["linen", "fabric", "fabric_dk", "wool", "wool_dark", "throw", "bed_linen"]); lo = z + rnd.uniform(1.6, 3.4); e = rnd.uniform(.2, .34); w0, w1 = d0 + e, d1 - e
                    bx0("garment", m, *P(u, w0, lo, u + t, w1, rz - .28), .07, seg=3); bx0("shoulder", m, *P(u + .01, w0 + .22, rz - .34, u + t - .01, w1 - .22, rz - .14), .09, seg=3)
                    tube0([(u + t / 2, dm, rz - .16), (u + t / 2, dm, rz + .05)] if along == "x" else [(dm, u + t / 2, rz - .16), (dm, u + t / 2, rz + .05)], .012, "brushed_steel"); u += t + rnd.uniform(.06, .2)
        for m, q in S.items(): many("stock", m, q)

    def desk(x0, y0, x1, y1, z, back, screen=True):
        """Oak desk against the wall on its `back` side, a chair before it, a lamp and a screen."""
        a0, b0, a1, b1 = X(x0), Y(y0), X(x1), Y(y1); legs(a0, b0, a1, b1, z, z + 2.3, .16); bx0("desk", "oak_x" if back in "NS" else "oak_y", a0, b0, z + 2.3, a1, b1, z + 2.45, .02)
        cx, cy = (a0 + a1) / 2, (b0 + b1) / 2; sx, sy, face = {"E": (a0 - .45, cy, "E"), "W": (a1 + .45, cy, "W"), "N": (cx, b0 - .45, "N"), "S": (cx, b1 + .45, "S")}[back]; chair(sx, sy, face, "chair_v3", z)
        if screen:
            if back in "EW":
                xx = a1 - .45 if back == "E" else a0 + .45; bx0("monitor", "black", xx - .04, cy - 1.0, z + 2.95, xx + .04, cy + 1.0, z + 4.15, .01); cyl("mstem", "brushed_steel", xx, cy, z + 2.45, z + 3.0, .05); bx0("mfoot", "brushed_steel", xx - .25, cy - .3, z + 2.45, xx + .25, cy + .3, z + 2.49, .01)
                k = -.9 if back == "E" else .9; bx0("keys", "brushed_steel", xx + k - .22, cy - .65, z + 2.45, xx + k + .22, cy + .65, z + 2.52, .01); lamp(cx, b1 - .5, z + 2.45, 1.5); bx0("paper", "paper", cx - .3, b0 + .3, z + 2.45, cx + .3, b0 + 1.1, z + 2.47, 0)

    def wc(xm, ym, z, out, roll=1):
        """Toilet with its back on the wall at (xm, ym), looking `out`."""
        fx.toilet(X(xm), Y(ym), z, out); u = fx.DIR[out][0]; fx.roll_holder(X(xm) + u[0] * 1.2 * roll, Y(ym) + u[1] * 1.2 * roll, z, out)

    def tub(xm, ym, z, wm, dm, tap_side=1):
        """Freestanding tub, its middle at (xm, ym), wm long by dm wide; a filler standing on the floor at one end."""
        w = fx.Wall(X(xm), Y(ym), z, "N"); a, c = wm * M_ / 2 - .05, dm * M_ / 2 - .03; q = dict(p=2.6, n=72)
        if PF.PLAIN: q = dict(p=6, n=72); w.loft("bath", "white_ceramic", [fx.oval(a - .1, c - .1, .02, **q), fx.oval(a - .04, c - .04, .12, **q), fx.oval(a, c, 1.78, **q), fx.oval(a - .02, c - .02, 1.82, **q), fx.oval(a - .16, c - .16, 1.82, **q), fx.oval(a - .2, c - .2, 1.76, **q), fx.oval(a - .32, c - .28, .55, **q), fx.oval(a - .6, c - .45, .36, **q)])
        else: w.loft("bath", "white_ceramic", [fx.oval(a - .45, c - .3, .02, **q), fx.oval(a - .3, c - .18, .2, **q), fx.oval(a - .04, c - .03, 1.65, **q), fx.oval(a, c, 1.78, **q), fx.oval(a - .04, c - .04, 1.82, **q), fx.oval(a - .14, c - .14, 1.8, **q), fx.oval(a - .28, c - .24, 1.2, **q), fx.oval(a - .5, c - .36, .5, **q), fx.oval(a - .9, c - .6, .36, **q)])
        px = X(xm) + tap_side * (a + .2); py = Y(ym); cyl("filler_foot", "brushed_steel", px, py, z, z + .05, .16); tube0([(px, py, z), (px, py, z + 2.45), (px - tap_side * .12, py, z + 2.62), (px - tap_side * .5, py, z + 2.62), (px - tap_side * .58, py, z + 2.45)], .045, "brushed_steel")

    def bathmat(x0, y0, x1, y1, z): box("bath_mat", "wool", x0, y0, x1, y1, z, z + .05, .02)

    def shower(x0, y0, x1, y1, z, back, side, top=8.0):
        if PF.PLAIN: PF.shower(b, fx, X(x0), Y(y0), X(x1), Y(y1), z, back, side, top)
        else: fx.shower(X(x0), Y(y0), X(x1), Y(y1), z, back, side, top)

    def vanity(xm, ym, z, out, width, depth, basins=1):
        if PF.PLAIN: PF.vanity(b, fx, X(xm), Y(ym), z, out, width * M_, depth, basins)
        else: fx.vanity(X(xm), Y(ym), z, out, width * M_, depth, basins)

    def washstand(xm, ym, z):
        """The wash room's slim one: an oak cabinet and stone top 2 ft long and 1 ft deep on the wall east of it, a small basin, the mirror."""
        if PF.PLAIN: PF.vanity(b, fx, X(xm), Y(ym), z, "W", 2.0, .9, 1); return
        w = fx.Wall(X(xm), Y(ym), z, "W"); a = 1.0
        w.box("vanity", "cabinet", -a + .02, 0, .62, a - .02, .88, 2.62, .01); w.box("vanity_top", "counter", -a, 0, 2.62, a, 1.0, 2.76, .015); w.box("vanity_back", "counter", -a, 0, 2.76, a, .05, 3.06, .01)
        for u0, u1 in ((-a + .035, -.008), (.008, a - .035)):
            w.box("vanity_door", "cabinet", u0, .88, .64, u1, .95, 2.60, .012); w.box("pull", "brushed_steel", (u0 + u1) / 2 - .18, .95, 2.30, (u0 + u1) / 2 + .18, .985, 2.335, .008)
        R, q, t, v = .55, .34, 2.755, .60
        w.loft("basin", "white_ceramic", [fx.oval(R * .84, q * .82, t, 0, v, 3.4), fx.oval(R * .97, q * .96, t + .12, 0, v, 3.4), fx.oval(R, q, t + .26, 0, v, 3.4), fx.oval(R - .012, q - .012, t + .278, 0, v, 3.4), fx.oval(R - .045, q - .045, t + .276, 0, v, 3.4), fx.oval(R - .07, q - .07, t + .23, 0, v, 3.4), fx.oval(R * .78, q * .68, t + .09, 0, v, 3.2), fx.oval(R * .45, q * .4, t + .045, 0, v, 2.6), fx.oval(.08, .08, t + .035, 0, v, 2)])
        w.post("basin_waste", "chrome", 0, v, [(.07, t + .035), (.07, t + .05), (.05, t + .055)]); fx.tap(w, 0, .15, 2.76, .66, .36)
        m, h = .825, 3.35; w.box("mirror_frame", "black_steel", -m + .10, 0, h, m - .10, .07, h + 3.3, .01); w.box("mirror", "mirror", -m + .14, .05, h + .04, m - .14, .078, h + 3.26, 0)

    # ------------------------------------------------------------ main floor
    # pantry: jars on open shelves along its north wall, clear of the gable window at the west end and of the door's swing at the east
    shelves(3.0, 17.4, 8.5, 19.0, F0, 7.4, "x", "jars")
    box("crate", "oak_x", 3.2, 15.25, 4.8, 16.2, F0, 1.0)
    # plant room: ground-source heat pump, hot water and buffer tanks, battery cabinet, electrical panel
    for xm, ht in ((3.0, 5.8), (5.4, 5.0)):
        x, y = X(xm), Y(25); r = .95 * M_
        cyl("tank", "stainless", x, y, .35, ht, r, n=36); cyl("tank_cap", "stainless", x, y, ht, ht + .25, r, r * .45, n=36); cyl("tank_band", "brushed_steel", x, y, 1.0, 1.12, r + .015, n=36)
        [cyl("tank_foot", "black", x + dx, y + dy, 0, .4, .09, n=10) for dx in (-.6, .6) for dy in (-.6, .6)]
        tube0([(x, y, ht + .2), (x, y, 7.2), (x, Y(26.0), 7.2)], .07, "stainless"); tube0([(x + .5, y - .3, ht + .1), (x + .5, y - .3, 7.6), (X(8.0), y - .3, 7.6), (X(8.0), Y(25.1), 7.6), (X(8.0), Y(25.1), 4.1)], .055, "stainless")
    box("heat_pump", "paper", 6.8, 24.2, 10.4, 26.0, .25, 4.0, .05); box("hp_foot", "black", 6.9, 24.3, 10.3, 25.9, 0, .25, 0); box("hp_panel", "black", 8.9, 24.16, 10.0, 24.22, 2.9, 3.5, 0); box("hp_seam", "brushed_steel", 6.85, 24.17, 10.35, 24.22, 2.55, 2.59, 0)
    tube0([(X(9.4), Y(25.1), 4.0), (X(9.4), Y(25.1), 9.4), (X(9.4), Y(26.2), 9.4)], .08, "stainless")
    for k in range(3):
        x0 = 2.0 + 1.5 * k; box("battery", "paper", x0 + .02, 19.45, x0 + 1.48, 20.6, .3, 4.4, .05); box("battery_foot", "black", x0 + .1, 19.5, x0 + 1.4, 20.5, 0, .3, 0); box("battery_led", "display", x0 + .55, 20.6, x0 + .95, 20.63, 3.7, 3.85, 0)
    box("panel", "steel_dark", 7.4, 19.34, 9.4, 19.75, 3.0, 6.4, .02); box("panel_door", "brushed_steel", 9.0, 19.75, 9.1, 19.8, 4.5, 5.0, 0); tube0([(X(8.4), Y(19.5), 6.4), (X(8.4), Y(19.5), C0)], .06, "steel_dark")
    # mudroom: washer and dryer on each other in the niche, a bench with shoes under it, hooks with coats
    xb, yc = X(21.28), Y(25.16); fx.washer(xb, yc, F0, "W"); box("stack_plate", "black", 19.3, 24.3, 21.2, 26.0, 3.16, 3.24, 0); fx.washer(xb, yc, 3.25, "W", True)
    box("niche_shelf", "oak_y", 19.6, 24.1, 21.28, 26.25, 7.0, 7.1); box("basket", "fabric_dk", 19.9, 24.3, 21.0, 25.1, 7.1, 7.75, .06); box("basket", "linen", 19.9, 25.25, 21.0, 26.05, 7.1, 7.6, .06)
    box("bench", "oak_x", 15.6, 19.4, 18.9, 20.7, 1.35, 1.55, .02); legs(X(15.6), Y(19.4), X(18.9), Y(20.7), 0, 1.35, .14)
    for k, m in enumerate(("black", "wool_dark", "steel_dark")):
        for q in (0, .4): box("boot", m, 16.0 + 1.0 * k + q, 19.55, 16.3 + 1.0 * k + q, 20.45, .02, .42, .06)
    box("hook_rail", "oak_x", 15.6, 19.34, 18.9, 19.46, 5.25, 5.55, .01)
    for k in range(5):
        x = X(15.95 + .65 * k); tube0([(x, Y(19.46), 5.4), (x, Y(19.46) + .2, 5.4), (x, Y(19.46) + .24, 5.55)], .025, "brushed_steel")
    for k, m in ((0, "wool_dark"), (2, "fabric_dk"), (4, "linen_green")):
        x = X(15.95 + .65 * k); bx0("coat", m, x - .32, Y(19.46) + .03, 2.6, x + .32, Y(19.46) + .34, 5.36, .14, seg=4)
    box("mat", "wool_dark", 15.2, 23.9, 18.2, 25.9, 0, .04, 0)
    # powder room
    wc(20.6, 23.7, F0, "S"); washstand(22.0, 20.9, F0)
    # main bedroom
    bed(52.6, 4.7, 58.28, 10.1, F0, "E"); night(57.05, 3.4, 58.25, 4.6, F0, "W"); night(57.05, 10.2, 58.25, 11.4, F0, "W")
    box("rug", "wool", 50.8, 3.4, 56.4, 11.4, F0, .05, 0)
    for y0 in (3.4, 8.4): sofa(X(38.05), Y(y0), X(40.6), Y(y0 + 2.4), F0, "W", "chair_v3", 1)
    cyl("side_top", "oak_x", X(39.0), Y(7.1), 1.55, 1.65, .55, n=28); cyl("side_stem", "brushed_steel", X(39.0), Y(7.1), 0, 1.55, .05); cyl("side_foot", "brushed_steel", X(39.0), Y(7.1), 0, .05, .4); lamp(X(39.0), Y(7.1), 1.65, 1.5)
    box("dresser", "oak_x", 38.3, 13.45, 43.6, 14.78, .45, 2.8); legs(X(38.3), Y(13.45), X(43.6), Y(14.78), 0, .45, .14)
    for k in range(3):
        for h in (1.2, 2.3): box("pull", "brushed_steel", 39.0 + 1.76 * k, 13.39, 39.55 + 1.76 * k, 13.45, h, h + .05, .005)
    for k, m in enumerate(("book2", "paper", "book3")): box("book", m, 39.0, 13.8, 39.9, 14.5, 2.8 + .1 * k, 2.9 + .1 * k, .01)
    cyl("vase", "white_ceramic", X(42.6), Y(14.1), 2.8, 3.65, .2, .12, n=28)
    # dressing: wardrobe along the wall to the bathroom, and a stool
    cupboard(49.2, 17.4, 55.2, 19.0, F0, 7.9, "S")
    box("stool", "chair_v3", 52.4, 15.8, 53.8, 16.6, 1.15, 1.5, .1); legs(X(52.4), Y(15.8), X(53.8), Y(16.6), 0, 1.15, .1)
    # main bath
    vanity(52.05, 19.34, F0, "N", 5.6, 2.0, 2)
    shower(49.0, 22.6, 51.5, 26.28, F0, "N", "W")
    tub(54.0, 25.0, F0, 4.6, 2.1); wc(58.28, 23.4, F0, "W", -1); fx.towel_rail(X(49.0), Y(20.8), F0, "E", 1.6)
    bathmat(52.6, 22.6, 55.4, 23.7, F0)

    # ------------------------------------------------------------ second floor
    z = F1
    bed(2.9, 8.5, 7.1, 14.25, z, "N"); night(1.8, 13.0, 2.8, 14.2, z, "S"); night(7.2, 13.0, 8.0, 14.2, z, "S"); box("rug", "wool", 2.2, 6.6, 7.8, 11.6, z, z + .05, 0)
    shelves(1.75, 14.7, 3.5, 17.9, z, 7.6, "y", "clothes", bay=1.9)                           # closet 2, short of the gable window
    zb = z + BATH_FLOOR; shower(1.72, 23.2, 3.9, 26.28, zb, "N", "W"); vanity(8.0, 23.4, zb, "W", 3.0, 1.7); wc(4.6, 18.94, zb, "N"); bathmat(2.0, 21.9, 3.7, 23.0, zb)
    zb = z + BATH_FLOOR; fx.towel_rail(X(1.72), Y(22.6), zb, "E", .9)
    bed(12.0, 4.4, 17.8, 8.8, z, "W"); night(12.05, 3.1, 13.2, 4.3, z, "E"); night(12.05, 8.9, 13.2, 10.1, z, "E"); box("rug", "wool", 14.2, 3.0, 20.4, 10.2, z, z + .05, 0)
    cupboard(20.3, 7.6, 21.95, 11.2, z, 3.0, "W"); cyl("vase", "white_ceramic", X(21.1), Y(8.6), z + 3.0, z + 3.7, .18, .1, n=28); lamp(X(21.1), Y(10.4), z + 3.0, 1.6)
    zb = z + BATH_FLOOR; shower(12.0, 14.14, 14.6, 17.0, zb, "S", "W"); vanity(12.0, 19.4, zb, "E", 4.0, 1.7); wc(15.8, 14.14, zb, "N"); bathmat(13.6, 17.3, 15.4, 18.4, zb); fx.towel_rail(X(14.6), Y(21.5), zb, "S", 2.0)
    shelves(20.75, 14.2, 21.98, 21.45, z, 7.8, "y", "linen")                                   # closet 3, off its lobby
    # office
    desk(45.9, 3.6, 48.0, 10.2, z, "E")
    books(b, rnd, X(38.0) + .02, Y(2.4), Y(12.8), z, 7.6)
    cupboard(40.6, 11.8, 41.65, 13.75, z, 2.6, "E"); box("rug", "wool_dark", 42.2, 3.6, 46.6, 9.8, z, z + .05, 0)
    # bedroom 4 and its dressing and bath
    bed(52.9, 8.0, 57.1, 13.75, z, "N", "linen_green"); night(51.95, 12.5, 52.8, 13.7, z, "S"); night(57.2, 12.5, 58.2, 13.7, z, "S"); box("rug", "wool", 52.0, 6.0, 58.0, 11.0, z, z + .05, 0)
    cupboard(52.0, 14.14, 58.2, 15.9, z, 7.9, "N")
    zb = z + BATH_FLOOR; vanity(51.9, 18.64, zb, "N", 5.4, 1.9, 2); shower(49.0, 22.2, 51.6, 26.28, zb, "N", "W"); tub(54.0, 25.0, zb, 4.4, 2.0); wc(58.28, 23.2, zb, "W", -1); bathmat(52.6, 22.6, 55.4, 23.7, zb); fx.towel_rail(X(49.0), Y(21.0), zb, "E", 1.8)

    # ------------------------------------------------------------ attic
    z = F2
    box("rug", "wool_dark", 23.6, 5.8, 33.0, 17.0, z, z + .05, 0)       # clear of the flue's column, which stands at (34.5, 7.5)
    sofa(X(24.2), Y(6.0), X(33), Y(8.2), z, "S", "sofa_v3", 4)
    box("ctable", "oak_x", 26.8, 10.2, 30.4, 12.4, z + .9, z + 1.1); legs(X(26.8), Y(10.2), X(30.4), Y(12.4), z, z + .9)
    box("media", "oak_x", 26.0, 20.0, 34.0, 21.2, z + .5, z + 1.7); legs(X(26.0), Y(20.0), X(34.0), Y(21.2), z, z + .5)
    box("screen_off", "black", 26.6, 20.5, 33.4, 20.62, z + 2.1, z + 6.0, .01); [box("screen_foot", "brushed_steel", xm, 20.45, xm + .12, 20.7, z + 1.7, z + 2.15, 0) for xm in (28.0, 31.9)]
    [box("speaker", "wool_dark", xm, 20.2, xm + .7, 21.0, z + 1.7, z + 2.9, .06) for xm in (26.1, 33.2)]
    # games table: a small slate billiard table
    box("slate", "oak_x", 14.2, 10.2, 19.8, 13.4, z + 2.1, z + 2.55, .03); box("cloth", "linen_green", 14.45, 10.45, 19.55, 13.15, z + 2.55, z + 2.57, 0)
    for q in ((14.2, 10.2, 19.8, 10.45), (14.2, 13.15, 19.8, 13.4), (14.2, 10.45, 14.45, 13.15), (19.55, 10.45, 19.8, 13.15)): box("cushion", "oak_x", *q, z + 2.55, z + 2.72, .03)
    legs(X(14.4), Y(10.4), X(19.6), Y(13.2), z, z + 2.1, .34)
    for k, (xm, ym) in enumerate(((15.6, 11.8), (17.9, 11.5), (18.2, 11.95), (18.2, 11.05), (18.5, 11.5), (16.4, 12.5))): cyl("ball", ("white_ceramic", "book1", "book2", "book3", "black", "throw")[k], X(xm), Y(ym), z + 2.57, z + 2.76, .095, n=14)
    tube0([(X(14.9), Y(12.8), z + 2.62), (X(18.8), Y(12.95), z + 2.62)], .03, "oak_x")
    # studio desk along the west gable, and low storage under the eaves
    desk(1.9, 6.4, 3.7, 11.4, z, "W", screen=False); xm = 2.3
    box("monitor", "black", 2.25, 7.9, 2.32, 9.9, z + 2.95, z + 4.0, .01); cyl("mstem", "brushed_steel", X(2.28), Y(8.9), z + 2.45, z + 3.0, .05)
    [box("monitor_speaker", "steel_dark", 2.1, ym, 2.8, ym + .55, z + 2.45, z + 3.3, .03) for ym in (6.7, 10.5)]; box("keys", "paper", 2.95, 7.8, 3.45, 10.0, z + 2.45, z + 2.55, .02); lamp(X(2.5), Y(11.0), z + 3.3, 1.0)
    cupboard(6.4, 5.2, 10.8, 6.8, z, 2.6, "N"); [box("record", m, 7.0 + .14 * k, 5.6, 7.1 + .14 * k, 6.5, z + 2.6, z + 3.55, 0) for k, m in enumerate(("book1", "paper", "book2", "black", "book3", "paper", "throw"))]
    # bedroom 5: the head under the eaves, a long low cupboard under the north ones
    bed(52.2, 5.3, 56.4, 11.0, z, "S"); night(50.9, 5.3, 52.05, 6.5, z, "N"); night(56.55, 5.3, 57.7, 6.5, z, "N"); box("rug", "wool", 51.0, 8.4, 57.6, 13.6, z, z + .05, 0)
    cupboard(49.2, 21.0, 57.4, 22.8, z, 3.4, "S"); [box("book", m, 50.0, 21.3, 51.0, 22.3, z + 3.4 + .1 * k, z + 3.5 + .1 * k, .01) for k, m in enumerate(("book2", "paper"))]; lamp(X(56.4), Y(21.9), z + 3.4, 1.4)
    # bath 5
    zb = z + BATH_FLOOR; tub(40.65, 6.35, zb, 4.7, 2.1); wc(45.0, 5.0, zb, "N"); vanity(48.0, 9.5, zb, "W", 3.8, 1.9); bathmat(39.2, 7.7, 42.0, 8.8, zb); fx.towel_rail(X(38.0), Y(9.9), zb, "E", 1.8)
    # the attic's open edge at the stair well
    y = Y(18.8); bx0("guard", "glass", X(41), y - .12, z + .05, X(48) - .02, y - .08, z + 3.4, 0); bx0("guard_shoe", "brushed_steel", X(41), y - .16, z - .02, X(48) - .02, y - .04, z + .18, .005); bx0("guard_rail", "brushed_steel", X(41), y - .15, z + 3.4, X(48) - .02, y - .05, z + 3.5, .01)

    doors(b, I)
    jambs(b)
    lights(b)


def books(b, rnd, x0, y0, y1, z, h):
    """A wall of books from y0 to y1 on the face x0, looking east (feet)."""
    many = b["many"]; n = 4; w = (y1 - y0) / n; H = [z + .12 + k * 1.2 for k in range(int((h - .3) // 1.2) + 1)]
    if PF.PLAIN: PF.standards(b, x0, y0, y1, z, H, z + h)
    else: many("shelf_side", "oak_z", [(x0, y0 + k * w - .04, z, x0 + 1.05, y0 + k * w + .04, z + h) for k in range(n + 1)]); many("shelf", "oak_y", [(x0, y0, q, x0 + 1.05, y1, q + .08) for q in H])
    S = {}
    for k in range(n):
        for q in H[:-1]:
            y = y0 + k * w + .1
            while y < y0 + (k + 1) * w - .3:
                if rnd.random() < .16: y += rnd.uniform(.3, .9); continue
                t = rnd.uniform(.07, .17); S.setdefault(rnd.choice(("book1", "book2", "book3", "paper", "linen", "fabric", "throw", "paper")), []).append((x0 + .06, y, q + .08, x0 + .06 + rnd.uniform(.55, .72), y + t, q + .08 + rnd.uniform(.62, .86) * 1.1)); y += t + .006
    for m, q in S.items(): many("books", m, q)


# ------------------------------------------------------------ doors: (level, x, y, width in modules, wall runs along, the side the leaf opens to: -1 or +1, and 1 where it hangs on the high (north or east) jamb)
DOORS = [(0, 9.4, 14.97, 2.3, "x", -1), (0, 11.5, 17, 2.4, "y", -1, 1), (0, 14.2, 19.17, 2.4, "x", 1), (0, 11.5, 23, 2.4, "y", -1),
         (0, 45.6, 14.97, 2.5, "x", -1), (0, 50.7, 14.97, 2.3, "x", 1), (0, 56.7, 19.17, 2.3, "x", 1),
         (1, 11.5, 24, 2.5, "y", -1), (1, 9.4, 14.47, 2.4, "x", -1), (1, 8.17, 16.4, 2.2, "y", -1), (1, 8.17, 20.6, 2.2, "y", -1), (1, 18.95, 21.67, 2.3, "x", -1), (1, 18.95, 13.97, 2.3, "x", -1), (1, 17.57, 18.6, 2.2, "y", -1, 1),
         (1, 43, 13.97, 2.4, "x", -1), (1, 48.5, 16, 2.5, "y", 1, 1), (1, 50.7, 13.97, 2.3, "x", -1), (1, 56.7, 18.47, 2.3, "x", 1),
         (2, 48.5, 14, 2.5, "y", 1), (2, 43, 11.87, 2.3, "x", -1)]
POCKET = (0, 20.5, 19.17, 2.3)
# the doors in the stone walls: the stone opening they stand in (from, to along y in modules, head over the floor in ft)
STONE = {(0, 11.5, 17): (15, 19, 6 * M_), (0, 11.5, 23): (21, 25, 6 * M_), (1, 11.5, 24): (22, 26, 6 * M_), (1, 48.5, 16): (14, 18, 6 * M_), (2, 48.5, 14): (12, 16, 6 * M_)}


def swings():
    """The floor each open door sweeps: (level, x0, y0, x1, y1) in feet."""
    out = []
    for l, x, y, w, q, s, *high in DOORS:
        t = .34 / 2 * M_ if (l, x, y) not in STONE else M_ / 2; W = w * M_ - .28
        if q == "x": hx = X(x + w / 2) - .13 - W if high else X(x - w / 2) + .13; f = Y(y) + s * t; out.append((l, hx, min(f, f + s * W), hx + W, max(f, f + s * W)))
        else: hy = Y(y + w / 2) - .13 - W if high else Y(y - w / 2) + .13; f = X(x) + s * t; out.append((l, min(f, f + s * W), hy, max(f, f + s * W), hy + W))
    return out


def doors(b, I):
    """Light oak leaf and frame, brushed steel lever, every leaf standing open at a right angle."""
    bx = b["bx"]; tube = b["tube"]; H = 6.93
    for l, x, y, w, q, s, *high in DOORS:
        z = FLOOR[l]; W = w * M_; stone = STONE.get((l, x, y))
        if stone:                                                        # an oak screen in the stone opening, flush with the face the door opens to
            face = X(x) + s * M_ / 2; a, c = sorted((face, face - s * .2)); y0, y1, head = Y(stone[0]) - .012, Y(stone[1]) + .012, stone[2] + .012; d0, d1 = Y(y) - W / 2, Y(y) + W / 2
            bx("screen_side", "oak_z", a, y0, z, c, d0 + .13, z + head, .006); bx("screen_side", "oak_z", a, d1 - .13, z, c, y1, z + head, .006); bx("screen_head", "oak_y", a, d0 + .13, z + H - .06, c, d1 - .13, z + head, .006)
        else:
            t = .34 / 2 * M_; face = (Y(y) if q == "x" else X(x)) + s * t
            a0 = (X(x) if q == "x" else Y(y)) - W / 2; a1 = a0 + W; c = Y(y) if q == "x" else X(x)
            for u0, u1, z0, z1 in ((a0, a0 + .13, z, z + 7.0), (a1 - .13, a1, z, z + 7.0), (a0 + .13, a1 - .13, z + H - .06, z + 7.0)):
                if q == "x": bx("jamb", "oak_z", u0, c - t - .03, z0, u1, c + t + .03, z1, .006)
                else: bx("jamb", "oak_z", c - t - .03, u0, z0, c + t + .03, u1, z1, .006)
            if PF.PLAIN:                                                 # a plain square casing round the opening, both faces
                for k in (-1, 1):
                    v0, v1 = sorted((c + k * (t + .001), c + k * (t + .072)))      # proud of the base board's face
                    for u0, u1, z0, z1 in ((a0 - .14, a0 + .07, z - .016, z + 6.93), (a1 - .07, a1 + .14, z - .016, z + 6.93), (a0 - .14, a1 + .14, z + 6.93, z + 7.14)):
                        if q == "x": bx("casing", "oak_z" if z1 - z0 > 1 else "oak_x", u0, v0, z0, u1, v1, z1, .003)
                        else: bx("casing", "oak_z" if z1 - z0 > 1 else "oak_y", v0, u0, z0, v1, u1, z1, .003)
        lw = W - .28; f0, f1 = sorted((face + s * .035, face + s * (.035 + lw)))
        if q == "x":
            hx = X(x + w / 2) - .27 if high else X(x - w / 2) + .13; bx("door", "oak_z", hx, f0, z + .03, hx + .14, f1, z + H - .1, .008); lever_y(tube, hx + .07, face + s * (lw - .16), z + 3.25, s)
        else:
            hy = Y(y + w / 2) - .27 if high else Y(y - w / 2) + .13; bx("door", "oak_z", f0, hy, z + .03, f1, hy + .14, z + H - .1, .008); lever_x(tube, face + s * (lw - .16), hy + .07, z + 3.25, s)
    # the wash room's door slides into the wall: its edge and pull show beside the jamb
    l, x, y, w = POCKET; W = w * M_; a0 = X(x) - W / 2; a1 = a0 + W; c = Y(y); t = .34 / 2 * M_
    for u0, u1, z0, z1 in ((a0, a0 + .1, 0, 7.0), (a1 - .1, a1, 0, 7.0), (a0 + .1, a1 - .1, H - .06, 7.0)):
        for f in (c - t - .03, c + t - .03): bx("jamb", "oak_z", u0, f, z0, u1, f + .06, z1, .006)
    bx("door", "oak_z", a0, c - .07, .03, a0 + .12, c + .07, H - .1, .008); [bx("pull", "brushed_steel", a0 + .104, f, 2.9, a0 + .118, f + .02, 3.7, .002) for f in (c - .09, c + .07)]


def lever_y(tube, x, y, z, s):
    """On a leaf that runs along y; the lever points back to the hinge (against s)."""
    for k in (-1, 1): tube([(x + k * .07, y, z), (x + k * .22, y, z), (x + k * .22, y - s * .38, z)], .025, "brushed_steel")


def lever_x(tube, x, y, z, s):
    """On a leaf that runs along x."""
    for k in (-1, 1): tube([(x, y + k * .07, z), (x, y + k * .22, z), (x - s * .38, y + k * .22, z)], .025, "brushed_steel")


def jambs(b):
    """A partition meets each gable in the middle of a window (plan.py's rooms): an oak board closes the slot from the partition's end to the window frame."""
    bx = b["bx"]
    for side, l, y0, y1 in ((0, 0, 19.0, 19.34), (0, 1, 18.6, 18.94), (5, 0, 19.0, 19.34), (5, 1, 18.3, 18.64)):
        z0, z1 = (4 * M_, 8 * M_) if l == 0 else (12 * M_, 16 * M_)
        a, c = (X(0) + .86, X(1) + .87) if side == 0 else (X(60) - M_ - .87, X(60) - .86)
        bx("window_board", "trim" if PF.PLAIN else "oak_z", a, Y(y0) + .03, z0, c, Y(y1) - .03, z1, .006)


# ------------------------------------------------------------ light
def fittings(b):
    """The two kinds of ceiling fitting: dot(xm, ym, top, power) and globe(xm, ym, low, top, power, r)."""
    cyl, light = b["cyl"], b["light"]

    def dot(xm, ym, top, power, size=1.4):
        """A downlight in the deck over the room."""
        cyl("dl_rim", "brushed_steel", X(xm), Y(ym), top - .025, top + .01, .3, n=20, c="lights"); cyl("dl", "downlight", X(xm), Y(ym), top - .035, top - .02, .22, n=16, c="lights"); light(X(xm), Y(ym), top - .06, size, size, power, warm)

    def globe(xm, ym, low, top, power, r=.45):
        """A linen pendant on a cord, its underside at `low`."""
        x, y = X(xm), Y(ym); cyl("cord", "black", x, y, low + r * 1.3, top + .1, .012, n=6, c="lights"); cyl("canopy", "brushed_steel", x, y, top - .06, top + .02, .18, n=16, c="lights")
        cyl("shade", "linen", x, y, low + r * .7, low + r * 1.3, r, r * .5, n=28, c="lights"); cyl("glow", "lamp", x, y, low + .06, low + r * .72, r * .62, r * .8, n=24, c="lights"); light(x, y, low, r * 1.6, r * 1.6, power, warm)
    return dot, globe


def lights(b):
    cyl, light = b["cyl"], b["light"]
    dot, globe = fittings(b)
    # main floor
    for xm, ym, p in ((3.6, 5.5, 14), (3.6, 11, 14), (10, 12.5, 12), (13.5, 3.5, 8), (20.5, 3.5, 8), (25.5, 17, 16), (34.5, 17, 16), (27, 22.5, 16), (33, 22.5, 16), (14.5, 17, 10), (19.5, 17, 10),
                      (4.5, 16.4, 9), (8.5, 16.4, 9), (4.5, 22.4, 14), (8.8, 22.4, 14), (14, 22.4, 12), (17, 23, 14), (20.6, 21.3, 9), (40.5, 17, 12), (45.5, 17, 12),
                      (40.5, 5, 9), (40.5, 11, 9), (46, 8, 14), (52, 5, 10), (52, 11, 10), (56, 8, 8), (51.5, 16.3, 10), (56.3, 16.8, 9), (51.3, 22, 12), (55.5, 22, 12)): dot(xm, ym, C0, p)
    for xm, ym, low in ((27.6, 6.6, 12.6), (30.4, 8.6, 14.2), (28.6, 10.2, 16.0)): globe(xm, ym, low, C1, 34, .75)         # the great hall, 21 ft high
    # second floor
    for xm, ym, p in ((4, 5, 12), (8.5, 5, 12), (5, 11.5, 12), (5.6, 16.4, 10), (5, 21.8, 14), (9.6, 17, 7), (9.6, 23.5, 7), (15, 5, 11), (19, 11, 11), (19, 5, 11), (14.8, 18, 12), (15, 20.6, 7), (19, 17.6, 9), (21.0, 17.6, 3),
                      (14.5, 23.8, 9), (19.5, 23.8, 9), (27, 18.5, 18), (33, 18.5, 18), (27, 23, 14), (33, 23, 14), (40.5, 16.2, 11), (45.5, 16.2, 11), (41.5, 5, 13), (41.5, 10, 10), (45, 7, 10),
                      (51.5, 5, 12), (56, 5, 9), (51.5, 10, 9), (53.5, 17, 10), (51.5, 21.8, 12), (55.5, 21.8, 12)): dot(xm, ym, C1, p)
    # attic: pendants under the slope
    for xm, ym, p in ((6, 9.5, 26), (6, 18.5, 26), (17, 8.5, 26), (17, 17, 30), (30, 10.5, 36), (30, 17.5, 30), (43, 15.5, 26), (43, 9, 22), (54, 9, 22), (54, 17.5, 26)):
        top = slope(ym); globe(xm, ym, min(top - 1.2, F2 + 7.2), top, p)
    globe(43, 22.0, F2 + 3.2, slope(22.0), 22)                            # over the stair
    # the set-back front: three lights in its soffit
    for xm in (25.5, 30, 34.5): dot(xm, 26.6, F2 - .56, 12, .8)


# W per sq ft as v2 lights the same kind of room (lighting() in v2's build_scene.py); 15% more where the ceiling is the oak deck (every room of the two lower floors)
DENS = {"Great hall": 1.2, "Foyer": 1.0, "Kitchen": .8, "Pantry": .7, "Powder": .6, "Main bath": .6, "Bath 2": .6, "Bath 3": .6, "Bath 4": .6, "Bath 5": .6, "Library landing": .5, "Gallery": .5}
BY_FLOOR = {"main": .6, "second": .45, "attic": .5}


def balance(b, rooms):
    """Every room to its watts: the fittings are turned up, and where one would have to give more than it should (glare) there are more of them.
    rooms: model.json's (rects in the game's feet). Call it when every light is in place, before the model is moved into the game's feet."""
    dot, globe = fittings(b); LC = b["col"]("lights"); F = .3048; W = 30 * M_
    def lamps(): return [(o, o.location.x / F + W, o.location.y / F, o.location.z / F) for o in LC.objects if o.type == "LIGHT" and o.data.type == "AREA"]
    def inside(q, x, y): return any(x0 - .3 <= x <= x1 + .3 and y0 - .3 <= y <= y1 + .3 for x0, y0, x1, y1 in q["rects"])
    def room_of(x, y, z):
        lv = "main" if z < F1 - .2 else "second" if z < F2 - .2 else "attic"
        for q in rooms:                                                  # the great hall is two storeys high
            if q["name"] == "Great hall" and lv != "attic" and inside(q, x, y): return q["id"]
        return next((q["id"] for q in rooms if q["level"] == lv and inside(q, x, y)), None)
    wells = {"main": (38 * M_, Y(18.07), 48 * M_, Y(26.3)), "second": (38 * M_, Y(18.8), 48 * M_, Y(25.7))}   # no ceiling over the stair
    table = []
    for q in rooms:
        lv = q["level"]; dens = DENS.get(q["name"], BY_FLOOR[lv]) * (1 if lv == "attic" else 1.15); area = sum((x1 - x0) * (y1 - y0) for x0, y0, x1, y1 in q["rects"]); want = dens * area
        def mine(): return [(o, x, y) for o, x, y, z in lamps() if room_of(x, y, z) == q["id"]]
        hall = q["name"] == "Great hall"; cap = 75 if hall else 55 if lv == "attic" else 30
        fixed = sum(o.data.energy for o, *_ in mine() if abs(o.data.size - o.data.size_y) > 1e-4)         # the cooker hood's strip and the like stay as they are
        def adj(): return [o for o, *_ in mine() if abs(o.data.size - o.data.size_y) <= 1e-4]
        need = max(0, math.ceil((want - fixed) / cap - 1e-6) - len(adj()))
        for k in range(need):
            x0, y0, x1, y1 = max(q["rects"], key=lambda r: (r[2] - r[0]) * (r[3] - r[1])); ix, iy = min(1.8, (x1 - x0) / 2), min(1.8, (y1 - y0) / 2); have = [(x, y) for _, x, y in mine()]
            C = [(x0 + ix + i * .4, y0 + iy + j * .4) for i in range(int((x1 - x0 - 2 * ix) / .4) + 1) for j in range(int((y1 - y0 - 2 * iy) / .4) + 1)]
            if lv in wells and not hall: a, c, d, e = wells[lv]; C = [(x, y) for x, y in C if not (a - .6 < x < d + .6 and c - .6 < y < e + .6)] or C
            if lv == "attic":                                             # high enough to walk under, and clear of the open doors
                C = [(x, y) for x, y in C if 7.8 * M_ <= y <= 20.2 * M_ and not any(l == 2 and a + 30 * M_ - 1.5 < x < c + 30 * M_ + 1.5 and d - 1.5 < y < e + 1.5 for l, a, d, c, e in swings())] or C
            x, y = max(C, key=lambda p: min([math.dist(p, h) for h in have] or [99.])); xm, ym = x / M_, y / M_
            if hall: globe(xm, ym, (13.2, 15.2, 14.2)[k % 3], F2 - .95, 40, .6)
            elif lv == "attic": top = slope(ym); globe(xm, ym, min(top - 1.2, F2 + 7.2), top, 30)
            else: dot(xm, ym, (F1 if lv == "main" else F2) - .95, 14)
        L = adj(); E = [o.data.energy for o in L]; left = want - fixed
        for _ in range(8):                                               # in proportion, no fitting over its cap
            t = sum(o.data.energy for o in L) or 1
            for o in L: o.data.energy = min(cap, o.data.energy * left / t)
        got = fixed + sum(o.data.energy for o in L); table.append((q["name"], round(area), len(mine()), round(got), round(got / area, 2), round(dens, 2)))
    print("LIGHT name | sq ft | fittings | W | W/sq ft | wanted")
    for r in table: print("LIGHT", " | ".join(map(str, r)))
    print("LIGHT all rooms", round(sum(r[3] for r in table) / sum(r[1] for r in table), 2))
