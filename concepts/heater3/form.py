"""Round 3 heater concept, the hearth in a sunken ring of sofas: the forms in pure Python (Blender scripts, plans, sections and sizing read
the same numbers). Feet; x east, y north, z up; main floor z = 0.

The hearth is one lofted stone surface. Its horizontal sections are superellipses |x/a|^n + |y/b|^n = 1, turned by phi:
  * base: a rectangle with soft corners (n about 7), the firebox inside, glass doors on the north and south faces;
  * flare: from the rectangle into a rounded square (n about 3), with vertical tangents top and bottom (a cubic Bezier
    profile: a short convex shoulder, then a long concave sweep), so there is no crease anywhere;
  * column: the rounded square rising to the 24 ft ceiling, and through the rec room to the ridge;
  * capital (variant 4 only): a trumpet that flares back out to meet the ceiling tangentially.
"""
from math import cos, sin, pi, radians, degrees, gamma, sqrt, acos, asin, atan2

HALL = dict(x=(38.0, 74.0), y=(0.7, 49.3), ax=56.0, ridge_y=25.0, ceil=24.0, attic=28.0, deck=(12.1, 14.0))
SPIRALS = [((44.6, 34.6), 5.36), ((67.4, 34.6), 5.36)]
BRIDGE = (44.7, 22.0, 67.3, 28.0)
GALLERY = [(38.7, 0.7, 44.7, 32.25), (67.3, 0.7, 73.3, 32.25)]
BAYS = [(39.5, 48.5), (51.5, 60.5), (63.5, 72.5)]
FL = -1.75                                                                  # pit floor
FB = dict(w=1.75, d=2.4, h=2.4, zf=0.0, door=(1.4, 1.5), dz=.2)              # firebox: inner E-W, N-S, height; floor; glass door; door sill above floor

BASE = dict(c=(56.0, 20.0), a0=2.5, b0=1.7, n0=7.0, zr=3.0, zc=10.0, ac=1.5, nc=3.0, at=1.42, nt=2.8, phi=0.0, h1=.22, h2=.70,
            top=25.2, cap=None, seam=None, joints=True, surround=1.3, mat_lo="ashlar", mat_hi="ashlar",
            pit=dict(r_front=5.6, r_back=8.6, r_rim=9.1, gap=3.0, gaps_on="axes", seat=-.33, back_top=.9, rim_top=1.0, hearth_r=4.0),
            halo=True, coffer=4.5)
VARIANTS = {
    1: dict(name="1_quiet_loft", title="Quiet loft", note="sandstone throughout, a gentle concave flare, black granite round the doors and on the hearth ring"),
    2: dict(name="2_contrast", title="Contrast", a0=2.6, b0=1.75, zr=2.6, zc=11.0, h1=.18, joints="hi", surround=None, mat_lo="black_polished",
            seam=dict(z=8.0, amp=5.2, k=6.0), note="polished black diabase below, flowing up the four corners in tongues to the bridge, sandstone column above"),
    3: dict(name="3_twist", title="Twist", phi=45.0, arris=True, zc=11.0, nc=2.6, nt=2.5, h1=.2, h2=.72,
            note="the rectangle turns 45 degrees as it rises, so the rounded-square column stands on the diagonal"),
    4: dict(name="4_capital", title="Capital", c=(56.0, 19.4), nc=2.8, nt=2.8, ac=1.45, at=1.4, cap=dict(z=17.0, a=3.6, n=2.3), halo=False, coffer=None,
            pit=dict(r_front=5.7, r_back=9.1, r_rim=9.6, gap=3.0, gaps_on="diagonals", seat=-.33, back_top=.9, rim_top=1.0, hearth_r=4.1),
            note="the column flares back out into the ceiling like a trumpet capital, mirroring the base; a larger ring with its entries on the diagonals"),
}


def variant(k):
    v = dict(BASE); v.update(VARIANTS[k]); v["pit"] = dict(BASE["pit"], **VARIANTS[k].get("pit", {})); v["k"] = k; return v


# ---------------------------------------------------------------- the loft
def bez(t, p0, p1, p2, p3): s = 1 - t; return s * s * s * p0 + 3 * s * s * t * p1 + 3 * s * t * t * p2 + t * t * t * p3


def smooth(t): return t * t * (3 - 2 * t)


def flare_t(v, z):
    """Bezier parameter of the flare at height z (z(t) is monotone): bisection."""
    zr, zc = v["zr"], v["zc"]; dz = zc - zr; Z = (zr, zr + v["h1"] * dz, zc - v["h2"] * dz, zc); lo, hi = 0.0, 1.0
    for _ in range(50):
        m = (lo + hi) / 2
        if bez(m, *Z) < z: lo = m
        else: hi = m
    return (lo + hi) / 2


def section(v, z):
    """(a, b, n, phi_deg) of the horizontal section at height z (below the capital)."""
    if z <= v["zr"]: return v["a0"], v["b0"], v["n0"], 0.0
    if z <= v["zc"]:
        t = flare_t(v, z); s = smooth(t)
        return bez(t, v["a0"], v["a0"], v["ac"], v["ac"]), bez(t, v["b0"], v["b0"], v["ac"], v["ac"]), v["n0"] + (v["nc"] - v["n0"]) * s, v["phi"] * s
    zt = v["cap"]["z"] if v["cap"] else v["top"]; f = min(1.0, (z - v["zc"]) / (zt - v["zc"]))
    a = v["ac"] + (v["at"] - v["ac"]) * f; return a, a, v["nc"] + (v["nt"] - v["nc"]) * f, v["phi"]


def capital(v, t):
    """Trumpet capital at parameter t (0 at the column, 1 at the ceiling): (z, a, n). Vertical at the bottom, tangent to the ceiling at the top."""
    c = v["cap"]; z0, z1 = c["z"], HALL["ceil"]; a0, a1 = v["at"], c["a"]; dz = z1 - z0
    z = bez(t, z0, z0 + .62 * dz, z1, z1); a = bez(t, a0, a0, a0 + .3 * (a1 - a0), a1); return z, a, v["nt"] + (c["n"] - v["nt"]) * smooth(t)


def se_point(a, b, n, u):
    """Superellipse point at parameter u (rad): x = a sgn(cos u)|cos u|^(2/n), y likewise."""
    c, s = cos(u), sin(u); return a * (1 if c >= 0 else -1) * abs(c) ** (2 / n), b * (1 if s >= 0 else -1) * abs(s) ** (2 / n)


def point(v, u, z=None, sec=None):
    """World point (x, y, z) of the loft surface at parameter u, height z (or a given (a, b, n, phi, z) section)."""
    a, b, n, ph, zz = sec if sec else (*section(v, z), z)
    x, y = se_point(a, b, n, u); p = radians(ph); cx, cy = v["c"]; return cx + x * cos(p) - y * sin(p), cy + x * sin(p) + y * cos(p), zz


def u_of_x(v, x, side=1):
    """Parameter u where the base rectangle has abscissa x on its north (side 1) or south (-1) face."""
    q = abs(x) / v["a0"]; c = q ** (v["n0"] / 2) * (1 if x >= 0 else -1); u = acos(max(-1, min(1, c))); return u if side > 0 else -u


def area(a, b, n): return 4 * a * b * gamma(1 + 1 / n) ** 2 / gamma(1 + 2 / n)


def seam_z(v, u):
    """Height of the black/sandstone seam (variant 2): low on the faces, rising in tongues up the four corners (u = 45, 135...)."""
    s = v["seam"]; w = abs(sin(2 * u)) ** s["k"]; return s["z"] + s["amp"] * w


def course_z(v):
    """Bed joints: equal steps of arc length along the profile (about 1.6 ft), so the courses crowd where the flare turns."""
    zs, P = [], []; z = FL; prev = None; L = 0.0; nxt = 1.45
    while z < (v["cap"]["z"] if v["cap"] else HALL["ceil"]):
        a = section(v, z)[0]
        if prev is not None: L += sqrt((z - prev[0]) ** 2 + (a - prev[1]) ** 2)
        if L >= nxt: zs.append(round(z, 3)); nxt += 1.6 if z < v["zc"] else 2.0
        prev = (z, a); z += .01
    return zs


# ---------------------------------------------------------------- the pit and the sofas
def gap_angles(v): return [0, 90, 180, 270] if v["pit"]["gaps_on"] == "axes" else [45, 135, 225, 315]


def quadrant(v, r0, r1, k, gap=None, n=24):
    """Quarter-ring between radii r0 and r1, k-th quadrant, cut square to the axis-parallel gaps of width gap (constant-width aisles)."""
    g = (gap if gap is not None else v["pit"]["gap"]) / 2; G = gap_angles(v); a0, a1 = G[k], G[(k + 1) % 4] + (360 if k == 3 else 0)
    e0 = degrees(asin(g / r0)); e1 = degrees(asin(g / r1)); f0 = degrees(asin(g / r1)); cx, cy = v["c"]
    out = [(cx + r1 * cos(radians(a0 + e1 + (a1 - a0 - 2 * e1) * i / n)), cy + r1 * sin(radians(a0 + e1 + (a1 - a0 - 2 * e1) * i / n))) for i in range(n + 1)]
    inn = [(cx + r0 * cos(radians(a1 - e0 - (a1 - a0 - 2 * e0) * i / n)), cy + r0 * sin(radians(a1 - e0 - (a1 - a0 - 2 * e0) * i / n))) for i in range(n + 1)]
    return out + inn


def arc(cx, cy, r, a0, a1, n=24): return [(cx + r * cos(radians(a0 + (a1 - a0) * i / n)), cy + r * sin(radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def circle(cx, cy, r, n=64): return arc(cx, cy, r, 0, 360, n)[:-1]


def outline(v, z, n=96):
    """Plan outline of the loft at height z."""
    return [point(v, 2 * pi * i / n, z)[:2] for i in range(n)]


# the bridge's round landing round the column (second floor), its oculus, and the routes from the front door
LANDING_R, WELL_R = 5.75, 2.75
ROUTES = {"to D15 library": [(56, 47), (51, 30), (46.5, 25), (42, 15), (38.4, 12.25)], "to D10 corridor": [(56, 47), (52.5, 33), (46, 28.6), (38.4, 27)],
          "to D16 breakfast": [(56, 47), (66, 44.6), (72.4, 41.6), (73.6, 38.0)], "to A01 kitchen": [(56, 47), (61, 31), (66.2, 26.5), (69.5, 18), (73.6, 13)],
          "to west spiral": [(56, 47), (52.5, 38), (50.5, 34.6)], "to east spiral": [(56, 47), (59.5, 38), (61.5, 34.6)],
          "to the south glass": [(56, 47), (61, 31), (66.2, 26.5), (68.5, 15), (66, 6), (60, 3.5)], "into the pit": [(56, 47), (56, 32)]}
