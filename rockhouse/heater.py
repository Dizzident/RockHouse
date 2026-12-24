"""The masonry heater in the great hall: the owner's choice of 2026-12-19 (round 5, S1 "twisting flutes", concepts/heater5), built into the
house. Pure numpy and math, so Blender (blender/build_scene.py), the drawings and the calcs read the same numbers as rockhouse.scene.
Feet; x east, y north, z up; main floor z = 0.

What it is, from the rock up:
  * a solid sandstone pier (5 x 5 ft) under the hearth, and round it one continuous coursed sandstone wall, 2 ft thick (r 8.35-10.35), from
    the rock to a stone ring beam, with two voussoir arches (north and west) and two lit niches: the round tasting room under the pit (owner
    2026-12-20, walkway concept D; it replaced eight 2 ft piers). The ring beam carries a sandstone basin, the pit floor; the main-floor beams
    at x 50 and 62 stop on its outer ledge. A round table wraps the hearth pier (ROUND_TABLE);
  * the sunken pit, 20.2 ft across and 21 in deep: a sandstone curb 12 in above the hall floor, sandstone flags, a black flamed granite
    hearth ring 10 ft across round the heater, four quadrant sofas on black honed toe plinths, 3 ft aisles on the axes, a tread half way down
    (owner 2026-12-20: the sofas pushed 1 ft back from the heater, the pit 18.2 -> 20.2 ft, about 15 seats at 24 in instead of 12: seats());
  * the heater and column in coursed, oiled soapstone: a soft 4.6 ft square round a firebox glazed on all four faces (owner 2026-12-20:
    "if we can see it from all four sides, even better"; it was a 5.0 x 3.4 ft rectangle with doors N and S), four corner posts and a
    lintel course carrying the column, a bell with a firebrick riser in the flare; flaring into a 3.0 ft rounded square that twists
    7 degrees a foot, with 24 shallow flutes (0.6 in) from 4.25 ft up; 1 ft courses of four blocks, the head joints alternating faces and corners; at 23.25 ft a shallow, flat collar (9 in deep, 4.5 ft across) meets the 24 ft
    ceiling (owner 2026-12-19: the round-5 trumpet read as a bottle neck from the entry);
  * the bridge's round landing, 11.5 ft across, with a 5.5 ft oculus round the column (black honed edge ring, glass guards); the column
    never touches the deck;
  * above the ceiling a plain sandstone core to the attic floor, then the flue's shell in the rec room: a 3 ft rounded-square sandstone
    shell, plumb to z 33, raked gently (12.8 degrees) north over 22 ft to the ridge line, plumb again to the roof, held by a stone yoke (two stone beams
    between the twin rib leaves at z 57.75-59.5);
  * a granite stack astride the ridge, stone only (no steel holds it), 3 ft above the ridge, with a granite cap on four posts.
"""
from rockhouse.stonedata import KG_M3
import math
import numpy as np

TAU = 2 * math.pi
C = (56.0, 20.0)                                                            # the heater's axis
FL = -1.75                                                                  # pit floor (top of the flags)
FORM = dict(a0=2.3, b0=2.3, n0=7.0, zr=3.0, zc=10.0, ac=1.5, nc=3.0, h1=.22, h2=.70)     # base half-sizes, flare from zr to zc, column half-size
COURSE = 1.0; ZT = 23.25; JOINTS = FL + COURSE * np.arange(1, int(round((ZT - FL) / COURSE)) + 1)    # bed joints -0.75 .. 23.25
COLLAR = dict(rise=.45, out=.30, R=1.95, nose=.30)                         # cove up and out from the column, a short flat soffit, a quarter-round nose to the ceiling
CEIL = 24.0; Z_SOF = ZT + COLLAR["rise"]; Z_SHAFT = 10.25
TWIST = 7.0                                                                 # degrees a foot, easing in over the flare
FLUTES = dict(n=24, depth=.05, stop=4.25)                                   # 0.6 in deep, stopped round below 4.25 ft (hands, the sofa backs)
FB = dict(w=2.6, d=2.6, h=3.0, zf=0.0, door=(2.2, 2.0), dz=.25, liner=.21, frame=.06, inset=.14)   # firebox: inner E-W, N-S, height; floor z; glass w x h (each face); sill
                                                                            # (on a bed joint); firebrick liner; the steel frame round the glass; glass behind the face
FACES = {"N": (0, 1), "S": (0, -1), "E": (1, 0), "W": (-1, 0)}               # glass on all four faces, each looking down an aisle
DOORS = ("N", "S")                                                          # side-hinged, gasketed, for loading and cleaning; E and W are fixed lights cleaned from inside
CODE = dict(front_base=400, front_bump=(150, 300, 50, 25), front_mfeuv=500, front_b365=450, side=(200, 300), view=48 / 12, any=36 / 12)   # mm / ft: see hearth_ext()
GAS = dict(slab=3.25, bell_top=8.25, wall=.5, riser_wall=.21, port=.5, throat=(.33, 1.8))   # bell over the firebox; 6 in soapstone walls; a firebrick riser up its middle
PIT = dict(r_front=6.6, r_back=9.6, r_rim=10.1, gap=3.0, seat=-.33, back_top=.9, rim_top=1.0, hearth_r=5.0, tread=-.875, curb_over=.06)   # hearth 4.0 -> 5.0 (2026-12-20): 23 in
                                                                            # in front of every light; the sofas 1 ft farther back (2026-12-20: r_front 5.6, r_back 8.6, r_rim 9.1)
BASIN = dict(slab=(-2.75, -2.0), ring=(8.6, 10.1), ring_z=(-4.75, -2.75), ledge=(10.1, 11.0), ledge_top=-2.07)   # under the flags: slab, ring beam (2 ft deep since the
                                                                            # pit grew, 2026-12-20: it spans 60 degrees between piers on a bigger circle), the beams' seat
# the round room's wall (owner 2026-12-20: "the recommendation with the round room in the basement", concepts/walkway option D): one coursed
# sandstone wall on the old pier ring, rock to ring beam, 21 in courses from the basement floor (the house's), a 27 in head course under the beam,
# a footing course below the floor (it runs on under the arches as their thresholds). Two semicircular voussoir arches, 4 ft at the wall's middle
# (radial joints, so the opening is 4.4 ft at the outer face, 3.6 ft at the inner), springing 6 ft up, 8 ft clear at the crown, a 12 in ring (a thinner
# ring failed the unbalanced thrust-line check): north into the lounge, west into the lobby.
# Two niches in the inside face, east and south, each lit. Stone only: the arches stand by thrust (calcs.heater.arch_thrust), nothing is steel.
ROUND = dict(r0=8.35, r1=10.35, foot=-16.0, floor=-14.0, top=-4.75, course=1.75, head=-7.0, arches=(90.0, 180.0), R=2.0, spring=-8.0, t=1.0, n=9, key=.25,
             zone=1.0, niches=(0.0, 270.0), niche=dict(w=2.0, z=(-10.5, -7.0), d=.7, stone=3.5), stone=3.0, foot_n=20, joint=.03, skin=.04)
ROUND_TABLE = dict(r=5.35, ped=4.3, z=-11.5, top=.15, stool_r=5.6, seat=.55, stool_h=1.5, stools=(0, 36, 60, 120, 144, 216, 252, 288, 324))   # 10.7 ft round, 30 in high,
                                                                            # 9 stools; none on the arch axes (90, 180): the walks in stay open
HEARTH_PIER = (53.5, 17.5, 58.5, 22.5)                                      # solid under the heater (the 4.6 ft square base), basement floor to the basin
AIR = dict(duct=(.5, .67), wash=(.125, .25), grille=90.0)               # combustion air: a 6 x 8 in stone duct up the hearth pier; an airwash slot up each corner post. Its
                                                                            # air is ducted from outdoors under the floor into the round table's pedestal; a closed cleanout plate there faces the north arch
PIER_FOOT = -16.0                                                           # the hearth pier and the round wall stand on the rock, through the basement floor's cellular glass (2026-12-19)
LANDING = dict(r=5.75, well=2.75, ring=.5, guard=3.37, deck=(12.1, 13.83, 14.0))   # landing radius, oculus radius, honed edge ring width, guard radius, deck z
CURB_BOX = 12.0                                                             # mm: side plates that box the oculus's ring curb and the landing's edge girder (calcs.grillage)
CEIL_HOLE = COLLAR["R"] + COLLAR["nose"] + .02                              # the hall ceiling's opening: a 1/4 in shadow gap round the collar's nose
CORE = dict(a=1.5, n=4.0, z=(CEIL, 27.83))                                  # plain sandstone core, ceiling to the attic floor slab: the rec shell's section, unturned, so the
                                                                            # two meet flush where the shell rises through the attic floor (owner 2026-12-20: they did not line up)
REC = dict(a=1.5, n=4.0, wall=.7, z0=27.83, bend0=33.0, rake=12.8, ridge_y=25.0)    # rec-room shell; plumb to bend0, raked north to the ridge line: a slow rake (2026-12-23; it was 30 degrees from
                                                                            # z 45), because the stack's weight 5 ft off the shaft's axis left the stone at the old knee (calcs.heater.flue_line)
YOKE = dict(z=(57.75, 59.5), x=(51.5, 60.5), y=((20.5, 23.5), (26.5, 29.5)), lug=.25, seat=1.0, drop=1.0, bevel=(.95, 1.11))   # two stone beams between the ribs' inner faces, either side of the shell, each with a 3 in lug past
                                                                            # it east and west; level with the second crown course of the ribs (z 57.75), where leaving out one 12 in block makes each end's seat (pieces.seats). Between the ribs
                                                                            # the beam hangs `drop` lower than its ends, its outer top edge beveled clear of the roof planks
STACK = dict(x=(54.0, 58.0), y=(23.0, 27.0), z0=60.0, above=3.0, posts=.83, cap=.67, cap_over=.25, flue=(12, 16), lap=(1.0, 1.25), play=.025, gutter=(.1, .12, .11))      # lap: the stack's own stones over the roof, along the ridge and down the slope (ft); play under them; gutter in the cut ridge stones: from the stack, width, depth
ATTIC_HOLE = REC["a"] + .2                                                  # square opening in the attic floor's steel (trimmers round it); the floor finish
FLUE_BORDER = 4 / 12                                                        # no wood within 4 in of the flue shell at the attic floor: a honed black granite border (2026-12-23)
FLOOR_GAP = .02                                                             # is cut to the shell's own outline with a 1/4 in shadow gap (owner 2026-12-20: no open hole)
RHO = dict(soapstone=2950.0, sandstone=KG_M3, granite=2700.0, black_granite=2950.0, firebrick=2000.0)   # kg/m3
FT, FT3 = .3048, .0283168


def rake_top(): return REC["bend0"] + (REC["ridge_y"] - C[1]) / math.tan(math.radians(REC["rake"]))


# ---------------------------------------------------------------- the four lights, the hearth and the clearances they need
def face_axes(f):
    """(normal, tangent, the face's distance from the axis) of face f."""
    n = FACES[f]; return n, (-n[1], n[0]), (FORM["b0"] if n[1] else FORM["a0"])


def local(f, t0, t1, s0, s1):
    """World plan box (x0, y0, x1, y1) of t0..t1 along face f and s0..s1 out from the axis."""
    (nx, ny), (tx, ty), _ = face_axes(f); P = [(C[0] + nx * s_ + tx * t_, C[1] + ny * s_ + ty * t_) for s_ in (s0, s1) for t_ in (t0, t1)]
    return min(p[0] for p in P), min(p[1] for p in P), max(p[0] for p in P), max(p[1] for p in P)


def openings():
    """Each face's light: the glass (half-width, z), the stone opening round its steel frame (the fireplace opening for the code), the glass plane."""
    gw, gh = FB["door"]; z0 = FB["zf"] + FB["dz"]; out = []
    for f in FACES:
        n, t, face = face_axes(f)
        out.append(dict(face=f, n=n, t=t, s=face, glass_hw=gw / 2, hw=gw / 2 + FB["frame"], z=(z0, z0 + gh), glass_s=face - FB["inset"], door=f in DOORS,
                        glass_m2=gw * gh * FT * FT))
    return out


def hearth_ext():
    """The hearth in front of and beside every light (mm, ft), the largest of:
    OBC 9.22.5.1.(1) 400 mm in front, 200 mm each side, plus 9.22.5.1.(2) for a fire chamber floor raised over 150 mm above the hearth
    (+50 mm to 300 mm, then +25 mm a 50 mm); CSA B365 (Ontario guide fig. 11.2) 450 mm beyond any side with a door; MFeuV 4.(8) 500 mm / 300 mm."""
    e = (FB["zf"] - FL) * 304.8; b0, b1, a, step = CODE["front_bump"]
    bump = 0 if e <= b0 else a if e <= b1 else a + step * math.ceil((e - b1) / 50)
    front = max(CODE["front_base"] + bump, CODE["front_mfeuv"], CODE["front_b365"]); side = max(CODE["side"])
    return dict(raise_mm=round(e), obc_front_mm=CODE["front_base"] + bump, front_mm=front, side_mm=side, front=front / 304.8, side=side / 304.8)


def hearth_need(f):
    """Plan rectangle the hearth must cover in front of face f's light (from the heater's face out, the opening's width plus the sides)."""
    o = next(o for o in openings() if o["face"] == f); x = hearth_ext()
    return local(f, -o["hw"] - x["side"], o["hw"] + x["side"], o["s"] - .05, o["s"] + x["front"])


def view_zone(f):
    """Plan rectangle that must stay clear of upholstery: 48 in out from face f's glass, across the light (CSA B365 front / fuelling side)."""
    o = next(o for o in openings() if o["face"] == f); return local(f, -o["hw"], o["hw"], o["glass_s"], o["glass_s"] + CODE["view"])


def glass_line(f):
    o = next(o for o in openings() if o["face"] == f); (nx, ny), (tx, ty), _ = face_axes(f); s_ = o["glass_s"]
    return [(C[0] + nx * s_ + tx * t_, C[1] + ny * s_ + ty * t_) for t_ in (-o["glass_hw"], o["glass_hw"])]


def bell_half(z):
    """Half-size of the bell's inner square at z: the flare's section less a 6 in soapstone wall (IRC R1002.5: heat-exchange walls 5 in and more)."""
    return section(z)[0] - GAS["wall"]


def riser_half(): fw, fdp = STACK["flue"][0] / 24, STACK["flue"][1] / 24; return fw + GAS["riser_wall"], fdp + GAS["riser_wall"]


# ---------------------------------------------------------------- the loft (round 3's form, the column not tapered)
def bez(t, p0, p1, p2, p3): s = 1 - t; return s * s * s * p0 + 3 * s * s * t * p1 + 3 * s * t * t * p2 + t * t * t * p3


def smooth(t): return t * t * (3 - 2 * t)


def sstep(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)


def flare_t(z):
    f = FORM; dz = f["zc"] - f["zr"]; Z = (f["zr"], f["zr"] + f["h1"] * dz, f["zc"] - f["h2"] * dz, f["zc"]); lo, hi = 0.0, 1.0
    for _ in range(50):
        m = (lo + hi) / 2
        if bez(m, *Z) < z: lo = m
        else: hi = m
    return (lo + hi) / 2


def section(z):
    """(a, b, n) of the horizontal section at height z, below the collar: |x/a|^n + |y/b|^n = 1."""
    f = FORM
    if z <= f["zr"]: return f["a0"], f["b0"], f["n0"]
    if z <= f["zc"]:
        t = flare_t(z); s = smooth(t); return bez(t, f["a0"], f["a0"], f["ac"], f["ac"]), bez(t, f["b0"], f["b0"], f["ac"], f["ac"]), f["n0"] + (f["nc"] - f["n0"]) * s
    return f["ac"], f["ac"], f["nc"]


def polar(a, b, n, th, phi=0.0):
    t = np.asarray(th) - phi; return (np.abs(np.cos(t) / a) ** n + np.abs(np.sin(t) / b) ** n) ** (-1.0 / n)


def area_se(a, b, n): return 4 * a * b * math.gamma(1 + 1 / n) ** 2 / math.gamma(1 + 2 / n)


def twist(z):
    """Section rotation (deg): none below the flare, easing in over it (the integral of a smoothstep rate), then TWIST a foot."""
    z0, L = FORM["zr"], FORM["zc"] - FORM["zr"]; z = np.asarray(z, float); x = np.clip((z - z0) / L, 0, 1)
    return TWIST * np.where(z < FORM["zc"], L * (x ** 3 - x ** 4 / 2), L / 2 + (z - FORM["zc"]))


def outline(z, n=192):
    """Plan outline of the heater at height z (no flutes): [(x, y)]."""
    th = np.arange(n) * TAU / n
    if z <= ZT: a, b, nn = section(z); r = polar(a, b, nn, th, math.radians(float(twist(min(z, ZT)))))
    else: r = np.full(n, collar_r(z))
    return list(zip(C[0] + r * np.cos(th), C[1] + r * np.sin(th)))


def collar_r(z):
    """Mean radius of the collar at height z (ZT .. CEIL)."""
    c = COLLAR; ac = FORM["ac"]
    if z <= Z_SOF: t = math.asin(min(1, max(0, (z - ZT) / c["rise"]))) / (math.pi / 2); return ac * 1.03 + c["out"] * (1 - math.cos(math.pi * t / 2))
    t = math.acos(min(1, max(-1, 1 - (z - Z_SOF) / c["nose"]))) / (math.pi / 2); return c["R"] + c["nose"] * math.sin(math.pi * t / 2)


# ---------------------------------------------------------------- the skin: rows of polar radii, a height field on top
class Skin:
    def __init__(s, rows, nth):
        s.nth = nth; s.dth = TAU / nth; s.th = np.arange(nth) * s.dth
        s.z = np.array([r[0] for r in rows]); s.kind = np.array([r[2] for r in rows]); s.rho = np.stack([r[1](s.th) for r in rows])
        s.R = s.rho.mean(1); s.m = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(s.z), np.diff(s.R)))])
        s.h = np.zeros_like(s.rho); s.extra = np.zeros_like(s.rho)

    def P(s): return np.stack([C[0] + s.rho * np.cos(s.th), C[1] + s.rho * np.sin(s.th), np.broadcast_to(s.z[:, None], s.rho.shape)], -1)

    def normals(s):
        P = s.P(); dt = np.roll(P, -1, 1) - np.roll(P, 1, 1); dm = np.empty_like(P); dm[1:-1] = P[2:] - P[:-2]; dm[0] = P[1] - P[0]; dm[-1] = P[-1] - P[-2]
        n = np.cross(dt, dm); return P, n / (np.linalg.norm(n, axis=-1, keepdims=True) + 1e-12)


def rows(dz=.03):
    """(z, rho(theta), kind) rows: kind 1 the heater and column, 2 the collar's cove, 3 its soffit, 4 its nose. meta: (a, b, n, phi, on a bed joint)."""
    zs = np.arange(FL + .004, ZT - .01, dz); zs = zs[np.min(np.abs(zs[:, None] - JOINTS[None, :]), 1) > .02]
    zs = np.sort(np.concatenate([zs, JOINTS[:-1] - .008, JOINTS[:-1], JOINTS[:-1] + .008, [ZT - .008, ZT]]))
    out, meta = [], []
    for z in zs:
        a, b, n = section(float(z)); ph = math.radians(float(twist(z)))
        out.append((float(z), (lambda th, a=a, b=b, n=n, ph=ph: polar(a, b, n, th, ph)), 1)); meta.append((a, b, n, ph, bool(np.isclose(JOINTS, z).any())))
    c = COLLAR; ac, nc = FORM["ac"], FORM["nc"]; ph = math.radians(float(twist(ZT)))
    for t in np.linspace(0, 1, 24)[1:]:                                     # the cove: the rounded square opens into a circle, up and out
        nt = nc + (2.0 - nc) * float(sstep(t)); ra = c["out"] * (1 - math.cos(math.pi * t / 2)); z = ZT + c["rise"] * math.sin(math.pi * t / 2)
        out.append((z, (lambda th, nt=nt, ra=ra: polar(ac, ac, nt, th, ph) + ra), 2)); meta.append((ac, ac, nt, ph, False))
    r0 = ac + c["out"]
    for q in np.linspace(0, 1, 8)[1:]: out.append((Z_SOF, (lambda th, q=q: np.full_like(th, r0 + (c["R"] - r0) * q)), 3)); meta.append((0, 0, 2, ph, False))
    for t in np.linspace(0, 1, 10)[1:]:
        out.append((Z_SOF + c["nose"] * (1 - math.cos(math.pi * t / 2)), (lambda th, t=t: np.full_like(th, c["R"] + c["nose"] * math.sin(math.pi * t / 2))), 4)); meta.append((0, 0, 2, ph, False))
    return out, meta


def fd(x): return (np.asarray(x) + .5) % 1.0 - .5                          # signed fraction difference


class Column:
    """The fluted soapstone skin: joints (fine V grooves), the door openings with a soft raised frame, the flutes."""
    def __init__(s, nth=240, dz=.06):
        R, s.meta = rows(dz); s.sk = Skin(R, nth); sk = s.sk; s.kind = sk.kind; s.Z = sk.z; s.col = s.kind == 1
        rho = sk.rho; d = np.hypot(rho * sk.dth, np.roll(rho, -1, 1) - rho); S = np.concatenate([np.zeros((len(rho), 1)), np.cumsum(d, 1)[:, :-1]], 1); s.P = d.sum(1)
        ph = np.array([m[3] for m in s.meta]) % TAU; s0 = np.array([np.interp(p, sk.th, S[i]) for i, p in enumerate(ph)]); s.S = ((S - s0[:, None]) / s.P[:, None]) % 1.0   # fraction round, twisting with the section
        s.jt = np.zeros_like(rho); s.cav = np.zeros_like(rho); s.cut = np.zeros(rho.shape, bool)
        s.joints(); s.doors(); s.flutes()

    def splits(s, i):
        """Head joints of row i (fractions round): four a course, alternately on the faces and the corners; eight in the collar. Beside the lights
        the joints fall in the openings (each corner post a block), and the lintel course over them has its joints on the posts."""
        if s.kind[i] >= 2: return np.arange(8) / 8
        z = s.Z[i]; zb, zt = FB["zf"] + FB["dz"], FB["zf"] + FB["dz"] + FB["door"][1]; k = int(np.searchsorted(JOINTS, z + 1e-6))
        face = True if zb - 1e-6 <= z <= zt + 1e-6 else False if z <= zt + COURSE + 1e-6 else k % 2 == 1
        return np.arange(4) / 4 + (0.0 if face else .125)

    def joints(s, dep=.012):
        sk = s.sk
        for i in range(len(sk.z)):
            if s.meta[i][4] or (s.kind[i] == 1 and abs(s.Z[i] - ZT) < 1e-6): sk.extra[i] -= dep; s.jt[i] = 1
            for sp in s.splits(i): j = int(np.argmin(np.abs(fd(s.S[i] - sp)))); sk.extra[i, j] -= dep; s.jt[i, j] = 1

    def doors(s):
        sk = s.sk; P = sk.P(); X, Y, Z = P[..., 0] - C[0], P[..., 1] - C[1], P[..., 2]; zb, zt = FB["zf"] + FB["dz"], FB["zf"] + FB["dz"] + FB["door"][1]; hw = FB["door"][0] / 2
        fr = np.zeros_like(X)
        for f in FACES:                                                     # a light on every face, a soft raised frame round each
            (nx, ny), (tx, ty), half = face_axes(f); S_, T_ = X * nx + Y * ny, X * tx + Y * ty; face = (S_ > half - .3) & s.col[:, None]
            s.cut |= face & (np.abs(T_) < hw) & (Z > zb) & (Z < zt)
            e = np.maximum(np.abs(T_) - hw, np.maximum(zb - Z, Z - zt)); fr = np.maximum(fr, np.where(face & (e >= 0) & (e < .22), np.cos(np.pi / 2 * np.clip(np.abs(e - .11) / .11, 0, 1)) ** 1.5, 0))
        sk.extra += .035 * fr

    def flutes(s):
        sk = s.sk; N, D = FLUTES["n"], FLUTES["depth"]; u = fd(s.S * N - .5) / N; ds = np.abs(u) * s.P[:, None]; w = .78 * s.P[:, None] / N / 2
        z0 = FLUTES["stop"] + .3; dzs = np.maximum(0, z0 - s.Z)[:, None]; d = np.hypot(ds, dzs)
        mc = sk.m[s.kind == 2]; fade = np.where(s.kind == 1, 1.0, np.where(s.kind == 2, 1 - sstep((sk.m - mc[0]) / (mc[-1] - mc[0]) * 1.25), 0.0))
        Rc = (w * w + D * D) / (2 * D); x = np.minimum(d, w); h = -(np.sqrt(Rc * Rc - x * x) - (Rc - D)) * fade[:, None] * (s.Z >= FLUTES["stop"])[:, None]
        sk.h += h; s.cav = np.clip(-h / D, 0, 1) ** 2

    def mesh(s):
        """(V, tris, jt, cav): world feet; the door openings left open (their frames close them)."""
        sk = s.sk; P, n = sk.normals(); V = (P + n * (sk.h + sk.extra)[..., None]).reshape(-1, 3); nr, nt = sk.rho.shape
        i, j = np.meshgrid(np.arange(nr - 1), np.arange(nt), indexing="ij"); j2 = (j + 1) % nt
        Q = np.stack([i * nt + j, i * nt + j2, (i + 1) * nt + j2, (i + 1) * nt + j], -1)
        keep = ~(s.cut[:-1] | np.roll(s.cut[:-1], -1, 1) | s.cut[1:] | np.roll(s.cut[1:], -1, 1)); Q = Q[keep]
        T = np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]); return V, T, s.jt.reshape(-1), s.cav.reshape(-1)

    def tool_angle(s):
        """Worst angle between the surface normal and its block's horizontal machining axis (shaft, flare) or 45 degrees down and out (collar)."""
        sk = s.sk; P, n0 = sk.normals(); Vd = P + n0 * (sk.h + sk.extra)[..., None]
        dt = np.roll(Vd, -1, 1) - np.roll(Vd, 1, 1); dm = np.empty_like(Vd); dm[1:-1] = Vd[2:] - Vd[:-2]; dm[0] = Vd[1] - Vd[0]; dm[-1] = Vd[-1] - Vd[-2]
        n = np.cross(dt, dm); n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-12; out = {}
        ok = (s.jt == 0) & (np.roll(s.jt, 1, 1) == 0) & (np.roll(s.jt, -1, 1) == 0) & ~s.cut; ok[1:] &= s.jt[:-1] == 0; ok[:-1] &= s.jt[1:] == 0
        for zone, sel in (("base_flare", s.col & (s.Z < Z_SHAFT)), ("shaft", s.col & (s.Z >= Z_SHAFT)), ("collar", s.kind >= 2)):
            worst = 0.0
            for i in np.flatnonzero(sel):
                sp = s.splits(i); c = (sp + (sp[1] - sp[0]) / 2) % 1; jc = np.argmin(np.abs(fd(s.S[i][None, :] - c[:, None])), 1)
                blk = np.argmin(np.abs(fd(s.S[i][:, None] - c[None, :])), 1); th = sk.th[jc][blk]; ax = np.stack([np.cos(th), np.sin(th), np.zeros_like(th)], -1)
                if s.kind[i] >= 2: ax = (ax - np.array([0, 0, 1.0])) / math.sqrt(2)
                ang = np.degrees(np.arccos(np.clip((n[i] * ax).sum(-1), -1, 1)))[ok[i]]; worst = max(worst, float(ang.max()) if len(ang) else 0.0)
            out[zone] = round(worst, 1)
        return out


def proxy(nth=96, dz=.25):
    """A closed, plain (unfluted) mesh of the heater from the pit floor to the ceiling, for the solids: (V, tris)."""
    zs = list(np.arange(FL, ZT, dz)) + [ZT]; th = np.arange(nth) * TAU / nth; R = []
    for z in zs: a, b, n = section(float(z)); R.append((z, polar(a, b, n, th, math.radians(float(twist(z))))))
    for z in np.linspace(ZT, CEIL, 8)[1:]: R.append((float(z), np.full(nth, collar_r(float(z)))))
    V = [np.stack([C[0] + r * np.cos(th), C[1] + r * np.sin(th), np.full(nth, z)], -1) for z, r in R]; V = np.concatenate(V + [np.array([[C[0], C[1], R[0][0]], [C[0], C[1], R[-1][0]]])])
    nr = len(R); b, t = nr * nth, nr * nth + 1; T = []
    for i in range(nr - 1):
        for j in range(nth): a0, a1, c0, c1 = i * nth + j, i * nth + (j + 1) % nth, (i + 1) * nth + j, (i + 1) * nth + (j + 1) % nth; T += [(a0, a1, c1), (a0, c1, c0)]
    for j in range(nth): T += [(b, (j + 1) % nth, j), (t, (nr - 1) * nth + j, (nr - 1) * nth + (j + 1) % nth)]
    return V, np.array(T)


# ---------------------------------------------------------------- the pit (plan pieces) and the sofas
def arc(r, a0, a1, n=24, c=C): return [(c[0] + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), c[1] + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def circle(r, n=96, c=C): return arc(r, 0, 360, n, c)[:-1]


def ring_piece(r0, r1, ai0, ai1, ao0, ao1, n=16): return arc(r1, ao0, ao1, n) + arc(r0, ai1, ai0, n)


GAPS = (0, 90, 180, 270)                                                    # aisles on the axes: the fire doors face the N and S aisles


def quadrant(r0, r1, k, parts=1, gap=PIT["gap"]):
    """The k-th quadrant ring between r0 and r1 in `parts` pieces, its ends cut square to the 3 ft aisles (constant-width aisles)."""
    a0 = GAPS[k]; a1 = GAPS[(k + 1) % 4] + (360 if k == 3 else 0); g = gap / 2; ei, eo = math.degrees(math.asin(g / r0)), math.degrees(math.asin(g / r1)); out = []
    for i in range(parts):
        f0, f1 = i / parts, (i + 1) / parts; ai = (a0 + ei, a1 - ei); ao = (a0 + eo, a1 - eo)
        I0, I1 = ai[0] + (ai[1] - ai[0]) * f0, ai[0] + (ai[1] - ai[0]) * f1; O0, O1 = ao[0] + (ao[1] - ao[0]) * f0, ao[0] + (ao[1] - ao[0]) * f1
        if 0 < i: I0 = O0 = (I0 + O0) / 2
        if i < parts - 1: I1 = O1 = (I1 + O1) / 2
        out.append(ring_piece(r0, r1, I0, I1, O0, O1, max(8, int(64 / parts))))
    return out


def aisle(k, r0, r1, gap=PIT["gap"]):
    """Plan of the k-th aisle (on axis GAPS[k]) from radius r0 to r1."""
    d = math.radians(GAPS[k]); g = gap / 2; rx, ry = math.cos(d), math.sin(d); tx, ty = -ry, rx; e1 = math.sqrt(max(r1 * r1 - g * g, 0))
    return [(C[0] + rx * r0 + tx * w, C[1] + ry * r0 + ty * w) for w in (-g, g)] + [(C[0] + rx * e1 + tx * g, C[1] + ry * e1 + ty * g), (C[0] + rx * e1 - tx * g, C[1] + ry * e1 - ty * g)]


def sofa_parts():
    """The upholstery of the four quadrant sofas: [(material, plan, z0, z1, bevel)]. A stone toe plinth (in the solids), an upholstered base,
    three seat cushions, a high back and three back cushions, low rounded arms at the aisles. No two parts share a face that looks the same way
    (they flickered in the game, 2026-12-20): the cushions stop at the arms' inner faces, and each arm stands ARM_PROUD proud of the base and back
    ends at the aisle (tests/test_sofas.py)."""
    rf, rb = PIT["r_front"], PIT["r_back"]; seat, bt = PIT["seat"], PIT["back_top"]; out = []; g0 = PIT["gap"] + .2; gc = g0 + 2 * ARM_W   # base and back ends; cushions, inside the arms
    for k in range(4):
        out += [("fabric_dk", q, FL + .3, seat - .45, .02) for q in quadrant(rf, rb, k, 1, g0)]
        out += [("fabric", q, seat - .45, seat, .05) for q in quadrant(rf, rb - .8, k, 3, gc)]
        out += [("fabric_dk", q, seat - .45, bt, .03) for q in quadrant(rb - .8, rb, k, 1, g0)]
        out += [("fabric", q, seat, bt - .12, .05) for q in quadrant(rb - 1.25, rb - .8, k, 3, gc)]
        for side in (0, 1):
            ga = GAPS[k] if side == 0 else GAPS[(k + 1) % 4]; s = 1 if side == 0 else -1; g = g0 / 2 - ARM_PROUD; d = math.radians(ga)
            tx, ty = -math.sin(d) * s, math.cos(d) * s; rx, ry = math.cos(d), math.sin(d)
            W = ARM_W + ARM_PROUD; rk = lambda w: math.sqrt((rb - .8) ** 2 - (g + w) ** 2)                     # its back corners on the back's front arc
            Q = [(C[0] + rx * r + tx * (g + w), C[1] + ry * r + ty * (g + w)) for r, w in ((rf, 0), (rk(0), 0), (rk(W), W), (rf, W))]; out.append(("fabric", Q, seat - .45, seat + .45, .05))
    return out


ARM_W, ARM_PROUD = .6, .03                                                  # arm width inside the base's end; how far the arm stands out past it (3/8 in)
SEAT_W = 2.0                                                                # a seat, measured along the cushions' mid-depth inside the arms


def seats():
    """The pit's seating: the seat cushions' length along their mid-depth arc between the arms, a sofa and in all, and seats at SEAT_W each."""
    rf, rb = PIT["r_front"], PIT["r_back"]; rm = (rf + rb - .8) / 2; g = (PIT["gap"] + .2 + 2 * ARM_W) / 2
    L = rm * (math.pi / 2 - 2 * math.asin(g / rm)); return dict(r_mid=round(rm, 2), sofa_ft=round(L, 2), total_ft=round(4 * L, 2), seats=int(4 * L / SEAT_W + 1e-9), per_sofa=round(L / SEAT_W, 2))


def pit_stone():
    """[(name, material, plan, z0, z1)]: the pit's stone and the toe plinths, as prisms."""
    rf, rb, rr = PIT["r_front"], PIT["r_back"], PIT["r_rim"]; rt = PIT["rim_top"]; out = [("heater_hearth_ring", "granite_tread", circle(PIT["hearth_r"]), FL - .25, FL)]
    out.append(("heater_pit_flags", "flags", circle(rb), FL - .25, FL))
    for k in range(4):
        out += [("heater_pit_wall", "ashlar", q, BASIN["slab"][1], rt - .3) for q in quadrant(rb, rr, k, 4)]
        out += [("heater_pit_curb", "ashlar", q, rt - .3, rt) for q in quadrant(rb - PIT["curb_over"], rr + PIT["curb_over"], k, 3)]
        out += [("heater_toe_plinths", "counter", q, FL, FL + .3) for q in quadrant(rf + .35, rb, k, 1, PIT["gap"] + .3)]
    for k in range(4):                                                      # one tread half way down each aisle: flamed granite on a sandstone block
        Q = aisle(k, rb - 1.3, rr + .02); out += [("heater_pit_treads", "ashlar", Q, FL, PIT["tread"] - .17), ("heater_pit_treads_top", "granite_tread", Q, PIT["tread"] - .17, PIT["tread"])]
    return out


# ---------------------------------------------------------------- the round room's wall: stones in the developed plane (s along the wall's middle, z)
def rm(): return (ROUND["r0"] + ROUND["r1"]) / 2


def beds():
    """Bed joints of the round wall, rock to ring beam: the footing course, 21 in courses from the floor, the 27 in head course."""
    R = ROUND; z = [R["foot"], R["floor"]]
    while z[-1] + R["course"] < R["head"] + 1e-6: z.append(round(z[-1] + R["course"], 4))
    return z + [R["top"]]


def arch_half():
    """Half-angle (deg) of an arch's opening at the wall's middle, and of the zone of cut stones round it (to the extrados plus ROUND['zone'])."""
    R = ROUND; return math.degrees(R["R"] / rm()), math.degrees((R["R"] + R["t"] + R["zone"]) / rm())


def arch_opening(n=48, grow=0.0):
    """The opening of an arch in its own developed plane (s, z): jambs from the floor to the springing, a semicircle over them."""
    R = ROUND; r = R["R"] + grow; f = R["floor"]
    return [(-r, f), (r, f)] + [(r * math.cos(math.pi * i / n), R["spring"] + r * math.sin(math.pi * i / n)) for i in range(n + 1)]


def voussoirs(m=8):
    """The ring of an arch, (s, z) polygons, springing to springing: n equal voussoirs on radial joints, the keystone standing up to the ring beam."""
    R = ROUND; n, r0, r1, zs = R["n"], R["R"], R["R"] + R["t"], R["spring"]; out = []
    for i in range(n):
        a0, a1 = math.pi * (1 - i / n), math.pi * (1 - (i + 1) / n); A = [a0 + (a1 - a0) * j / m for j in range(m + 1)]
        P = [(r0 * math.cos(a), zs + r0 * math.sin(a)) for a in A]
        if i == n // 2: P += [(r1 * math.cos(a1), R["top"]), (r1 * math.cos(a0), R["top"])]          # the key: its sides on the joints, its top on the beam
        else: P += [(r1 * math.cos(a), zs + r1 * math.sin(a)) for a in A[::-1]]
        out.append(P)
    return out


def round_stones():
    """Every stone of the round wall: dict(code, name, phi (deg: the angle of the stone's s = 0), poly [(s, z)], k (course), niche).
    Plain course stones split each run between the arches into equal stones near ROUND['stone'] long, the odd courses starting half a stone along
    (lap = half a stone); round each arch, from the course holding the springing up, cut stones closing on the ring; a niche stone (3.5 ft) in
    each niche's course. Mirror pairs share a code (the far one is turned end for end). Needs shapely (not in Blender)."""
    import shapely.geometry as sg
    from shapely.ops import unary_union
    R = ROUND; r_ = rm(); Z = beds(); ho, hz = arch_half(); out = []; deg = lambda s_: math.degrees(s_ / r_); arc = lambda d: math.radians(d) * r_
    nf = R["foot_n"]; Lf = arc(360 / nf)
    for i in range(nf): out.append(dict(code=f"HRF{round(Lf * 12)}", name="Round wall footing stone, on the rock (under an arch: its threshold)", phi=R["arches"][0] + 360 / nf * i, poly=[(-Lf / 2, Z[0]), (Lf / 2, Z[0]), (Lf / 2, Z[1]), (-Lf / 2, Z[1])], k=0, niche=False))
    hole = sg.Polygon(arch_opening()); ring = unary_union([sg.Polygon(p) for p in voussoirs()]); nw = R["niche"]["stone"]
    for k, (za, zb) in enumerate(zip(Z[1:], Z[2:]), start=1):
        cut = zb > R["spring"] + 1e-6; h_ = hz if cut else ho; blocks = [(a, h_) for a in R["arches"]]
        nich = [a for a in R["niches"] if za >= R["niche"]["z"][0] - 1e-6 and zb <= R["niche"]["z"][1] + 1e-6]
        blocks += [(a, deg(nw / 2)) for a in nich]
        B = sorted(((a - h) % 360, 2 * h) for a, h in blocks)                    # (start, width), round from the first
        runs = [(b0 + w, B[(i + 1) % len(B)][0] + (360 if i == len(B) - 1 else 0)) for i, (b0, w) in enumerate(B)]
        for a0, a1 in runs:
            L = arc(a1 - a0); n = max(1, round(L / R["stone"])); l = L / n
            cuts = [l * j for j in range(n + 1)] if k % 2 == 0 or n == 1 else [0.0] + [l / 2 + l * j for j in range(n)] + [L]
            for u0, u1 in zip(cuts, cuts[1:]):
                w = u1 - u0; out.append(dict(code=f"HRC{round(w * 12)}{'h' if zb - za > R['course'] + .01 else ''}", name=f"Round wall stone, {round(w * 12)} in along its middle" + (", head course" if zb - za > R["course"] + .01 else ""),
                                             phi=a0 + deg(u0 + w / 2), poly=[(-w / 2, za), (w / 2, za), (w / 2, zb), (-w / 2, zb)], k=k, niche=False))
        for a in nich: out.append(dict(code="HRN", name=f"Round wall niche stone, {round(nw * 12)} in: the niche cut {round(R['niche']['w'] * 12)} in wide, {round(R['niche']['d'] * 12)} in deep in its face", phi=a,
                                       poly=[(-nw / 2, za), (nw / 2, za), (nw / 2, zb), (-nw / 2, zb)], k=k, niche=True))
        if cut:
            zw = arc(hz); band = sg.box(-zw, za, zw, zb).difference(hole).difference(ring)
            for a in R["arches"]:
                for side, half in (("l", sg.box(-zw, za - 1, 0, zb + 1)), ("r", sg.box(0, za - 1, zw, zb + 1))):
                    for g in getattr(band.intersection(half), "geoms", [band.intersection(half)]):
                        if g.area > .05: out.append(dict(code=f"HRA{k}", name=f"Round wall stone beside an arch, course {k}, cut to the ring" + (" (set turned end for end)" if side == "r" else ""), phi=a,
                                                         poly=[tuple(p) for p in g.exterior.coords[:-1]], k=k, niche=False))
    for a in R["arches"]:
        for i, P in enumerate(voussoirs()): out.append(dict(code="HRK" if i == R["n"] // 2 else "HRV", name="Round room arch keystone, up to the ring beam" if i == R["n"] // 2 else "Round room arch voussoir", phi=a, poly=P, k=-1, niche=False))
    return out


def round_room_lights():
    """The round room's light (the room has no grid of its own: model Room.lit = []): a cove of warm LED strips on the 3 in ledge at the wall's
    top, under the ring beam, washing the beam's face and the soffit (long strips facing up, not ceiling lights); eight recessed downlights in
    the basin's soffit over the table's rim; a strip in the head of each niche. dict(kind, x, y, z, a (deg), size (ft), w (W))."""
    R, B = ROUND, BASIN; out = []; rc = (R["r0"] + B["ring"][0]) / 2; n = 24; Lc = 2 * math.pi * rc / n - .1
    for k in range(n):
        a = 360 / n * (k + .5); c, s_ = math.cos(math.radians(a)), math.sin(math.radians(a)); out.append(dict(kind="cove", x=C[0] + rc * c, y=C[1] + rc * s_, z=R["top"] + .04, a=a, size=(Lc, .12), w=9.0))
    for k in range(8):
        a = 22.5 + 45 * k; c, s_ = math.cos(math.radians(a)), math.sin(math.radians(a)); out.append(dict(kind="downlight", x=C[0] + 6.0 * c, y=C[1] + 6.0 * s_, z=B["slab"][0], a=a, size=(1.6, 1.6), w=10.0))
    nc = R["niche"]; rn = R["r0"] + nc["d"] / 2
    for a in R["niches"]:
        c, s_ = math.cos(math.radians(a)), math.sin(math.radians(a)); out.append(dict(kind="niche", x=C[0] + rn * c, y=C[1] + rn * s_, z=nc["z"][1] - .08, a=a, size=(2.0, .4), w=6.0))
    return out


def ring_plan(z=-10.0, n=192):
    """The round wall cut in plan at height z (shapely): the annulus less the arches' openings and the niches at that height. For the drawings."""
    import shapely.geometry as sg_
    R = ROUND; rm_ = rm(); P = sg_.Point(C).buffer(R["r1"], n).difference(sg_.Point(C).buffer(R["r0"], n)); cut = []
    def wedge(a, h, r0, r1):
        A = [math.radians(a) + h * (i / 8 - 1) for i in range(17)]
        return sg_.Polygon([(C[0] + r0 * math.cos(t), C[1] + r0 * math.sin(t)) for t in A] + [(C[0] + r1 * math.cos(t), C[1] + r1 * math.sin(t)) for t in A[::-1]])
    for a in R["arches"]:
        if R["floor"] - 1 < z < R["spring"] + R["R"]: hw = R["R"] if z <= R["spring"] else math.sqrt(R["R"] ** 2 - (z - R["spring"]) ** 2); cut.append(wedge(a, hw / rm_, R["r0"] - 1, R["r1"] + 1))
    nc = R["niche"]
    for a in R["niches"]:
        if nc["z"][0] < z < nc["z"][1]: cut.append(wedge(a, nc["w"] / 2 * R["r0"] / rm_ ** 2, R["r0"] - 1, R["r0"] + nc["d"]))
    for c_ in cut: P = P.difference(c_)
    return P


def round_room_area():
    """Clear floor inside the round wall, less the hearth pier (sq ft)."""
    hp = HEARTH_PIER; return math.pi * ROUND["r0"] ** 2 - (hp[2] - hp[0]) * (hp[3] - hp[1])


def arch_points(a, d=.5):
    """(inside, outside) plan points on arch a's axis, d ft off the wall's two faces."""
    c, s_ = math.cos(math.radians(a)), math.sin(math.radians(a)); return [(C[0] + r * c, C[1] + r * s_) for r in (ROUND["r0"] - d, ROUND["r1"] + d)]


def arch_zone(a, depth=2.5, d=.3):
    """Plan polygons kept clear in front of arch a on both sides, the opening's width (at the face) and `depth` deep, like a door's (audit _clear_zones)."""
    c, s_ = math.cos(math.radians(a)), math.sin(math.radians(a)); t = (-s_, c); hw = ROUND["R"]; out = []
    for r0, r1 in ((ROUND["r0"] - d - depth, ROUND["r0"] - d), (ROUND["r1"] + d, ROUND["r1"] + d + depth)):
        out.append([(C[0] + r * c + w * t[0], C[1] + r * s_ + w * t[1]) for r, w in ((r0, -hw), (r1, -hw), (r1, hw), (r0, hw))])
    return out


def ring_rects(q, r_in=None, r_out=None, step=.25, disc=False):
    """Room rectangle q less the round room's disc: rectangles covering everything of q outside the wall's outer face (r_out) and nothing inside
    r_in (the wall's middle + ROOM_GAP), so their edges fall inside the 2 ft of stone (model.House.rooms trims the basement rooms with this). [q] if it misses.
    disc: the round room itself instead, q its bounding square: rectangles covering the disc r_in, inside r_out."""
    r_in = rm() + ROOM_GAP if r_in is None else r_in; r_out = ROUND["r1"] if r_out is None else r_out; cx, cy = C; x0, y0, x1, y1 = q
    near = lambda a, b: 0.0 if a <= cx <= b else min(abs(a - cx), abs(b - cx))
    far = lambda a, b: max(abs(a - cx), abs(b - cx))
    if not disc and near(x0, x1) ** 2 + (0 if y0 <= cy <= y1 else min(abs(y0 - cy), abs(y1 - cy))) ** 2 >= r_in ** 2: return [list(q)]
    def strip(a, b):
        """(below, above) y limits of strip a..b, or None if one rect each side does not fit between the faces."""
        dn = near(a, b)
        if dn >= r_in: return (cy, cy)
        hi = math.sqrt(r_in ** 2 - dn ** 2); lo = math.sqrt(max(r_out ** 2 - far(a, b) ** 2, 0))      # inner chord at its widest, outer at its narrowest
        return (cy - hi, cy + hi) if hi <= lo + 1e-9 else None
    grid = sorted({x0, x1} | {v for v in (cx - r_out, cx - r_in, cx, cx + r_in, cx + r_out) if x0 < v < x1} | {x0 + step * i for i in range(1, int((x1 - x0) / step) + 1) if x0 + step * i < x1})
    merged = []; out = []; i = 0
    while i < len(grid) - 1:                                                   # the widest strips that still fit, left to right
        j = i + 1
        while j + 1 < len(grid) and strip(grid[i], grid[j + 1]) is not None: j += 1
        lim = strip(grid[i], grid[j])
        if lim is None: dn = near(grid[i], grid[j]); hi = math.sqrt(max(r_in ** 2 - dn ** 2, 0)); lim = (cy - hi, cy + hi)     # narrower than the grid: never into the room
        merged.append((grid[i], grid[j], lim)); i = j
    if disc: return [[round(u, 4), round(lo, 4), round(v, 4), round(hi, 4)] for u, v, (lo, hi) in merged]
    for u, v, (lo, hi) in merged:
        if hi - lo < 1e-9: out.append([round(u, 4), y0, round(v, 4), y1]); continue            # clear of the disc: one rect
        if lo > y0 + 1e-6: out.append([round(u, 4), y0, round(v, 4), round(min(lo, y1), 4)])
        if hi < y1 - 1e-6: out.append([round(u, 4), round(max(hi, y0), 4), round(v, 4), y1])
    out = sorted((r for r in out if r[2] - r[0] > 1e-3 and r[3] - r[1] > 1e-3), key=lambda r: (r[1], r[3], r[0])); M = []
    for r in out:                                                              # side by side with the same top and bottom: one rect
        if M and M[-1][1] == r[1] and M[-1][3] == r[3] and abs(M[-1][2] - r[0]) < 1e-6: M[-1][2] = r[2]
        else: M.append(list(r))
    return sorted(M, key=lambda r: (r[0], r[1]))


def room_rects():
    """The round room as rectangles (model.House.rooms): the disc inside the wall, each edge within the stone."""
    r = ROUND["r0"]; return ring_rects((C[0] - r, C[1] - r, C[0] + r, C[1] + r), r, rm() - ROOM_GAP, disc=True)


ROOM_GAP = .35                                                              # rooms each side stop this far short of the wall's middle: 0.7 ft of stone between them


def under_ring(x, y, pad=.1):
    """True if plan point (x, y) lies under the pit's ring beam or inside it (no floor post there: the hall beams stop on the ledge)."""
    return math.hypot(x - C[0], y - C[1]) < BASIN["ledge"][1] + pad


def beam_stops(g):
    """(y0, y1): where a main-floor beam on grid x = g stops on the ring beam's outer ledge, south and north of the pit; None if it misses the pit."""
    rp = BASIN["ring"][1] + .05
    if abs(g - C[0]) >= rp: return None
    e = math.sqrt(rp ** 2 - (g - C[0]) ** 2); return C[1] - e, C[1] + e


def rec_section(n=64):
    """The rec-room shell's outer section about its own axis: [(dx, dy)]."""
    th = np.arange(n) * TAU / n; r = polar(REC["a"], REC["a"], REC["n"], th); return list(zip(r * np.cos(th), r * np.sin(th)))


def landing_xc(y=22.0): return math.sqrt(LANDING["r"] ** 2 - (y - C[1]) ** 2)   # half-width where the landing's arc meets the bridge's south edge


def stack_top(ridge_top): return ridge_top + STACK["above"]                 # the shaft; the cap posts and slab above it


# The fire seen through the four lights (2026-12-20): a glowing bed of embers on the firebox floor, five logs stacked two, two and one across,
# and flame cards standing in the stack. Feet from the firebox's centre and floor. The flame cards carry the flipbook (rockhouse.textures.fire,
# 4 x 4 frames): each card starts on its own frame, so no two burn in step. Everything stays 4 in inside the firebrick and below the glass head.
LOGS = [((-.92, -.42, .29), (.92, -.40, .27), .2), ((-.9, .43, .27), (.92, .45, .28), .19),               # bottom pair, E-W
        ((-.42, -.9, .66), (-.38, .9, .64), .18), ((.43, -.88, .63), (.40, .9, .65), .17),            # across them, N-S
        ((-.62, .52, .97), (.58, -.48, .95), .15)]                                                       # a split log on top, corner to corner
EMBERS = [(0, 0, 1.08, 1.02, .16), (.42, .38, .62, .52, .13), (-.45, -.3, .58, .64, .12), (.4, -.45, .5, .45, .1), (-.38, .45, .5, .5, .11)]   # x, y, rx, ry, height
FLAMES = [(0, 0, 0, 1.7, 1.85, .22), (0, 0, 60, 1.6, 1.7, .22), (0, 0, 120, 1.6, 1.75, .22), (0, 0, 90, 1.25, 1.45, .3),             # dx, dy, angle (deg),
          (.28, .3, 30, 1.0, 1.25, .38), (-.3, -.26, 150, 1.0, 1.15, .38), (.36, -.3, 95, .85, 1.0, .5), (-.32, .32, 15, .85, .95, .55),   # width, height, foot z
          (.5, .05, 75, .7, .8, .3), (-.5, -.05, 165, .7, .85, .3), (.05, .55, 5, .7, .75, .3), (-.05, -.55, 100, .7, .8, .3)]
FLIP = 4                                                                    # the flipbook's frames a side


def flame_cards():
    """The flames as quads: [(4 corners (x, y, z) in plan feet, 4 uv), ...], counter-clockwise from the foot. Each card's uv is its own flipbook cell."""
    cx, cy = C; zf = FB["zf"]; out = []
    for k, (dx, dy, a, w, h, z0) in enumerate(FLAMES):
        t = np.array([math.cos(math.radians(a)), math.sin(math.radians(a))]); p = np.array([cx + dx, cy + dy]); c0, c1 = (k % FLIP) / FLIP, (k // FLIP % FLIP) / FLIP
        P = [(*(p - t * w / 2), zf + z0), (*(p + t * w / 2), zf + z0), (*(p + t * w / 2), zf + z0 + h), (*(p - t * w / 2), zf + z0 + h)]
        e = .004; out.append((P, [(c0 + e, c1 + e), (c0 + 1 / FLIP - e, c1 + e), (c0 + 1 / FLIP - e, c1 + 1 / FLIP - e), (c0 + e, c1 + 1 / FLIP - e)]))
    return out


def solids(by0=22.0):
    """The heater's own parts as manifold3d solids, {name: (material, solid)}; by0: the bridge's south edge (the landing lies south of it).
    (manifold3d is imported here, not at the top: Blender's Python reads this module without it.)"""
    from manifold3d import Manifold, CrossSection, Mesh, OpType
    def _ccw(p): p = np.array(p, float); a = .5 * np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]); return p if a > 0 else p[::-1]
    def union(L): L = [m for m in L if not m.is_empty()]; return Manifold.batch_boolean(L, OpType.Add) if L else Manifold()
    box = lambda x0, y0, z0, x1, y1, z1: Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))
    Z = lambda poly, z0, z1: Manifold.extrude(CrossSection([_ccw(poly)]), z1 - z0).translate((0, 0, z0))
    cx, cy = C; cyl = lambda r, z0, z1, q=192: Manifold.cylinder(z1 - z0, r, quality=q).translate((cx, cy, z0)); L = LANDING; B = BASIN; out = {}
    G = {}
    for n, mat, poly, z0, z1 in pit_stone(): G.setdefault((n, mat), []).append(Z(poly, z0, z1))
    for (n, mat), M in G.items(): out[n] = (mat, union(M) - (cyl(PIT["hearth_r"], -5, 0) if n == "heater_pit_flags" else Manifold()))
    out["heater_basin"] = ("sandstone", cyl(PIT["r_rim"], *B["slab"]))
    out["heater_ring_beam"] = ("sandstone", (cyl(B["ring"][1], *B["ring_z"]) - cyl(B["ring"][0], B["ring_z"][0] - 1, 0)) + (cyl(B["ledge"][1], B["ring_z"][0], B["ledge_top"]) - cyl(B["ledge"][0], B["ring_z"][0] - 1, 0)))
    RW = round_wall(); out["heater_round_wall"] = ("ashlar", union(RW["stones"])); out["heater_round_arches"] = ("ashlar", union(RW["arches"])); out["heater_round_joints"] = ("mortar", RW["joints"])
    hp = HEARTH_PIER; out["heater_hearth_pier"] = ("sandstone", box(*hp[:2], PIER_FOOT, *hp[2:], B["slab"][0]))
    # the round table wraps the hearth pier: a sandstone pedestal (four stones, one to each face of the pier, joints on its diagonals) under a honed
    # black granite top; the combustion air comes from outdoors (services A-F, 2026-12-23) up through the floor inside the pedestal, along a duct to the pier's stone
    # duct, up it to the ash pit, under the grate and up an airwash slot in each corner post to the head of each light
    T = ROUND_TABLE; fl = ROUND["floor"]; zt = T["z"] - T["top"]; J = ROUND["joint"] / 2; pier = box(*hp[:2], fl - 1, *hp[2:], T["z"] + 1)
    ga = math.radians(AIR["grille"]); gx, gy = cx + T["ped"] * math.cos(ga), cy + T["ped"] * math.sin(ga); hw = .5
    gr = box(gx - .04, gy - hw, -13.4, gx + .04, gy + hw, -12.9) if abs(math.cos(ga)) > .5 else box(gx - hw, gy - .04, -13.4, gx + hw, gy + .04, -12.9)
    duct = box(min(gx, hp[0]) - .05, gy - .33, -13.35, max(gx, hp[0]) + .01, gy + .33, -12.95) + gr if abs(math.cos(ga)) > .5 else box(gx - .33, hp[3] - .01, -13.35, gx + .33, gy + .05, -12.95) + gr + box(gx - .63, hp[3] + .55, fl - .01, gx + .63, hp[3] + 1.25, -12.95)
    Q = []
    for k in range(4):
        a0, a1 = math.radians(45 + 90 * k) + J / T["ped"], math.radians(135 + 90 * k) - J / T["ped"]; A = np.linspace(a0, a1, 32)
        Q.append(Z([(cx + T["ped"] * math.cos(a), cy + T["ped"] * math.sin(a)) for a in A] + [(cx, cy)], fl, zt) - pier - duct)
    out["heater_table_base"] = ("ashlar", union(Q)); out["heater_table_joints"] = ("mortar", (cyl(T["ped"] - .04, fl, zt) - pier - duct) - union(Q))
    out["heater_table_top"] = ("counter", cyl(T["r"], zt, T["z"]) - pier)
    out["heater_air_grille"] = ("stainless", gr)                           # a closed, gasketed cleanout plate in the pedestal's face (it was an open grille: the fire drew on the house)
    # the firebox, glazed on all four faces: a firebrick box free of the soapstone, a steel frame through the wall round each light, the glass 1 3/4 in
    # behind the stone's face; above it the bell (6 in soapstone walls) with a firebrick riser up its middle into the flue (Blender draws the fluted skin, Column)
    w, d, hh, zf = FB["w"] / 2, FB["d"] / 2, FB["h"], FB["zf"]; t = FB["liner"]; fr = FB["frame"]
    def lbox(f, t0, t1, s0, s1, z0, z1): x0, y0, x1, y1 = local(f, t0, t1, s0, s1); return box(x0, y0, z0, x1, y1, z1)
    inner = box(cx - w, cy - d, zf, cx + w, cy + d, zf + hh); outer = box(cx - w - t, cy - d - t, zf - t, cx + w + t, cy + d + t, GAS["slab"])
    O = openings(); tun = union([lbox(o["face"], -o["glass_hw"], o["glass_hw"], d - .1, o["s"] + .2, *o["z"]) for o in O])                                 # the lights
    env = union([lbox(o["face"], -o["hw"], o["hw"], d + t, o["s"] + .2, o["z"][0] - fr, o["z"][1] + fr) for o in O])
    face_in = union([lbox(o["face"], -o["hw"] - .01, o["hw"] + .01, d, o["s"] - .02, o["z"][0] - fr - .01, o["z"][1] + fr + .01) for o in O])      # 1/4 in behind the stone's face
    zs = np.r_[np.arange(GAS["slab"], GAS["bell_top"], .25), GAS["bell_top"]]; bh = [bell_half(float(z)) for z in zs]
    bell = union([box(cx - b, cy - b, z0, cx + b, cy + b, z1) for b, z0, z1 in zip(bh[1:], zs[:-1], zs[1:])])     # stepped 3 in a course: the inside of the flare, less 6 in
    rx, ry = riser_half(); fw, fdp = STACK["flue"][0] / 24, STACK["flue"][1] / 24; pz = GAS["slab"] + GAS["port"]
    riser = box(cx - rx, cy - ry, GAS["slab"], cx + rx, cy + ry, GAS["bell_top"]) - box(cx - fw, cy - fdp, GAS["slab"] - 1, cx + fw, cy + fdp, GAS["bell_top"] + 1) \
        - box(cx - fw, cy - ry - .1, GAS["slab"], cx + fw, cy + ry + .1, pz)                                                  # ports at its foot, N and S
    flue = box(cx - fw, cy - fdp, GAS["bell_top"] - .01, cx + fw, cy + fdp, CEIL + .01)
    V, T = proxy(); out["heater_column"] = ("soapstone", Manifold(Mesh(vert_properties=V.astype("f4"), tri_verts=T.astype("u4"))) - outer - env - bell - flue)
    tw, tl = GAS["throat"]; thr = union([box(cx + (w - tw if s_ > 0 else -w), cy - tl / 2, zf + hh - .01, cx + (w if s_ > 0 else -w + tw), cy + tl / 2, GAS["slab"] + .01) for s_ in (-1, 1)])
    out["heater_firebox"] = ("firebrick", outer - inner - tun - thr)                                                              # two throat slots, E and W, into the bell
    out["heater_riser"] = ("firebrick", riser)
    out["heater_door_frame"] = ("black_steel", (env ^ face_in) - tun)                                                             # a bronze-black liner through the wall round each light
    out["heater_door_glass"] = ("glass", union([lbox(o["face"], -o["glass_hw"], o["glass_hw"], o["glass_s"] - .01, o["glass_s"] + .01, *o["z"]) for o in O]))
    def rod(a, b, r):
        a, b = np.add(a, (cx, cy, zf)), np.add(b, (cx, cy, zf)); d = b - a; L = float(np.linalg.norm(d)); z = d / L; x = np.cross(z, (0, 0, 1) if abs(z[2]) < .9 else (1, 0, 0)); x /= np.linalg.norm(x)
        return Manifold.cylinder(L, r, r * .94, 20).transform(np.c_[np.column_stack([x, np.cross(z, x), z]), a])
    out["heater_embers"] = ("embers", union([Manifold.sphere(1, 32).scale((rx, ry, hz)).translate((cx + x, cy + y, zf)) for x, y, rx, ry, hz in EMBERS]) ^ box(cx - w, cy - d, zf, cx + w, cy + d, zf + 1))
    out["heater_logs"] = ("logs", union([rod(a, b, r) for a, b, r in LOGS]))
    out["heater_fire"] = ("fire", union([Manifold.extrude(CrossSection([_ccw([P[0][:2], P[1][:2], np.add(P[1][:2], (.01 * (P[0][1] - P[1][1]), .01 * (P[1][0] - P[0][0]))), np.add(P[0][:2], (.01 * (P[0][1] - P[1][1]), .01 * (P[1][0] - P[0][0])))])]),
                                                       P[2][2] - P[0][2]).translate((0, 0, P[0][2])) for P, _ in flame_cards()]))       # thin slabs for the scene; Blender draws the cards (export: their uv)
    # above the collar: a plain core to the attic floor, then the rec-room shell, its cleanout, its yoke
    th = np.arange(64) * TAU / 64; r = polar(CORE["a"], CORE["a"], CORE["n"], th)                                       # the rec shell's section (rec_section), so they meet flush
    out["heater_core"] = ("ashlar", Z(list(zip(cx + r * np.cos(th), cy + r * np.sin(th))), *CORE["z"]))
    sec = rec_section(); fw, fdp = STACK["flue"][0] / 24, STACK["flue"][1] / 24
    def shell(x, y, z0, z1, rake=0.0): return (Z(sec, 0, z1 - z0) - box(-fw, -fdp, -1, fw, fdp, z1 - z0 + 1)).transform(np.array([[1, 0, 0, x], [0, 1, rake, y], [0, 0, 1, z0]], float))
    zb0, zb1, yr = REC["bend0"], rake_top(), REC["ridge_y"]; tn = math.tan(math.radians(REC["rake"]))
    SH = union([shell(cx, cy, REC["z0"], zb0), shell(cx, cy, zb0, zb1, tn), shell(cx, yr, zb1, STACK["z0"])])
    plug = box(cx - .45, cy - REC["a"] - .06, zb0 - 1.1, cx + .45, cy - REC["a"] + .5, zb0 - .2)                        # cleanout at the lower bend: a dry-set soapstone plug
    out["heater_rec_shell"] = ("ashlar", SH - plug); out["heater_cleanout"] = ("soapstone", plug - box(cx - fw, cy - fdp - .3, 0, cx + fw, cy + fdp, 99))
    Q = YOKE; (a0, a1), (b0, b1), (z0_, z1_), (x0_, x1_), (by, bz) = *Q["y"], Q["z"], Q["x"], Q["bevel"]; zl = z0_ - Q["drop"]; ends = box(x0_ - Q["seat"], a0, z0_, x1_ + Q["seat"], b1, z1_ + 1) + box(x0_ + .02, a0 - 1, zl - 1, x1_ - .02, b1 + 1, z1_ + 1)
    beam = [(a0, zl), (a1, zl), (a1, z1_), (a0 + by, z1_), (a0, z1_ - bz)]; prism = lambda P: Manifold.extrude(CrossSection([P]), x1_ - x0_ + 2 * Q["seat"]).transform(np.array([[0, 0, 1, x0_ - Q["seat"]], [1, 0, 0, 0], [0, 1, 0, 0]], float))
    seat_ = [box(xa, y0, z0_, xb, y1, z1_) for xa, xb in ((x0_ - Q["seat"], x0_), (x1_, x1_ + Q["seat"])) for y0, y1 in Q["y"]]
    lugs = [box(xa, y0, zl, xb, y1, z1_) for xa, xb in ((x0_ + .02, cx - REC["a"] - .02), (cx + REC["a"] + .02, x1_ - .02)) for y0, y1 in ((a1, a1 + Q["lug"]), (b0 - Q["lug"], b0))]
    out["heater_yoke"] = ("ashlar", union([(prism(beam) + prism([(a0 + b1 - y, z) for y, z in beam][::-1])) ^ ends] + seat_ + lugs))
    sq = REC["a"] + FLUE_BORDER; out["heater_flue_border"] = ("counter", box(cx - sq, cy - sq, REC["z0"], cx + sq, cy + sq, 28.0) - Z([(cx + x * (1 + FLOOR_GAP / REC["a"]), cy + y * (1 + FLOOR_GAP / REC["a"])) for x, y in sec], REC["z0"] - 1, 28.0 + 1))
    # the bridge's round landing about the column, the oculus with its honed edge ring; the deck never touches the column
    south = box(cx - 9, cy - 9, 11, cx + 9, by0, 15); wr = L["well"]
    out["heater_landing_deck"] = ("drywall", (cyl(L["r"], L["deck"][0], L["deck"][1]) ^ south) - cyl(wr + .03, 11, 15))
    out["heater_landing_floor"] = ("oak_floor", (cyl(L["r"], L["deck"][1], L["deck"][2]) ^ south) - cyl(wr + L["ring"], 11, 15))
    out["heater_landing_fascia"] = ("oak", (cyl(L["r"] + .04, 11.9, L["deck"][2] + .02) - cyl(L["r"], 11, 15)) ^ box(cx - 9, cy - 9, 11, cx + 9, by0 - .2, 15))
    out["heater_oculus_ring"] = ("counter", (cyl(wr + L["ring"], L["deck"][1], L["deck"][2] + .03) + cyl(wr + .03, 11.95, L["deck"][1])) - cyl(wr - .02, 11, 15))
    return out


def ring_solid(poly, phi, r0=None, r1=None, refine=.2):
    """manifold3d solid of a developed (s, z) polygon through the wall, r0..r1, bent round the ring about the heater's axis at angle phi (deg):
    s runs along the middle radius, every joint radial."""
    from manifold3d import Manifold, CrossSection
    r0 = ROUND["r0"] if r0 is None else r0; r1 = ROUND["r1"] if r1 is None else r1; p = np.array(poly, float)
    if 0.5 * np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]) < 0: p = p[::-1]
    m = Manifold.extrude(CrossSection([p]), r1 - r0).translate((0, 0, r0)).refine_to_length(refine); r_ = rm(); ph = math.radians(phi)
    def f(V):
        V = np.asarray(V); a = ph + V[:, 0] / r_; r = V[:, 2]; return np.stack([C[0] + r * np.cos(a), C[1] + r * np.sin(a), V[:, 1]], 1)
    return m.warp_batch(f)


def round_wall():
    """{'stones': [solid], 'arches': [solid], 'joints': solid}: each stone shrunk half a joint all round in s and z (a 3/8 in joint), the niches cut;
    the mortar fills the joints to 1/2 in behind the faces, rock to ring beam."""
    from manifold3d import Manifold, CrossSection, OpType
    import shapely.geometry as sg
    R = ROUND; J = R["joint"] / 2; sk = R["skin"]; nc = R["niche"]; ST, AR = [], []
    def niche(phi, g=0.0):
        hw = nc["w"] / 2 + g; return ring_solid([(-hw * R["r0"] / rm(), nc["z"][0] - g), (hw * R["r0"] / rm(), nc["z"][0] - g), (hw * R["r0"] / rm(), nc["z"][1] + g), (-hw * R["r0"] / rm(), nc["z"][1] + g)], phi, R["r0"] - 1, R["r0"] + nc["d"] + g)
    N = {a: niche(a) for a in R["niches"]}
    for d in round_stones():
        q = sg.Polygon(d["poly"]).buffer(-J, join_style=2); m = ring_solid(list(q.exterior.coords[:-1]), d["phi"])
        if d["niche"]: m = m - N[d["phi"]]
        (AR if d["code"] in ("HRV", "HRK") else ST).append(m)
    ann = Manifold.cylinder(R["top"] - R["foot"], R["r1"] - sk, quality=256) - Manifold.cylinder(R["top"] - R["foot"] + 2, R["r0"] + sk, quality=256).translate((0, 0, -1))
    core = ann.translate((C[0], C[1], R["foot"])) - Manifold.batch_boolean([ring_solid(arch_opening(grow=sk), a, R["r0"] - 1, R["r1"] + 1) for a in R["arches"]] + [niche(a, sk) for a in R["niches"]], OpType.Add)
    U = lambda L: Manifold.batch_boolean(L, OpType.Add)
    return dict(stones=ST, arches=AR, joints=core - U(ST + AR))


def footprint_solid(S=None):
    """The round wall (stone, arches and joints as one) and the hearth pier, from the rock up: what the basement's floor, its cellular glass and
    the partitions are cut round. S: solids() if already built."""
    S = S or solids(); return S["heater_round_wall"][1] + S["heater_round_arches"][1] + S["heater_round_joints"][1] + S["heater_hearth_pier"][1]


def info():
    """Key numbers for model.json, the drawings and the report."""
    return dict(c=C, fl=FL, zt=ZT, ceil=CEIL, form=FORM, collar=COLLAR, twist=TWIST, flutes=FLUTES, firebox=FB, faces=list(FACES), doors=DOORS, hearth_ext=hearth_ext(), gas=GAS, pit=PIT, seats=seats(), basin=BASIN, round=dict(ROUND, rm=rm(), beds=beds(), area=round(round_room_area(), 1), half=arch_half()), round_table=ROUND_TABLE, hearth_pier=HEARTH_PIER, air=AIR,
                landing=LANDING, ceil_hole=CEIL_HOLE, core=CORE, rec=dict(REC, bend1=rake_top()), yoke=YOKE, stack=STACK, attic_hole=ATTIC_HOLE)
