"""The stone kit as watertight solids: sawn bars and plain blocks, every one made by through saw passes plus a few plunge cuts.

Kit axes of every solid made here (inches, right-handed): x along the piece, y inward from the weather face (walls: level;
roof: square to the slope), z up (roof: up the slope). Planks, ribs and blocks use x along, y north, z up.

Wall skin   a granite bar: wash and level land on top, upstand behind them, a hooked tail that lies in the sandstone bed
            joint, and a saw kerf in each end for a loose baffle. It bears on the land of the bar below.
Roof skin   the v2 Z section on an 18 in plan course, with a land that carries the bar above, a level heel that sits in a
            rebate of the plank, and the v2 side lap cut with a saw (no raised rib; the gutter is a slot).
Sandstone   a rebated bar behind the skin, plain blocks elsewhere; planks are bars with plumb beds, one rebate and two seats.

The functions block(), backing(), special(), make() return the same solids in the axes the shop drawings were written for
(u along, s up, n inward), as before."""
import math
from functools import lru_cache
from pathlib import Path
import numpy as np
import trimesh
from manifold3d import Manifold, CrossSection, Mesh
from .model import House, ROOT

IN = 1.0
SWAP = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0]], float)        # kit axes <-> drawing axes (u, s, n)
SKEW = 9.0                                                                  # flat-arch joints lean this far in one course; a skewback starts above the upstand of the course below


def _xf(m, T): return m.transform(T)


def _ccw(p):
    p = np.array(p, float); a = 0.5 * np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])
    return p if a > 0 else p[::-1]


def _cs(*polys): return sum((CrossSection([_ccw(p)]) for p in polys[1:]), CrossSection([_ccw(polys[0])]))


def bar(sec, x0, x1):
    """Prism of a (y, z) section (polygon or CrossSection) from x0 to x1."""
    m = Manifold.extrude(sec if isinstance(sec, CrossSection) else _cs(sec), x1 - x0)
    return m.transform(np.array([[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0]], float))


def slab(outline, y0, y1):
    """Prism of an (x, z) outline from y0 to y1."""
    m = Manifold.extrude(outline if isinstance(outline, CrossSection) else _cs(outline), y1 - y0)
    return m.transform(np.array([[1, 0, 0, 0], [0, 0, -1, y1], [0, 1, 0, 0]], float))


def cube(x0, y0, z0, x1, y1, z1): return Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def _extrude_u(poly, u0, u1): return bar(poly, u0, u1).transform(SWAP)       # drawing axes (u, s, n)


def _box(u0, u1, s0, s1, n0, n1): return Manifold.cube((u1 - u0, s1 - s0, n1 - n0)).translate((u0, s0, n0))


class Joint:
    """Shared numbers for one family (roof or wall)."""
    def __init__(self, h: House, kind):
        self.kind = kind; self.u = h.p["stone_unit"][kind]; self.__dict__.update(self.u)
        self.angle = math.degrees(h.pitch) if kind == "roof" else 90.0          # inclination of the s axis
        # the shoulder rises inward at fall_deg above horizontal. In (n, s): horizontal inward direction is
        # (sin a, cos a); up is (-cos a, sin a) because n points inward and the outward normal points up on a roof.
        a = math.radians(self.angle); f = math.radians(self.fall_deg)
        d = (math.cos(f) * math.sin(a) - math.sin(f) * math.cos(a), math.cos(f) * math.cos(a) + math.sin(f) * math.sin(a))
        self.slope = d[1] / d[0]                                               # ds/dn along the shoulder
        self.cs, self.sn = math.cos(a), math.sin(a); self.tanf = math.tan(f)
        r = h.p["roof"]; self.plank_t, self.cavity = r["plank_in"], (r["cavity_in"] if kind == "roof" else self.u.get("cavity", .5))
        self.cover = self.side_lip - self.rib - self.gap                       # stone in front of the side-joint water stop
        self.tanp = h.tan                                                      # roof pitch: the gable skin is cut to it
        self.plank_hall = r.get("plank_hall_in", r["plank_in"]); self.drop = (self.plank_hall - self.plank_t) / math.cos(h.pitch)   # hall planks are thicker downward
        # plank seat: 6 in north of the lower bed, and this far above the wing soffit line at that bed, which puts every seat on a wall course joint
        self.seat = (6.0, h.tan * 372 - r["plank_z0"] * 12)
        self.ridge_h = r["plank_z0"] * 12 + h.tan * (h.D * 6 - 6) + self.plank_t / math.cos(h.pitch) - 21 * 36 + 1      # ridge plank: from the top of wall course 35 to 1 in above the top arris of the last plank
        self.rake0 = r["plank_z0"] * 12 - h.tan * 360                         # plank soffit above the bed of a rake bar at its low end (the bar starts 360 in + 18 in a course back from the wall face)
        self.cope = math.floor(r["plank_z0"] * 12 - self.drop - h.tan * h.ts * 12 - 18 * 21 - .25)     # wall-head course: height left at its outer face under the hall planks

    def world(self, n, s):
        """(n, s) -> (horizontal inward, vertical up)."""
        a = math.radians(self.angle)
        return n * math.sin(a) + s * math.cos(a), -n * math.cos(a) + s * math.sin(a)

    def ns(self, y, z):
        """(horizontal inward, vertical up) -> (n, s)."""
        return y * self.sn - z * self.cs, y * self.cs + z * self.sn


# ------------------------------------------------------------ sections (n, s)
def wall_section(J):
    """Wall bar: bed, rebate over the upstand below, back, hooked tail, upstand, level land, wash."""
    g, c, t, lip, tf = J.gap, J.course, J.t, J.lip, J.lip + J.gap; e = t + J.tail; a = c + g; b = a + J.tail_t
    return [(0, 0), (lip, 0), (lip, J.lap + g), (t, J.lap + g), (t, a), (e, a), (e, b + J.lug_h), (e - J.lug, b + J.lug_h), (e - J.lug, b), (t, b),
            (t, c + J.lap), (tf, c + J.lap), (tf, c), (J.land, c), (0, c - J.land * J.tanf)]


def sand_section(J, depth=24.0):
    """Sandstone bar behind the wall skin, y from its outer face: the rebate in its bed takes the tail and lug of the granite course below."""
    g = J.gap; r1 = g + J.tail_t + g; rw = J.t + J.tail - (J.t + J.cavity) + g
    return [(0, r1), (J.nib, r1), (J.nib, r1 + J.lug_h), (rw, r1 + J.lug_h), (rw, 0), (depth, 0), (depth, J.course), (0, J.course)]


def head_section(J, depth=36.0):
    """Through-wall flat-arch stone: flat soffit, the wall bar's wash, land and upstand on top."""
    c, tf = J.course, J.lip + J.gap
    return [(0, 0), (depth, 0), (depth, c), (J.t, c), (J.t, c + J.lap), (tf, c + J.lap), (tf, c), (J.land, c), (0, c - J.land * J.tanf)]


def sill_section(J, depth=36.0, flat=False, nose=3.0):
    """One-piece sill through the wall: wash falling outward from the glass line (flat for a door), nose, and one rebate
    over the upstand, tail and lug of the course below."""
    c, g = J.course, J.gap; r = J.t + J.tail + g; top = [(depth, c), (-nose, c), (-nose, c - 5), (0, c - 5)] if flat else \
        [(depth, c), (depth - 5, c), (-nose, c - (depth - 5 + nose) * J.tanf), (-nose, c - (depth - 5 + nose) * J.tanf - 5), (0, c - (depth - 5 + nose) * J.tanf - 5)]
    return [(0, 0), (J.lip, 0), (J.lip, J.lap + g), (r, J.lap + g), (r, 0), (depth, 0)] + top


def roof_section(J, kind="field", end=False):
    """Roof bar as a CrossSection. field: v2 Z section + land + heel. eave: solid square nose, heel and toe heel.
    ridge: weather face carried up to a plumb cut near the ridge, short heel on the ridge plank. end: the ridge bar at a
    gable, which runs on to the ridge line under the saddle so that the two slopes close the gap between them (a number:
    that far past half a joint short of the ridge line)."""
    g, c, lip, t, ns, k = J.gap, J.course, J.lip, J.t, J.nose, J.slope; sh = lambda n: k * n; tf = lip + g; rear0 = sh(tf) + J.lap + g; top = c + sh(tf) + J.lap
    K = J.sn / J.cs; zu = lambda y: K * y - t / J.cs; step = 18.0; drop = step * K                                  # underside of the bar, plan step of one course
    def heel(y0, y1, floor): return [J.ns(y0, zu(y0) + 1), J.ns(y0, floor), J.ns(y1, floor), J.ns(y1, zu(y1) + 1)]
    y0 = 2 * step; floor = K * y0 - (t + J.cavity) / J.cs - J.heel_stop                                               # level floor of the plank rebate
    land = [(lip - J.land, c + sh(lip - J.land)), (lip, c + sh(lip)), (lip, c + sh(lip) + g), (lip - J.land, c + sh(lip - J.land) + g)]
    if kind == "ridge":
        yc = 2 * step - J.ridge_gap; s0, s1 = yc / J.cs, (yc - t * J.sn) / J.cs; zf = K * (2 * step - 6) - (t + J.cavity) / J.cs - (J.heel_stop - 1)      # heel floor: the bed of the channel in the ridge plank, which stands 1 in above the top arris of the last plank
        ye = yc if end is False else 2 * step - g / 2 + (0 if end is True else end); on = [J.ns(ye, zu(ye)), J.ns(ye, K * yc)] if end is not False else []
        return _cs([(-ns, sh(-ns) + g), (lip, sh(lip) + g), (lip, rear0), (t, rear0), (t, s1)] + on + [(0, s0), (0, c)], [J.ns(yc - 2.6, zu(yc - 2.6) + 1), J.ns(yc - 2.6, zf), J.ns(ye, zf), J.ns(ye, zu(ye) + 1)])
    low = [(0, 0), (t, 0)] if kind == "eave" else [(-ns, sh(-ns) + g), (lip, sh(lip) + g), (lip, rear0)]
    P = low + [(t, rear0), (t, top), (tf, top), (tf, c + sh(tf)), (0, c)]
    S = _cs(P, land, heel(y0, y0 + J.heel, floor))
    return S + _cs(heel(y0 - step, y0 - step + J.heel, floor - drop)) if kind == "eave" else S


def profile(J):
    """Field bar section in (n, s) for the drawings: outline of the wall bar, or of the roof bar with its land and heel."""
    if J.kind == "wall": return _ccw(wall_section(J))
    return _ccw(max(roof_section(J).to_polygons(), key=len))


def plank_section(J, t=None, groove=True):
    """Roof plank in (y, z): plumb beds, sloping faces; y from its lower bed, z from the wing soffit line there. A plank
    thicker than the wing plank grows downward. The rebate in the top is level: it takes the heel of the granite bar."""
    t = t or J.plank_t; K = J.sn / J.cs; W = 18.0 - J.gap; T = J.plank_t / J.cs; d = (t - J.plank_t) / J.cs; top = lambda y: K * y + T; a = 6.0; b = a + J.heel + .25
    P = [(0, -d), (W, K * W - d), (W, top(W))] + ([(b, top(b)), (b, top(a) - J.heel_stop), (a, top(a) - J.heel_stop), (a, top(a))] if groove else []) + [(0, top(0))]
    return P


# ------------------------------------------------------------ wall pieces
def kerf(J, x0, x1, z0=-1.0, z1=None, up=0.0, y0=0.0):
    """Saw kerf for the baffle between x0 and x1: a slot leaning inward at the fall angle, `cover` behind the face at the bed.
    up: the course it serves starts this far below z = 0. y0: where the weather face is."""
    z1 = J.course + J.lap + 1 if z1 is None else z1; w = J.groove_w / 2; n = lambda z: y0 + J.cover + w + (z + up) * J.tanf
    return bar([(n(z0) - w, z0), (n(z0) + w, z0), (n(z1) + w, z1), (n(z1) - w, z1)], x0, x1)


def wall_bar(J, L=None, kerfs=(True, True), skew=None, rake=None):
    """Wall skin bar. kerfs: baffle kerf in the left and right end. skew 'L'/'R': that end cut back to seat a flat arch.
    rake 'L'/'R'/'A': top cut to the roof line rising from that end, rake_gap under the plank soffit (A: both, the apex
    stone; it is whole, and the ridge plank is cut to pass over it)."""
    L = L or J.width; m = bar(wall_section(J), 0, L); d = J.groove_d; top = J.course + J.lap + 2; K = J.tanp; h0 = J.lap + J.gap; r0 = J.rake0 - J.rake_gap
    if kerfs[0]: m -= kerf(J, -.01, d)
    if kerfs[1]: m -= kerf(J, L - d, L + .01)
    if skew == "R": m -= slab([(L, h0), (L + 1, h0), (L + 1, J.course), (L - SKEW, J.course)], -1, J.t + J.cavity)
    if skew == "L": m -= slab([(0, h0), (SKEW, J.course), (-1, J.course), (-1, h0)], -1, J.t + J.cavity)
    if rake in ("L", "A"): m ^= slab([(-r0 / K, 0), (L + 1, 0), (L + 1, top), (min((top - r0) / K, L + 1), top)], -1, J.t + J.tail + 1)
    if rake in ("R", "A"): m ^= slab([(L + r0 / K, 0), (max(L - (top - r0) / K, -1), top), (-1, top), (-1, 0)], -1, J.t + J.tail + 1)
    return m


def baffle(J):
    """Loose granite strip that closes a vertical skin joint: stands in the two kerfs, leaning with them."""
    return cube(-J.groove_d + .125, -.1875, 0, J.groove_d - .125, .1875, (J.course + J.lap) / math.cos(math.radians(J.fall_deg)) - .25)


def sand_bar(J, L, depth=24.0, cope=False):
    """Rebated sandstone bar. cope: wall-head course, its top outer arris sawn off parallel to the roof so the planks pass over it."""
    S = _cs(sand_section(J, depth)); c = J.course + 1
    return bar(S - _cs([(-1, J.cope - J.tanp), ((c - J.cope) / J.tanp, c), (-1, c)]) if cope else S, 0, L)


def cuboid(a, b, c=21.0): return cube(0, 0, 0, a, b, c)


def pier_block(J, wx, ly, flags=()):
    """Plain pier block (wx along the wall, ly deep, back face at y = ly) with what the skin needs from it.
    'a'/'b': baffle kerfs in the left/right side (the course beside it and the top of the course below);
    'na'/'nb': skewback for a flat arch on that side; 'ca'/'cb': kerfs in the back face for the gable skin at that corner."""
    m = cuboid(wx, ly, J.course); d = J.groove_d; y0 = ly - J.t - J.cavity; c = J.course; h0 = J.lap + J.gap
    for f in flags:
        if f in "ab":
            x0, x1 = (-.01, d) if f == "a" else (wx - d, wx + .01); m -= kerf(J, x0, x1, -1, c + 1, y0=y0) + kerf(J, x0, x1, -1, J.lap + .5, up=c, y0=y0)
        elif f[0] == "n":
            m -= slab([(-1, h0), (0, h0), (SKEW, c), (-1, c)] if f[1] == "a" else [(wx, h0), (wx + 1, h0), (wx + 1, c), (wx - SKEW, c)], y0 - 1, ly + .01)
        else:                                                   # gable skin meets the back face: the same kerfs turned a quarter turn
            q = (kerf(J, -.01, d, -1, c + 1) + kerf(J, -.01, d, -1, J.lap + .5, up=c)).transform(np.array([[0, 1, 0, 0], [-1, 0, 0, ly], [0, 0, 1, 0]], float))
            m -= q if f[1] == "a" else q.mirror((1, 0, 0)).translate((wx, 0, 0))
    return m


def head(J, kind, w=24.0, depth=36.0):
    """Flat-arch stone, soffit from x = 0 to w. 'VL'/'VR': voussoir leaning left/right; 'VLe'/'VRe': the end one, whose nose
    sits in the skewback of the pier or skin (granite zone only) and whose upstand stops at the jamb; 'K': key."""
    c = J.course; t = c + J.lap + 1; s = SKEW; A = lambda P: slab(P, -1, depth + 1); m = bar(head_section(J, depth), -s - 1, w + s + 1); h0 = J.lap + J.gap
    if kind == "K": return m ^ A([(0, 0), (w, 0), (w + s, c), (w + s, t), (-s, t), (-s, c)])
    left = kind.startswith("VL"); P = [(0, 0), (w, 0), (w - s, c), (w - s, t), (-s, t), (-s, c)]
    if kind.endswith("e"): cut = slab([(0, 0), (w, 0), (w - s, c), (w - s, t), (0, t), (0, c), (-s, c), (0, h0)], -1, J.t + J.cavity) + slab([(0, 0), (w, 0), (w - s, c), (w - s, t), (0, t)], J.t + J.cavity, depth + 1)
    else: cut = A(P)
    m ^= cut
    return m if left else m.mirror((1, 0, 0)).translate((w, 0, 0))


def sill(J, L, flat=False, depth=36.0): return bar(sill_section(J, depth, flat), 0, L)


# ------------------------------------------------------------ roof pieces
def roof_bar(J, kind="field", L=None, left=True, right=True, leg=None, top=False, end=False, over=False):
    """Roof bar of nominal length L. left: ledge and gutter slot under the neighbour's lip; right: lip over the neighbour.
    A plain end is square. leg 'L'/'R': verge bar, with a leg that covers the plank ends; top: the leg stops at a plumb
    cut (True: short of the heel of the top course; a number: that far up the slope in plan). end: see roof_section; the
    joint between the two slopes is stepped, so that no straight line passes it: the last 6 in of a bar with a square left
    end reach past the ridge line, and the last 6 in of a bar with a square right end stop short like any top bar.
    over: an eave bar whose right lip lies on a hall bar that has a course below it: the lip is cut to clear that course."""
    w = L or J.width; g, sl, lp = J.gap, J.side_lip, J.side_lap; S0, S1 = -60, 120; m = bar(roof_section(J, kind, end), 0, w + (lp if right else 0)); k = J.slope; c = J.course
    if end and not left: m += bar(roof_section(J, kind, J.ridge_gap - g / 2), 0, 6)
    if end and not right: m = bar(roof_section(J, kind, end), 0, w - 6 - g) + bar(roof_section(J, kind), w - 6 - g - .01, w)
    if kind != "ridge":                                                  # weep through the land, where the gutter of the course above empties
        a = lp / 2 + g + .5 + w / 2; n0, n1 = J.lip - J.land - .01, J.lip + .01
        if w > 30: m -= bar([(n0, c + k * n0 - .01), (n1, c + k * n1 - .01), (n1, c + k * n1 + g + .1), (n0, c + k * n0 + g + .1)], a - .75, a + .75)
    if right: m -= cube(w - g, sl, S0, w + lp + 1, 80, S1)                # lower layer stops short: the neighbour's ledge lies there
    if over: m -= bar([(-9, -30), (20, -30), (20, 20 * k + g), (-9, -9 * k + g)], w - g, w + lp + 1)
    if left:
        m -= cube(-1, -10, S0, lp + g, sl + g, S1); gx = lp / 2 + g + .5
        m -= cube(gx - J.groove_w / 2, sl, S0, gx + J.groove_w / 2, sl + g + J.groove_d, S1)
    if leg:                                                              # an eave bar's leg starts at the nose
        s0 = 0 if kind == "eave" else k * (J.lip + g) + J.lap + g + .2; x0 = 0 if leg == "L" else w - 6; yc = 54 - J.ridge_gap - 2.8 if top is True else top
        q = cube(x0, J.t - .01, s0, x0 + 6, J.t + J.cavity + J.plank_t + (1. if top is True else .5), c + k * (J.lip + g) + J.lap)    # the last leg under the ridge hangs half an inch lower: it closes the corner between the apex stone, the ridge plank and the top plank
        m += q ^ bar([J.ns(-99, -99), J.ns(yc, -99), J.ns(yc, 199), J.ns(-99, 199)], x0 - 1, x0 + 7) if top else q
    return m


def saddle(h, J, w=None, right=True, left=True):
    """Ridge saddle over both slopes, bearing on the top course faces. Drawing axes: section in x, y; length along z."""
    w = w or J.width; L, T = 22.0, 11.25; cp, sp = math.cos(h.pitch), math.sin(h.pitch)
    pt = lambda d, n, side: (side * (d * cp + n * sp), -d * sp + n * cp)             # d down the slope from the apex, n outward from the top course face
    prof = [(0, T / cp), pt(L, T, 1), pt(L, 0, 1), pt(2, 0, 1), pt(2, 0, -1), pt(L, 0, -1), pt(L, T, -1)]
    lay = lambda n0, n1, z0, z1: Manifold.extrude(CrossSection([_ccw([(0, n1 / cp), pt(L, n1, 1), pt(L, n0, 1), (0, n0 / cp), pt(L, n0, -1), pt(L, n1, -1)])]), z1 - z0).translate((0, 0, z0))
    g, lp, md = J.gap, J.side_lap, 5.5                          # outer layer md..T laps the neighbour, inner layer carries the gutter slot
    m = Manifold.extrude(CrossSection([_ccw(prof)]), w - (g if right else 0))
    if left: m -= lay(md, T + 1, -1, lp + g) + lay(md - J.groove_d, md + .01, lp / 2 + g, lp / 2 + g + J.groove_w)
    if right: m += lay(md + g, T, w - g - .01, w + lp)
    return m


def plank(J, L, t=None, seats=((0, 18), (-18, 0)), groove=True):
    """Roof plank of length L. seats: (x0, x1) stretches of the soffit cut level and plumb to sit on a stepped support;
    a negative value counts back from the far end."""
    m = bar(plank_section(J, t, groove), 0, L)
    for a, b in seats: m -= cube(a if a >= 0 else L + a, J.seat[0], -40, b if b > 0 else L + b, 40, J.seat[1])
    return m


def ridge_plank(J, L, hgt=None, end=None):
    """Bar on the crown blocks under the ridge: a level channel in its top is the bed for the short heels of both top courses.
    end (a, b): at a gable the soffit of the first a inches is cut up by b, so that the bar passes over the apex stone of the
    skin with no notch through the skin beside it."""
    W = 12.0 - J.gap; a = 2.0 - J.gap / 2; hgt = hgt or J.ridge_h
    m = bar([(0, 0), (W, 0), (W, hgt), (W - a, hgt), (W - a, hgt - J.heel_stop), (a, hgt - J.heel_stop), (a, hgt), (0, hgt)], 0, L)
    return m - cube(-1, -1, -1, end[0], W + 1, end[1]) if end else m


# ------------------------------------------------------------ ribs and the kitchen arch
def on_lattice(h):
    """True if this house stands on the kit lattice: 18 in of plan to one 21 in wall course, the plank line through the
    lattice, 24 in of sandstone, 50 ft deep. Then its stones are the catalogue's. Design studies also try houses that are not."""
    r, w = h.p["roof"], h.p["stone_unit"]["wall"]
    return abs(h.tan - 7 / 6) < 1e-6 and abs(r["plank_z0"] * 12 - 421) < 1e-3 and abs(h.ts - 2) < 1e-9 and abs(h.D - 50) < 1e-9 and w["course"] == 21 and w["width"] == 36


def pier_edge(nose, k):
    """Outer edge (in, negative outward from the inner wall face) of pier course k for a pier whose nose is at `nose`.
    The top courses step back with the roof to seat the planks; a pier shallower than the eave is corbelled out to it in two courses."""
    ke = int((nose + 348) // 18); return 18 * k - 348 if k >= ke else (nose + 18 * ke - 348) / 2 if k == ke - 1 else nose


def rib_stones(h):
    """One half of one rib leaf from the wall to the crown, as stones: dicts of code, name, poly (y, z in inches), order.
    Springers (tas-de-charge) are level-bedded courses of the wall, one stone each, from the outer sandstone face to the soffit.
    Above plank level one ring of wedges: joints square to the soffit, tops cut to the hall planks with one level seat each.
    Past the last seat the wedges have level tops and meet at a plumb crown joint. The soffit is the v2 curve in chords.
    Also returns the joints (foot on the soffit, head) for the thrust line."""
    J = Joint(h, "roof"); c = 21.0; r = h.p["rib"]; tan = h.tan; mid = h.D * 6
    P = np.array([(0.0, r["spring_z"] * 12), np.array(r["control"]) * 12.0, (mid, h.z_plank(h.D / 2) * 12 - r["apex_depth"] * 12)])
    B = lambda t: np.outer((1 - t) ** 2, P[0]) + np.outer(2 * t * (1 - t), P[1]) + np.outer(t * t, P[2]); T = np.linspace(0, 1, 40001); C = B(T); top = int(np.argmax(C[:, 1]))
    yi = lambda z: 0.0 if z <= P[0][1] else float(np.interp(z, C[:top + 1, 1], C[:top + 1, 0]))                      # soffit y at height z (rising part)
    zp = lambda y: h.z_plank(0) * 12 - J.drop + tan * y                                                           # underside of the hall planks
    nose = lambda j: (18.0 * j - 366, c * j); horn = lambda j: ((c * j - zp(0)) / tan, c * j); O = lambda j: (18.0 * j - 353, zp(18.0 * j - 353))
    def foot(o): i = int(np.argmin(((C - o) ** 2).sum(1))); return i
    ks = math.ceil(348 / 18 + 1e-9); k0 = math.floor(P[0][1] / c); jc = math.ceil((P[2][1] + 40) / c); out = []; joints = []
    for k in range(k0, ks):                                                                                       # springers
        z0, z1 = c * k, c * k + c; a = max(-h.ts * 12, 18.0 * k - 348); q = [(a, z0), (yi(z0), z0)] + ([tuple(P[0])] if z0 < P[0][1] < z1 else []) + [(yi(z1), z1), (a, z1)]
        out.append(dict(code=f"RS{k}", name=f"Rib springer, course {k}", poly=q, order=k - k0)); joints.append(((yi(z1), z1), (a, z1)))
    F = {j: foot(O(j)) for j in range(ks + 1, jc)}; f = lambda j: tuple(C[F[j]]); j0 = ks + 1
    out.append(dict(code=f"RK{ks}", name="Rib skewback", poly=[(18.0 * ks - 348, c * ks), (yi(c * ks), c * ks), f(j0), O(j0), horn(j0), nose(j0)], order=ks - k0))
    for j in range(j0 + 1, jc):                                                                                   # ring wedges, one plank seat each
        out.append(dict(code=f"RW{j}", name=f"Rib wedge under plank {j}", poly=[f(j - 1), f(j), O(j), horn(j), nose(j), (nose(j)[0], zp(nose(j)[0])), O(j - 1)], order=j - 1 - k0))
    for j in range(j0, jc): joints.append((f(j), O(j)))
    i0 = F[jc - 1]; arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C[i0:], axis=0), axis=1))]; n = max(2, round(arc[-1] / 26)); zt = c * jc; S = []
    for q in range(1, n):
        i = i0 + int(np.searchsorted(arc, arc[-1] * q / n)); d = C[i + 1] - C[i - 1]; nrm = np.array((-d[1], d[0])) / np.linalg.norm(d); S.append((tuple(C[i]), tuple(C[i] + nrm * (zt - C[i][1]) / nrm[1])))
    S.append((tuple(P[2]), (mid, zt))); prev = (f(jc - 1), None)
    for q, (a, b) in enumerate(S):
        q0 = [prev[0], a, b] + ([prev[1]] if prev[1] else [nose(jc), (nose(jc)[0], zp(nose(jc)[0])), O(jc - 1)])
        out.append(dict(code=f"RC{q + 1}", name="Rib crown wedge" if q < n - 1 else "Rib key, half", poly=q0, order=jc - 1 - k0 + q)); joints.append((a, b)); prev = (a, b)
    return out, joints, dict(crown=jc, top=zt, plane=zp, soffit=C)


def arch_stones(h, n=8, depth=30.0, thick=24.0):
    """Kitchen arch in the east cross wall. One ring of equal voussoirs on the circle of the opening; the courses around it
    are closed with stones cut to the back of the ring. s runs along the wall from 3 ft before the opening; the pocket of
    the bridge girder falls in this stretch. Returns the voussoir outline (about the circle centre), the centre, the angles
    and the fill stones (code, name, poly (s, z), flip: the mirror image of this type, set turned half round)."""
    o = next(q for q in h.openings if q.kind == "arch"); w = o.w * 6; z1 = o.z1 * 12; sp = 96.0; r = z1 - sp; R = (w * w + r * r) / (2 * r); a0 = math.asin(w / R); m = 36 + w; zc = z1 - R; da = 2 * a0 / n
    pt = lambda rad, a, cx=m, cz=zc: (cx + rad * math.sin(a), cz + rad * math.cos(a)); arcp = [pt(R, -a0 + 2 * a0 * i / (6 * n)) for i in range(6 * n + 1)]
    vous = [pt(R, -da / 2 + da * q / 6, 0, 0) for q in range(7)] + [pt(R + depth, da / 2, 0, 0), pt(R + depth, -da / 2, 0, 0)]
    ring = _cs(arcp + [pt(R + depth, a0 - da * i) for i in range(n + 1)]); hole = _cs([(36, -1), (36 + 2 * w, -1)] + arcp[::-1]); k0, k1 = math.floor(sp / 21), math.ceil((z1 + depth) / 21); W = 2 * m
    fill = _cs([(0, 21 * k0), (m, 21 * k0), (m, 21 * k1), (0, 21 * k1)]) - hole - ring; y = h.D * 6 - 33; pocket = _cs([(W - y - 9, 142), (W - y + 9, 142), (W - y + 9, 21 * k1 + 1), (W - y - 9, 21 * k1 + 1)])
    out = []; ok = lambda q: abs(CrossSection([_ccw(q)]).area()) > 150 and np.ptp(np.array(q)[:, 1]) > 5; thin = []
    for k in range(k0, k1):
        band = fill ^ _cs([(-1, 21 * k), (W, 21 * k), (W, 21 * k + 21), (-1, 21 * k + 21)])
        for a in range(0, int(m), 36):
            cell = band ^ _cs([(a, 0), (a + 36, 0), (a + 36, 999), (a, 999)]) if 21 * k + 21 > zc + R + depth - 12 else band if a == 0 else None      # only the course over the crown is long enough to need perpends
            for q in (cell.to_polygons() if cell is not None else []):
                if not ok(q): thin += [a] if k == k1 - 1 else []; continue
                q = np.array(q); i = len(out); rect = len(q) == 4 and abs(abs(CrossSection([q]).area()) - np.ptp(q[:, 0]) * 21) < 1e-6; code = f"SC{round(np.ptp(q[:, 0]))}" if rect else f"AF{k}{'abcdef'[a // 36]}"
                name = "Stone beside the kitchen arch, course %d" % k; out.append(dict(code=code, name=name, poly=q * (-1, 1) + (W, 0), flip=True, k=k))               # the far half: mirror images
                cut = (CrossSection([q]) - pocket).to_polygons(); same = len(cut) == 1 and abs(abs(CrossSection(cut).area()) - abs(CrossSection([q]).area())) < 1e-6
                if same: out.append(dict(code=code, name=name, poly=q, flip=False, k=k))
                else: out += [dict(code=f"AF{k}{'abcdef'[a // 36]}p{t or ''}", name=name + ", at the girder pocket", poly=np.array(c), flip=False, k=k) for t, c in enumerate(cut) if ok(c)]
    cap = None
    if thin:                                                             # over the crown the last band is a feather edge: there the course above is cut to the back of the ring instead
        sa = min(thin); cap = (sa, W - sa); q = np.array((_cs([(sa, 21 * k1 - 21), (m, 21 * k1 - 21), (m, 21 * k1 + 21), (sa, 21 * k1 + 21)]) - hole - ring).to_polygons()[0]); code = f"AF{k1}{'abcdef'[sa // 36]}"
        out += [dict(code=code, name="Stone over the crown of the kitchen arch", poly=q * (-1, 1) + (W, 0), flip=True, k=k1), dict(code=code, name="Stone over the crown of the kitchen arch", poly=q, flip=False, k=k1)]
    return dict(vous=vous, centre=(m, zc), angles=[-a0 + da * (i + .5) for i in range(n)], fill=out, k=(k0, k1), width=W, thick=thick, cap=cap)


# ------------------------------------------------------------ the catalogue
PIER_FLAGS = [(), ("a",), ("b",), ("na",), ("nb",), ("a", "b"), ("a", "nb"), ("na", "b"), ("na", "nb"), ("ca",), ("cb",)]


class Kit:
    """Every stone type of the house, by code. solid(code) is the stone in kit axes, inches. Nothing in the build is cut to
    fit: a piece is one of these solids turned and moved into place.
    pile: which kit axes are the piece's length, height and depth when it waits in the yard; lie: which of those points up."""
    def __init__(self, h):
        self.h = h; W, R = self.W, self.R = Joint(h, "wall"), Joint(h, "roof"); self.types = {}; self._m = {}; g = R.gap; c = W.course
        def add(code, name, kind, mat, fn, pile="xzy", lie="s"): assert code not in self.types, code; self.types[code] = dict(name=name, kind=kind, mat=mat, fn=fn, pile=pile, lie=lie)
        G, S = ("granite_wall", "granite"), ("sandstone_wall", "sandstone")
        # granite wall skin
        for L in (36, 18):
            add(f"WB{L}", f"Wall bar, {L} in", *G, lambda L=L: wall_bar(W, L))
            for e in "LR": add(f"WB{L}s{e}", f"Wall bar, {L} in, {'left' if e == 'L' else 'right'} end cut back to seat a flat arch", *G, lambda L=L, e=e: wall_bar(W, L, (e == "R", e == "L"), skew=e))
        add("WRL", "Gable rake bar, rising to the right", *G, lambda: wall_bar(W, 48, (False, True), rake="L")); add("WRR", "Gable rake bar, rising to the left", *G, lambda: wall_bar(W, 48, (True, False), rake="R"))
        add("WA60", "Gable apex stone", *G, lambda: wall_bar(W, 60, (False, False), rake="A")); add("BF", "Baffle strip for a vertical skin joint", "granite_baffle", "granite", lambda: baffle(W), "zyx")
        for k, n in (("VLe", "end voussoir, left"), ("VL", "voussoir, left"), ("VR", "voussoir, right"), ("VRe", "end voussoir, right")): add("H" + k, "Flat arch " + n, "granite_head", "granite", lambda k=k: head(W, k))
        for w in (24, 12): add(f"HK{w}", f"Flat arch key, {w} in soffit", "granite_head", "granite", lambda w=w: head(W, "K", w))
        for L in (72, 108):
            add(f"SL{L}", f"Window sill, {L} in, one piece through the wall", "granite_sill", "granite_smooth", lambda L=L: sill(W, L)); add(f"TH{L}", f"Door threshold, {L} in, one piece through the wall", "granite_sill", "granite_smooth", lambda L=L: sill(W, L, True))
        # granite blocks: plinth and piers. Plain blocks are named long side first; blocks that carry kerfs or a skewback are named width x depth
        for a, b in ((36, 36), (36, 24), (36, 18), (24, 24), (24, 18), (18, 18)): add(f"G{a}x{b}", f"Granite block {a} x {b}", "granite_pier", "granite", lambda a=a, b=b: cuboid(a, b, c))
        for a in (36, 24, 18):
            for b in (36, 24, 18):
                for f in PIER_FLAGS[1:]:
                    n = ", ".join({"a": "baffle kerfs left", "b": "baffle kerfs right", "na": "skewback left", "nb": "skewback right", "ca": "kerfs for the gable skin, left", "cb": "kerfs for the gable skin, right"}[q] for q in f)
                    add(f"G{a}x{b}" + "".join(f), f"Pier block {a} x {b}: {n}", "granite_pier", "granite", lambda a=a, b=b, f=f: pier_block(W, a, b, f))
        add("FT", "Footing block", "footing", "granite_smooth", lambda: cuboid(36, 30, 27))
        # sandstone walls
        for L in (36, 24, 18, 12):
            add(f"SR{L}", f"Sandstone bar behind the skin, {L} in", *S, lambda L=L: sand_bar(W, L)); add(f"ST{L}", f"Sandstone wall-head bar, {L} in", *S, lambda L=L: sand_bar(W, L, cope=True))
        add("SQ24", "Sandstone corner bar, 36 deep", *S, lambda: sand_bar(W, 24, 36.0))
        for L in (36, 30, 24, 18, 12): add(f"SC{L}", f"Sandstone block, {L} in", *S, lambda L=L: cuboid(L, 24, c))
        for L in (48, 54): add(f"LT{L}", f"Sandstone lintel, {L} in", *S, lambda L=L: cuboid(L, 24, c))
        add("SP18", "Sandstone block behind a girder pocket", *S, lambda: cuboid(18, 12, c))
        self.arch = A = arch_stones(h); add("AV", "Kitchen arch voussoir", *S, lambda: slab(A["vous"], 0, A["thick"]), "xyz")
        for d in A["fill"]:
            if d["code"] not in self.types: q = np.array(d["poly"]) * ((-1, 1) if d["flip"] else (1, 1)); add(d["code"], d["name"], *S, lambda q=q: slab(q - q.min(0), 0, A["thick"]))
        # ribs
        self.rib, self.rib_joints, self.rib_info = rib_stones(h); self.leaf = h.p["rib"]["leaf_in"]
        for d in self.rib: add(d["code"], d["name"], "sandstone_rib", "sandstone", lambda q=np.array(d["poly"]): bar(q - q.min(0), 0, self.leaf), "yxz")
        add("RL36", "Rib crown block", "sandstone_rib", "sandstone", lambda: bar([(0, 0), (36, 0), (36, c), (0, c)], 0, self.leaf), "yxz")
        # planks: seats at a rib or pier, at a cross wall, and the stopped seats of the end bay over the gable wall or the end pier
        fr, cr, e = 18.25, 30.25, 51 - g / 2; og, op, hp = (e - 24.25, e + .25), (e - 36.25, e + 18.25), 57.25; neg = lambda q: (-q[1], -q[0]); th = R.plank_hall
        P = [("P108", 108, None, ((0, fr), (-fr, 0))), ("P120", 120, None, ((0, cr), (-cr, 0))), ("P159gL", 159, None, (og, (-fr, 0))), ("P159gR", 159, None, ((0, fr), neg(og))), ("P159pL", 159, None, (op, (-fr, 0))), ("P159pR", 159, None, ((0, fr), neg(op))),
             ("PH144", 144, th, ((0, fr), (-fr, 0))), ("PH156", 156, th, ((0, cr), (-cr, 0)))]
        for code, L, t, seats in P: add(code, f"Roof plank, {L} in" + (f", {th:g} in thick" if t else ""), "sandstone_plank", "sandstone", lambda L=L, t=t, seats=seats: plank(R, L - g, t, seats), lie="n")
        for code, L, seats in [("E108", 108, P[0][3]), ("E120", 120, P[1][3]), ("E144", 144, P[6][3]), ("E156", 156, P[7][3]), ("E159L", 159, P[4][3]), ("E159R", 159, P[5][3]), ("E183L", 183, ((0, hp), (-fr, 0))), ("E183R", 183, ((0, fr), (-hp, 0)))]:
            add(code, f"Granite plank, {L} in, for an eave or the side of the hall roof", "granite_plank", "granite_roof", lambda L=L, seats=seats: plank(R, L - g, None, seats), lie="n")
        for L in (108, 120, 144, 156): add(f"RP{L}", f"Ridge plank, {L} in", "sandstone_plank", "sandstone", lambda L=L: ridge_plank(R, L - g))
        add("RP159", "Granite ridge plank at a gable, 159 in: cut to pass over the apex stone; its end shows between the verge legs", "granite_plank", "granite_roof", lambda: ridge_plank(R, 159 - g, end=(e - W.t - W.cavity - 24 + W.t + W.tail + .25, W.lap + W.rake_gap)))       # cut back to a quarter inch behind the tail of the apex stone
        # roof skin. L/R: that end is square (no lap); v: verge bar with a leg over the plank ends; H: half length
        N = dict(field=("R", "Roof bar", "granite_roof"), eave=("RE", "Roof eave bar", "granite_eave"), ridge=("RR", "Roof bar of the top course", "granite_roof"))
        for kind, (pre, name, k) in N.items():
            for suf, L, lf, rt, leg in (("F", 36, 1, 1, None), ("H", 18, 1, 1, None), ("FL", 36, 0, 1, None), ("FR", 36, 1, 0, None), ("HL", 18, 0, 1, None), ("HR", 18, 1, 0, None), ("FLv", 36, 0, 1, "L"), ("FRv", 36, 1, 0, "R"), ("HLv", 18, 0, 1, "L"), ("HRv", 18, 1, 0, "R")):
                n = name + (", half" if L == 18 else "") + ("" if lf and rt else ", %s end square" % ("left" if rt else "right")) + (", with verge leg" if leg else "")
                if leg and kind == "ridge":                                          # no leg on the top course: at a gable it runs on to the ridge line instead
                    add(pre + suf, name + (", half" if L == 18 else "") + ", at a gable: cut on the ridge line", k, "granite_roof", lambda L=L, lf=lf, rt=rt: roof_bar(R, "ridge", L, bool(lf), bool(rt), end=True), lie="n"); continue
                add(pre + suf, n, "granite_verge" if leg else k, "granite_roof", lambda kind=kind, L=L, lf=lf, rt=rt, leg=leg: roof_bar(R, kind, L, bool(lf), bool(rt), leg), lie="n")
                if leg and kind == "field":
                    add(pre + suf + "T", n + ", leg stopped at the ridge", "granite_verge", "granite_roof", lambda L=L, lf=lf, rt=rt, leg=leg: roof_bar(R, "field", L, bool(lf), bool(rt), leg, top=True), lie="n")
                    add(pre + suf + "S", n + ", leg stopped under the wing eave", "granite_verge", "granite_roof", lambda L=L, lf=lf, rt=rt, leg=leg: roof_bar(R, "field", L, bool(lf), bool(rt), leg, top=48 - g), lie="n")
        add("REFj", "Roof eave bar, right lip cut to lie on the lower hall roof", "granite_eave", "granite_roof", lambda: roof_bar(R, "eave", 36, over=True), lie="n")
        add("SD", "Ridge saddle", "granite_ridge", "granite_roof", lambda: saddle(h, R), "zyx"); add("SDa", "Ridge saddle, first of the run", "granite_ridge", "granite_roof", lambda: saddle(h, R, left=False), "zyx")
        add("SD18", "Ridge saddle, last of the run", "granite_ridge", "granite_roof", lambda: saddle(h, R, 18.0, right=False), "zyx")

    def solid(self, code):
        if code not in self._m: self._m[code] = self.types[code]["fn"]()
        return self._m[code]


# ------------------------------------------------------------ the same solids in the drawing axes (u, s, n)
def roof_axes(J):
    """Kit axes of a roof piece -> plan and height: (x, y, z) = (u, n, s) -> (u, horizontal up the slope, up)."""
    return np.array([[1, 0, 0, 0], [0, J.sn, J.cs, 0], [0, -J.cs, J.sn, 0]], float)


def from_world(J):
    """Plan and height -> drawing axes (u, s, n) of the roof: for planks, which are made level and plumb."""
    return np.array([[1, 0, 0, 0], [0, J.cs, J.sn, 0], [0, J.sn, -J.cs, 0]], float)


def volume(m): return float(m.volume())


def to_trimesh(m):
    q = m.to_mesh(); return trimesh.Trimesh(np.asarray(q.vert_properties)[:, :3], np.asarray(q.tri_verts), process=True)


def block(J: Joint, width=None, left=True, right=True, key=True, erode=0.0):
    """One field bar in drawing axes. Exposure = J.course. `key` is kept for old callers: the kit has no keys."""
    m = (wall_bar(J, width) if J.kind == "wall" else roof_bar(J, "field", width, left, right)).transform(SWAP)
    return m - _box(-80, 160, -60, 120, -20, erode / 25.4) if erode else m


def backing(J: Joint, width=None, depth=None, above=True):
    """Sandstone behind one bar, drawing axes. Wall: the course behind it and (above=True) the course over its tail.
    Roof: the plank that holds its heel and the plank below."""
    w = width or J.width
    if J.kind == "wall":
        b = sand_bar(J, w, depth or 24.0).translate((0, J.t + J.cavity, 0)); return (b + b.translate((0, 0, J.course)) if above else b).transform(SWAP)
    K = J.sn / J.cs; z = lambda y0: K * y0 - (J.t + J.cavity + J.plank_t) / J.cs; p = plank(J, w, depth, seats=())
    m = p.translate((0, 30, z(30))); return (m + p.translate((0, 12, z(12))) if above else m).transform(from_world(J))


def special(h, J, which):
    """Edge pieces, drawing axes (the ridge saddle and the sill have their section in x, y and their length along z)."""
    if which == "eave": return roof_bar(J, "eave").transform(SWAP)
    if which == "verge": return roof_bar(J, "field", left=False, leg="L").transform(SWAP)
    if which == "ridge": return saddle(h, J)
    if which == "sill": return sill(J, 72.0).transform(np.array([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0]], float))
    if which == "corner": return pier_block(J, 36.0, 36.0, ("a",)).transform(SWAP)
    raise KeyError(which)


TYPES = [("R1", "Roof bar", "roof", None), ("R2", "Roof eave bar", "roof", "eave"), ("R3", "Roof verge bar", "roof", "verge"),
         ("R4", "Ridge saddle", "roof", "ridge"), ("W1", "Wall bar", "wall", None), ("W2", "Pier block with baffle kerfs", "wall", "corner"),
         ("W3", "Window sill", "wall", "sill")]


def make(h, code):
    _, _, fam, sp = next(t for t in TYPES if t[0] == code); J = Joint(h, fam)
    return special(h, J, sp) if sp else block(J)


# ------------------------------------------------------------ verification
def verify(h, kind, erode=0.0):
    """Running-bond patch: overlap volume, assembly sweep, drainage of the side joint and worst-case lap."""
    J = Joint(h, kind); b = block(J, erode=erode); w, c = J.width, J.course; r = {}
    pos = {"right": (w, 0, 0), "left": (-w, 0, 0), "above right": (w / 2, c, 0), "above left": (-w / 2, c, 0)}
    r["overlap_in3"] = {k: volume(b ^ b.translate(v)) for k, v in pos.items()}
    back = backing(J); r["backing_overlap_in3"] = volume(b ^ back)
    # assembly: the bar is lowered plumb on to the course below, past the neighbour already set and the sandstone already
    # there (wall: the course behind it; the course over its tail is laid afterwards. roof: its planks)
    up = np.array((0, 1, 0) if kind == "wall" else (0, J.sn, -J.cs), float)
    fixed = [b.translate((w, 0, 0)), b.translate((w / 2, -c, 0)), b.translate((-w / 2, -c, 0)), backing(J, above=kind == "roof")]
    r["assembly_collision_in3"] = max(sum(volume(b.translate(tuple(up * d)) ^ f) for f in fixed) for d in np.linspace(0, c + 14, 23))
    # pulled straight out (wind suction, frost jacking) the lug must bind behind the sandstone nib, the heel behind the plank's stop
    r["pullout_bind_in3"] = volume(b.translate((0, 0, -1.5)) ^ back)
    # lap that remains: vertical climb water must make to pass the upstand
    tf = J.lip + J.gap; e = erode / 25.4
    r["upstand_mm"] = J.lap * math.sin(math.radians(J.angle)) * 25.4
    r["lip_left_mm"] = (J.lip - e) * 25.4; r["side_lip_left_mm"] = (J.cover - e) * 25.4
    r["side_barrier_mm"] = (J.rib + J.gap + J.groove_d) * 25.4 * (math.cos(math.radians(J.angle)) if kind == "roof" else 1)
    # wash / shoulder falls outward in the world frame
    x0, z0 = J.world(0, 0); x1, z1 = J.world(tf, J.slope * tf); r["shoulder_fall_deg"] = math.degrees(math.atan2(z1 - z0, x1 - x0))
    # roof: the gutter slot must pass in front of the upstand below, so it empties outside. wall: the baffle kerf must reach
    # the bed in front of the land, so the baffle drains on to the wash of the course below
    r["gutter_clear_in"] = tf - (J.side_lip + J.gap + J.groove_d) if kind == "roof" else J.land - (J.cover + J.groove_w)
    r["watertight"] = all(to_trimesh(x).is_watertight for x in (b, back)); r["volume_ft3"] = volume(b) / 1728
    r["weight_lb"] = r["volume_ft3"] * 168.7
    return r


@lru_cache(maxsize=4)
def _weights(key):
    h = key.h; R, W = Joint(h, "roof"), Joint(h, "wall"); r1 = volume(roof_bar(R)) / 1728; w1 = volume(wall_bar(W)) / 1728; ft = R.width / 12
    leg = (volume(roof_bar(R, left=False, leg="L")) - volume(roof_bar(R, left=False))) / 1728 / (R.course / 12)
    pl = volume(plank(R, 108.0, seats=())) / (108 * (18 - R.gap) * R.plank_t / R.cs)                         # rebated plank against a plain slab of its thickness
    return dict(roof_factor=r1 / (R.t * R.course * R.width / 1728), wall_factor=w1 / (W.t * W.course * W.width / 1728), plank_factor=pl * (18 - R.gap) / 18,
                ridge=volume(saddle(h, R)) / 1728 / ft, eave=(volume(roof_bar(R, "eave")) / 1728 - r1) / ft, verge=leg, ridge_plank=volume(ridge_plank(R, 12.0)) / 1728)


class _Key:
    """Hash a House by the parameters that shape the stones."""
    def __init__(self, h): self.h = h; self.k = repr((h.p["stone_unit"], h.p["roof"], h.p["wall"]))
    def __hash__(self): return hash(self.k)
    def __eq__(self, o): return self.k == o.k


def granite_weights(h):
    """Real bar volumes against flat slabs: factors for laps, lands, heels and tails, plus extra cu ft per running ft at
    ridge and eave and per ft of slope at a verge."""
    return _weights(_Key(h))


def verify_edges(h):
    """Eave and verge bars against their planks, the course above and their neighbours (overlap volumes, in3)."""
    J = Joint(h, "roof"); e, v, b = special(h, J, "eave"), special(h, J, "verge"), block(J); w, c = J.width, J.course; back = backing(J)
    low = backing(J).translate((0, -c, 0)); up = np.array((0, J.sn, -J.cs))                               # eave: its heels sit in the eave plank and the next
    cut = back ^ _box(6, 99, -99, 199, -9, 99)                                                            # planks stop at the verge leg
    sweep = max(volume(e.translate(tuple(up * d)) ^ (back + low)) for d in (0, 1, 2, 4, 8, 12, 16))        # eave bar lowered plumb
    slide = max(volume(v.translate(tuple(up * d)) ^ cut) for d in (0, 2, 5, 10, 20, 30))
    return dict(eave_plank=volume(e ^ (back + low)), eave_above=volume(e ^ b.translate((w / 2, c, 0))), eave_beside=volume(e ^ e.translate((w, 0, 0))), eave_lowering=sweep,
                verge_plank=volume(v ^ cut), verge_stack=volume(v ^ v.translate((0, c, 0))), verge_slide=slide)


def verify_corner(h):
    """Pier block with baffle kerfs: the wall bar beside it, the baffle in the two kerfs, and the block above."""
    J = Joint(h, "wall"); q = pier_block(J, 36.0, 36.0, ("a",)).translate((0, J.t + J.cavity - 36, 0)); b = wall_bar(J).translate((-36, 0, 0)); F = math.radians(J.fall_deg)
    R = np.array([[1, 0, 0, 0], [0, math.cos(F), math.sin(F), J.cover + J.groove_w / 2 + .1 * math.sin(F)], [0, -math.sin(F), math.cos(F), .1 * math.cos(F)]], float); bf = baffle(J).transform(R)
    lift = lambda d: bf.translate((0, d * math.sin(F), d * math.cos(F))); c = J.course; here = q + b + q.translate((0, 0, -c)) + b.translate((0, 0, -c))
    return {"stack_overlap_in3": volume(q ^ q.translate((0, 0, c))), "neighbour_overlap_in3": volume(q ^ b),                              # the baffle goes in before the course above
            "lift_in_in3": max(volume(lift(d) ^ here) for d in (0, 2, 5, 9, 20)), "baffle_under_next_course_in3": volume(bf ^ (q.translate((0, 0, c)) + b.translate((0, 0, c))))}


def export_stl(h, out=ROOT / "out" / "stl"):
    out.mkdir(parents=True, exist_ok=True); rows = []
    for code, name, fam, sp in TYPES:
        m = to_trimesh(make(h, code)); m.export(out / f"{code}_{name.replace(' ', '_').lower()}.stl"); rows.append((code, name, m))
    for k in ("roof", "wall"):
        J = Joint(h, k); to_trimesh(backing(J)).export(out / f"{k}_sandstone_backing.stl")
    return rows


if __name__ == "__main__":
    h = House()
    for k in ("roof", "wall"):
        for e in (0, 87):
            print(k, e, {a: (b if isinstance(b, (dict, bool)) else round(b, 2)) for a, b in verify(h, k, e).items()})
    print("edges", {k: round(v, 3) for k, v in verify_edges(h).items()}, "corner", {k: round(v, 3) for k, v in verify_corner(h).items()}, "weights", {k: round(v, 4) for k, v in granite_weights(h).items()})
    for c_, n, m in export_stl(h): print(c_, n, "watertight", m.is_watertight, "bodies", m.body_count, "ft3", round(m.volume / 1728, 2), "extent in", m.extents.round(1))
