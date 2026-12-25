"""The site in one place: noise, height(x, y), driveway, path, masks. Feet, x east, y north, z up, same origin as rockhouse/model.py."""
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree
from pathlib import Path
from contextlib import contextmanager

OUT = Path(__file__).resolve().parent.parent / "out/landscape"
GRADE, WATER = -1.5, -21.5
# Two houses side by side, south faces in line towards the lake: v2 at the origin, the frozen v1 (git tag v1) V1_DX ft east, its stone yards touching v2's east yard.
# v3 (under C$10M, 71 x 33 ft) stands west of v2, lake faces in line, its east stone yard ending at x -132 (v2's west yard starts at -130).
# Each rectangle list below holds v2's first, then v1's (from the v1 tag, moved east), then v3's. rect_dist takes one rectangle or a list.
V1_DX = 344.
V3_DX = -265.
V3_YARDS = dict(W=(-62., -30., -20., 80.), E=(91., -30., 133., 80.))      # v3's stone yards in its own feet (concepts/v3_house/pieces.py reads them here)
def _v3(*rs): return [(r[0] + V3_DX, r[1], r[2] + V3_DX, r[3]) for r in rs]
def _v1(*rs): return [(r[0] + V1_DX, r[1], r[2] + V1_DX, r[3]) for r in rs]
APRON = [(-16., -27., 128., 74.)] + _v1((-16., -27., 128., 60.)) + _v3((-16., -27., 87., 57.))           # stone apron (v2: house 50 ft deep, apron to D + 24), top z -1.52, underside -2.10
WALK = [(49., 74., 63., 170.), (-22., 34., -16., 104.), (-16., 98., 1., 104.)] + _v1((49., 60., 63., 156.)) + _v3((28.4, 57., 42.4, 150.))               # stone walks, top z -1.53: to the front door; from the mudroom door D02 to the side drive, clear of the roof snow (model.House.winter_walk)
WALLS = [(-3.5, -3.5, 115.5, 53.5)] + _v1((-3.5, -3.5, 115.5, 39.5)) + _v3((-1., -1., 72., 34.1))      # granite skin + 0.5 ft; piers (north to y 60, south to -17) lie inside the apron
YARDS = [(-130., -100., -22., 160.), (134., -100., 242., 160.), (68., 76., 150., 144.)] + _v1((-100., -84., -20., 140.), (132., -84., 212., 140.), (68., 64., 127., 118.)) + _v3(*V3_YARDS.values())   # stone laydown yards W, E, N of each house (rockhouse/pieces.py YARDS): no planting, rocks or paths
RING_C, RING_R, RING_W = np.array([56., 209.4]), 33., 14.
EYE = np.array([56., 5., 5.6])
_BASE = len(APRON) - 1                        # v1's and v2's rectangles: the natural ground is shaped by these alone, so it did not move when v3 came
V3_ON = [True]


@contextmanager
def without_v3():
    """The site as it was before v3, so that v1's and v2's planting can be drawn exactly as before (placement.py), and v3's ground cleared after."""
    L = (APRON, WALK, WALLS, YARDS); n = (len(APRON) - 1, len(WALK) - 1, len(WALLS) - 1, len(YARDS) - len(V3_YARDS)); tail = [q[k:] for q, k in zip(L, n)]
    for q, k in zip(L, n): del q[k:]
    V3_ON[0] = False
    try: yield
    finally:
        for q, t in zip(L, tail): q.extend(t)
        V3_ON[0] = True


def smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def _h(ix, iy, s): v = (ix.astype(np.int64) * 374761393 + iy.astype(np.int64) * 668265263 + s * 1274126177) & 0xffffffff; v = ((v ^ (v >> 13)) * 1274126177) & 0xffffffff; return (v ^ (v >> 16)) & 0xffffffff


def noise(x, y, s=0):
    """Gradient noise, about -1..1, unit wavelength."""
    x, y = np.asarray(x, float), np.asarray(y, float); x0, y0 = np.floor(x), np.floor(y); fx, fy = x - x0, y - y0; u, v = fx ** 3 * (fx * (fx * 6 - 15) + 10), fy ** 3 * (fy * (fy * 6 - 15) + 10)
    def g(i, j): a = _h(x0 + i, y0 + j, s) / 4294967296 * 2 * np.pi; return np.cos(a) * (fx - i) + np.sin(a) * (fy - j)
    return 1.5 * ((g(0, 0) * (1 - u) + g(1, 0) * u) * (1 - v) + (g(0, 1) * (1 - u) + g(1, 1) * u) * v)


def fbm(x, y, s=0, o=4, gain=.5): return sum(gain ** k * noise(x * 2 ** k + 17.3 * k, y * 2 ** k - 9.1 * k, s + k) for k in range(o)) / sum(gain ** k for k in range(o))


def rect_dist(r, x, y):
    if isinstance(r[0], (tuple, list)): return np.minimum.reduce([rect_dist(q, x, y) for q in r])
    return np.hypot(np.maximum(np.maximum(r[0] - x, x - r[2]), 0), np.maximum(np.maximum(r[1] - y, y - r[3]), 0))


def yard_dist(x, y): return np.minimum.reduce([rect_dist(r, np.asarray(x, float), np.asarray(y, float)) for r in YARDS])


# ------------------------------------------------------------ natural ground
def shore_y(x):
    """Y of the nominal shoreline: a bay south of the house between two headlands."""
    return -390 + 15 * np.sin(x / 83 + .6) + 8 * np.sin(x / 37 + 2) + 30 * noise(x / 130, x * 0 + .37, 201) - 190 * smooth(-210, -470, x) - 150 * smooth(330, 560, x) + 130 * smooth(-620, -900, x) + 110 * smooth(760, 1000, x)


DOMES = [(-58, -78, 30, 15, 2.6, 20), (176, -64, 34, 19, 3.2, -25), (4, -172, 26, 15, 2.4, 15), (128, -206, 36, 18, 3.4, -20), (158, 112, 24, 14, 2.2, 35), (-60, 112, 30, 18, 2.8, -30), (214, 24, 30, 20, 4.2, 70), (-118, 20, 34, 20, 4.4, 80),
         (118, 262, 22, 13, 2.6, 10), (262, 300, 28, 16, 3.6, 60), (-20, 262, 34, 18, 3.4, 15), (140, 372, 40, 22, 5, 30), (-170, -190, 44, 24, 5, 20), (300, -150, 46, 26, 6, -30), (150, -330, 40, 18, 3, 5), (-40, -335, 42, 18, 3, -5)]   # x, y, rx, ry, height, rotation


def _domes(x, y):
    z = np.zeros_like(x); m = np.zeros_like(x)
    for cx, cy, a, b, h, r in DOMES:
        c, s = np.cos(np.radians(r)), np.sin(np.radians(r)); u, v = ((x - cx) * c + (y - cy) * s) / a, ((y - cy) * c - (x - cx) * s) / b; d = np.hypot(u, v) * (1 + .22 * noise(x / 17, y / 17, 41)); k = 1 - smooth(.15, 1.15, d); z = np.maximum(z, h * k ** .8); m = np.maximum(m, 1 - smooth(.62, .98, d))
    return z, m


ISLANDS = [(-150, -1080, 105, 48, 15, 18), (640, -1640, 170, 70, 20, -12), (-1150, -1500, 220, 90, 24, 25)]


def far_shore(x): return -2150 + 260 * np.sin(x / 1130 + 1.1) + 90 * np.sin(x / 390) + 60 * noise(x / 210, x * 0, 211) + 900 * smooth(2400, 5000, np.abs(x))


def _far(x, y, z):
    """Islands, the far shore and the low hills around the lake."""
    for cx, cy, a, b, h, r in ISLANDS:
        c, s = np.cos(np.radians(r)), np.sin(np.radians(r)); u, v = ((x - cx) * c + (y - cy) * s) / a, ((y - cy) * c - (x - cx) * s) / b; d = np.hypot(u, v) * (1 + .3 * noise(x / 60, y / 60, 221)); z = np.where(d < 1.6, np.maximum(z, WATER - 16 + (16 + h) * (1 - smooth(.1, 1.6, d))), z)
    f = far_shore(x) - y; hill = 95 * smooth(0, 1300, f) * (1 + .75 * fbm(x / 1500, y / 1100, 231, 3)) + 16 * smooth(0, 400, f) * (1 + fbm(x / 330, y / 260, 233, 3)); z = np.where(f > -160, np.maximum(z, WATER + np.minimum(.1 * f, 5) + np.where(f > 0, hill, 0)), z)
    r = np.hypot(x - 56, (y - 20)); n = smooth(950, 3600, r) * smooth(-300, 300, y - shore_y(x)); return z + n * (70 + 95 * fbm(x / 1300, y / 1000, 241, 3))


LOOK = np.array([70., float(shore_y(np.array(70.))) + 20])     # flat rock lookout


def natural(x, y):
    """(height, bedrock exposure 0..1) before grading."""
    x, y = np.asarray(x, float), np.asarray(y, float); d = rect_dist(APRON[:_BASE], x, y); a = smooth(45, 260, d); far = smooth(300, 1000, d)
    c, s = np.cos(np.radians(62)), np.sin(np.radians(62)); u, v = x * c + y * s, y * c - x * s                     # ice flow grain, NNE
    big = fbm(u / 620, v / 330, 3, 4); mid = fbm(u / 210, v / 105, 11, 3); rel = a * (9 * big + 5.5 * mid) + far * 16 * fbm(u / 900, v / 520, 21, 3)
    z = GRADE - .15 + rel * np.where(y < -60, 1 - .75 * smooth(-60, -300, y), 1) + .55 * smooth(15, 60, d) * fbm(x / 70, y / 70, 5, 3) + a * .022 * np.maximum(y - 100, 0)
    sy = shore_y(x); t = (y + 62) / (sy + 62); t = np.where(y < -62, np.maximum(t, 0), 0)
    drop = 20.2 * (.45 * np.minimum(t, 1) + .55 * np.minimum(t, 1) ** 1.7)
    lw = fbm(x / 60, y / 60, 31, 3) * .09; led = sum(q * (smooth(t0 - .018, t0 + .018, t + lw) - smooth(t0 - .16, t0 + .16, t + lw)) for t0, q in ((.36, 2.6), (.68, 3.0)))       # bedrock ledges
    under = np.maximum(sy - y, 0) + 0.; z = z - drop - led - np.minimum(13, under * .13 + 1.2 * smooth(0, 14, under)) - 9 * smooth(80, 420, under)
    r1 = fbm(u / 150, v / 62, 51, 4); rm = smooth(.16, .34, r1) * smooth(70, 150, d) * smooth(-40, 30, y - sy)
    dz, dm = _domes(x, y); z = z + 3.4 * smooth(.12, .5, r1) * smooth(70, 150, d) + dz; ls = np.abs(smooth(0, 1, 0) + np.exp(-((t + lw - .36) / .03) ** 2) + np.exp(-((t + lw - .68) / .03) ** 2)) * (y < -70)
    sh = np.exp(-((y - sy - 4) / 17) ** 2) * smooth(-.25, .15, fbm(x / 45, y / 45, 61, 3)); rock = np.clip(np.maximum.reduce([rm, dm, .95 * ls * smooth(-.3, .1, noise(x / 33, y / 33, 71)), sh]), 0, 1)
    z = z + rock * (.5 * fbm(u / 22, v / 9, 81, 3) + .16 * fbm(x / 5, y / 5, 91, 2)); z = _far(x, y, z)
    return z, rock * smooth(8, 30, d)


# ------------------------------------------------------------ driveway and path centrelines
def spline(P, step=1.0, smooth_z=None, bc="natural"):
    P = np.asarray(P, float); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1) ** .75)]; c = CubicSpline(t, P, bc_type=bc); q = c(np.linspace(0, t[-1], 4000)); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; n = max(2, int(round(L[-1] / step)) + 1)
    s = np.linspace(0, L[-1], n); p = np.stack([np.interp(s, L, q[:, k]) for k in (0, 1)], 1); T = np.gradient(p, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); return s, p, np.stack([-T[:, 1], T[:, 0]], 1)


def _profile(p, sig, ends=(None, None), n=1):
    z = natural(p[:, 0], p[:, 1])[0]; k = len(z); e0, e1 = ends
    for _ in range(3):
        z = gaussian_filter1d(z, sig, mode="nearest")
        if e1 is not None: w = smooth(k - 1 - 70, k - 1, np.arange(k)); z = z * (1 - w) + e1 * w
        if e0 is not None: w = 1 - smooth(0, 60, np.arange(k)); z = z * (1 - w) + e0 * w
    return z


GATE_Y = 444.
DRIVE_PTS = [(338, 486), (316, 452), (286, 404), (240, 356), (214, 300), (203, 260), (168, 222), (124, 220), (89, 213)]
SPUR_PTS = [(23.5, 213), (19, 188), (9, 156), (4.6, 114), (4.5, 74)]
BRANCH_PTS = [(25, 207), (-20, 203), (-90, 200), (-160, 192), (-205, 178), (-225, 165), (V3_DX + 35.4, 148)]      # from the west side of the forecourt to v3's front walk
PATH_PTS = [(56, -27), (53, -55), (33, -98), (25, -150), (40, -205), (74, -250), (92, -300), (84, -345), tuple(LOOK + (2, 2))]
DRIVE = dict(zip("spn", spline(DRIVE_PTS))); DRIVE["w"] = 12.; DRIVE["z"] = _profile(DRIVE["p"], 22, (None, GRADE)); SPUR = dict(zip("spn", spline(SPUR_PTS))); SPUR["w"] = 10.
SPUR["z"] = np.full(len(SPUR["s"]), GRADE) - .035 * smooth(0, 1, SPUR["s"] / SPUR["s"][-1]); PATH = dict(zip("spn", spline(PATH_PTS))); PATH["w"] = 4.; PATH["z"] = _profile(PATH["p"], 6, (GRADE - .04, None))
ROAD_PTS = [(-1100, 640), (-600, 600), (-200, 560), (120, 520), (360, 492), (640, 500), (1100, 560)]; ROAD = dict(zip("spn", spline(ROAD_PTS, 2.))); ROAD["w"] = 20.; ROAD["z"] = _profile(ROAD["p"], 25)
BRANCH = dict(zip("spn", spline(BRANCH_PTS))); BRANCH["w"] = 10.; BRANCH["z"] = _profile(BRANCH["p"], 12, (GRADE - .04, GRADE - .04))
i0 = np.argmin(np.hypot(*(ROAD["p"] - DRIVE["p"][0]).T)); DRIVE["z"] = DRIVE["z"] + (ROAD["z"][i0] - DRIVE["z"][0]) * (1 - smooth(0, 130, DRIVE["s"]))
for L in (DRIVE, SPUR, BRANCH, PATH, ROAD): L["t"] = cKDTree(L["p"]); L["hw"] = np.full(len(L["s"]), L["w"] / 2)
_d = np.hypot(*(DRIVE["p"] - RING_C).T) - RING_R - RING_W / 2; DRIVE["hw"] = 6 + 7 * (1 - smooth(-2, 15, _d)) ** 1.6 + 6 * (1 - smooth(8, 26, DRIVE["s"])) ** 1.5       # flares at the forecourt and the road
DRIVE["z"] = DRIVE["z"] - .04 * smooth(6, 0, _d); SPUR["z"] = SPUR["z"] - .03 * (1 - smooth(20, 45, SPUR["s"]))


def line_dist(L, x, y):
    """Distance to a centreline and its graded height there."""
    d, i = L["t"].query(np.stack([np.ravel(x), np.ravel(y)], 1)); return d.reshape(np.shape(x)), L["z"][i].reshape(np.shape(x))


def line_edge(L, x, y): d, i = L["t"].query(np.stack([np.ravel(x), np.ravel(y)], 1)); return (d - L["hw"][i]).reshape(np.shape(x)), L["z"][i].reshape(np.shape(x))


def ring_dist(x, y): return np.abs(np.hypot(x - RING_C[0], y - RING_C[1]) - RING_R)


def drive_edge(x, y):
    """Signed distance outside the nearest driveway surface (negative on it)."""
    d = np.minimum.reduce([line_edge(DRIVE, x, y)[0], line_edge(SPUR, x, y)[0], ring_dist(x, y) - RING_W / 2])
    return np.minimum(d, line_edge(BRANCH, x, y)[0]) if V3_ON[0] else d


def path_edge(x, y): return line_dist(PATH, x, y)[0] - 2


def height(x, y, rock=False):
    x, y = np.asarray(x, float), np.asarray(y, float); z, rk = natural(x, y)
    def grade(z, d, zp, hw, reach, sunk): w = smooth(hw + 1, hw + reach, d); return np.where(d < hw - .25, zp - sunk, z * w + (zp - .07) * (1 - w)), w
    dl = np.hypot(x - LOOK[0], y - LOOK[1]); w = smooth(13, 30, dl); z = z * w + (1 - w) * (WATER + 2.7 + .22 * fbm(x / 9, y / 9, 7, 2)); rk = np.maximum(rk, 1 - smooth(16, 27, dl))
    d, zp = line_dist(ROAD, x, y); z, w = grade(z, d, zp, 10, 30, 0); rk = rk * w
    d, zp = line_dist(PATH, x, y); w = smooth(2.2, 9, d); z = np.where(dl < 12, z, z * w + (zp - .03) * (1 - w)); rk = np.where(dl < 20, rk, rk * smooth(1.5, 5, d))
    dr = np.hypot(x - RING_C[0], y - RING_C[1]); isl = np.where(dr < RING_R, GRADE + 1.5 * (1 - smooth(4, 25, dr)), z); z = np.where(dr < RING_R, isl, z)
    d, zp = line_edge(DRIVE, x, y); z, w = grade(z, d, zp, 0, 20, .3); rk = rk * smooth(0, 8, d)
    d, zp = line_dist(SPUR, x, y); z, w = grade(z, d, zp, 5, 22, .3); rk = rk * smooth(5, 12, d)
    z, w = grade(z, np.abs(dr - RING_R), GRADE, RING_W / 2, 20, .3); rk = np.where(np.abs(dr - RING_R) < 12, 0, rk)
    if V3_ON[0]:                                              # v3's site levelled, fading out before v2's west yard (x -130), and its drive branch
        d = np.minimum.reduce([rect_dist(r, x, y) for r in (APRON[-1], WALK[-1], *YARDS[-len(V3_YARDS):])]); w = (1 - smooth(5, 70, d)) * smooth(-131, -165, x); z = z * (1 - w) + (GRADE - .3) * w; rk = rk * (1 - w)
        d, zp = line_dist(BRANCH, x, y); q, w = grade(z, d, zp, 5, 22, .3); out = smooth(RING_R + RING_W / 2, RING_R + RING_W / 2 + 6, dr); z = z + (q - z) * out; rk = rk * smooth(5, 12, d)      # the forecourt and its island keep their ground
    for r, b in ((APRON, 40), (WALK, 22)): d = rect_dist(r, x, y); w = smooth(0, b, d); z = np.where(d <= 0, -1.74, np.where(np.abs(dr - RING_R) < RING_W / 2, z, np.where((drive_edge(x, y) < -.25), z, z * w + -1.70 * (1 - w))))
    return (z, np.clip(rk, 0, 1)) if rock else z


def slope(x, y, e=1.): return np.hypot((height(x + e, y) - height(x - e, y)) / (2 * e), (height(x, y + e) - height(x, y - e)) / (2 * e))


# ------------------------------------------------------------ land cover
def corridor(x, y):
    """1 inside the view corridor from the big window to the lake, 0 outside."""
    t = np.maximum(-27 - y, 0); c = 56 + .02 * t; hw = 62 + .20 * t; q = np.where(y < -20, 1 - smooth(hw - 14, hw + 14, np.minimum(np.abs(x - c), np.abs(x - c - V1_DX)) + 9 * noise(x / 40, y / 40, 101)), 0)
    return np.maximum(q, corridor3(x, y)) if V3_ON[0] else q


def corridor3(x, y):
    """The same before v3."""
    t = np.maximum(-27 - y, 0); c = V3_DX + 35.4 + .02 * t; hw = 44 + .20 * t; return np.where(y < -20, 1 - smooth(hw - 14, hw + 14, np.abs(x - c) + 9 * noise(x / 40, y / 40, 101)), 0)


def canopy(x, y):
    """Tree cover density 0..1."""
    x, y = np.asarray(x, float), np.asarray(y, float); dw = rect_dist(WALLS, x, y) + 9 * noise(x / 34, y / 34, 111); z = height(x, y); c = smooth(66, 96, dw) * (1 - .93 * corridor(x, y)); c = c * smooth(-.5, 4, drive_edge(x, y)) * smooth(0, 5, path_edge(x, y)) * smooth(10, 16, line_dist(ROAD, x, y)[0]) * smooth(WATER + .8, WATER + 2.6, z) * smooth(RING_R + 9, RING_R + 22, np.hypot(x - RING_C[0], y - RING_C[1]) + 5 * noise(x / 22, y / 22, 121))
    return c * (1 - .5 * smooth(.28, .5, fbm(x / 190, y / 190, 131, 3)))


def cover(x, y):
    """Vertex colour weights (rock, forest floor, gravel); what is left is meadow."""
    z, rk = height(x, y, True); g = canopy(x, y); g = smooth(.12, .55, g); moss = .75 + .25 * noise(x / 8, y / 8, 141); rk = np.clip(rk * 1.15 * moss, 0, 1)
    de, pe, rd = drive_edge(x, y), path_edge(x, y), line_dist(ROAD, x, y)[0] - 10; b = np.maximum.reduce([1 - smooth(.4, 2.6, de + .8 * noise(x / 3, y / 3, 151)), .85 * (1 - smooth(-.6, .9, pe + .5 * noise(x / 2.2, y / 2.2, 161))), 1 - smooth(-1, 3, rd + noise(x / 4, y / 4, 171))]); b = np.where(np.hypot(x - LOOK[0], y - LOOK[1]) < 15, 0, b)
    lake = smooth(WATER + 1.2, WATER - 1.5, z); sand = lake * smooth(-.1, .3, fbm(x / 50, y / 50, 181, 2)); rk = np.maximum(rk, lake - sand); b = np.maximum(b, sand); rk = rk * (1 - b); g = g * (1 - b) * (1 - rk); return np.clip(np.stack([rk, g, b], -1), 0, 1)
