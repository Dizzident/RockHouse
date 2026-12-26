"""Bathroom and laundry fixtures, modelled in feet. Each is drawn in wall coordinates: u along the wall, v out from it, z up."""
import math
import bmesh
import numpy as np

G = {}                                                                   # helpers shared by build_scene: mesh, bx, tube, MAT
DIR = {"N": ((1, 0), (0, 1)), "S": ((-1, 0), (0, -1)), "E": ((0, -1), (1, 0)), "W": ((0, 1), (-1, 0))}


class Wall:
    """Origin on the wall face at floor level; `out` is the compass direction the fixture faces."""
    def __init__(s, x, y, z, out): s.o = (x, y, z); s.u, s.v = DIR[out]
    def p(s, u, v, z): return (s.o[0] + s.u[0] * u + s.v[0] * v, s.o[1] + s.u[1] * u + s.v[1] * v, s.o[2] + z)
    def box(s, name, mat, u0, v0, z0, u1, v1, z1, bev=.02, seg=2):
        a, b = s.p(u0, v0, z0), s.p(u1, v1, z1); lo, hi = [min(p) for p in zip(a, b)], [max(p) for p in zip(a, b)]; return G["bx"](name, mat, *lo, *hi, bev, seg=seg)
    def tube(s, P, r, mat): return G["tube"]([s.p(*q) for q in P], r, mat)
    def loft(s, name, mat, rings, sharp=32):
        """Skin over closed rings of equal point count; both ends capped."""
        n = len(rings[0]); V = [s.p(*q) for r in rings for q in r]; f = [list(range(n)), list(range((len(rings) - 1) * n, len(rings) * n))[::-1]]
        for k in range(len(rings) - 1): f += [[k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i][::-1] for i in range(n)]
        o = G["mesh"](name, V, f, mat, "furniture"); b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.recalc_face_normals(b, faces=b.faces)
        for q in b.faces: q.smooth = True
        for e in b.edges: e.smooth = len(e.link_faces) == 2 and e.calc_face_angle() < math.radians(sharp)
        b.to_mesh(o.data); b.free(); return o
    def disc(s, name, mat, u, z, prof, n=40):
        """Turned on an axis pointing out of the wall. prof: (radius, v)."""
        return s.loft(name, mat, [[(u + r * math.cos(a), v, z + r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)] for r, v in prof])
    def post(s, name, mat, u, v, prof, n=28):
        """Turned on a vertical axis. prof: (radius, z)."""
        return s.loft(name, mat, [[(u + r * math.cos(a), v + r * math.sin(a), z) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)] for r, z in prof])


def oval(a, b, z, u=0., v=0., p=2., n=56):
    """Superellipse ring: p 2 is an ellipse, higher is squarer."""
    t = np.linspace(0, 2 * math.pi, n, endpoint=False); c, s = np.cos(t), np.sin(t); return [(u + a * math.copysign(abs(x) ** (2 / p), x), v + b * math.copysign(abs(y) ** (2 / p), y), z) for x, y in zip(c, s)]


def egg(w, v0, v1, z, n=56):
    """Toilet outline: squarish at the wall end, round at the front."""
    m = v0 + .42 * (v1 - v0); out = []
    for t in np.linspace(0, 2 * math.pi, n, endpoint=False):
        c, s = math.cos(t), math.sin(t); p = 2.15 if s > 0 else 4.0; out.append((w * math.copysign(abs(c) ** (2 / p), c), m + (v1 - m if s > 0 else m - v0) * math.copysign(abs(s) ** (2 / p), s), z))
    return out


def toilet(x, y, z, out):
    """Close-coupled, skirted base, soft-close seat and lid, dual flush."""
    w = Wall(x, y, z, out); c = "white_ceramic"
    w.loft("wc_base", c, [egg(.355, .30, 2.00, 0), egg(.36, .29, 2.01, .04), egg(.375, .28, 2.06, .45), egg(.43, .27, 2.16, .85), egg(.53, .26, 2.29, 1.12), egg(.580, .26, 2.355, 1.23), egg(.590, .26, 2.365, 1.28), egg(.575, .27, 2.35, 1.315)])
    w.loft("wc_seat", c, [egg(.585, .66, 2.37, 1.325), egg(.602, .65, 2.395, 1.34), egg(.602, .65, 2.395, 1.375), egg(.590, .66, 2.38, 1.39)])
    w.loft("wc_lid", c, [egg(.590, .66, 2.38, 1.398), egg(.604, .65, 2.397, 1.410), egg(.600, .655, 2.39, 1.440), egg(.565, .70, 2.34, 1.462), egg(.30, 1.0, 1.95, 1.472)])
    for u in (-.27, .27): w.box("wc_hinge", "chrome", u - .07, .60, 1.33, u + .07, .70, 1.42, .03)
    w.loft("wc_tank", c, [oval(.56, .265, 1.22, v=.30, p=7), oval(.60, .285, 1.30, v=.30, p=7), oval(.625, .295, 2.40, v=.30, p=7)]); w.loft("wc_tank_lid", c, [oval(.635, .305, 2.405, v=.305, p=7), oval(.645, .312, 2.42, v=.305, p=7), oval(.645, .312, 2.475, v=.305, p=7), oval(.615, .285, 2.50, v=.305, p=7)])
    w.post("wc_button", "chrome", 0, .30, [(.095, 2.49), (.095, 2.512), (.08, 2.52)]); w.tube([(.72, .05, .55), (.72, .16, .55), (.72, .18, .70), (.60, .22, 1.24)], .018, "chrome")


def tap(w, u, v, z, h=.62, reach=.42, m="chrome"):
    w.post("tap_base", m, u, v, [(.085, z), (.085, z + .025), (.05, z + .04)]); r = reach / 2
    w.tube([(u, v, z), (u, v, z + h - r)] + [(u, v + r - r * math.cos(a), z + h - r + r * math.sin(a)) for a in np.linspace(.2, math.pi, 10)] + [(u, v + reach, z + h - r - .10)], .036, m); w.tube([(u + .05, v, z + .18), (u + .24, v, z + .26)], .022, m)


def basin(cx, cy, top, w, d, depth=.38):
    """A moulded basin filling an opening of w x d in a top: a flat rim out to the square cut, one smooth bowl inside it, a waste (as concepts/v3_house/plain.py)."""
    n = 64; a, c = w / 2, d / 2
    def ring(a_, c_, z):
        q = []
        for i in range(n):
            t = 2 * math.pi * i / n; co, si = math.cos(t), math.sin(t); q.append((cx + math.copysign(abs(co) ** .4, co) * a_, cy + math.copysign(abs(si) ** .4, si) * c_, z))
        return q
    m = min(a, c); s = min(1., (m - .1) / .27); r = min(.1, .9 * (m - .03 - .27 * s)); lip = ring(a - .03, c - .03, top)
    edge = [(cx + (x - cx) / max(abs(x - cx) / a, abs(y - cy) / c), cy + (y - cy) / max(abs(x - cx) / a, abs(y - cy) / c), top) for x, y, _ in lip]
    for u, v in ((a, c), (-a, c), (-a, -c), (a, -c)): edge[min(range(n), key=lambda i: (edge[i][0] - cx - u) ** 2 + (edge[i][1] - cy - v) ** 2)] = (cx + u, cy + v, top)
    R = [edge, lip] + [ring(a - .03 - i * (s if a < c else 1), c - .03 - j * (s if c <= a else 1), top - k) for i, j, k in ((.012, .012, .012), (.035, .033, .06), (.065, .058, .15), (.11, .095, depth * .68), (.17, .14, depth * .9), (.27, .21, depth))]
    R.append([(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n), top - depth - .012) for i in range(n)])
    V = [p for q in R for p in q]; Fc = [[k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i] for k in range(len(R) - 1) for i in range(n)]; Fc.append([(len(R) - 1) * n + i for i in range(n)])
    o = G["mesh"]("basin", V, Fc, "white_ceramic", "furniture")
    for p in o.data.polygons: p.use_smooth = n <= p.index < len(o.data.polygons) - 1
    for e in o.data.edges: e.use_edge_sharp = all(n <= v < 2 * n for v in e.vertices)
    G["cyl"]("basin_waste", "brushed_steel", cx, cy, top - depth - .013, top - depth + .006, .95 * r, n=20)


def vanity(x, y, z, out, width, depth, basins=1, mirror=True, moulded=False):
    """Wall-hung cabinet, granite top, round-cornered basins, mirror above. x, y: middle of the back, on the wall. moulded (the attic baths; owner,
    2026-12-25: plainer attic and basement): a plain white one-piece top with its basins moulded in, the cabinet open under them."""
    w = Wall(x, y, z, out); a = width / 2; d = depth; n = max(2, round(width / 1.35)); s = width / n; w.box("vanity", "cabinet", -a, 0, .62, a, d - .09, 2.62 - (.42 if moulded else 0), .01)
    top = "white_ceramic" if moulded else "counter"
    if not moulded: w.box("vanity_top", top, -a - .03, 0, 2.62, a + .03, d + .05, 2.76, .015)
    else:
        bw, v0, v1 = min(1.7, width / basins - .6), .38, d - .14; U = [(k + .5) * width / basins - a for k in range(basins)]; e = -a - .03
        for u in U + [None]: w.box("vanity_top", top, e, 0, 2.62, a + .03 if u is None else u - bw / 2, d + .05, 2.76, 0); e = None if u is None else u + bw / 2
        for u in U:
            w.box("vanity_top", top, u - bw / 2, 0, 2.62, u + bw / 2, v0, 2.76, 0); w.box("vanity_top", top, u - bw / 2, v1, 2.62, u + bw / 2, d + .05, 2.76, 0)
            p = w.p(u, (v0 + v1) / 2, 2.76); basin(p[0], p[1], p[2], *((bw, v1 - v0) if out in "NS" else (v1 - v0, bw))); tap(w, u, .20, 2.76, .78, .46)
        for u in (-a + .03, a - .03): w.box("vanity", "cabinet", u - .03, 0, 2.2, u + .03, d - .09, 2.62, 0)
    w.box("vanity_back", top, -a - .03, 0, 2.76, a + .03, .06, 3.06, .01)
    for i in range(n):
        u0, u1 = -a + i * s + .015, -a + (i + 1) * s - .015; w.box("vanity_drawer", "cabinet", u0, d - .09, 2.02, u1, d, 2.60, .012); w.box("vanity_door", "cabinet", u0, d - .09, .64, u1, d, 1.99, .012)
        for h in (2.31, 1.86): w.box("pull", "brushed_steel", (u0 + u1) / 2 - .22, d + .05, h - .018, (u0 + u1) / 2 + .22, d + .085, h + .018, .012); [w.box("pull_post", "brushed_steel", (u0 + u1) / 2 + q - .015, d - .01, h - .012, (u0 + u1) / 2 + q + .015, d + .06, h + .012, 0) for q in (-.18, .18)]
    for k in range(0 if moulded else basins):
        u = (k + .5) * width / basins - a; v, t = d * .56, 2.755; c = "white_ceramic"; R = min(.80, .40 * width / basins)
        w.loft("basin", c, [oval(R * .86, .47, t, u, v, 3.4), oval(R * .97, .55, t + .16, u, v, 3.4), oval(R, .57, t + .33, u, v, 3.4), oval(R - .012, .558, t + .352, u, v, 3.4), oval(R - .045, .525, t + .350, u, v, 3.4), oval(R - .07, .50, t + .30, u, v, 3.4), oval(R * .80, .42, t + .12, u, v, 3.2), oval(R * .50, .26, t + .055, u, v, 2.6), oval(.10, .10, t + .04, u, v, 2)])
        w.post("basin_waste", "chrome", u, v, [(.085, t + .04), (.085, t + .058), (.06, t + .064)]); tap(w, u, .20, 2.76, .78, .46)
    if mirror: h = 3.35; w.box("mirror_frame", "black_steel", -a + .10, .0, h, a - .10, .07, h + 3.3, .01); w.box("mirror", "mirror", -a + .14, .05, h + .04, a - .14, .078, h + 3.26, 0)


def bath(x, y, z, out, width, depth):
    w = Wall(x, y, z, out); a, b, v = width / 2, depth / 2, depth / 2; c = "white_ceramic"; q = dict(v=v, p=6.5, n=72)
    w.loft("bath", c, [oval(a - .10, b - .10, 0, **q), oval(a - .06, b - .06, .10, **q), oval(a - .02, b - .02, 1.60, **q), oval(a, b, 1.70, **q), oval(a, b, 1.76, **q), oval(a - .03, b - .03, 1.79, **q), oval(a - .19, b - .19, 1.79, **q), oval(a - .24, b - .24, 1.74, **q), oval(a - .34, b - .30, 1.10, **q), oval(a - .50, b - .38, .52, v=v, p=5, n=72), oval(a - .85, b - .62, .36, v=v, p=4, n=72)])
    w.post("bath_waste", "chrome", a - 1.15, v, [(.11, .355), (.11, .375), (.08, .382)]); w.disc("bath_spout_plate", "chrome", 0, 2.42, [(.13, 0), (.13, .025), (.05, .04)]); w.tube([(0, .02, 2.42), (0, .52, 2.42), (0, .58, 2.38), (0, .60, 2.28)], .052, "chrome")
    for u in (-.42, .42): w.disc("bath_valve", "chrome", u, 2.42, [(.12, 0), (.12, .025), (.06, .035), (.06, .16), (.045, .18)]); w.tube([(u, .13, 2.42), (u, .13, 2.60)], .02, "chrome")


def shower(x0, y0, x1, y1, z, back, side, top=8.0, holes=()):
    """Corner shower: tray, stone-lined walls, frameless glass, rain head and hand spray. back, side: compass walls it stands against
    (side at right angles to back); holes: (u0, u1, z0, z1[, v]) windows in the back wall, in its wall coordinates, the lining stops round them;
    a hole with v is a rib casing standing v out from the wall at the lining's top: a side lining under it stops below it that far out."""
    o = {"S": ((x0 + x1) / 2, y0), "N": ((x0 + x1) / 2, y1), "W": (x0, (y0 + y1) / 2), "E": (x1, (y0 + y1) / 2)}[back]; out = {"N": "S", "S": "N", "E": "W", "W": "E"}[back]; w = Wall(*o, z, out)
    W, Dp = ((x1 - x0), (y1 - y0)) if back in "NS" else ((y1 - y0), (x1 - x0)); a = W / 2
    p = {"W": (x0, o[1]), "E": (x1, o[1]), "S": (o[0], y0), "N": (o[0], y1)}[side]; s = 1 if (p[0] - o[0]) * w.u[0] + (p[1] - o[1]) * w.u[1] > 0 else -1
    w.box("shower_tray", "white_ceramic", -a, 0, .02, a, Dp, .20, .03)
    pieces = [(-a, a, .20, top)]
    for h0, h1, hz0, hz1, *_ in holes:                                   # cut the back lining round a window
        nxt = []
        for u0, u1, z0, z1 in pieces:
            if h1 <= u0 or h0 >= u1 or hz1 <= z0 or hz0 >= z1: nxt.append((u0, u1, z0, z1)); continue
            nxt += [q for q in ((u0, u1, z0, max(z0, hz0)), (u0, u1, min(z1, hz1), z1), (u0, max(u0, h0), max(z0, hz0), min(z1, hz1)), (min(u1, h1), u1, max(z0, hz0), min(z1, hz1))) if q[1] - q[0] > .05 and q[3] - q[2] > .05]
        pieces = nxt
    for u0, u1, z0, z1 in pieces: w.box("shower_back", "flags", u0, 0, z0, u1, .045, z1, 0)
    u0, u1 = sorted((s * a, s * (a - .045))); k = [(hz0, v) for h0, h1, hz0, hz1, *v in holes if v and h0 < u1 and h1 > u0 and hz0 < top]
    if k: w.box("shower_side", "flags", u0, .045, .20, u1, k[0][1][0], k[0][0], 0)
    w.box("shower_side", "flags", u0, k[0][1][0] if k else .045, .20, u1, Dp, top, 0)
    g0, g1 = sorted((-s * a, -s * (a - .035))); w.box("shower_glass", "glass", g0, .05, .21, g1, Dp - .02, 6.8, 0); r0, r1 = sorted((-s * a, -s * (a - 1.15))); w.box("shower_glass", "glass", r0, Dp - .04, .21, r1, Dp - .005, 6.8, 0)
    for h in (.20, 6.8): w.box("shower_rail", "chrome", g0 - .01, .04, h, g1 + .01, Dp, h + .035, 0)
    w = Wall(o[0] + w.v[0] * .045, o[1] + w.v[1] * .045, z, out); w.box("shower_drain", "chrome", -.55, .16, .20, .55, .30, .212, 0)
    hr = min(7.0, top - .3); w.disc("rain_plate", "chrome", 0, hr, [(.11, 0), (.11, .02), (.05, .03)]); w.tube([(0, .02, hr), (0, 1.15, hr), (0, 1.25, hr - .05), (0, 1.27, hr - .16)], .035, "chrome"); w.post("rain_head", "chrome", 0, 1.27, [(.42, hr - .21), (.43, hr - .2), (.43, hr - .175), (.10, hr - .14)], 48)
    if not any(h0 < .3 and h1 > -.3 and hz0 < 4.1 and hz1 > 3.7 for h0, h1, hz0, hz1 in holes): w.disc("shower_valve", "chrome", 0, 3.9, [(.22, 0), (.22, .02), (.10, .03), (.10, .14), (.08, .16)]); w.tube([(0, .12, 3.9), (.14, .13, 3.98)], .02, "chrome")
    k = s * (a - .6)                                                     # hand spray on its rail, near the solid side
    w.tube([(k, .16, 3.4), (k, .16, 5.9)], .022, "chrome"); w.tube([(k, .16, 5.45), (k, .34, 5.62)], .03, "chrome"); w.disc("hand_spray", "chrome", k, 5.64, [(.05, .28), (.16, .33), (.16, .37), (.12, .38)]); [w.tube([(k, 0, h), (k, .16, h)], .022, "chrome") for h in (3.45, 5.85)]
    w.tube([(k, .30, 5.55), (k + .05, .36, 4.9), (k - .03, .34, 3.6), (k - .15, .20, 3.1), (k - .25, .06, 3.25)], .018, "chrome")


def walkin(b):
    """The attic baths' built-in walk-in shower (rockhouse.model attic_baths): its walls are the scene's piers, wet wall and porcelain lining; here
    the porcelain floor laid to a linear drain at the back, one fixed frameless panel in a floor channel on the wc side (the bench side open),
    rain head on an arm from the back wall, thermostatic valve and hand spray on its rail by the opening, a shelf in the niche."""
    bx = G["bx"]; z = b["z"]; x0, y0, x1, y1 = b["shower"]; T = b["top"]; s = -1 if b["east"] else 1             # s: +x toward the glass side
    bx("shower_floor", "porc_floor", x0, y0, z + .004, x1, y1, z + .03, .008)                                      # porcelain, falls 1:50 to the drain
    d = b["drain"]; bx("shower_drain", "brushed_steel", d[0], d[1], z + .03, d[2], d[3], z + .036, .004)
    for k in range(1, int((d[2] - d[0]) / .25)): xx = d[0] + k * .25; bx("drain_slot", "black", xx - .06, d[1] + .05, z + .0355, xx + .06, d[3] - .05, z + .0365, 0)
    g0, g1, yg = b["glass"]; bx("shower_glass", "glass", g0, yg - .016, z + .1, g1, yg + .016, z + T - .01, 0)
    bx("glass_channel", "brushed_steel", g0, yg - .06, z + .03, g1, yg + .06, z + .14, .008)
    c0 = g1 - .05 if s > 0 else g0; bx("glass_clamp", "brushed_steel", c0, yg - .045, z + .1, c0 + .05, yg + .045, z + T - .01, .006)      # wall channel on the side lining
    w = Wall(b["rain"][0], y1, z, "S"); zr, arm = b["rain"][2] - z, b["rain"][3]                                     # u runs west on a south-facing wall
    w.disc("rain_plate", "chrome", 0, zr, [(.11, 0), (.11, .02), (.05, .03)]); w.tube([(0, .02, zr), (0, arm - .1, zr), (0, arm, zr - .05), (0, arm + .02, zr - .16)], .035, "chrome")
    w.post("rain_head", "chrome", 0, arm + .02, [(.55, zr - .23), (.56, zr - .22), (.56, zr - .195), (.12, zr - .16)], 48)
    w = Wall(b["valve"][0], y1, z, "S"); zv = b["valve"][2] - z
    w.disc("shower_valve", "chrome", 0, zv, [(.24, 0), (.24, .02), (.10, .03), (.10, .14), (.08, .16)]); w.tube([(0, .12, zv), (-.15 * s, .13, zv + .08)], .02, "chrome")
    w.disc("diverter", "chrome", 0, zv - .7, [(.12, 0), (.12, .02), (.05, .03), (.05, .10)])
    k = b["valve"][0] - b["spray"][0]                                                                               # hand spray on its rail, toward the middle
    w.tube([(k, .16, 3.4), (k, .16, 5.9)], .022, "chrome"); w.tube([(k, .16, 5.45), (k, .34, 5.62)], .03, "chrome"); w.disc("hand_spray", "chrome", k, 5.64, [(.05, .28), (.16, .33), (.16, .37), (.12, .38)]); [w.tube([(k, 0, h), (k, .16, h)], .022, "chrome") for h in (3.45, 5.85)]
    w.tube([(k, .30, 5.55), (k + .05, .36, 4.9), (k - .03, .34, 3.6), (k + .15, .20, 3.1), (0, .06, zv - .7)], .018, "chrome")
    n = b["niche"]; nb = n[2] + (n[5] - n[2]) * .5                                                                  # a tiled shelf across the niche, and what stands in it
    bx("niche_shelf", "porc_wall", n[0], n[1] + .01, nb - .03, n[3], n[4], nb + .03, .006)
    for k_, (u, hh, m) in enumerate(((.25, .55, "white_ceramic"), (.55, .45, "linen"), (.85, .5, "white_ceramic"))):
        cx = n[0] + u * (n[3] - n[0]); G["bx"]("bottle", m, cx - .08, n[4] - .28, n[2] + .002, cx + .08, n[4] - .12, n[2] + hh * .9, .05, seg=3) if k_ != 1 else G["bx"]("soap", m, cx - .12, n[4] - .3, nb + .03, cx + .12, n[4] - .12, nb + .1, .03, seg=3)


def bench(i, z, side):
    """Tiled bench against a wall (owner, 2026-12-25: plainer attic and basement): a 2 1/2 in slab on a recessed plinth, towel hooks over it."""
    o = {"W": (i["x0"], (i["y0"] + i["y1"]) / 2), "E": (i["x1"], (i["y0"] + i["y1"]) / 2)}[side]; out = {"W": "E", "E": "W"}[side]; w = Wall(*o, z, out); a = (i["y1"] - i["y0"]) / 2 - .01; dp = i["x1"] - i["x0"]
    w.box("bench_top", "porc_floor", -a, 0, 1.29, a, dp, 1.5, .012); w.box("bench_plinth", "porc_wall", -a + .25, 0, 0, a - .25, dp - .3, 1.29, .006)
    for u in (-a * .6, 0, a * .6): w.tube([(u, 0, 5.4), (u, .14, 5.4), (u, .2, 5.5)], .025, "chrome"); w.disc("hook_plate", "chrome", u, 5.4, [(.06, 0), (.06, .02), (.03, .03)])
    w.box("towel", "linen", -a * .6 - .45, .12, 4.0, -a * .6 + .45, .26, 5.45, .03, 3)


def washer(x, y, z, out, dryer=False):
    w = Wall(x, y, z, out); d = 2.42; c = "white_ceramic"; w.box("washer", c, -1.12, .05, .06, 1.12, d, 3.15, .04, 3); w.box("washer_feet", "black", -1.05, .12, 0, 1.05, d - .10, .07, 0); w.box("washer_panel", "black", -1.06, d - .01, 2.72, 1.06, d + .012, 3.06, .01); zc = 1.55
    w.disc("washer_ring", "chrome", 0, zc, [(.80, d - .01), (.80, d + .05), (.76, d + .085), (.62, d + .095), (.58, d + .05), (.58, d - .01)], 56); w.disc("washer_window", "black", 0, zc, [(.585, d - .01), (.585, d + .045), (.48, d + .085), (.25, d + .105), (.05, d + .11)], 56); w.box("washer_grip", "black", .66, d + .05, zc - .16, .74, d + .10, zc + .16, .02)
    w.disc("washer_dial", "chrome", -.05 if dryer else .10, 2.89, [(.125, d), (.125, d + .07), (.11, d + .085)], 36); w.box("washer_display", "display", .42, d + .010, 2.80, .92, d + .016, 2.98, 0); w.box("washer_kick", c, -1.10, d - .02, .12, 1.10, d + .008, .52, .01)
    if not dryer: w.box("washer_drawer", c, -1.04, d, 2.74, -.40, d + .03, 3.04, .015)


def towel_rail(x, y, z, out, width=2.0, towel="linen"):
    w = Wall(x, y, z, out); a = width / 2; w.tube([(-a, .20, 4.0), (a, .20, 4.0)], .028, "chrome"); [w.tube([(u, 0, 4.0), (u, .20, 4.0)], .028, "chrome") for u in (-a + .04, a - .04)]; w.box("towel", towel, -a * .62, .235, 2.2, a * .62, .30, 4.03, .03, 3); w.box("towel", towel, -a * .62, .10, 2.7, a * .62, .165, 4.03, .03, 3); w.box("towel", towel, -a * .62, .10, 3.99, a * .62, .30, 4.06, .03, 3)


def roll_holder(x, y, z, out):
    w = Wall(x, y, z, out); w.disc("roll_plate", "chrome", 0, 2.3, [(.07, 0), (.07, .02), (.03, .03)]); w.tube([(0, .02, 2.3), (0, .26, 2.3), (.02, .27, 2.3), (.42, .27, 2.3)], .02, "chrome")
    w.loft("roll", "linen", [[(u, .27 + .17 * math.cos(a), 2.3 + .17 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 28, endpoint=False)] for u in (.06, .40)])


def install():
    """Every wc, basin, tub, shower and washer in the model, each turned to the wall it stands against. Shelving and vanities stop short of doorways."""
    M, LV, room_at, mid, backs, clip, spot, plank, bx = (G[k] for k in ("M", "LV", "room_at", "mid", "backs", "clip", "spot", "plank", "bx")); OPP = {"N": "S", "S": "N", "E": "W", "W": "E"}
    def origin(i, q, side, a=None):
        """Point on the wall face behind item i (snapped onto the wall when the model leaves a small gap)."""
        x, y = mid(i); e = {"N": i["y1"], "S": i["y0"], "W": i["x0"], "E": i["x1"]}[side]; f = {"N": q[3], "S": q[1], "W": q[0], "E": q[2]}[side]; e = f if abs(f - e) < .8 else e
        if a is not None: x, y = (a, y) if side in "NS" else (x, a)
        return (x, e) if side in "NS" else (e, y)
    def toward(o, out, q, k):
        """Point k along the wall from o, on the side nearer the room centre."""
        u = DIR[out][0]; c = ((q[0] + q[2]) / 2 - o[0]) * u[0] + ((q[1] + q[3]) / 2 - o[1]) * u[1]; s = 1 if c >= 0 else -1; return (o[0] + u[0] * k * s, o[1] + u[1] * k * s)
    baths = {}
    for i in M["items"]:
        n = i["name"].split(); lv = i["level"]; z = LV[lv]; r, q = room_at(*mid(i), lv)
        kind = next((k for k in ("wc", "vanity", "tub", "shower", "washer", "bench") if k in n), None)
        if kind is None or q is None: continue
        baths.setdefault((r["id"], lv), (r, q, []))[2].append(i)
        if kind == "wc":
            side = backs(i, q, False); out = OPP[side]; o = origin(i, q, side); toilet(*o, z, out); roll_holder(*toward(o, out, q, 1.55), z, out)
        elif kind == "vanity":
            side = backs(i, q, True); out = OPP[side]; ax = 0 if side in "NS" else 1; segs = clip(lv, (i["x0"], i["y0"], i["x1"], i["y1"]), ax, 2.0)
            if not segs: continue
            a0, a1 = max(segs, key=lambda s: s[1] - s[0]); wd = a1 - a0; dp = min(2.0, (i["y1"] - i["y0"]) if ax == 0 else (i["x1"] - i["x0"])); vanity(*origin(i, q, side, (a0 + a1) / 2), z, out, wd, dp, 2 if wd >= 5 else 1, moulded=lv == "attic")
        elif kind == "tub":
            side = backs(i, q, True); out = OPP[side]; o = origin(i, q, side); W, Dp = (i["x1"] - i["x0"], i["y1"] - i["y0"]) if side in "NS" else (i["y1"] - i["y0"], i["x1"] - i["x0"]); bath(*o, z, out, W, Dp)
            w = Wall(*o, z, out); w.box("bath_mat", "rug_grey", -1.4, Dp + .3, 0, 1.4, Dp + 2.1, .05, .02)
        elif kind == "bench": bench(i, z, "W" if i["x0"] - q[0] < q[2] - i["x1"] else "E")
        elif kind == "shower" and lv == "attic": walkin(next(b for b in M["attic_baths"] if b["name"] == i["name"]))
        elif kind == "shower":
            d = {"S": i["y0"] - q[1], "N": q[3] - i["y1"], "W": i["x0"] - q[0], "E": q[2] - i["x1"]}; back = min(("S", "N"), key=d.get); side = min(("W", "E"), key=d.get)
            x0, y0, x1, y1 = i["x0"], i["y0"], i["x1"], i["y1"]
            if d[back] < .8: y0, y1 = (q[1], y1) if back == "S" else (y0, q[3])
            if d[side] < .8: x0, x1 = (q[0], x1) if side == "W" else (x0, q[2])
            yw = y0 if back == "S" else y1; top = 8.0 if lv != "attic" else min(8.0, plank(yw) - z - .2); holes = []
            ext = (back == "S" and q[1] < 1) or (back == "N" and q[3] > G["M"]["p"]["plan"]["depth"] - 1)
            cx = (x0 + x1) / 2; ud = DIR[OPP[back]][0][0]
            for op in M["openings"] if ext else ():
                if op["wall"] == back and op["level"] == lv: h0, h1 = sorted(((op["c"] - op["w"] / 2 - cx) * ud, (op["c"] + op["w"] / 2 - cx) * ud)); holes.append((h0 - .15, h1 + .15, op["z0"] - z - .15, op["z1"] - z + .15))
            rb = np.array(M["rib"], float); fn = M["p"]["wall"]["finish"]; sf = lambda d: np.interp(d - .13, rb[:, 0], rb[:, 1]) - .25   # just under the soffit of the casing round a rib haunch (Scene.rib_casings), d out from the stone
            for g in M["frames"] if ext and lv == "second" else ():
                h0, h1 = sorted(((g - 1.65 - cx) * ud, (g + 1.65 - cx) * ud)); dd = np.linspace(0, 4, 401); holes.append((h0, h1, sf(fn) - z, 99, dd[np.argmax(sf(dd) >= z + top)] - fn + .05))
            shower(x0, y0, x1, y1, z, back, side, top, holes)
        elif kind == "washer":
            side = backs(i, q, True); out = OPP[side]; o = origin(i, q, side); W = (i["x1"] - i["x0"]) if side in "NS" else (i["y1"] - i["y0"]); w = Wall(*o, z, out)
            ww = Wall(*w.p(-1.25, 0, 0)[:2], z, out); washer(*ww.o[:2], z, out); wd = Wall(*w.p(1.25, 0, 0)[:2], z, out); washer(*wd.o[:2], z, out, True)
            w.box("laundry_top", "oak", -W / 2, 0, 3.2, W / 2, 2.5, 3.32, .015); [w.box("laundry_shelf", "oak", -W / 2, 0, h, W / 2, 1.0, h + .09, .01) for h in (5.4, 6.9)]
            [w.box("basket", m, u, .12, 5.49, u + .95, .95, 6.2, .06, 3) for u, m in ((-W / 2 + .2, "linen"), (-W / 2 + 1.35, "fabric"), (W / 2 - 1.15, "linen"))]
    for (rid, lv), (r, q, I) in baths.items():                         # a towel rail on a free stretch of each bathroom wall
        if not any(k in i["name"].split() for i in I for k in ("tub", "shower", "vanity")): continue
        z = LV[lv]; cols = {"W1": "linen_green", "W2": "fabric_blue", "E1": "linen", "E2": "linen_green"}
        for side in ("W", "E", "N", "S"):
            s = spot(lv, q, side, 2.6, .5, 0, below=4.3)
            if s: w = Wall(*{"N": ((s[0] + s[1]) / 2, q[3]), "S": ((s[0] + s[1]) / 2, q[1]), "W": (q[0], (s[0] + s[1]) / 2), "E": (q[2], (s[0] + s[1]) / 2)}[side], z, OPP[side]); towel_rail(*w.o[:2], z, OPP[side], 2.2, cols.get(rid[1:3], "linen")); break
