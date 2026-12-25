"""The stone kit as watertight solids: sawn bars and plain blocks, every one made by through saw passes plus a few plunge cuts.

Kit axes of every solid made here (inches, right-handed): x along the piece, y inward from the weather face (walls: level;
roof: square to the slope), z up (roof: up the slope). Planks, ribs and blocks use x along, y north, z up.

Wall skin   a granite bar: wash and level land on top, upstand behind them, a saw kerf in each end for a loose baffle and a
            dovetail kerf along its back. It stands on the land of the bar below, its centre of gravity over that land. Between it and
            the sandstone: a drained gap and cellular glass, crossed only by two loose granite ties a bar (tie()), whose noses hang in
            the dovetail kerf and whose tails lie in the rebate of the sandstone bed joint, a lug behind the sandstone's nib.
Roof skin   the v2 Z section on an 18 in plan course, with a land that carries the bar above. Under it a drained cavity and cellular
            glass on the planks; the bar stands on two plumb granite struts (roof_strut()) from the level rebate of a plank to a
            level slot sawn along its underside, and the v2 side lap cut with a saw (no raised rib; the gutter is a slot).
Piers       plain granite blocks standing clear of the sandstone: the cellular glass runs on behind them, and the rib thrust crosses
            it on granite struts (pier_strut()) in the rebates of the sandstone bed joints.
Sandstone   a rebated bar behind the skin, plain blocks elsewhere; planks are bars with plumb beds, one rebate and two seats.

The functions block(), backing(), special(), make() return the same solids in the axes the shop drawings were written for
(u along, s up, n inward), as before."""
import copy
import math
import os
from functools import lru_cache
from pathlib import Path
import numpy as np
import trimesh
from manifold3d import Manifold, CrossSection, Mesh, JoinType
from .model import House, ROOT

IN = 1.0
SWAP = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0]], float)        # kit axes <-> drawing axes (u, s, n)
SKEW = 9.0                                                                  # flat-arch joints lean this far in one course; a skewback starts above the upstand of the course below


def _xf(m, T): return m.transform(T)


def roof_bars(h): return os.environ.get("RH_ROOF_BARS") or h.p["roof"].get("bars", "short")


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
        r = h.p["roof"]; self.courses = 1; self.plank_t, self.cavity = r["plank_in"], (r["cavity_in"] if kind == "roof" else self.u.get("cavity", .5))
        self.cg = r.get("cg_in", 0.0) if kind == "roof" else self.cavity - self.u.get("drain", self.cavity); self.strut = r.get("strut_in", 1.25); self.plate_w = r.get("strut_w", self.strut); self.lean = r.get("strut_lean"); self.strut_at = r.get("strut_at", 9.0)   # cellular glass; roof strut, square
        if kind == "roof" and roof_bars(h) == "bay": self.bay = b = r["bay"]; self.strut, self.plate_w, self.lean, self.heel = b["strut_in"], b["strut_w"], b["strut_lean"], b["heel"]
        self.pier_back = self.u.get("pier_back", self.u["t"] + self.cavity)                                      # back of a pier block from the skin face
        self.sand = self.u["t"] + self.cavity                                                                     # the sandstone face, from the skin face
        self.cover = self.side_lip - self.rib - self.gap                       # stone in front of the side-joint water stop
        self.tanp = h.tan                                                      # roof pitch: the gable skin is cut to it
        self.plank_hall = r.get("plank_hall_in", r["plank_in"]); self.drop = (self.plank_hall - self.plank_t) / math.cos(h.pitch)   # hall planks are thicker downward
        # plank seat: 6 in north of the lower bed, and this far above the wing soffit line at that bed, which puts every seat on a wall course joint
        self.seat = (6.0, h.tan * 372 - r["plank_z0"] * 12)
        self.ridge_h = r["plank_z0"] * 12 + h.tan * (h.D * 6 - 6) + self.plank_t / math.cos(h.pitch) - 21 * 36 + 1      # ridge plank: from the top of wall course 35 to 1 in above the top arris of the last plank
        self.rake0 = r["plank_z0"] * 12 - h.tan * 360                         # plank soffit above the bed of a rake bar at its low end (the bar starts 360 in + 18 in a course back from the wall face)
        self.cope = math.floor(r["plank_z0"] * 12 - self.drop - h.tan * h.ts * 12 - 18 * 21 - .25)     # wall-head course: height left at its outer face under the hall planks
        self.eave_cut = r["plank_z0"] * 12 - self.drop - h.tan * h.tw * 12 - 17 * 21 - self.u.get("rake_gap", .5)   # top skin course (17): its top, at the face, cut parallel to the planks

    def world(self, n, s):
        """(n, s) -> (horizontal inward, vertical up)."""
        a = math.radians(self.angle)
        return n * math.sin(a) + s * math.cos(a), -n * math.cos(a) + s * math.sin(a)

    def ns(self, y, z):
        """(horizontal inward, vertical up) -> (n, s)."""
        return y * self.sn - z * self.cs, y * self.cs + z * self.sn


# ------------------------------------------------------------ sections (n, s)
def wall_section(J):
    """Wall bar: bed, rebate over the upstand below, back, upstand, level land, wash. No tail: it stands on its land."""
    g, c, t, lip, tf = J.gap, J.course, J.t, J.lip, J.lip + J.gap
    return [(0, 0), (lip, 0), (lip, J.lap + g), (t, J.lap + g), (t, c + J.lap), (tf, c + J.lap), (tf, c), (J.land, c), (0, c - J.land * J.tanf)]


FLARE = 0.5                                                                 # the dovetail kerf and the tie's nose widen this much, up and down, over the kerf depth


def tie_kerf(J):
    """(n, s) section of the dovetail kerf along the back of a wall bar, two inclined saw passes: its mouth takes the tie with play, its
    flanks widen inward so that the tie's nose cannot pull out. The tie lies on the sandstone course at s = course."""
    c, a, p, d, t = J.course, J.tie, J.play, J.kerf_d, J.t
    return [(t + .01, c - p / 2), (t - d, c - FLARE - p / 2), (t - d, c + a + FLARE + p / 2), (t + .01, c + a + p / 2)]


def tie_section(J):
    """(n, s) section of a wall tie, s = 0 on the sandstone course it lies on: dovetail nose in the bar's kerf, body across the drained gap
    and the cellular glass, tail in the rebate of the sandstone course above with a lug behind the nib, and a drip notch in the gap."""
    a, p, d, t = J.tie, J.play, J.kerf_d, J.t; n0 = t - d + p; fd = FLARE * (d - p) / d; e = J.sand + J.tie_in; q = t + J.drain / 2
    return [(n0, -fd), (t, 0), (q - .125, 0), (q - .125, .25), (q + .125, .25), (q + .125, 0), (e, 0), (e, a + J.lug_h), (e - J.lug, a + J.lug_h), (e - J.lug, a), (t, a), (n0, a + fd)]


def tie(J):
    """A loose granite wall tie, J.tie wide: kit x along the wall, y = n from the skin face, z = 0 on the sandstone course."""
    return bar(tie_section(J), 0, J.tie)


def sand_rebate(J):
    """(rebate height, groove height, nib, rebate depth) of the front rebate in a sandstone bed, from its outer face: it takes the tie's tail
    and lug (with play), and the pier struts."""
    p = J.play; return J.tie + p, J.tie + J.lug_h + 2 * p, J.tie_in - J.lug - p, J.tie_in + p


def sand_section(J, depth=24.0):
    """Sandstone bar behind the wall skin, y from its outer face: the rebate in its bed takes the ties and lugs of the granite course below."""
    r1, rg, nib, rw = sand_rebate(J)
    return [(0, r1), (nib, r1), (nib, rg), (rw, rg), (rw, 0), (depth, 0), (depth, J.course), (0, J.course)]


def pier_strut(J, w=None, ease=False):
    """Granite strut across the cellular glass behind a pier, w wide (kit x), J.tie high: from the pier's back face to the back of the
    rebate in the sandstone (or rib springer) bed, where it bears. It carries the rib's thrust in compression; it lies on the course below."""
    w = w or J.strut_w; y0, y1 = J.pier_back, J.sand + sand_rebate(J)[3]
    if not ease: return cube(0, y0, 0, w, y1, J.tie)
    e = J.tie / 4; return bar([(y0, e), (y0 + e, 0), (y1 - e, 0), (y1, e), (y1, J.tie - e), (y1 - e, J.tie), (y0 + e, J.tie), (y0, J.tie - e)], 0, w)      # its long edges eased 45 degrees: each end bears on the middle half of its height, so uneven stones cannot load it along one edge and bend it (2026-12-23)


def zstrut_section(J):
    """(n, z) section of the climbing pier strut, z from the bed it stands on: a granite slab that leans inward across the cellular glass and
    climbs two courses, from a toe on the pier course below (let into the back of the pier block above it) to a stepped head under both
    ceilings of the sandstone's bed rebate two courses up (let into the sandstone course between). It carries the rib's weight and thrust
    down and out onto the pier along its own axis, about 78 degrees from level. A foot at the toe reaches out under the pier block above, and the head
    stands behind the sandstone's nib on the course below it, so the strut is hooked at both ends: it also carries tension (stone.zstrut_tension),
    which bonds the two leaves (2026-12-19)."""
    r1, rg, nib, rw = sand_rebate(J); p = J.play / 2; n0 = J.pier_back - J.toe; b = J.web; zr = 21.0 * J.rise; s = (J.sand + rw / 2 - (n0 + b / 2)) / (zr + r1)
    f, fh = J.u.get("foot", 0.0), J.u.get("foot_h", 0.0); ft = [(n0 - f, 0), (n0 + b, 0)] if f else [(n0, 0), (n0 + b, 0)]     # the foot reaches out under the pier block above: hooked
    return ft + [(n0 + b + s * zr, zr), (J.sand + rw - p, zr), (J.sand + rw - p, zr + rg), (J.sand + nib + p, zr + rg), (J.sand + nib + p, zr + r1), (n0 + s * (zr + r1), zr + r1)] + ([(n0 + s * fh, fh), (n0 - f, fh)] if f else [])


def zstrut(J): return bar(zstrut_section(J), 0, J.zstrut_w)


def zstrut_tension(J, m):
    """Tension one climbing strut carries, kN, and what limits it (long-term stress 0.2 MOR in tension, 0.2 f'c in bearing): the granite neck; the foot,
    a granite cantilever under the pier block above that holds the vertical part; the sandstone nib, which holds the horizontal part at the head,
    spread at 45 degrees over its height."""
    r1, rg, nib, rw = sand_rebate(J); lt = m["long_term_stress_ratio"]; I = .0254; th = math.atan2(21 * J.rise + J.tie, J.sand + rw / 2 - (J.pier_back - J.toe + J.web / 2))
    neck = J.zstrut_w * J.web * I * I * m["granite"]["mor"] * lt * 1000
    foot = (J.zstrut_w * J.u["foot_h"] ** 2 / 6 * I ** 3 * m["granite"]["mor"] * lt * 1000) / (J.u["foot"] / 2 * I) / math.sin(th) if J.u.get("foot") else 0.0
    hn = rg - r1; wn = J.zstrut_w + 2 * hn; nib_ = (wn * nib ** 2 / 6 * I ** 3 * m["sandstone"]["mor"] * lt * 1000) / (hn / 2 * I) / math.cos(th)
    return dict(T=min(neck, foot, nib_), neck=neck, foot=foot, nib=nib_, deg=math.degrees(th))


def zstrut_pocket(J, x0):
    """The pocket the climbing strut needs in a pier block or a sandstone block, kit axes of the strut (x along, y = n, z from its bed), x0 along."""
    return bar(_cs(zstrut_section(J)).offset(J.play / 3, JoinType.Miter), x0 - J.play / 3, x0 + J.zstrut_w + J.play / 3)


ZX = ((5.75, 0.5), (0.25, 6.5))      # climbing strut and level strut along the left and the right 12 in rib leaf behind a frame pier, from the leaf's left end


def head_section(J, depth=12.0):
    """Flat-arch stone of the skin, from the face to the pier backs (over the drained gap): flat soffit, the wall bar's wash, land and upstand
    on top. The sandstone over the opening is a separate lintel, behind the cellular glass."""
    c, tf = J.course, J.lip + J.gap
    return [(0, 0), (depth, 0), (depth, c), (J.t, c), (J.t, c + J.lap), (tf, c + J.lap), (tf, c), (J.land, c), (0, c - J.land * J.tanf)]


def sill_section(J, depth=12.0, flat=False, nose=3.0):
    """Sill in the skin, across the drained gap to the cellular glass under the window frame: wash falling outward from the frame (flat for a
    door), nose, and one rebate over the upstand of the course below."""
    c, g = J.course, J.gap; top = [(depth, c), (-nose, c), (-nose, c - 5), (0, c - 5)] if flat else \
        [(depth, c), (depth - 5, c), (-nose, c - (depth - 5 + nose) * J.tanf), (-nose, c - (depth - 5 + nose) * J.tanf - 5), (0, c - (depth - 5 + nose) * J.tanf - 5)]
    return [(0, 0), (J.lip, 0), (J.lip, J.lap + g), (depth, J.lap + g)] + top


STRUT_Y = 36.5                                                              # plan, from a roof bar's lower nose: the down-slope face of its struts (6 1/2 in up a plank's rebate)


def strut_rows(J, kind):
    """The two struts (granite plates) under a roof bar, for each row of them: (side, plan y of the middle of the foot, of the head, level the foot
    stands on), in bar axes (plan in, up in, from the bar's lower nose on its weather face). side: -1 for the left plate, which leans up the slope,
    +1 for the right one, which leans down. Field bars: one row, both feet in the one rebate of the plank under the bar's back, the land of the bar
    below carrying the lower end; eave bars: a second row a course lower; top bars: plumb, in the channel of the ridge plank."""
    K = J.sn / J.cs; step = 18.0; under = (J.t + J.cavity + J.cg) / J.cs; m = STRUT_Y + J.strut / 2              # bar face to plank top, plumb
    if J.courses == 2: fl = K * 2 * step - under - J.heel_stop; L = J.bay["double"]; return [(q, L["foot"][i], L["head"][i], fl + i * step * K) for i, q in enumerate((-1, 1))]      # a two-course bar (params roof.bay)
    if kind == "ridge": return [(q, m - 4, m - 4, K * (2 * step - 6) - under - (J.heel_stop - 1)) for q in (-1, 1)]
    fl = K * 2 * step - under - J.heel_stop; L = J.lean or dict(foot=(m, m), head=(m, m)); rows = [(q, L["foot"][i], L["head"][i], fl) for i, q in enumerate((-1, 1))]
    return rows + [(q, f - step, t - step, l - step * K) for q, f, t, l in rows] if kind == "eave" else rows


def strut_head(J, y):
    """Level of the seat sawn into a roof bar's underside for a strut whose head is centred on plan y."""
    return J.sn / J.cs * (y + J.strut / 2 + .1875) - J.t / J.cs + 1.5


def strut_slot(J, row):
    """The slot sawn along a roof bar's underside for a strut's head (n, s): level at the top, its sides leaning with the strut (bay roof: one of them). d: how far under the underside the cut's
    outline is closed; a leg that leans 0.3 needs more than one that leans 0.17, or a skin of stone is left. Two legs with one head share a slot that flares."""
    _, yf, yh, fl = row; K = J.sn / J.cs; zu = lambda y: K * y - J.t / J.cs; p = .1875; zt = strut_head(J, yh); k = (yh - yf) / (zt - fl); ya, yb = yh - J.strut / 2 - p, yh + J.strut / 2 + p
    d = 2 * J.courses - 1; za = zu(ya) - d; zb = zu(yb) - d; ka = kb = k
    if getattr(J, "bay", None): ka, kb = max(k, 0), min(k, 0)      # the bay roof: the wall that would strike the plate's head as the bar comes down is plumb, the other leans with the plate
    return [J.ns(ya - ka * (zt - za), za), J.ns(ya, zt), J.ns(yb, zt), J.ns(yb - kb * (zt - zb), zb)]


def roof_strut(J, kind="field", side=-1):
    """Granite plate, strut thick and strut_w wide along the bar, from a plank's rebate floor through the cellular glass and the drained cavity
    into the slot of a roof bar, both ends sawn level: kit x along the bar, y up the slope in plan from the foot's lower face, z up."""
    _, yf, yh, fl = next(r for r in strut_rows(J, kind) if r[0] == side); H = strut_head(J, yh) - fl; d = yh - yf; t = J.strut
    return bar([(0, 0), (t, 0), (t + d, H), (d, H)], 0, J.plate_w)


def strut_x(J, n, sq="", leg=False):
    """Left edges along a roof bar n in long of its two plates. sq: the end that is square ('L', 'R'); leg: it carries a verge leg, 6 in thick."""
    m = n / 2 + (3 if leg and sq == "L" else -3 if leg and sq == "R" else 0) * (n < 36); a = J.strut_at * (n / 36 if n > 36 else 1) if n >= 36 else (n - J.plate_w - 3) / 2
    return m - a - J.plate_w / 2, m + a - J.plate_w / 2


def roof_section(J, kind="field", end=False):
    """Roof bar as a CrossSection. field: v2 Z section + land, with a level slot along its underside for the heads of its struts.
    eave: solid square nose, two strut slots. ridge: weather face carried up to a plumb cut near the ridge, its strut slot over the
    channel of the ridge plank. end: the ridge bar at a
    gable, which runs on to the ridge line under the saddle so that the two slopes close the gap between them (a number:
    that far past half a joint short of the ridge line)."""
    g, c, lip, t, ns, k = J.gap, J.course, J.lip, J.t, J.nose, J.slope; sh = lambda n: k * n; tf = lip + g; rear0 = sh(tf) + J.lap + g; top = c + sh(tf) + J.lap
    K = J.sn / J.cs; zu = lambda y: K * y - t / J.cs; step = 18.0; drop = step * K                                  # underside of the bar, plan step of one course
    slots = _cs(*[strut_slot(J, r) for r in strut_rows(J, kind)])
    land = [(lip - J.land, c + sh(lip - J.land)), (lip, c + sh(lip)), (lip, c + sh(lip) + g), (lip - J.land, c + sh(lip - J.land) + g)]
    if kind == "ridge":
        yc = 2 * step - J.ridge_gap; s0, s1 = yc / J.cs, (yc - t * J.sn) / J.cs
        ye = yc if end is False else 2 * step - g / 2 + (0 if end is True else end); on = [J.ns(ye, zu(ye)), J.ns(ye, K * yc)] if end is not False else []
        return _cs([(-ns, sh(-ns) + g), (lip, sh(lip) + g), (lip, rear0), (t, rear0), (t, s1)] + on + [(0, s0), (0, c)]) - slots
    low = [(0, 0), (t, 0)] if kind == "eave" else [(-ns, sh(-ns) + g), (lip, sh(lip) + g), (lip, rear0)]
    P = low + [(t, rear0), (t, top), (tf, top), (tf, c + sh(tf)), (0, c)]
    return _cs(P, land) - slots


def profile(J):
    """Field bar section in (n, s) for the drawings: outline of the wall bar, or of the roof bar with its land and strut slot."""
    if J.kind == "wall": return _ccw(wall_section(J))
    return _ccw(max(roof_section(J).to_polygons(), key=len))


def plank_section(J, t=None, groove=True):
    """Roof plank in (y, z): plumb beds, sloping faces; y from its lower bed, z from the wing soffit line there. A plank
    thicker than the wing plank grows downward. The rebate in the top is level: it seats the struts of the granite bar above."""
    t = t or J.plank_t; K = J.sn / J.cs; W = 18.0 - J.gap; T = J.plank_t / J.cs; d = (t - J.plank_t) / J.cs; top = lambda y: K * y + T; a = 6.0; b = a + J.heel + .25
    P = [(0, -d), (W, K * W - d), (W, top(W))] + ([(b, top(b)), (b, top(a) - J.heel_stop), (a, top(a) - J.heel_stop), (a, top(a))] if groove else []) + [(0, top(0))]
    return P


# ------------------------------------------------------------ wall pieces
def kerf(J, x0, x1, z0=-1.0, z1=None, up=0.0, y0=0.0):
    """Saw kerf for the baffle between x0 and x1: a slot leaning inward at the fall angle, `cover` behind the face at the bed.
    up: the course it serves starts this far below z = 0. y0: where the weather face is."""
    z1 = J.course + J.lap + 1 if z1 is None else z1; w = J.groove_w / 2; n = lambda z: y0 + J.cover + w + (z + up) * J.tanf
    return bar([(n(z0) - w, z0), (n(z0) + w, z0), (n(z1) + w, z1), (n(z1) - w, z1)], x0, x1)


def wall_bar(J, L=None, kerfs=(True, True), skew=None, rake=None, cope=False):
    """Wall skin bar, with the dovetail kerf for its ties along its back. kerfs: baffle kerf in the left and right end. skew 'L'/'R': that
    end cut back to seat a flat arch. rake 'L'/'R'/'A': top cut to the roof line rising from that end, rake_gap under the plank soffit (A: both,
    the apex stone; it is whole, and the ridge plank is cut to pass over it). cope: the top course of a long wall, its top cut parallel to the
    planks over it."""
    L = L or J.width; m = bar(_cs(wall_section(J)) - _cs(tie_kerf(J)), 0, L); d = J.groove_d; top = J.course + J.lap + 2; K = J.tanp; h0 = J.lap + J.gap; r0 = J.rake0 - J.rake_gap
    if kerfs[0]: m -= kerf(J, -.01, d)
    if kerfs[1]: m -= kerf(J, L - d, L + .01)
    if skew == "R": m -= slab([(L, h0), (L + 1, h0), (L + 1, J.course), (L - SKEW, J.course)], -1, J.t + J.cavity)
    if skew == "L": m -= slab([(0, h0), (SKEW, J.course), (-1, J.course), (-1, h0)], -1, J.t + J.cavity)
    if rake in ("L", "A"): m ^= slab([(-r0 / K, 0), (L + 1, 0), (L + 1, top), (min((top - r0) / K, L + 1), top)], -1, J.t + 1)
    if rake in ("R", "A"): m ^= slab([(L + r0 / K, 0), (max(L - (top - r0) / K, -1), top), (-1, top), (-1, 0)], -1, J.t + 1)
    if cope: m ^= bar([(-1, -1), (J.t + 1, -1), (J.t + 1, J.eave_cut + K * (J.t + 1)), (-1, J.eave_cut - K)], -1, L + 1)
    return m


def baffle(J, cope=False):
    """Loose granite strip that closes a vertical skin joint: stands in the two kerfs, leaning with them. cope: in the top course of a long wall,
    cut short with the bars it stands in (their top at its place, less 1/4 in), so that it stops under the planks."""
    a = math.radians(J.fall_deg); L = (J.course + J.lap) / math.cos(a) - .25
    if cope: L = min(L, (J.eave_cut + J.tanp * (J.cover + J.groove_w / 2)) / (math.cos(a) - J.tanp * math.sin(a)) - .25)
    t = (J.groove_w - .125) / 2; return cube(-J.groove_d + .125, -t, 0, J.groove_d - .125, t, L)     # 1/16 in play each side in the kerf


def sand_bar(J, L, depth=24.0, cope=False):
    """Rebated sandstone bar. cope: wall-head course, its top outer arris sawn off parallel to the roof so the planks pass over it."""
    S = _cs(sand_section(J, depth)); c = J.course + 1
    return bar(S - _cs([(-1, J.cope - J.tanp), ((c - J.cope) / J.tanp, c), (-1, c)]) if cope else S, 0, L)


def cuboid(a, b, c=21.0): return cube(0, 0, 0, a, b, c)


def pier_block(J, wx, ly, flags=()):
    """Plain pier block (wx along the wall, ly deep, back face at y = ly) with what the skin needs from it.
    'a'/'b': baffle kerfs in the left/right side (the course beside it and the top of the course below);
    'na'/'nb': skewback for a flat arch on that side; 'ca'/'cb': kerfs in the back face for the gable skin at that corner."""
    m = cuboid(wx, ly, J.course); d = J.groove_d; y0 = ly - J.pier_back; c = J.course; h0 = J.lap + J.gap
    for f in flags:
        if f in "ab":
            x0, x1 = (-.01, d) if f == "a" else (wx - d, wx + .01); m -= kerf(J, x0, x1, -1, c + 1, y0=y0) + kerf(J, x0, x1, -1, J.lap + .5, up=c, y0=y0)
        elif f[0] == "n":
            m -= slab([(-1, h0), (0, h0), (SKEW, c), (-1, c)] if f[1] == "a" else [(wx, h0), (wx + 1, h0), (wx + 1, c), (wx - SKEW, c)], y0 - 1, ly + .01)
        else:                                                   # gable skin meets the back face: the same kerfs turned a quarter turn
            q = (kerf(J, -.01, d, -1, c + 1) + kerf(J, -.01, d, -1, J.lap + .5, up=c)).transform(np.array([[0, 1, 0, 0], [-1, 0, 0, ly], [0, 0, 1, 0]], float))
            m -= q if f[1] == "a" else q.mirror((1, 0, 0)).translate((wx, 0, 0))
    return m


def head(J, kind, w=24.0, depth=12.0):
    """Flat-arch stone, soffit from x = 0 to w. 'VL'/'VR': voussoir leaning left/right; 'VLe'/'VRe': the end one, whose nose
    sits in the skewback of the pier or skin (granite zone only) and whose upstand stops at the jamb; 'K': key."""
    c = J.course; t = c + J.lap + 1; s = SKEW; A = lambda P: slab(P, -1, depth + 1); m = bar(head_section(J, depth), -s - 1, w + s + 1); h0 = J.lap + J.gap
    if kind == "K": return m ^ A([(0, 0), (w, 0), (w + s, c), (w + s, t), (-s, t), (-s, c)])
    left = kind.startswith("VL"); P = [(0, 0), (w, 0), (w - s, c), (w - s, t), (-s, t), (-s, c)]
    if kind.endswith("e"): cut = slab([(0, 0), (w, 0), (w - s, c), (w - s, t), (0, t), (0, c), (-s, c), (0, h0)], -1, J.pier_back) + slab([(0, 0), (w, 0), (w - s, c), (w - s, t), (0, t)], J.pier_back, depth + 1)
    else: cut = A(P)
    m ^= cut
    return m if left else m.mirror((1, 0, 0)).translate((w, 0, 0))


def sill(J, L, flat=False, depth=None): return bar(sill_section(J, depth or J.pier_back, flat), 0, L)


def jamb_stub(J, L):
    """Top granite jamb stub beside an inset opening, the course under a flat arch: the bar's bed (rebate over the upstand below) and the tie kerf,
    but a level top at the course line, on which the end voussoir's soffit bears. No baffle kerfs: no baffle stands at its ends."""
    g, c, t, lip = J.gap, J.course, J.t, J.lip
    return bar(_cs([(0, 0), (lip, 0), (lip, J.lap + g), (t, J.lap + g), (t, c), (0, c)]) - _cs(tie_kerf(J)), 0, L)


# ------------------------------------------------------------ roof pieces
def roof_bar(J, kind="field", L=None, left=True, right=True, leg=None, top=False, end=False, over=False, joint=None):
    """Roof bar of nominal length L. left: ledge and gutter slot under the neighbour's lip; right: lip over the neighbour.
    A plain end is square. leg 'L'/'R': verge bar, with a leg that covers the plank ends; top: the leg stops at a plumb
    cut (True: short of the heel of the top course; a number: that far up the slope in plan). end: see roof_section; the
    joint between the two slopes is stepped, so that no straight line passes it: the last 6 in of a bar with a square left
    end reach past the ridge line, and the last 6 in of a bar with a square right end stop short like any top bar.
    joint: where the side joint of the course above falls along the bar (default its middle).
    over: an eave bar whose right lip lies on a hall bar that has a course below it: the lip is cut to clear that course."""
    w = L or J.width; g, sl, lp = J.gap, J.side_lip, J.side_lap; S0, S1 = -60, 120; m = bar(roof_section(J, kind, end), 0, w + (lp if right else 0)); k = J.slope; c = J.course
    if end and not left: m += bar(roof_section(J, kind, J.ridge_gap - g / 2), 0, 6)
    if end and not right: m = bar(roof_section(J, kind, end), 0, w - 6 - g) + bar(roof_section(J, kind), w - 6 - g - .01, w)
    if kind != "ridge":                                                  # weep through the land, where the gutter of the course above empties
        many = isinstance(joint, (list, tuple)); hw = max(.75, J.groove_w / 2); n0, n1 = J.lip - J.land - .01, J.lip + .01
        for q in joint if many else [joint or w / 2]:
            a = lp / 2 + g + 1 - J.groove_w / 2 + q
            if many or w > 30: m -= bar([(n0, c + k * n0 - .01), (n1, c + k * n1 - .01), (n1, c + k * n1 + g + .1), (n0, c + k * n0 + g + .1)], a - hw, a + hw)
    if right and J.u.get("drip_d") and kind != "ridge":                  # kerfs across the wash, falling outward with it, one each side of the open inner joint
        for x, n1 in ((w - g - J.drip_x - J.drip_w, J.lip + g), (w + J.drip_x, sl + .01)): m -= bar([(-.01, c - .01 * k - J.drip_d), (n1, c + k * n1 - J.drip_d), (n1, c + k * n1 + .05), (-.01, c + .05)], x, x + J.drip_w)
    if right and J.u.get("tip_d"): x = w + lp / 2 + g + 1 - J.tip_w; m -= cube(x, sl - J.tip_d, S0, x + J.tip_w, sl + .01, S1)      # the drip kerf under the lip
    if left and J.u.get("drip_d") and kind != "ridge":                   # the inner kerf goes on across the neighbour's wash, behind the back of the lip
        m -= bar([(sl, c + k * sl - J.drip_d), (J.lip + g, c + k * (J.lip + g) - J.drip_d), (J.lip + g, c + k * (J.lip + g) + .05), (sl, c + k * sl + .05)], J.drip_x, J.drip_x + J.drip_w)
    if right: m -= cube(w - g, sl, S0, w + lp + 1, 80, S1)                # lower layer stops short: the neighbour's ledge lies there
    if over: m -= bar([(-9, -30), (20, -30), (20, 20 * k + g), (-9, -9 * k + g)], w - g, w + lp + 1)
    if left:
        m -= cube(-1, -10, S0, lp + g, sl + g, S1); gx = lp / 2 + g + 1 - J.groove_w / 2                   # its slot-side edge stays put
        m -= cube(gx - J.groove_w / 2, sl, S0, gx + J.groove_w / 2, sl + g + J.groove_d, S1)
    if J.u.get("strip"):                                                  # kerfs for the loose strip that crosses the side joint
        q = J.u["strip"]
        if left: m -= cube(-1, q["n"], S0, q["d"], q["n"] + q["kerf"], S1)
        if right: m -= cube(w - g - q["d"], q["n"], S0, w + lp + 1, q["n"] + q["kerf"], S1)
    if leg:                                                              # an eave bar's leg starts at the nose
        s0 = 0 if kind == "eave" else k * (J.lip + g) + J.lap + g + .2; x0 = 0 if leg == "L" else w - 6; yc = 36 + 18 * J.courses - J.ridge_gap - 2.8 if top is True else top
        q = cube(x0, J.t - .01, s0, x0 + 6, J.t + J.cavity + J.cg + J.plank_t + (1. if top is True else .5), c + k * (J.lip + g) + J.lap)    # the last leg under the ridge hangs half an inch lower: it closes the corner between the apex stone, the ridge plank and the top plank
        hl, ho = J.u.get("leg_lap", 0), J.u.get("leg_out", 0)
        if hl:                                                           # half lap from leg to leg: water blown at a joint has to climb hl up the slope behind the outer half
            xo = (x0, x0 + ho) if leg == "L" else (x0 + 6 - ho, x0 + 6); n0, n1 = J.lip + g + .0625, J.t + J.cavity + J.cg + J.plank_t + 2          # it laps the end of the upstand too: the joint over the upstand is open at the gable
            if kind != "eave": q += cube(xo[0], n0, s0 - hl, xo[1], J.t + J.cavity + J.cg + J.plank_t + .5, s0 + .01)
            if top is not True: cut = cube(xo[0] - 1 if leg == "L" else xo[0] - g, J.lip + g, c + k * (J.lip + g) + J.lap - hl, xo[1] + g if leg == "L" else xo[1] + 1, n1, 300); q -= cut; m -= cut
        for r_ in strut_rows(J, kind): m += bar(_cs(strut_slot(J, r_)) ^ _cs([(0, -99), (J.t, -99), (J.t, 199), (0, 199)]), x0, x0 + 6)      # the strut slot stops at the leg: run through, it was open at the gable
        m += q ^ bar([J.ns(-99, -99), J.ns(yc, -99), J.ns(yc, 199), J.ns(-99, 199)], x0 - 1, x0 + 7) if top else q
    return m


def two_course(J):
    """The joint of a bar two courses high: the same section on a doubled course, its struts by params roof.bay.double."""
    j = copy.copy(J); j.course = 2 * J.course; j.courses = 2; return j


def bay_rows(h):
    """The rows of bay-long bars (params roof.bars: bay): (roof half, plan y of the bar's lower corner, courses high, kinds and joints), y and the joints in
    inches in the half's own frame. A joint stands 9 in to one side of a rib or cross-wall line, to the other side in the next row, so that every gutter
    empties on to the wash of a whole stone and never on a joint. The ridge row is cut at the stack."""
    from .heater import STACK
    lines = sorted(round(g * 12) for g in list(h.frames) + list(h.cross_lines)); Z = [[round(v * 12) for v in z] for z in h.roof_zones]; x0, x1, e = Z[0][0], Z[-1][1], Z[0][2]; a, b, low = Z[1][:3]; ridge = e + 18 * (round((h.D * 6 - e) / 18) - 2)
    def js(s, a=x0, b=x1): return [a, a + 45 + s] + [l + s for l in lines if a + 60 < l < b - 60] + [b - 45 + s, b]      # 36 or 54 in verge stones
    full = js(9); w, e_ = h.p["roof"]["bay"]["hall_sides"]; own = [a, a + w] + [q for q in full if a + 60 < q < b - e_] + [b - e_, b]      # the hall's one-course row in line with the wing eaves
    B = h.p["roof"]["bay"]

    def cut(j, s, below):                               # a run over max_in: a short stone at the rib, on the other end if the row below has a joint too near
        out = j[:1]
        for u, v in zip(j, j[1:]):
            if v - u > B["max_in"]:
                c, d = (u + B["short_in"], v - B["short_in"])[::1 if s < 0 else -1]; out.append(d if any(abs(c - q) < 18 for q in below) else c)
            out.append(v)
        return out

    south = [q for q in full if q < a] + own + [q for q in full if q > b]; sx = [round(v * 12) for v in STACK["x"]]
    up = [(y, 2, [("field", js(-9 if k % 2 == 0 else 9))]) for k, y in enumerate(range(e + 18, ridge, 36))] + [(ridge, 1, [("ridge", sorted([q for q in full if not sx[0] <= q <= sx[1]] + sx))])]
    hall = [(low, 1, [("eave", js(-9, a, b))]), (low + 18, 2, [("field", js(9, a, b))]), (low + 54, 2, [("field", js(-9, a, b))])]
    kinds = [("eave", [q for q in south if q <= a]), ("field", own), ("eave", [q for q in south if q >= b])]
    rows = []
    for side, part in (("HS", hall + [(e, 1, kinds)] + up), ("HN", [(e, 1, [("eave", full)])] + up)):
        below = []
        for y, c, runs in part:
            runs = [(k, cut(j, -9 if j[1] - j[0] == 36 or any(l - 9 in j for l in lines) else 9, below)) for k, j in runs]
            rows.append((side, y, c, runs)); below = [q for _, j in runs for q in j]
    return rows


def bay_layout(h):
    """Every bar of bay_rows as a stone: (bars, types). bars: dict(side, x, y, n, courses, kind, code, legs: (side, x along the bar) of its plates). types: code ->
    what roof_bar() needs. A code is kind and courses (RD two-course, RS one-course field, RE eave, RR ridge), v: verge leg, length, the square end, how its
    leg stops (T at the ridge; S, S4 under the wing eave, from two and four courses down), j: lip cut to the lower hall roof. Every bar under the ridge row has a
    weep 18 in from BOTH ends, so that nobody has to tell two stones of one length apart; where a joint above stands elsewhere (three hall bars) the code has
    it as well."""
    from .heater import STACK
    R = h.p["roof"]; B = R["bay"]; g = h.p["stone_unit"]["roof"]["gap"]; Z = [[round(v * 12) for v in z] for z in h.roof_zones]; x0, x1, e = Z[0][0], Z[-1][1], Z[0][2]; a, b = Z[1][:2]; sx = [round(v * 12) for v in STACK["x"]]
    rows = bay_rows(h); ridge = max(r[1] for r in rows); wing = 18 * 13 - 372                              # the lowest bed of the wing planks
    J = {(s, y): {q for _, js in runs for q in js[1:-1] if not (y == ridge and q in sx)} | {js[0] for _, js in runs[1:]} for s, y, c, runs in rows}; bars = []
    w, (l0, l1) = B["strut_w"], B["lanes"]
    for side, y, courses, runs in rows:
        for kind, js in runs:
            for u, v in zip(js, js[1:]):
                if kind == "ridge" and u == sx[0]: continue
                n = v - u; vl, vr = (u == x0 or y < e and u == a), (v == x1 or y < e and v == b); cl, cr = (kind == "ridge" and u == sx[1]), (kind == "ridge" and v == sx[0])
                leg = "" if kind == "ridge" or not (vl or vr) else "L" if vl else "R"
                top = True if leg and kind == "field" and y + 18 * courses == ridge else wing - y - g if leg and kind == "field" and y < e else False
                over = side == "HS" and kind == "eave" and v == a
                weeps = () if kind == "ridge" else tuple(q - u for q in sorted(J[side, y + 18 * courses]) if u < q < v)
                ol, or_ = B["verge"] if vl else l0, B["verge"] if vr else l0                      # from an outer end the lane stands clear of the leg
                if courses == 1 and kind != "ridge" and not leg and {u, v} & {a, b}: ol, or_ = ol + B["step_in"], or_ + B["step_in"]      # beside the hall's low roof
                if courses == 2: legs = [(q, x) for x in (ol, n - or_ - w) for q in (-1, 1)]         # one lane an end, plate A below plate B up the slope: all over the ribs
                elif kind == "ridge": legs = [(-1, ol), (-1, n - or_ - w)]                           # one plate an end, in the outer lane: a pair carried no more
                elif n <= 36 and (vl or vr): p = [(-1, B["verge"]), (1, B["verge"] + l1 - l0)]; legs = p if vl else [(q, n - x - w) for q, x in p]
                else: legs = [(-1, ol), (1, ol + l1 - l0), (1, n - or_ - (l1 - l0) - w), (-1, n - or_ - w)]      # one course: both feet in one rebate, so two lanes
                pre = dict(eave="RE", ridge="RR", field="RD" if courses == 2 else "RS")[kind]; sq = "L" if vl or cl else "R" if vr or cr else ""
                stop = "" if not top else "T" if top is True else "S" if top < 60 else "S4"
                base = f"{pre}{'v' if leg else ''}{n}{sq}{stop}{'j' if over else ''}{'s' if cl or cr else ''}"
                spec = (kind, courses, n, sq, leg, top, over, kind == "ridge" and (vl or vr))
                bars.append(dict(side=side, x=u, y=y, n=n, courses=courses, kind=kind, sq=sq, legs=legs, code=base, spec=spec, weeps=weeps))
    cut = {}; types = {}
    for q in bars: cut.setdefault(q["code"], set() if q["kind"] == "ridge" else {18, q["n"] - 18}).update(q.pop("weeps"))
    for q in bars: spec = q.pop("spec") + (tuple(sorted(cut[q["code"]])),); assert types.setdefault(q["code"], spec) == spec, q["code"]      # one code, one stone
    return bars, types


def side_strip(J, kind="field"):
    """Loose strip in the two kerfs of a side joint (stone_unit.roof.strip), axes of the bar to its left with x = 0 at that bar's nominal right end: its
    foot on the wash of the course below, its head under the bar above."""
    q = J.u["strip"]; n1 = q["n"] + q["kerf"] - .01; n0 = n1 - q["t"]; f0 = J.slope * n1 + .06; f1 = f0 + J.course + J.lap - .1 if kind != "ridge" else min(f0 + J.course + J.lap - .1, roof_section_top(J) - .1)
    return bar([(n0, f0), (n1, f0), (n1, f1), (n0, f1)], -J.gap - q["d"] + q["play"], q["d"] - q["play"])


def roof_section_top(J):
    """How far up the slope a top-course bar reaches at the depth of its strip."""
    b = bar(roof_section(J, "ridge"), 0, 1) ^ cube(-1, J.u["strip"]["n"], -99, 2, J.u["strip"]["n"] + J.u["strip"]["kerf"], 299); return b.bounding_box()[5]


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


def _taper(poly, z0, z1, k):
    """Prism on a plan polygon symmetric about x = 0 at z1, its sides drawn in by k an inch of depth below z1 (a wedge). poly is convex."""
    f = lambda z: [(x - math.copysign(k * (z1 - z), x), y, z) for x, y in poly]; return Manifold.hull_points(f(z0) + f(z1))


def deck_key(J, D, z=None, gap=0.0, over=0.0):
    """Dovetail wedge across the bed joint of two planks (params deck.key), kit axes of the upper plank: x about the key's middle, y from the upper
    plank's lower bed, z from its soffit line there. gap: that bed is cut back this far. over: made longer up and down, to cut its grooves with."""
    k = D["key"]; z0, z1 = z or k["z"]; w, e, d = k["waist"] / 2, k["end"] / 2, k["d"]; y0, y1 = -J.gap, gap; lo, hi = z0 - over, z1 + over; q = k["taper"]; w += q * over; e += q * over
    return _taper([(-e, y0 - d), (e, y0 - d), (w, y0), (-w, y0)], lo, hi, q) + _taper([(-w, y0 - .01), (w, y0 - .01), (w, y1 + .01), (-w, y1 + .01)], lo, hi, q) + _taper([(-w, y1), (w, y1), (e, y1 + d), (-e, y1 + d)], lo, hi, q)


def deck_tongue(J, D, over=0.0):
    """Level wedge in the ends of two planks on one bearing (params deck.tongue): x across the end joint, 0 at the first plank's end, y and z of the plank."""
    k = D["tongue"]; y1 = 18.0 - J.gap + over; h, q = k["h"], k["taper"]; f = lambda y: h - q * (18.0 - J.gap - y); x0, x1 = -k["d"], J.gap + k["d"]
    P = [(k["y0"], k["z"]), (y1, k["z"]), (y1, k["z"] + f(y1)), (k["y0"], k["z"] + f(k["y0"]))]; return bar(P, x0, x1)


def plank(J, L, t=None, seats=((0, 18), (-18, 0)), groove=True, cut=0.0, deck=None, keys=(), low=True, ends=""):
    """Roof plank of length L. seats: (x0, x1) stretches of the soffit cut level and plumb to sit on a stepped support;
    a negative value counts back from the far end. cut: the lower bed cut back this far (the warm row of the eave break)."""
    m = bar(plank_section(J, t, groove), 0, L)
    if cut: m -= cube(-1, -1, -80, L + 1, cut, 120)
    for a, b in seats: m -= cube(a if a >= 0 else L + a, J.seat[0], -40, b if b > 0 else L + b, 40, J.seat[1])
    if deck:                                                                # deck: grooves for the wedges, x of the keys in both beds (low: in the lower one too), the ends ('L', 'R') that take a tongue
        up = deck_key(J, deck, over=30).translate((0, 18, 21)); lo = deck_key(J, deck, gap=cut, over=30)
        for x in keys: m -= up.translate((x, 0, 0)) + (lo.translate((x, 0, 0)) if low else Manifold())
        T = deck_tongue(J, deck, 2.0)
        if "L" in ends: m -= T.translate((-J.gap, 0, 0))
        if "R" in ends: m -= T.translate((L, 0, 0))
    return m


def ridge_plank(J, L, hgt=None, end=None):
    """Bar on the crown blocks under the ridge: a level channel in its top is the bed for the short heels of both top courses.
    end (a, b): at a gable the soffit of the first a inches is cut up by b, so that the bar passes over the apex stone of the
    skin with no notch through the skin beside it."""
    W = 12.0 - J.gap; a = 2.0 - J.gap / 2; hgt = hgt or J.ridge_h
    m = bar([(0, 0), (W, 0), (W, hgt), (W - a, hgt), (W - a, hgt - J.heel_stop), (a, hgt - J.heel_stop), (a, hgt), (0, hgt)], 0, L)
    return m - cube(-1, -1, -1, end[0], W + 1, end[1]) if end else m


# ------------------------------------------------------------ ribs and the kitchen arch
def fixes(h):
    """The stone fixes of 2026-12-23 (params stone_fixes; RH_FIX=arch,lintel,rib or none tries them one by one)."""
    e = os.environ.get("RH_FIX"); return {k for k, v in h.p.get("stone_fixes", {}).items() if v} if e is None else set(e.split(",")) - {"none"}


def bond_cut(n): return 24 if n % 2 else 12          # in along the rib's 36: where ring stone n is split, so no split stands over another


def on_lattice(h):
    """True if this house stands on the kit lattice: 18 in of plan to one 21 in wall course, the plank line through the
    lattice, 24 in of sandstone, 50 ft deep. Then its stones are the catalogue's. Design studies also try houses that are not."""
    r, w = h.p["roof"], h.p["stone_unit"]["wall"]
    return abs(h.tan - 7 / 6) < 1e-6 and abs(r["plank_z0"] * 12 - 421) < 1e-3 and abs(h.ts - 2) < 1e-9 and abs(h.D - 50) < 1e-9 and w["course"] == 21 and w["width"] == 36


def pier_edge(nose, k):
    """Outer edge (in, negative outward from the inner wall face) of pier course k for a pier whose nose is at `nose`.
    The top courses step back with the roof to seat the planks; a pier shallower than the eave is corbelled out to it in two courses."""
    ke = int((nose + 348) // 18); return 18 * k - 348 if k >= ke else (nose + 18 * ke - 348) / 2 if k == ke - 1 else nose


def pocketed(h):
    """Rib springer courses that a climbing pier strut passes through (the course above its toe); the other such courses take an SB12."""
    k0 = math.floor(h.p["rib"]["spring_z"] * 12 / 21); ks = math.ceil(348 / 18 + 1e-9); sh = short_springers(h)
    return {f"RS{k + 1}" for k in h.p["pier"]["struts"]["PZ"] if k0 <= k + 1 < ks and k + 1 not in sh}


def short_springers(h):
    """Springer courses that stop at the inner face of the wall: the head courses of the outer openings beside the ribs. There the sandstone over
    the opening is a lintel that bears 12 in on the wall's own stones in the springer's place, behind the cellular glass (18 in over an inset window)."""
    k0, ks = math.floor(h.p["rib"]["spring_z"] * 12 / 21), math.ceil(348 / 18 + 1e-9)
    return {round(o.z1 * 12 / 21) for o in h.openings if o.wall in "SN"} & set(range(k0, ks))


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
    short = short_springers(h)
    for k in range(k0, ks):                                                                                       # springers
        z0, z1 = c * k, c * k + c; a = 0.0 if k in short else max(-h.ts * 12, 18.0 * k - 348); r1, rg, nib, rw = sand_rebate(Joint(h, "wall"))
        bed = [(a, z0 + r1), (a + nib, z0 + r1), (a + nib, z0 + rg), (a + rw, z0 + rg), (a + rw, z0)] if a == -h.ts * 12 else [(a, z0)]        # at the wall face: the bed rebate the pier struts bear in
        q = bed + [(yi(z0), z0)] + ([tuple(P[0])] if z0 < P[0][1] < z1 else []) + [(yi(z1), z1), (a, z1)]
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


def attic_seat(h):
    """(back of the pocket, end of the beam, edge of the bearing) in y inches for the attic floor beams' ends, which sit in the rib springers: the
    pocket is `d` deep from the soffit at the seat's level."""
    k = h.p["rib"]["pocket"]; C = rib_stones(h)[2]["soffit"]; y = float(np.interp(k["attic"], C[:, 1][:int(np.argmax(C[:, 1])) + 1], C[:, 0][:int(np.argmax(C[:, 1])) + 1])); b = round((y - k["d"]) * 4) / 4
    return b, b + h.p["fire"]["beam_gap_in"], y - k["edge"]


def rib_pockets(h):
    """Springers notched for the attic floor beams: code -> {suffix: (z0, z1) of the notch}. T1 over the hall is deeper than B1 in the wings and
    reaches one stone higher: that stone comes with the notch (t) and without."""
    k = h.p["rib"]["pocket"]; S = h.p["steel_sections"]; A = h.lv["attic"] * 12; topB = A - 15 + S["B1"]["d"] / 50.8 + 1; topT = A - 10.8 + S["T1"]["d"] / 50.8 + 1; out = {}
    for d in rib_stones(h)[0]:
        z = [q[1] for q in d["poly"]]; lo, hi = min(z), max(z)
        if not d["code"].startswith("RS") or hi <= k["attic"] or lo >= topT: continue
        cut = (max(lo - 1, k["attic"]), hi + 1 if topB > hi - 5 else topT)
        out[d["code"]] = {"": None, "t": cut} if lo >= topB else {"": cut}
    return out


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
        long_ = "arch" in fixes(h) and band.bounds()[2] - band.bounds()[0] > 48      # a long filler hung out over the ring and carried the wall in bending: split, its inner half loads the ring
        for a in range(0, int(m), 36):
            cell = band ^ _cs([(a, 0), (a + 36, 0), (a + 36, 999), (a, 999)]) if 21 * k + 21 > zc + R + depth - 12 or long_ else band if a == 0 else None      # only the course over the crown is long enough to need perpends
            for q in (cell.to_polygons() if cell is not None else []):
                if not ok(q): thin += [a] if k == k1 - 1 else []; continue
                q = np.array(q); i = len(out); rect = len(q) == 4 and abs(abs(CrossSection([q]).area()) - np.ptp(q[:, 0]) * 21) < 1e-6; code = f"SC{round(np.ptp(q[:, 0]))}" if rect else f"AF{k}{'abcdef'[a // 36]}"
                name = "Stone beside the kitchen arch, course %d" % k; out.append(dict(code=code, name=name, poly=q * (-1, 1) + (W, 0), flip=True, k=k))               # the far half: mirror images
                cut = (CrossSection([q]) - pocket).to_polygons(); same = len(cut) == 1 and abs(abs(CrossSection(cut).area()) - abs(CrossSection([q]).area())) < 1e-6
                if same: out.append(dict(code=code, name=name, poly=q, flip=False, k=k))
                elif "arch" in fixes(h): out.append(dict(code=f"AF{k}{'abcdef'[a // 36]}p", name=name + ", with the girder pocket sawn half way through", poly=q, flip=False, k=k, pocket=(W - y - 9, 142, W - y + 9, 21 * k1 + 1)))
                else: out += [dict(code=f"AF{k}{'abcdef'[a // 36]}p{t or ''}", name=name + ", at the girder pocket", poly=np.array(c), flip=False, k=k) for t, c in enumerate(cut) if ok(c)]
    cap = None
    if thin:                                                             # over the crown the last band is a feather edge: there the course above is cut to the back of the ring instead
        sa = min(thin); cap = (sa, W - sa); q = np.array((_cs([(sa, 21 * k1 - 21), (m, 21 * k1 - 21), (m, 21 * k1 + 21), (sa, 21 * k1 + 21)]) - hole - ring).to_polygons()[0]); code = f"AF{k1}{'abcdef'[sa // 36]}"
        # a door in the floor above can start on this course (owner 2026-12-20: the stone stood in bedroom 4's doorway): the stone stops at its jamb, a type of its own
        e = o.c + o.w / 2 if o.wall == "CE" else None; s_ = (lambda y: (e - y) * 12 + 36) if o.wall == "CE" else (lambda y: (y - (o.c - o.w / 2)) * 12 + 36)
        doors = [sorted((s_(d.c - d.w / 2), s_(d.c + d.w / 2))) for d in h.openings if d.wall == o.wall and d.kind != "arch" and d.z0 * 12 < 21 * k1 + 21 and d.z1 * 12 > 21 * k1]
        for flip, p_ in ((True, q * (-1, 1) + (W, 0)), (False, q)):
            c_ = CrossSection([_ccw(p_)])
            for d0, d1 in doors: c_ = c_ - _cs([(d0, 21 * k1 - 30), (d1, 21 * k1 - 30), (d1, 21 * k1 + 30), (d0, 21 * k1 + 30)])
            P_ = [np.array(c) for c in c_.to_polygons() if ok(c)]; cut = abs(c_.area() - abs(CrossSection([_ccw(p_)]).area())) > 1e-6
            out += [dict(code=code + (("k" if flip else "j") if cut else ""), name="Stone over the crown of the kitchen arch" + (", stopped at the door above" if cut else ""), poly=pp, flip=flip and not cut, k=k1) for pp in P_]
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
        add("WB6", "Wall bar, 6 in: granite jamb stub between a pier and an inset window, sill course and up", *G, lambda: wall_bar(W, 6))
        add("WJ6", "Granite jamb stub, 6 in, top course under a flat arch: level top for the end voussoir", *G, lambda: jamb_stub(W, 6))
        for L in (36, 18):
            add(f"WB{L}", f"Wall bar, {L} in", *G, lambda L=L: wall_bar(W, L))
            for e in "LR": add(f"WB{L}s{e}", f"Wall bar, {L} in, {'left' if e == 'L' else 'right'} end cut back to seat a flat arch", *G, lambda L=L, e=e: wall_bar(W, L, (e == "R", e == "L"), skew=e))
            add(f"WB{L}c", f"Wall bar, {L} in, top course of a long wall: top cut parallel to the planks over it", *G, lambda L=L: wall_bar(W, L, cope=True))
        for L in (42, 24): add(f"WB{L}", f"Wall bar, {L} in, at the end of a gable course: runs on behind the corner pier's back", *G, lambda L=L: wall_bar(W, L))
        add("WT", "Wall tie: loose granite, dovetail nose in the bar's back kerf, tail and lug in the sandstone bed rebate", "granite_tie", "granite", lambda: tie(W), "yzx")
        add("PS", f"Level pier strut: granite, {W.strut_w:g} x {W.tie:g} in, across the cellular glass from the pier's back into the sandstone bed rebate", "granite_tie", "granite", lambda: pier_strut(W, ease="strut" in fixes(h)), "yzx")
        add("PZ", f"Climbing pier strut: granite slab {W.zstrut_w:g} in wide, {W.web:g} in thick, from a toe on the pier, its foot hooked under the pier block, two courses up into the sandstone bed rebate", "granite_tie", "granite", lambda: zstrut(W), "yzx")
        for L in (36, 24): add(f"GP{L}", f"Skin plinth block on the levelled rock, {L} in, {W.t + W.drain:g} in deep", "footing", "granite", lambda L=L: cuboid(L, W.t + W.drain, c))
        add("WRL", "Gable rake bar, rising to the right", *G, lambda: wall_bar(W, 48, (False, True), rake="L")); add("WRR", "Gable rake bar, rising to the left", *G, lambda: wall_bar(W, 48, (True, False), rake="R"))
        add("WA60", "Gable apex stone", *G, lambda: wall_bar(W, 60, (False, False), rake="A")); add("BF", "Baffle strip for a vertical skin joint", "granite_baffle", "granite", lambda: baffle(W), "zyx"); add("BFc", "Baffle strip, top course of a long wall: cut short under the planks", "granite_baffle", "granite", lambda: baffle(W, True), "zyx")
        for k, n in (("VLe", "end voussoir, left"), ("VL", "voussoir, left"), ("VR", "voussoir, right"), ("VRe", "end voussoir, right")): add("H" + k, "Flat arch " + n, "granite_head", "granite", lambda k=k: head(W, k))
        for w in (24, 12): add(f"HK{w}", f"Flat arch key, {w} in soffit", "granite_head", "granite", lambda w=w: head(W, "K", w))
        for L in (72, 108):
            add(f"SL{L}", f"Window sill, {L} in, in the skin: to the frame in the plane of the cellular glass", "granite_sill", "granite_smooth", lambda L=L: sill(W, L)); add(f"TH{L}", f"Door threshold, {L} in, in the skin", "granite_sill", "granite_smooth", lambda L=L: sill(W, L, True))
        add("SL60", "Window sill, 60 in, in the skin between two jamb stubs: to the frame in the plane of the cellular glass", "granite_sill", "granite_smooth", lambda: sill(W, 60))
        # granite blocks: plinth and piers. Plain blocks are named long side first; blocks that carry kerfs or a skewback are named width x depth
        for a, b in ((36, 36), (36, 24), (36, 18), (24, 24), (24, 18), (18, 18), (36, 12), (24, 12), (18, 12)): add(f"G{a}x{b}", f"Granite block {a} x {b}", "granite_pier", "granite", lambda a=a, b=b: cuboid(a, b, c))
        for a in (36, 24, 18):
            for b in (36, 24, 18, 12):                                          # 12 deep: the top course of a pier, which stops 6 in short of the sandstone
                for f in PIER_FLAGS[1:]:
                    n = ", ".join({"a": "baffle kerfs left", "b": "baffle kerfs right", "na": "skewback left", "nb": "skewback right", "ca": "kerfs for the gable skin, left", "cb": "kerfs for the gable skin, right"}[q] for q in f)
                    add(f"G{a}x{b}" + "".join(f), f"Pier block {a} x {b}: {n}", "granite_pier", "granite", lambda a=a, b=b, f=f: pier_block(W, a, b, f))
        for b in (36, 24, 18, 12):                                              # the back block of a frame pier at a climbing strut's toe: two pockets
            for f in PIER_FLAGS:
                add(f"G36x{b}" + "".join(f) + "z", f"Pier block 36 x {b}" + ("".join(", " + q for q in f)) + ", pocketed for two climbing struts", "granite_pier", "granite",
                    lambda b=b, f=f: pier_block(W, 36, b, f) - sum((zstrut_pocket(W, l + ZX[i][0]).translate((0, b - W.pier_back, 0)) for i, l in enumerate((0, 24))), Manifold()))
        add("FT", "Footing block", "footing", "granite_smooth", lambda: cuboid(36, 30, 27)); add("FT54", "Footing block, 54 in", "footing", "granite_smooth", lambda: cuboid(54, 30, 27)); add("FT96", "Footing block, 96 in", "footing", "granite_smooth", lambda: cuboid(96, 30, 27))
        # sandstone walls
        for L in (54, 36, 24, 18, 12, *((30,) if fixes(h) & {'short', 'shortcross'} else ())):
            add(f"SR{L}", f"Sandstone bar behind the skin, {L} in", *S, lambda L=L: sand_bar(W, L)); add(f"ST{L}", f"Sandstone wall-head bar, {L} in", *S, lambda L=L: sand_bar(W, L, cope=True))
        add("SR6", "Sandstone bar behind the skin, 6 in: between a rib springer and the jamb of an inset window", *S, lambda: sand_bar(W, 6))
        add("SQ24", "Sandstone corner bar, 36 deep", *S, lambda: sand_bar(W, 24, 36.0))
        PK = h.p["rib"]["pocket"]; two = lambda: (zstrut_pocket(W, ZX[0][0]) + zstrut_pocket(W, 24 + ZX[1][0])).translate((0, -W.sand, -c))      # the two climbing struts behind a frame pier
        add("SB36", "Sandstone jamb bar behind a frame pier, 36 in, pocketed for two climbing pier struts", *S, lambda: sand_bar(W, 36) - two())
        add("SB36n", f"Sandstone jamb bar behind a frame pier, 36 in, pocketed for two climbing pier struts, notched {PK['w']:g} x {PK['d']:g} in for the end of a floor beam", *S, lambda: sand_bar(W, 36) - two() - cube(18 - PK["w"] / 2, 24 - PK["d"], -1, 18 + PK["w"] / 2, 25, c + 1))
        add("BP12", f"Pad stone under a floor beam's end, {PK['w']:g} in, {PK['pad']:g} in high, between the ends of two lintels", *S, lambda: cuboid(PK["w"], 24, PK["pad"]))
        for L in (54, 36, 30, 24, 18, 12): add(f"SC{L}", f"Sandstone block, {L} in", *S, lambda L=L: cuboid(L, 24, c))
        FX = fixes(h)
        if "legs" in FX:                                                         # the legs under the kitchen arch: each block in two through the wall, like the ring that stands on them
            for L in (54, 36, 30, 24, 18): [add(f"SC{L}x{w_}", f"Sandstone block, {L} in, {w_} in part of the wall's thickness", *S, lambda L=L, w_=w_: cuboid(L, w_, c)) for w_ in (16, 8)]
        if "lintel" in FX:                                                       # two courses deep: bending stress a quarter of one course (2026-12-23). The ends of an outer lintel stop at one course, under the jamb stones
            for L in (48, 54): add(f"LT{L}", f"Sandstone lintel, {L} in, two courses deep", *S, lambda L=L: cuboid(L, 24, 2 * c))
            add("LT48p", "Sandstone lintel, 48 in, two courses deep, pocketed for a bridge girder", *S, lambda: cuboid(48, 24, 2 * c) - cube(6, -1, c, 24, 12, 2 * c + 1))
            for L, sfx, a_, b_ in ((96, "", 12, 84), (102, "", 0, 90), (102, "r", 12, 102)): add(f"LR{L}{sfx}", f"Sandstone lintel over an outer opening, {L} in, two courses deep, its ends one course where a jamb stone stands on them", *S, lambda L=L, a_=a_, b_=b_: sand_bar(W, L) + cube(a_, 0, c - .01, b_, 24, 2 * c))
            if "halves" in FX:                                                   # an outer and an inner half, like the hall's: one can crack or be lost and the other still carries
                for L, sfx, a_, b_ in ((96, "", 12, 84), (102, "", 0, 90), (102, "r", 12, 102)):
                    for hf, y0_, y1_ in (("f", 0, 12), ("b", 12, 24)): add(f"LR{L}{sfx}{hf}", f"Sandstone lintel over an outer opening, {L} in, two courses deep, {'outer' if hf == 'f' else 'inner'} half", *S, lambda L=L, a_=a_, b_=b_, y0_=y0_, y1_=y1_: ((sand_bar(W, L) + cube(a_, 0, c - .01, b_, 24, 2 * c)) ^ cube(-1, y0_, -1, L + 1, y1_, 99)).translate((0, -y0_, 0)))
            for sfx, y0_, y1_ in (("f", 0, 12), ("b", 12, 24)): add(f"LR132{sfx}", f"Sandstone lintel over a hall opening, 132 in, two courses deep, {'outer' if sfx == 'f' else 'inner'} half", *S, lambda y0_=y0_, y1_=y1_: ((sand_bar(W, 132) + cube(12, 0, c - .01, 120, 24, 2 * c)) ^ cube(-1, y0_, -1, 133, y1_, 99)).translate((0, -y0_, 0)))
        else:
          for L in (48, 54): add(f"LT{L}", f"Sandstone lintel, {L} in", *S, lambda L=L: cuboid(L, 24, c))
          for L in (96, 102, 132): add(f"LR{L}", f"Sandstone lintel over an outer opening, {L} in (12 in bearing each side, 18 in at a corner), rebated like the bars for the ties", *S, lambda L=L: sand_bar(W, L))
        add("SP18", "Sandstone block behind a girder pocket", *S, lambda: cuboid(18, 12, c))
        self.arch = A = arch_stones(h); add("AV", "Kitchen arch voussoir", *S, lambda: slab(A["vous"], 0, A["thick"]), "xyz")
        if "arch" in FX: [add(f"AV{w_}", f"Kitchen arch voussoir, {w_} in part", *S, lambda w_=w_: slab(A["vous"], 0, w_), "xyz") for w_ in (16, 8)]      # every ring stone in two through the wall, the splits staggered like the ribs'
        for d in A["fill"]:
            if d["code"] not in self.types: q = np.array(d["poly"]) * ((-1, 1) if d["flip"] else (1, 1)); add(d["code"], d["name"], *S, lambda q=q, b=d.get("pocket"): slab(q - q.min(0), 0, A["thick"]) - (cube(b[0], -1, b[1], b[2], 12, b[3]).translate((-q[:, 0].min(), 0, -q[:, 1].min())) if b else Manifold()))
        if "arch" in FX:                                                         # the skewback the ring stands on, in two as well
            sk = next(d for d in A["fill"] if d["k"] == A["k"][0] and d["code"].startswith("AF")); q = np.array(sk["poly"]) * ((-1, 1) if sk["flip"] else (1, 1)); self.skew = sk["code"]
            for w_ in (16, 8): add(f"{self.skew}{w_}", sk["name"] + f", under the foot of the ring, {w_} in part", *S, lambda q=q, w_=w_: slab(q - q.min(0), 0, w_))
        # ribs
        self.rib, self.rib_joints, self.rib_info = rib_stones(h); self.leaf = 2 * h.p["rib"]["leaf_in"] + h.p["rib"]["slot_in"]
        Z = pocketed(h); self.beam_seat = rib_pockets(h)
        for d in self.rib:
            for sfx, zt in self.beam_seat.get(d["code"], {"": None}).items():
                note = (", pocketed for two climbing pier struts" if d["code"] in Z else "") + (f", notched {PK['w']:g} in wide from the soffit for the end of an attic floor beam" if zt else "")
                add(d["code"] + sfx, d["name"] + note, "sandstone_rib", "sandstone", lambda q=np.array(d["poly"]), z=d["code"] in Z, zt=zt: bar(q - q.min(0), 0, self.leaf) - (two() if z else Manifold())
                    - (cube(18 - PK["w"] / 2, attic_seat(h)[0] - q[:, 0].min(), zt[0] - q[:, 1].min(), 18 + PK["w"] / 2, 99, zt[1] - q[:, 1].min()) if zt else Manifold()), "yxz")
                if "rib" in FX and d["order"] >= 5:                              # from course 16 up: every ring stone in two, the splits staggered from stone to stone, so no one stone carries the ring alone
                    w_ = bond_cut(d["order"])
                    for e_, x0_, x1_ in (("L", 0, w_), ("R", w_, self.leaf)): add(d["code"] + sfx + e_, d["name"] + note + f", {x1_ - x0_:g} in part", "sandstone_rib", "sandstone", lambda k=d["code"] + sfx, x0_=x0_, x1_=x1_: (self.solid(k) ^ cube(x0_, -99, -99, x1_, 999, 999)).translate((-x0_, 0, 0)), "yxz")
        if "rib" in FX: [add(f"RL{w_}", f"Rib crown block, {w_} in part", "sandstone_rib", "sandstone", lambda w_=w_: bar([(0, 0), (36, 0), (36, c), (0, c)], 0, w_), "yxz") for w_ in (24, 12)]
        add("RL36", "Rib crown block", "sandstone_rib", "sandstone", lambda: bar([(0, 0), (36, 0), (36, c), (0, c)], 0, self.leaf), "yxz")
        # planks: seats at a rib or pier, at a cross wall, and the stopped seats of the end bay over the gable wall or the end pier
        fr, cr, e = 18.25, 30.25, 51 - g / 2; og, op, hp = (e - 24.25, e + .25), (e - h.tw * 12 - .25, e + 18.25), 57.25; neg = lambda q: (-q[1], -q[0]); th = R.plank_hall
        P = [("P108", 108, None, ((0, fr), (-fr, 0))), ("P120", 120, None, ((0, cr), (-cr, 0))), ("P159gL", 159, None, (og, (-fr, 0))), ("P159gR", 159, None, ((0, fr), neg(og))), ("P159pL", 159, None, (op, (-fr, 0))), ("P159pR", 159, None, ((0, fr), neg(op))),
             ("PH144", 144, th, ((0, fr), (-fr, 0))), ("PH156", 156, th, ((0, cr), (-cr, 0)))]
        DK = h.p["deck"]; x_ = R.heel - R.u["heel"]; DK = self.deck = dict(DK, tongue=dict(DK["tongue"], y0=DK["tongue"]["y0"] + x_)) if x_ else DK      # a wider rebate (roof.bay.heel): the tongue starts as much higher, clear of it
        cl = DK["key"]["clear"]; ks_ = lambda L, s0, s1: (s0 + cl - g / 2, L - s1 - cl - g / 2)      # keys just clear of the seats, whose inner ends lie s0 and s1 in from the plank's ends
        E_ = lambda code: "R" if "L" in code[4:] else "L" if "R" in code[4:] else "LR"; run = lambda code: (max(op[1], og[1]), fr) if "L" in code[4:] else (fr, max(op[1], og[1])) if "R" in code[4:] else {108: (fr, fr), 144: (fr, fr), 120: (cr, cr), 156: (cr, cr)}[int(code[-3:])]
        self.keys = {code: ks_(L, *run(code)) for code, L, *_ in P}
        for code, L, t, seats in P: add(code, f"Roof plank, {L} in" + (f", {th:g} in thick" if t else ""), "sandstone_plank", "sandstone", lambda L=L, t=t, seats=seats, code=code: plank(R, L - g, t, seats, deck=DK, keys=self.keys[code], ends=E_(code)), lie="n")
        bk = h.p["roof"].get("eave_break_in", 0)
        if bk:                                                                   # the warm row over a long wall, its outer bed cut back for the glass of the eave break
            bh = h.p["roof"].get("eave_break_hall_in", bk)
            for code, L, t, seats in P: b_ = bh if code.startswith("PH") else bk; add(code + "c", f"Roof plank, {L} in" + (f", {th:g} in thick" if t else "") + f", over a long wall: outer bed cut back {b_:g} in for the eave break", "sandstone_plank", "sandstone",
                                            lambda L=L, t=t, seats=seats, b_=b_, code=code: plank(R, L - g, t, seats, cut=b_, deck=DK, keys=self.keys[code], ends=E_(code)), lie="n")
        for code, L, seats in [("E108", 108, P[0][3]), ("E120", 120, P[1][3]), ("E144", 144, P[6][3]), ("E156", 156, P[7][3]), ("E159L", 159, P[4][3]), ("E159R", 159, P[5][3]), ("E183L", 183, ((0, hp), (-fr, 0))), ("E183R", 183, ((0, fr), (-hp, 0)))]:
            self.keys[code] = tuple(x + (L - 156 if code[-1] == "L" else 0) for x in self.keys["PH156"]) if L == 183 else self.keys[{"E159L": "P159gL", "E159R": "P159gR", "E144": "PH144", "E156": "PH156"}.get(code, f"P{L}")]      # in line with the planks above
            for sfx, lo_ in (("k", True),) if L == 183 else (("", False),):
                add(code + sfx, f"Granite plank, {L} in, for an eave or the side of the hall roof" + (", keyed to the plank below it" if lo_ else ""), "granite_plank", "granite_roof", lambda L=L, seats=seats, code=code, lo_=lo_: plank(R, L - g, None, seats, deck=DK, keys=self.keys[code], low=lo_, ends=E_("E..." + code[-1])), lie="n")
        z_ = DK["key"]["z"]; zc = lambda b_: (max(z_[0], h.tan * (b_ + DK["key"]["d"]) + .4), z_[1])
        self.key_types = {0: "DK"}; add("DK", f"Deck key: dovetail wedge across a plank joint, {DK['key']['end']:g} in at the ends, {DK['key']['waist']:g} at the waist, {z_[1] - z_[0]:.3g} in high", "granite_key", "granite", lambda: deck_key(R, DK), "yzx")
        for b_ in sorted({h.p["roof"].get("eave_break_in", 0), h.p["roof"].get("eave_break_hall_in", 0)} - {0}): self.key_types[b_] = f"DK{b_:g}"; add(f"DK{b_:g}", f"Deck key across the eave break, {b_:g} in longer", "granite_key", "granite", lambda b_=b_: deck_key(R, DK, zc(b_), b_), "yzx")
        add("DT", f"Deck tongue: level wedge in the ends of two planks over a rib or a cross wall, {DK['tongue']['h']:g} in high", "granite_key", "granite", lambda: deck_tongue(R, DK), "yzx")
        for L in (108, 120, 144, 156): add(f"RP{L}", f"Ridge plank, {L} in", "sandstone_plank", "sandstone", lambda L=L: ridge_plank(R, L - g))
        add("RP159", "Granite ridge plank at a gable, 159 in: cut to pass over the apex stone; its end shows between the verge legs", "granite_plank", "granite_roof", lambda: ridge_plank(R, 159 - g, end=(e - W.cavity - 24 + .25, W.lap + W.rake_gap)))       # cut back to a quarter inch behind the back of the apex stone
        # roof skin. L/R: that end is square (no lap); v: verge bar with a leg over the plank ends; H: half length
        N = dict(field=("R", "Roof bar", "granite_roof"), eave=("RE", "Roof eave bar", "granite_eave"), ridge=("RR", "Roof bar of the top course", "granite_roof"))
        for kind, (pre, name, k) in N.items():
            for suf, L, lf, rt, leg in (("F", 36, 1, 1, None), ("H", 18, 1, 1, None), ("FL", 36, 0, 1, None), ("FR", 36, 1, 0, None), ("HL", 18, 0, 1, None), ("HR", 18, 1, 0, None), ("FLv", 36, 0, 1, "L"), ("FRv", 36, 1, 0, "R"), ("JL", 54, 0, 1, None), ("JR", 54, 1, 0, None), ("JLv", 54, 0, 1, "L"), ("JRv", 54, 1, 0, "R")):
                jt = {"JL": 36, "JR": 18}.get(suf[:2]); n = name + (", half" if L == 18 else ", one and a half" if L == 54 else "") + ("" if lf and rt else ", %s end square" % ("left" if rt else "right")) + (", with verge leg" if leg else "")
                if leg and kind == "ridge":                                          # no leg on the top course: at a gable it runs on to the ridge line instead
                    add(pre + suf, n + ": cut on the ridge line", k, "granite_roof", lambda L=L, lf=lf, rt=rt: roof_bar(R, "ridge", L, bool(lf), bool(rt), end=True), lie="n"); continue
                add(pre + suf, n, "granite_verge" if leg else k, "granite_roof", lambda kind=kind, L=L, lf=lf, rt=rt, leg=leg, jt=jt: roof_bar(R, kind, L, bool(lf), bool(rt), leg, joint=jt), lie="n")
                if leg and kind == "field":
                    add(pre + suf + "T", n + ", leg stopped at the ridge", "granite_verge", "granite_roof", lambda L=L, lf=lf, rt=rt, leg=leg, jt=jt: roof_bar(R, "field", L, bool(lf), bool(rt), leg, top=True, joint=jt), lie="n")
                    add(pre + suf + "S", n + ", leg stopped under the wing eave", "granite_verge", "granite_roof", lambda L=L, lf=lf, rt=rt, leg=leg, jt=jt: roof_bar(R, "field", L, bool(lf), bool(rt), leg, top=48 - g, joint=jt), lie="n")
                    add(pre + suf + "S3", n + ", leg stopped under the wing eave a course lower down", "granite_verge", "granite_roof", lambda L=L, lf=lf, rt=rt, leg=leg, jt=jt: roof_bar(R, "field", L, bool(lf), bool(rt), leg, top=66 - g, joint=jt), lie="n")
        add("REFj", "Roof eave bar, right lip cut to lie on the lower hall roof", "granite_eave", "granite_roof", lambda: roof_bar(R, "eave", 36, over=True), lie="n")
        for q_, sfx, way in ((-1, "u", "up"), (1, "d", "down")): add("RT" + sfx, f"Roof strut: granite plate {R.plate_w:g} x {R.strut:g} in, leaning {way} the slope from a plank's rebate to the slot under a roof bar", "granite_strut", "granite", lambda q_=q_: roof_strut(R, side=q_), "zxy")
        for kd, sfx in (("field", ""), ("ridge", "r")): add("RB" + sfx, f"Loose strip across a roof bar's side joint, {R.u['strip']['t']:g} in thick" + (", short: top course, and where the next course has its joint straight above" if sfx else ""), "granite_strip", "granite", lambda kd=kd: side_strip(R, kd), lie="n")
        add("RTr", f"Roof strut under a top-course bar: plumb granite plate {R.plate_w:g} x {R.strut:g} in, ridge-plank channel to the bar's slot", "granite_strut", "granite", lambda: roof_strut(R, "ridge"), "zxy")
        rs = h.p["roof"].get("ridge_strip")
        if rs:                                                                   # on the glass's crest, up to the saddle: see params roof.ridge_strip
            self.ridge_strip = (rs, -(R.t + R.cavity) / R.cs - h.tan * rs / 2, -2 * R.sn - .125); hs_ = self.ridge_strip[2] - self.ridge_strip[1]
            for L in (36, 18): add(f"RZ{L}", f"Loose ridge strip, {L} in: closes the cavity between the two slopes", "granite_strut", "granite", lambda L=L: cuboid(L - .125, rs, hs_))
        add("SD", "Ridge saddle", "granite_ridge", "granite_roof", lambda: saddle(h, R), "zyx"); add("SDa", "Ridge saddle, first of the run", "granite_ridge", "granite_roof", lambda: saddle(h, R, left=False), "zyx")
        add("SD18", "Ridge saddle, last of the run", "granite_ridge", "granite_roof", lambda: saddle(h, R, 18.0, right=False), "zyx")
        self.bay = None
        if roof_bars(h) == "bay": self.bay_kit(add)

    def bay_kit(self, add):
        """The stones of the roof of bay-long bars (params roof.bars: bay); their plates are longer and thicker, and two-course bars have their own."""
        R = self.R; D = two_course(R); self.bay, types = bay_layout(self.h)
        for code, (kind, courses, n, sq, leg, top, over, gable, weeps) in sorted(types.items()):
            name = dict(eave="Roof eave bar", ridge="Roof bar of the top course", field="Roof bar")[kind] + (" of two courses" if courses == 2 else "") + f", {n} in"
            name += (f", {'left' if sq == 'L' else 'right'} end square" if sq else "") + (", with verge leg" if leg else "") + (", cut on the ridge line" if gable else "")
            name += ("" if not top else ", leg stopped at the ridge" if top is True else ", leg stopped under the wing eave") + (", right lip cut to lie on the lower hall roof" if over else "")
            name += f", weep{'s' if len(weeps) > 1 else ''} {', '.join(map(str, weeps))} in from the left end" if weeps else ""
            add(code, name, "granite_verge" if leg else "granite_eave" if kind == "eave" else "granite_roof", "granite_roof", lambda J=D if courses == 2 else R, kind=kind, n=n, sq=sq, leg=leg, top=top, over=over, gable=gable, weeps=weeps:
                roof_bar(J, kind, n, sq != "L", sq != "R", leg or None, top=top, end=gable, over=over, joint=list(weeps)), lie="n")
        for q_, sfx, way in ((-1, "A", "up"), (1, "B", "down")): add("RT" + sfx, f"Roof strut under a two-course bar: granite plate {R.plate_w:g} x {R.strut:g} in, leaning {way} the slope from a plank's rebate to the slot under the bar", "granite_strut", "granite", lambda q_=q_: roof_strut(D, side=q_), "zxy")
        add("RBD", f"Loose strip across the side joint of a two-course roof bar, {R.u['strip']['t']:g} in thick", "granite_strip", "granite", lambda: side_strip(D), lie="n")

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
    K = J.sn / J.cs; z = lambda y0: K * y0 - (J.t + J.cavity + J.cg + J.plank_t) / J.cs; p = plank(J, w, depth, seats=())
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


BAY_MAIN = dict(R1="RD120", R2="RE108", R3="RDv54L")                     # under the roof of bay-long bars the main roof types are these stones of the kit


def make(h, code):
    if code in BAY_MAIN and roof_bars(h) == "bay": return Kit(h).solid(BAY_MAIN[code]).transform(SWAP)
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
    # pulled out (wind suction, frost jacking, earthquake): wall: the bar binds on its ties' noses and each tie's lug behind the sandstone nib, within
    # the play; roof: pushed down the slope, the bar's slot binds on its strut heads. Kit axes here (x along, y inward or plan up the slope, z up)
    if kind == "wall":
        kb = wall_bar(J); T = [tie(J).translate((x - J.tie / 2, 0, c)) for x in (w / 4, 3 * w / 4)]; S2 = sand_bar(J, w).translate((0, J.sand, c)); S1 = sand_bar(J, w).translate((0, J.sand, 0))
        r["tie_overlap_in3"] = sum(volume(q ^ (kb + S1 + S2)) for q in T)
        bind = lambda mv: min(sum(volume(kb.translate((0, -mv, 0)) ^ q) for q in T), sum(volume(q.translate((0, -mv, 0)) ^ S2) for q in T))
        lo, hi = 0.0, 1.0                                                              # how far it moves before the dovetail and the lug both bind
        for _ in range(12): m = (lo + hi) / 2; lo, hi = (lo, m) if bind(m) > 1e-3 else (m, hi)
        r["pullout_travel_in"] = hi; r["pullout_bind_in3"] = bind(hi + .1)
        A = CrossSection([_ccw(wall_section(J))]) - CrossSection([_ccw(tie_kerf(J))]); P = np.array(A.to_polygons()[0]); x_, y_ = P[:, 0], P[:, 1]; cr = x_ * np.roll(y_, -1) - np.roll(x_, -1) * y_
        r["cg_n_in"] = float(((x_ + np.roll(x_, -1)) * cr).sum() / (3 * cr.sum())); r["land_in"] = (J.land, J.lip); r["stands_on_land"] = J.land < r["cg_n_in"] < J.lip
    else:
        kb = roof_bar(J).transform(roof_axes(J)); q = sum((roof_strut(J, side=r_[0]).translate((x_, r_[1] - J.strut / 2, r_[3])) for x_, r_ in zip(strut_x(J, w), strut_rows(J, "field"))), Manifold())
        r["tie_overlap_in3"] = volume(kb ^ q); r["pullout_bind_in3"] = volume(kb.translate((0, -1.5, 0)) ^ q)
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
    bay = {}
    if roof_bars(h) == "bay": D = two_course(R); bay["roof_factor"] = volume(roof_bar(D, "field", 120, joint=[18, 102])) / (D.t * D.course * 120)      # bay-long bars: most are two courses
    leg = (volume(roof_bar(R, left=False, leg="L")) - volume(roof_bar(R, left=False))) / 1728 / (R.course / 12)
    pl = volume(plank(R, 108.0, seats=())) / (108 * (18 - R.gap) * R.plank_t / R.cs)                         # rebated plank against a plain slab of its thickness
    return dict(roof_factor=r1 / (R.t * R.course * R.width / 1728), wall_factor=w1 / (W.t * W.course * W.width / 1728), plank_factor=pl * (18 - R.gap) / 18,
                ridge=volume(saddle(h, R)) / 1728 / ft, eave=(volume(roof_bar(R, "eave")) / 1728 - r1) / ft, verge=leg, ridge_plank=volume(ridge_plank(R, 12.0)) / 1728) | bay


class _Key:
    """Hash a House by the parameters that shape the stones."""
    def __init__(self, h): self.h = h; self.k = repr((h.p["stone_unit"], h.p["roof"], h.p["wall"], roof_bars(h)))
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
    J = Joint(h, "wall"); q = pier_block(J, 36.0, 36.0, ("a",)).translate((0, J.pier_back - 36, 0)); b = wall_bar(J).translate((-36, 0, 0)); F = math.radians(J.fall_deg)
    R = np.array([[1, 0, 0, 0], [0, math.cos(F), math.sin(F), J.cover + J.groove_w / 2 + .1 * math.sin(F)], [0, -math.sin(F), math.cos(F), .1 * math.cos(F)]], float); bf = baffle(J).transform(R)
    lift = lambda d: bf.translate((0, d * math.sin(F), d * math.cos(F))); c = J.course; here = q + b + q.translate((0, 0, -c)) + b.translate((0, 0, -c))
    return {"stack_overlap_in3": volume(q ^ q.translate((0, 0, c))), "neighbour_overlap_in3": volume(q ^ b),                              # the baffle goes in before the course above
            "lift_in_in3": max(volume(lift(d) ^ here) for d in (0, 2, 5, 9, 20)), "baffle_under_next_course_in3": volume(bf ^ (q.translate((0, 0, c)) + b.translate((0, 0, c))))}


def export_stl(h, out=ROOT / "out" / "stl"):
    out.mkdir(parents=True, exist_ok=True); rows = []
    for f in out.glob("*.stl"): f.unlink()                                       # no file of a shape that no longer exists
    for code, name, fam, sp in TYPES:
        m = to_trimesh(make(h, code)); m.export(out / f"{code}_{name.replace(' ', '_').lower()}.stl"); rows.append((code, name, m))
    for k in ("roof", "wall"):
        J = Joint(h, k); to_trimesh(backing(J)).export(out / f"{k}_sandstone_backing.stl")
    return rows


if __name__ == "__main__":
    h = House()
    for k in ("roof", "wall"):
        for e in (0, 87):
            print(k, e, {a: (round(b, 2) if isinstance(b, (int, float)) and not isinstance(b, bool) else b) for a, b in verify(h, k, e).items()})
    print("edges", {k: (round(v, 3) if isinstance(v, float) else v) for k, v in verify_edges(h).items()}, "corner", {k: (round(v, 3) if isinstance(v, float) else v) for k, v in verify_corner(h).items()}, "weights", {k: round(v, 4) for k, v in granite_weights(h).items()})
    for c_, n, m in export_stl(h): print(c_, n, "watertight", m.is_watertight, "bodies", m.body_count, "ft3", round(m.volume / 1728, 2), "extent in", m.extents.round(1))
