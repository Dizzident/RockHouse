"""Blender kit for the second round of heater concepts: round masonry (drums, rings, columns), a fire seen through glass on the north
and south faces, the bridge's round landing, and the hall cleared of its seating. Builds on concepts/heater/common.py (materials,
coursed masses, seating, lights, render) and reads every dimension from layout.py.

    blender -b out/rockhouse.blend --python-exit-code 1 -P concepts/heater2/opt1_hearth_column.py -- [--quick] [--view entry|far|detail]
"""
import math
import sys
from math import cos, sin, pi, radians, degrees, asin  # noqa: F401
from pathlib import Path

HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent / "heater")); sys.path.insert(0, str(HERE))
import common as C                                                         # noqa: E402
import layout as L                                                         # noqa: E402

C.OUT = Path("/games/Projects/RockHouse/out/heater_concepts2")
J = C.J


def setup_hall():
    """Materials; the hall's seating, lamps, rugs and floor boxes go (the entry rug stays)."""
    C.materials()
    C.clear([(38.2, .5, -.2, 73.8, 32.0, 9.0)], colls=("furniture",))


def sectors(a0, a1, gaps):
    """Split the arc a0..a1 (deg) around gaps [(centre, half)] -> list of (b0, b1)."""
    out = [(a0, a1)]
    for c, h in gaps:
        nxt = []
        for b0, b1 in out:
            for k in (-360, 0, 360):
                g0, g1 = c - h + k, c + h + k
                if g1 <= b0 or g0 >= b1: continue
                nxt += [q for q in ((b0, g0), (g1, b1)) if q[1] - q[0] > .5]; break
            else: nxt.append((b0, b1))
        out = nxt
    return out


def ring(acc, mat, c, r0, r1, z0, z1, n=8, rot=0.0, gaps=(), j=J, seg=4):
    """One course of curved stones between radii r0 and r1, n to the turn, rotated rot deg, leaving the gaps open."""
    for i in range(n):
        a0 = rot + 360 * i / n; a1 = a0 + 360 / n
        for b0, b1 in sectors(a0, a1, gaps):
            m = max(2, int((b1 - b0) / 360 * 48 * seg / 4) + 1); acc.prism(mat, L.ring_sector(*c, r0, r1, b0, b1, m) if r0 > 0 else [tuple(c)] + L.arc(*c, r1, b0, b1, m), z0, z1, "z", j=j)


def disc(acc, mat, c, r, z0, z1, n=48, j=J): acc.prism(mat, L.circle(*c, r, n), z0, z1, "z", j=j)


def drum(acc, mat, c, r, z0, z1, course=1.25, n=8, depth=.75, gaps=lambda za, zb: (), base=0.0, ylim=None):
    """A round coursed drum: each course n curved stones `depth` deep, joints staggered half a stone; mortar core inside (cut by the holes)."""
    zs = sorted({z0, z1} | {base + k * course for k in range(-20, 60) if z0 < base + k * course < z1})
    for k, (za, zb) in enumerate(zip(zs, zs[1:])): ring(acc, mat, c, r - depth, r, za, zb, n, rot=(180 / n) * (k % 2), gaps=gaps(za, zb))
    core(acc, c, r - .02, z0, z1, ylim=ylim)


def core(acc, c, r, z0, z1, mat="mortar", k=36, ylim=None):
    """Fill a cylinder with strips of mortar (boxes, so the firebox and tunnel holes cut them), kept inside ylim (the flat faces)."""
    for i in range(k):
        x0 = -r + 2 * r * i / k; x1 = x0 + 2 * r / k; h = math.sqrt(max(r * r - max(abs(x0), abs(x1)) ** 2, 0)) if x0 * x1 > 0 else r
        ya, yb = c[1] - h, c[1] + h
        if ylim: ya, yb = max(ya, ylim[0]), min(yb, ylim[1])
        if h > .05: acc.box(mat, (c[0] + x0, ya, z0, c[0] + x1, yb, z1), j=0)


def column(acc, mat, c, r0, r1, z0, z1, course=1.75, n=40, band=None):
    """A round column in drums of stone (one stone a course), tapering r0 -> r1; band = (mat, every k courses) for a dark ring joint."""
    zs = sorted({z0, z1} | {z0 + k * course for k in range(1, 80) if z0 + k * course < z1 - .3})
    for k, (za, zb) in enumerate(zip(zs, zs[1:])):
        r = r0 + (r1 - r0) * ((za + zb) / 2 - z0) / (z1 - z0); disc(acc, mat, c, r, za, zb, n)
    acc.prism("mortar", L.circle(*c, r1 - .02, n), z0, z1, "z", j=0)


def cyl_x(acc, mat, x0, x1, y, z, r, n=10):
    V = [(x, y + r * cos(2 * pi * i / n), z + r * sin(2 * pi * i / n)) for x in (x0, x1) for i in range(n)]
    acc.raw(mat, V, [list(range(n)), list(range(2 * n - 1, n - 1, -1))] + [[i, n + i, n + (i + 1) % n, (i + 1) % n] for i in range(n)])


def flame_y(acc, mat, x, y, z0, h, r):
    """C.flame turned a quarter: flattened across a firebox that is seen from the north and south."""
    t = C.Acc(); C.flame(t, mat, x, y, z0, h, r)
    for m, (V, Fc) in t.d.items(): acc.raw(mat, [(x + (q[1] - y), y + (q[0] - x), q[2]) for q in V], [f[::-1] for f in Fc])


def firebox_y(acc, xc, yc, zf, w, d, h, faces, door, dz=.2, frame="black_steel", spill=30, glow=6, logs=True, nlogs=4, fh=None):
    """Firebrick firebox w (E-W) x d (N-S) x h, floor zf, with a glass door in each face: faces = {+1: y of the north face, -1: y of the south}.
    Registers the box and the door tunnels as holes; builds lining, tunnel frames, doors, logs, embers, flames and lights."""
    t = .21; x0, x1, y0, y1 = xc - w / 2, xc + w / 2, yc - d / 2, yc + d / 2; dw, dh = door; zb = zf + dz
    acc.holes.append((x0 - t, y0 - t, zf - t, x1 + t, y1 + t, zf + h + t))
    for s, yf in faces.items():
        yi = y1 if s > 0 else y0; acc.holes.append((xc - dw / 2, min(yi, yf + .3 * s) - .01, zb, xc + dw / 2, max(yi, yf + .3 * s) + .01, zb + dh))
    lin = [(x0 - t, y0 - t, zf - t, x1 + t, y1 + t, zf), (x0 - t, y0 - t, zf + h, x1 + t, y1 + t, zf + h + t), (x0 - t, y0, zf, x0, y1, zf + h), (x1, y0, zf, x1 + t, y1, zf + h)]
    for s, yw in ((1, (y1, y1 + t)), (-1, (y0 - t, y0))):
        b = (x0 - t, yw[0], zf, x1 + t, yw[1], zf + h); lin += C.sub_all(b, [(xc - dw / 2, yw[0] - 1, zb, xc + dw / 2, yw[1] + 1, zb + dh)]) if s in faces else [b]
    for b in lin: acc.box("firebrick", b, j=0, holes=[])
    for s, yf in faces.items():
        yi = y1 if s > 0 else y0; ya, yb = sorted((yi + t * s, yf - .05 * s))
        for b in C.sub_all((xc - dw / 2 - .02, ya, zb - .02, xc + dw / 2 + .02, yb, zb + dh + .02), [(xc - dw / 2, ya - 1, zb, xc + dw / 2, yb + 1, zb + dh)]): acc.box("black_steel", b, j=0, holes=[])
        fw = .12; fa, fb_ = sorted((yf - .06 * s, yf + .03 * s))
        for b in C.sub_all((xc - dw / 2 - fw, fa, zb - fw, xc + dw / 2 + fw, fb_, zb + dh + fw), [(xc - dw / 2 + .03, fa - 1, zb + .03, xc + dw / 2 - .03, fb_ + 1, zb + dh - .03)]): acc.box(frame, b, j=0, holes=[])
        ga, gb = sorted((yf - .035 * s, yf - .02 * s)); acc.box("glass", (xc - dw / 2 + .02, ga, zb + .02, xc + dw / 2 - .02, gb, zb + dh - .02), j=0, holes=[])
        hx = xc + dw / 2 - .02; ha, hb = sorted((yf + .03 * s, yf + .1 * s)); acc.box(frame, (hx - .05, ha, zb + dh * .45, hx + .05, hb, zb + dh * .55), j=0, holes=[])
        L_ = C.bpy.data.lights.new("fire_spill", "AREA"); L_.energy = spill * (dw / 1.5) if logs else 0; L_.color = (1.0, .48, .18); L_.size = dw * C.F * .9; L_.size_y = dh * C.F * .8; L_.shape = "RECTANGLE"
        o = C.bpy.data.objects.new("fire_spill", L_); o.location = (xc * C.F, (yf + .1 * s) * C.F, (zb + dh / 2) * C.F); o.rotation_euler = (radians(90 * s), 0, 0); o.visible_camera = False; C.bpy.context.scene.collection.objects.link(o)
    if logs:
        ym = yc
        for i, (dy, dzl, r) in enumerate(((-.22, .12, .15), (.2, .12, .14), (0.0, .36, .13), (-.05, .58, .11))[:nlogs]): cyl_x(acc, "bark", x0 + .12, x1 - .12, ym + dy * min(1, d / 1.7), zf + dzl, r)
        for i in range(int(18 * w)): u, v = (i * .618) % 1, (i * .381) % 1; acc.box("ember", (x0 + .1 + u * (w - .3), y0 + .1 + v * (d - .3), zf, x0 + .2 + u * (w - .3), y0 + .2 + v * (d - .3), zf + .06 + .04 * ((i * 7) % 3)), j=0, holes=[])
        nf = max(6, int(w / .25)); hs = fh or min(1.0, h / 2.6); fr = lambda q: (q * .6180339) % 1
        for k in range(nf):                                                  # tongues of uneven height, two rows, the tallest near the middle
            u = (k + .5 + .6 * (fr(k * 3.1) - .5)) / nf; mid = 1 - abs(2 * u - 1) ** 2; hh = (.45 + .5 * fr(k * 7.3) + .45 * mid) * hs
            flame_y(acc, "fire_core" if fr(k * 5.7) < .3 else "fire", x0 + .2 + (w - .4) * u, yc + (.12 if k % 2 else -.1) * min(1, d / 1.5), zf + (.42 if nlogs >= 3 else .22) + .08 * fr(k * 2.9), hh, .1 + .07 * fr(k * 4.1))
    Lp = C.bpy.data.lights.new("fire", "POINT"); Lp.energy = glow * max(1, w / 2) if logs else 0; Lp.color = (1.0, .5, .2); Lp.shadow_soft_size = .12
    o = C.bpy.data.objects.new("fire_light", Lp); o.location = (xc * C.F, yc * C.F, (zf + .8) * C.F); C.bpy.context.scene.collection.objects.link(o)


def pads(acc, P, z, mat="leather", t=.17):
    """Seat pads: polygons laid on a bench top at z."""
    for q in P: acc.prism(mat, q, z, z + t, "z", j=.04)


def guard_arc(acc, c, r, a0, a1, z0=14.0, n=12):
    """Glass guard on an arc of a landing edge, with a brushed steel shoe and cap rail."""
    for i in range(n):
        b0 = a0 + (a1 - a0) * i / n; b1 = b0 + (a1 - a0) / n
        acc.prism("glass", L.ring_sector(*c, r - .1, r - .045, b0 + .15, b1 - .15, 3), z0 + .03, z0 + 3.43, "z", j=0)
        acc.prism("brushed_steel", L.ring_sector(*c, r - .16, r, b0, b1, 3), z0, z0 + .18, "z", j=0); acc.prism("brushed_steel", L.ring_sector(*c, r - .135, r - .025, b0, b1, 3), z0 + 3.4, z0 + 3.5, "z", j=0)


def tie_deck(acc, P, holes=()):
    """A piece of gallery deck in plan P: drywall soffit and edge, oak top, oak fascia band at the edge."""
    acc.prism("drywall", P, L_DECK[0], L_DECK[1], "z", j=0); acc.prism("oak_x", P, L_DECK[1], 14.0, "z", j=0)


L_DECK = (12.1, 13.83)


def spot_at(name, at, target, power, deg=30, blend=.6): return C.spot(name, at, target, power, deg, blend)


def block(acc, mat, b, d=.67, c=1.36, lens=(3.0, 2.25, 3.5, 2.75), seed=0, base=0.0, gap=None):
    """A freestanding coursed block dressed on all four faces, d deep; the corners bond (quoins alternate course by course); mortar core.
    gap = (xa, xb): the long faces stop either side of it (a full-height stone of another kind stands there)."""
    x0, y0, z0, x1, y1, z1 = b
    for k, (za, zb) in enumerate(C.courses(z0, z1, c, base)):
        q = (k + seed) % 2; ex = d * (1 - q); ey = d * q; segs = [(x0 + ex, x1 - ex)] if not gap else [(x0 + ex, gap[0]), (gap[1], x1 - ex)]
        for ya, yb in ((y0, y0 + d), (y1 - d, y1)): [acc.box(mat, (a, ya, za, e, yb, zb)) for sa, sb in segs for a, e in C.runs(sa, sb, k + seed + (sa > x0 + 1), lens, seed)]
        for xa, xb in ((x0, x0 + d), (x1 - d, x1)): [acc.box(mat, (xa, a, za, xb, e, zb)) for a, e in C.runs(y0 + ey, y1 - ey, k + seed + 1, (y1 - y0,), seed)]
    acc.box("mortar", (x0 + .02, y0 + .02, z0, x1 - .02, y1 - .02, z1), j=0)
