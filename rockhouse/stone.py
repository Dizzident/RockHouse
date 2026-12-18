"""Granite interlocking blocks as watertight solids.

Local block axes (inches): u = lateral, s = up the wall / up the slope, n = depth, 0 at the weather face, increasing INWARD.
Every joint is made of: a shoulder that falls outward, an upstand ("tongue") behind it, and a side half-lap with a gutter
that runs the full height of the block and empties through the nose onto the face of the course below.
Blocks go in by sliding DOWN (-s) so the flared rear key drops into its sandstone pocket."""
import math
from functools import lru_cache
from pathlib import Path
import numpy as np
import trimesh
from manifold3d import Manifold, CrossSection, Mesh
from .model import House, ROOT

IN = 1.0


def _extrude_u(poly, u0, u1):
    """poly in (n, s); extrude along u."""
    m = Manifold.extrude(CrossSection([np.array(poly, float)]), u1 - u0)     # x=n, y=s, z=u
    T = np.array([[0, 0, 1, u0], [0, 1, 0, 0], [1, 0, 0, 0]], float)         # -> (u, s, n)
    return _xf(m, T)


def _xf(m, T):
    r = m.transform(T)
    return r


def _ccw(p):
    p = np.array(p, float); a = 0.5 * np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])
    return p if a > 0 else p[::-1]


def _box(u0, u1, s0, s1, n0, n1):
    return Manifold.cube((u1 - u0, s1 - s0, n1 - n0)).translate((u0, s0, n0))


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

    def world(self, n, s):
        """(n, s) -> (horizontal inward, vertical up)."""
        a = math.radians(self.angle)
        return n * math.sin(a) + s * math.cos(a), -n * math.cos(a) + s * math.sin(a)


def key_pos(J, w):
    """Where the rear keys sit along a block, in inches from its left end: fixed offsets, so a long or short block keeps its
    keys (and the pockets in the sandstone behind) at the same places as the standard block."""
    base = [.25 * J.width, .65 * J.width]; out = [c + k * J.width for k in range(int(w // J.width) + 1) for c in base]
    out = [c for c in out if c + J.key_w / 2 + 2 <= w]; return out or [w / 2]


def profile(J):
    """Field block section in (n, s): shoulder at top (s = course at the face), nose lapping the course below."""
    g, c, lip, t, ns = J.gap, J.course, J.lip, J.t, J.nose
    sh = lambda n: J.slope * n
    tf = lip + g                                             # front face of the tongue
    rear0 = sh(tf) + J.lap + g                               # rear leg starts above the tongue below
    P = [(-ns, sh(-ns) + g), (lip, sh(lip) + g), (lip, rear0), (t, rear0), (t, c + sh(tf) + J.lap), (tf, c + sh(tf) + J.lap), (tf, c + sh(tf)), (0, c)]
    return _ccw(P)


def block(J: Joint, width=None, left=True, right=True, key=True, erode=0.0):
    """One field block. Exposure = J.course. left: carries the gutter ledge. right: overlapping lip."""
    w = width or J.width; g, c, k = J.gap, J.course, J.slope
    tf = J.lip + g
    P = profile(J); rear0 = k * tf + J.lap + g
    body = _extrude_u(P, 0, w)
    # side half-laps
    sl, lp = J.side_lip, J.side_lap
    S0, S1 = -60, 120
    if right:
        body += _extrude_u(P, w - .01, w + lp) ^ _box(w - .01, w + lp, S0, S1, -10, sl)                # lip reaches over the neighbour
        body -= _box(w + .75 - g, w + 1.75 + g, S0, S1, sl - J.rib - g, sl + .01)                      # slot for the water-stop rib
    body -= _box(w - g, w + lp + 1, S0, S1, sl, 60)                                                    # clear the neighbour ledge
    if left:
        body -= _box(-1, lp + g, S0, S1, -10, sl + g)                                                  # ledge under the neighbour lip
        body += (_extrude_u(P, .75, 1.75) ^ _box(.75, 1.75, S0, S1, sl - J.rib, sl + 1))                # water-stop rib behind the gutter
        gx = lp / 2 + g + .5
        body -= _box(gx - J.groove_w / 2, gx + J.groove_w / 2, S0, S1, sl, sl + g + J.groove_d)        # gutter
    if key:
        for cu in key_pos(J, w): body += _key(J, cu, rear0)
    if erode: body -= _box(-80, 160, S0, S1, -20, erode / 25.4)
    return body


def _key(J, cu, rear0, grow=0.0, up=0.0):
    """Rear key, flared in u (dovetail) with a seat on its lower face."""
    a, b, d = J.key_w / 2 + grow, J.key_w / 2 + J.key_flare + grow, J.key_d + grow
    s0 = rear0 + 1.0 - grow * 0
    pl = _ccw([(cu - a, J.t - .05), (cu + a, J.t - .05), (cu + b, J.t + d), (cu - b, J.t + d)])        # (u, n)
    m = Manifold.extrude(CrossSection([pl]), J.key_h + up)                                             # x=u, y=n, z=s
    return _xf(m, np.array([[1, 0, 0, 0], [0, 0, 1, s0], [0, 1, 0, 0]], float)) if True else m


def backing(J: Joint, width=None, depth=14.0):
    """Sandstone course behind one granite block: pockets open at the top, 1 in drained cavity on bosses."""
    w = width or J.width; cav = 1.0 if J.kind == "roof" else 0.5
    rear0 = J.slope * (J.lip + J.gap) + J.lap + J.gap
    s0 = rear0 + 1.0 + J.key_h - J.course + 0.0
    # bed joints fall outward like the granite shoulders, so cavity water cannot run in along them
    a, e = J.t + cav, J.t + depth; k = J.slope if J.kind == "roof" else 0.0
    b = _extrude_u(_ccw([(a, s0), (e, s0 + k * (e - a)), (e, s0 + J.course + k * (e - a)), (a, s0 + J.course)]), 0, w)
    for cu in key_pos(J, w): b -= _key(J, cu, rear0, grow=0.25, up=2 * J.course) if True else None
    return b


def mirror_v(m):
    """Mirror reversed orientation is handled by manifold."""
    return m.mirror((1, 0, 0))


def volume(m): return float(m.volume())


def to_trimesh(m):
    q = m.to_mesh(); return trimesh.Trimesh(np.asarray(q.vert_properties)[:, :3], np.asarray(q.tri_verts), process=True)


def special(h, J, which):
    """Edge pieces built from the same joint profile."""
    w = J.width; b = block(J); deep = J.t + 1 + h.p["roof"]["plank_in"] + .5       # roof edge legs reach just past the sandstone plank
    if which == "eave":                                        # bottom edge: solid nose, drip groove, and a leg covering the plank end
        b = block(J, key=False); rear0 = J.slope * (J.lip + J.gap) + J.lap + J.gap  # straight keys: this course is set square to the slope
        for cu in key_pos(J, w): b += _box(cu - J.key_w / 2, cu + J.key_w / 2, rear0 + 1, rear0 + 1 + J.key_h, J.t - .05, J.t + J.key_d)
        b += _box(0, w - J.gap, -6, .4, J.t - .05, deep)
        solid = _box(0, w, -6, J.course * .6, 0, J.t)
        solid -= _box(0, J.side_lap + J.gap, -60, 120, -10, J.side_lip + J.gap)
        solid += _box(.75, 1.75, -6, J.course * .6, J.side_lip - J.rib, J.side_lip + 1)
        gx = J.side_lap / 2 + J.gap + .5
        solid -= _box(gx - J.groove_w / 2, gx + J.groove_w / 2, -60, 120, J.side_lip, J.side_lip + J.gap + J.groove_d)
        solid -= _box(w - J.gap, w + 50, -60, 120, J.side_lip, 60)
        solid += _box(w - .01, w + J.side_lap, -6, J.course * .6, 0, J.side_lip)
        solid -= _box(w + .75 - J.gap, w + 1.75 + J.gap, -60, 120, J.side_lip - J.rib - J.gap, J.side_lip + .01)
        m = b + solid
        for n in (4.0,): m -= _box(-1, w + 60, -7, -5, n, n + 1.25)     # drip
        return m
    if which == "verge":                                       # gable edge: no right lip, 3 in raised water bar, drip below
        m = block(J, right=False)
        bar = _extrude_u(_ccw([(-3, J.slope * -2 + J.gap), (1, J.gap + J.slope), (1, J.course - 2.5), (-3, J.course - 2.5)]), w - J.gap - 4, w - J.gap)
        r0 = J.slope * (J.lip + J.gap) + J.lap + J.gap; a, e, k = J.t - .05, deep, J.slope * (deep - J.t)        # leg covering the plank ends
        m += _extrude_u(_ccw([(a, r0 + .2), (e, r0 + .2 + k), (e, r0 + J.course - .2 + k), (a, r0 + J.course - .2)]), w - J.gap - 6, w - J.gap)
        return m + bar
    if which == "ridge":                                       # saddle stone, both slopes
        a = math.radians(90 - J.angle); L = 22.0; T = 11.25
        prof = []
        def pt(d, n, side): # d down slope from apex, n outward from the top course face
            return (side * (d * math.cos(h.pitch) + n * math.sin(h.pitch)), -d * math.sin(h.pitch) + n * math.cos(h.pitch))
        n_out, n_in = T, 0.0
        ap_o = T / math.cos(h.pitch); ap_i = 0.0
        prof = [(0, ap_o), pt(L, T, 1), pt(L, 0.5, 1), pt(2, 0.5, 1), pt(2, 0.5, -1), pt(L, 0.5, -1), pt(L, T, -1)]
        lay = lambda n0, n1, z0, z1: Manifold.extrude(CrossSection([_ccw([(0, n1 / math.cos(h.pitch)), pt(L, n1, 1), pt(L, n0, 1),
                (0, n0 / math.cos(h.pitch)), pt(L, n0, -1), pt(L, n1, -1)])]), z1 - z0).translate((0, 0, z0))
        g, lp, md = J.gap, J.side_lap, 5.5                      # outer layer md..T laps the neighbour, inner layer carries the gutter
        m = Manifold.extrude(CrossSection([_ccw(prof)]), w - g)
        m -= lay(md, T + 1, -1, lp + g)
        m += lay(md - 1, md + J.rib, .75, 1.75)
        m -= lay(md - J.groove_d, md + .01, lp / 2 - .4, lp / 2 + 2.1)
        m += lay(md + g, T, w - g - .01, w + lp) - lay(md, md + g + J.rib + g, w + .75 - g, w + 1.75 + g)
        return m
    if which == "sill":                                        # recess sill: falls outward 10 deg, rear upstand and end dams
        W, D = 72.0, 42.0; f = math.tan(math.radians(10))
        prof = _ccw([(0, 0), (D, 0), (D, 12), (D - 5, 12), (D - 5, 9), (0, 9 - (D - 5) * f), (0, 0)][:-1])
        m = Manifold.extrude(CrossSection([prof]), W)
        end = _ccw([(0, 0), (D, 0), (D, 12), (0, 12 - (D - 5) * f)])
        for z in (0, W - 4): m += Manifold.extrude(CrossSection([end]), 4).translate((0, 0, z))
        m -= Manifold.cube((1.25, .75, W + 2)).translate((1.5, -.01, -1))
        return m
    if which == "corner":                                      # L quoin: two wall blocks mitre-free, one piece
        a_ = block(J, left=False, right=True, key=False, width=30)
        b_ = a_.mirror((1, 0, 0))                               # runs to -u
        # rotate b_ so its face looks to -u: (u, s, n) -> (n, s, -u) with corner at origin
        r = _xf(b_, np.array([[0, 0, 1, 0], [0, 1, 0, 0], [-1, 0, 0, 0]], float))
        q = a_ + r
        # top surface at the corner follows the nearer outer face: keep only what is below BOTH leg profiles
        tf = J.lip + J.gap; c = J.course; H = c + J.slope * tf + J.lap
        low = _ccw([(-1, -60), (60, -60), (60, H), (tf, H), (tf, c + J.slope * tf), (-1, c - J.slope)])
        A = _extrude_u(low, -1, 80); B = _xf(A.mirror((1, 0, 0)), np.array([[0, 0, 1, 0], [0, 1, 0, 0], [-1, 0, 0, 0]], float))
        return q ^ A ^ B
    raise KeyError(which)


TYPES = [("R1", "Roof field block", "roof", None), ("R2", "Roof eave block", "roof", "eave"), ("R3", "Roof verge block", "roof", "verge"),
         ("R4", "Ridge saddle", "roof", "ridge"), ("W1", "Wall field block", "wall", None), ("W2", "Wall corner quoin", "wall", "corner"),
         ("W3", "Recess sill", "wall", "sill")]


def make(h, code):
    _, _, fam, sp = next(t for t in TYPES if t[0] == code); J = Joint(h, fam)
    return special(h, J, sp) if sp else block(J)


# ------------------------------------------------------------ verification
def verify(h, kind, erode=0.0):
    """Running-bond patch: overlap volume, assembly sweep, gutter continuity and worst-case lap."""
    J = Joint(h, kind); b = block(J, erode=erode); w, c = J.width, J.course; r = {}
    pos = {"right": (w, 0, 0), "left": (-w, 0, 0), "above right": (w / 2, c, 0), "above left": (-w / 2, c, 0)}
    r["overlap_in3"] = {k: volume(b ^ b.translate(v)) for k, v in pos.items()}
    back = backing(J); r["backing_overlap_in3"] = volume(b ^ back)
    # assembly: new block slides down s from clear, past installed left neighbour, lower course and its own backing
    worst = 0.0; fixed = [b.translate((-w, 0, 0)), b.translate((w / 2, -c, 0)), b.translate((-w / 2, -c, 0)), back]
    for d in np.linspace(0, c + 14, 23):
        m = b.translate((0, d, 0))
        worst = max(worst, sum(volume(m ^ f) for f in fixed))
    r["assembly_collision_in3"] = worst
    # pulled straight out (wind suction / frost jacking) the flared key must bind in its pocket
    r["pullout_bind_in3"] = volume(b.translate((0, 0, -1.5)) ^ back)
    # lap that remains: vertical climb water must make to pass the tongue
    tf = J.lip + J.gap; e = erode / 25.4
    r["upstand_mm"] = J.lap * math.sin(math.radians(J.angle)) * 25.4
    r["lip_left_mm"] = (J.lip - e) * 25.4; r["side_lip_left_mm"] = (J.side_lip - J.rib - J.gap - e) * 25.4
    r["side_barrier_mm"] = (J.rib + J.gap + J.groove_d) * 25.4 * (math.cos(math.radians(J.angle)) if kind == "roof" else 1)
    # shoulder falls outward in the world frame
    x0, z0 = J.world(0, 0); x1, z1 = J.world(tf, J.slope * tf); r["shoulder_fall_deg"] = math.degrees(math.atan2(z1 - z0, x1 - x0))
    # gutter floor must pass in front of the tongue below, so it empties outside
    r["gutter_clear_in"] = tf - (J.side_lip + J.gap + J.groove_d)
    r["watertight"] = all(to_trimesh(x).is_watertight for x in (b, back)); r["volume_ft3"] = volume(b) / 1728
    r["weight_lb"] = r["volume_ft3"] * 168.7
    return r


@lru_cache(maxsize=4)
def _weights(key):
    h = key.h; R, W = Joint(h, "roof"), Joint(h, "wall"); r1 = volume(block(R)) / 1728; w1 = volume(block(W)) / 1728; ft = R.width / 12
    return dict(roof_factor=r1 / (R.t * R.course * R.width / 1728), wall_factor=w1 / (W.t * W.course * W.width / 1728),
                ridge=volume(special(h, R, "ridge")) / 1728 / ft, eave=(volume(special(h, R, "eave")) / 1728 - r1) / ft, verge=15.5 / 12 * .5)


class _Key:
    """Hash a House by the parameters that shape the stones."""
    def __init__(self, h): self.h = h; self.k = repr((h.p["stone_unit"], h.p["roof"], h.p["wall"]))
    def __hash__(self): return hash(self.k)
    def __eq__(self, o): return self.k == o.k


def granite_weights(h):
    """Real block volumes against flat slabs: factors for keys and noses, plus extra cu ft per running ft at ridge and eave."""
    return _weights(_Key(h))


def verify_edges(h):
    """Eave and verge stones against their planks, the course above and their neighbours."""
    J = Joint(h, "roof"); e, v, b, back = special(h, J, "eave"), special(h, J, "verge"), block(J), backing(J); w, c = J.width, J.course
    cut = back ^ _box(-99, w - J.gap - 6.75, -99, 199, -9, 99)                                          # plank stops 3/4 in short of the verge leg
    sweep = max(volume(e.translate((0, 0, -d)) ^ back) for d in (0, 1, 2, 4, 8, 12, 16))                 # eave block lowered square to the slope
    slide = max(volume(v.translate((0, d, 0)) ^ cut) for d in (0, 2, 5, 10, 20, 30))
    return dict(eave_plank=volume(e ^ back), eave_above=volume(e ^ b.translate((w / 2, c, 0))), eave_beside=volume(e ^ e.translate((w, 0, 0))), eave_lowering=sweep,
                verge_plank=volume(v ^ cut), verge_stack=volume(v ^ v.translate((0, c, 0))), verge_slide=slide)


def verify_corner(h):
    """Quoins must stack on each other and accept a field block beside them."""
    J = Joint(h, "wall"); q = special(h, J, "corner")
    return {"stack_overlap_in3": volume(q ^ q.translate((0, J.course, 0))), "neighbour_overlap_in3": volume(q ^ block(J).translate((30, 0, 0))),
            "lift_in_in3": max(volume(q.translate((0, J.course + d, 0)) ^ q) for d in (0, 2, 5, 9))}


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
    for c_, n, m in export_stl(h): print(c_, n, "watertight", m.is_watertight, "bodies", m.body_count, "ft3", round(m.volume / 1728, 2), "extent in", m.extents.round(1))
