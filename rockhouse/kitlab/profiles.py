"""Cross-sections of the proposed bars, as polygons in (n, s): n = depth from the weather face (inward), s = up the wall
or up the roof slope. Every profile is a pure extrusion: a bar is sawn to this section, then cross-cut to length.
The only end feature is one inclined saw kerf per end that takes a loose stone baffle (the perpend joint)."""
import math
import numpy as np
from . import plan as P

G = 0.375                                    # open joint, a capillary break (v2 value)
FALL = math.radians(10)                      # shoulders fall outward (v2 value)


# ---------- 2D helpers ----------
def area(p): p = np.asarray(p, float); return 0.5 * abs(np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]))


def centroid(p):
    p = np.asarray(p, float); x, y = p[:, 0], p[:, 1]; x1, y1 = np.roll(x, -1), np.roll(y, -1); c = x * y1 - x1 * y; a = c.sum() / 2
    return float(((x + x1) * c).sum() / (6 * a)), float(((y + y1) * c).sum() / (6 * a))


def ccw(p):
    p = np.asarray(p, float); a = 0.5 * np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])
    return p if a > 0 else p[::-1]


def obb2(p):
    """Smallest rectangle (short, long) around a polygon: tries every edge direction of the convex hull."""
    from scipy.spatial import ConvexHull
    p = np.asarray(p, float); h = p[ConvexHull(p).vertices]; best = None
    for a, b in zip(h, np.roll(h, -1, 0)):
        d = (b - a) / np.linalg.norm(b - a); q = h @ np.array([[d[0], -d[1]], [d[1], d[0]]])
        e = sorted(q.max(0) - q.min(0))
        if best is None or e[0] * e[1] < best[0] * best[1]: best = e
    return float(best[0]), float(best[1])


# ---------- wall ----------
WALL = dict(t=12.0, c=P.COURSE, lip=8.25, lap=7.0, land=6.0, tail=5.5, tail_t=4.0, lug=2.0, lug_h=1.5, nib=2.625, cav=P.CAV)


def wall_bar(J=WALL, tail=True):
    """Granite wall bar. Like the v2 block it has a shoulder falling outward and a rear upstand behind the lip of the
    course above. New: a level LAND behind the wash that carries the block (v2 hangs every block on two keys); and the
    two dovetail keys become one continuous hooked TAIL that lies in the sandstone bed joint, its lug held behind a
    downward nib of the sandstone course above. The tail top is also a cavity tray at every course."""
    t, c, lip, lap = J["t"], J["c"], J["lip"], J["lap"]; tf = lip + G; top = c + lap
    p = [(0, 0), (lip, 0), (lip, lap + G), (t, lap + G)]                                  # lip soffit (level), lip back, rear soffit
    if tail: p += [(t, top - J["tail_t"]), (t + J["tail"], top - J["tail_t"]), (t + J["tail"], top + J["lug_h"]),
                   (t + J["tail"] - J["lug"], top + J["lug_h"]), (t + J["tail"] - J["lug"], top)]
    else: p += [(t, top)]
    p += [(tf, top), (tf, c), (J["land"], c), (0, c - J["land"] * math.tan(FALL))]         # upstand, land, wash
    return ccw(p)


def wall_kerf(J=WALL, kw=0.4):
    """Inclined baffle kerf in each end face: foot on the wash of the course below with the v2 erosion cover in front of
    it, head inside the upstand so the baffle also closes the notch between neighbouring upstands."""
    tf = J["lip"] + G; n0 = P.COVER_V2_IN["wall"] + kw / 2 + 0.1; n1 = tf + 0.8; top = J["c"] + J["lap"]
    k = (n1 - n0) / J["c"]
    return (n0, 0.0), (n0 + k * top, top)


def sand_bar_hooked(J=WALL):
    """24 x 21 sandstone bar of the outer wall: plain except for a rebate and groove along its lower front edge
    (downward-opening, so it cannot hold water) that take the granite tail and lug of the course below."""
    rb = J["tail_t"] + 2 * G; nb = J["nib"]; gw = J["lug"] + 2 * G; gh = rb + J["lug_h"]
    return ccw([(0, rb), (nb, rb), (nb, gh), (nb + gw, gh), (nb + gw, 0), (P.TS, 0), (P.TS, P.COURSE), (0, P.COURSE)])


def plain(w, h): return ccw([(0, 0), (w, 0), (w, h), (0, h)])


def wall_checks(J=WALL):
    """Geometry criteria the v2 joint meets, applied to the proposed bar. Each row: (name, value, limit, ok)."""
    p = wall_bar(J); cg = centroid(p)[0]; (n0, _), (n1, _) = wall_kerf(J); tf = J["lip"] + G; k = (n1 - n0) / (J["c"] + J["lap"])
    rows = [("upstand vs gust head (mm)", J["lap"] * 25.4, P.GUST_HEAD_MM, J["lap"] * 25.4 > P.GUST_HEAD_MM),
            ("capillary rise in the 3/8 in joint (mm)", 2 * 0.0728 / (9810 * G * 0.0254) * 1000, J["lap"] * 25.4, True),
            ("baffle cover vs v2 side-joint cover (in)", n0 - 0.2, P.COVER_V2_IN["wall"], n0 - 0.2 >= P.COVER_V2_IN["wall"]),
            ("cover vs design erosion (mm)", (n0 - 0.2) * 25.4, P.EROSION_MM["design"], (n0 - 0.2) * 25.4 > P.EROSION_MM["design"]),
            ("cover vs upper erosion on a wall (mm)", (n0 - 0.2) * 25.4, P.EROSION_MM["wall_upper"], (n0 - 0.2) * 25.4 > P.EROSION_MM["wall_upper"]),
            ("centre of gravity over the land (in)", cg, J["land"], J["land"] + 0.25 < cg < J["lip"] - 0.25),
            ("baffle foot lands on the wash, in front of the land (in)", n0 + 0.2, J["land"], n0 + 0.2 < J["land"]),
            ("baffle stays in the lip below the rear soffit (in)", n0 + k * (J["lap"] + G) + 0.2, J["lip"] - 0.6, n0 + k * (J["lap"] + G) + 0.2 < J["lip"] - 0.6),
            ("baffle is inside the upstand above the land (in)", n0 + k * J["c"] - 0.2, tf + 0.5, n0 + k * J["c"] - 0.2 >= tf + 0.5),
            ("lug engagement behind the sandstone nib (in)", J["lug_h"], 2 * G, J["lug_h"] > 2 * G),
            ("sandstone bearing left beside the rebate (in)", P.TS - J["nib"] - J["lug"] - 2 * G, 0.75 * P.TS, P.TS - J["nib"] - J["lug"] - 2 * G > 0.75 * P.TS)]
    return rows


# ---------- roof ----------
ROOF = dict(t=P.ROOF_T, c=P.ROOF_COURSE, lip=13.75, lap=10.0, nose=2.0, tail_n=5.5, tail_t=4.0, lug=2.0, lug_h=1.25, cav=P.ROOF_CAV)
KR = 1 / math.tan(P.PITCH - FALL)             # bed joints fall outward 10 deg from level: ds/dn in slope coordinates


def roof_bar(J=ROOF, tail=True):
    """Granite roof bar: the v2 Z section (same lip, upstand, gap and fall, so the v2 water checks still apply) on a
    27.66 in course. The keys become a continuous tail lying in the plank bed joint (which already falls outward in v2):
    the block hangs on it like a tile on a batten. Cavity water still drains to the eave, as in v2."""
    t, c, lip, lap, ns = J["t"], J["c"], J["lip"], J["lap"], J["nose"]; tf = lip + G; sh = lambda n: KR * n; top = c + sh(tf) + lap
    p = [(-ns, sh(-ns) + G), (lip, sh(lip) + G), (lip, sh(tf) + lap + G), (t, sh(tf) + lap + G)]
    if tail:                                  # tail root sits below the top so the piece stays inside the reject-block envelope
        a = J["tail_n"]; dt = J["tail_t"] * math.hypot(1, KR); dl = J["lug_h"] * math.hypot(1, KR); s1 = top - KR * a - dl - 0.5
        p += [(t, s1 - dt), (t + a, s1 - dt + KR * a), (t + a, s1 + KR * a + dl), (t + a - J["lug"], s1 + KR * (a - J["lug"]) + dl),
              (t + a - J["lug"], s1 + KR * (a - J["lug"])), (t, s1), (t, top)]
    else: p += [(t, top)]
    p += [(tf, top), (tf, c + sh(tf)), (0, c)]
    return ccw(p)


def roof_kerf(J=ROOF, kw=0.4):
    tf = J["lip"] + G; sh = lambda n: KR * n; n0 = P.COVER_V2_IN["roof"] + kw / 2 + 0.1; s0 = sh(n0) + G
    n1 = tf + 0.9; s1 = J["c"] + sh(tf); k = (n1 - n0) / (s1 - s0); top = J["c"] + sh(tf) + J["lap"]
    return (n0, s0), (n1 + k * (top - s1), top)


def plank_bar(J=ROOF, t=P.PLANK_T):
    """Sandstone roof plank: a parallelogram bar (beds fall outward as in v2) with a rebate and groove along its lower bed
    for the granite tail. No pockets."""
    c = J["c"]; k = KR; rb = (J["tail_t"] + 2 * G) * math.hypot(1, KR); a = J["tail_n"] - J["cav"]; nb = a - J["lug"] - G
    gh = rb + (J["lug_h"] + G) * math.hypot(1, KR)
    return ccw([(0, rb), (nb, rb + k * nb), (nb, gh + k * nb), (a + G, gh + k * (a + G)), (a + G, k * (a + G)), (t, k * t), (t, c + k * t), (0, c)])


def roof_checks(J=ROOF):
    (n0, s0), (n1, s1) = roof_kerf(J); sn = math.sin(P.PITCH)
    return [("upstand, vertical, vs gust head (mm)", J["lap"] * 25.4 * sn, P.GUST_HEAD_MM, J["lap"] * 25.4 * sn > P.GUST_HEAD_MM),
            ("baffle cover vs v2 side-joint cover (in)", n0 - 0.2, P.COVER_V2_IN["roof"], n0 - 0.2 >= P.COVER_V2_IN["roof"]),
            ("cover vs upper erosion (mm)", (n0 - 0.2) * 25.4, P.EROSION_MM["upper"], (n0 - 0.2) * 25.4 > P.EROSION_MM["upper"]),
            ("baffle head inside the upstand (in)", n1, J["t"] - 0.8, J["lip"] + G + 0.5 < n1 < J["t"] - 0.8)]


# ---------- solids, measured the way rockhouse.bill measures them ----------
def solid(poly, length, kerf=None, kw=0.4, kd=1.5):
    """Extrude a profile to a bar; kerf = ((n0, s0), (n1, s1)) cuts the baffle kerf in both ends."""
    from manifold3d import Manifold, CrossSection
    m = Manifold.extrude(CrossSection([np.asarray(poly, float)]), length)
    if kerf:
        a, b = np.array(kerf[0], float), np.array(kerf[1], float); d = (b - a) / np.linalg.norm(b - a); q = np.array([-d[1], d[0]]) * kw / 2
        a, b = a - d * 2, b + d * 2; k = Manifold.extrude(CrossSection([ccw([a - q, b - q, b + q, a + q])]), kd + 1)
        m = m - k.translate((0, 0, -1)) - k.translate((0, 0, length - kd))
    return m


def measure(m):
    """volume in3, area in2, planar faces (same count as rockhouse.bill.shape), sorted oriented-box dimensions."""
    import trimesh
    g = m.to_mesh(); t = trimesh.Trimesh(np.asarray(g.vert_properties)[:, :3], np.asarray(g.tri_verts), process=True)
    flat = sum(len(f) for f in t.facets); faces = len(t.facets) + len(t.faces) - flat
    return float(m.volume()), float(t.area), faces, sorted(float(x) for x in t.bounding_box_oriented.primitive.extents)
