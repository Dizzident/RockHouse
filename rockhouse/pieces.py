"""Every stone and steel piece of the shell as its own solid, with the order it is set in and where it waits before that.

  uv run python -m rockhouse.pieces      -> out/pieces/{pieces.glb, data.exr, pieces.json}
  uv run python -m rockhouse.pieces --if-stale     the same, only when pieces.json's fingerprint (`source`) no longer matches the house

Every stone is a catalogue solid (stone.Kit) turned and moved into place: nothing is cut to fit. Walls and roof are laid
out on one lattice, 18 in along and 21 in up, and filled from stock lengths. Order: one sandstone course, the pier blocks
and granite course in front of it, their baffles, all round; then the ribs; then planks and roof bars from both eaves up.
World axes are the model's: feet, x east, y north, z up. data.exr holds four texels per piece in Unreal axes and metres."""
import hashlib
import json
import math
import os
import struct
import sys
import itertools
from collections import Counter, defaultdict
import numpy as np
from manifold3d import Manifold
from .model import House, ROOT
from .scene import box, union
from .stone import Kit, two_course, attic_seat, rib_pockets, roof_axes, short_springers, strut_rows, strut_x, pocketed, ZX, fixes, bond_cut
from . import heater as HT, rejects

OUT = ROOT / "out" / "pieces"; COLS = 128

SOURCES = ("out/model.json", "params.yaml", "kit/stones.yaml", "rockhouse/pieces.py", "rockhouse/stone.py", "rockhouse/kit.py", "rockhouse/rejects.py")      # what the pieces are made from


def fingerprint(root=ROOT):
    """sha1 over SOURCES (paths from the repository root). In ray traced mode the game shows these granite pieces as the finished skin, so pieces
    from an older house stand inside the new one: stale head stones through the attic gables flickered against the sandstone (2026-12-20).
    unreal/RockHouse/Scripts/rh.py repeats this to refuse stale pieces."""
    h = hashlib.sha1()
    for f in SOURCES: q = root / f; h.update(f.encode() + b"\0" + (q.read_bytes() if q.exists() else b"-") + b"\0")
    if os.environ.get("RH_ROOF_BARS"): h.update(os.environ["RH_ROOF_BARS"].encode())      # stone.roof_bars(): its params half is in params.yaml above
    return h.hexdigest()


def stale():
    try: return json.load(open(OUT / "pieces.json")).get("source") != fingerprint() or not (OUT / "pieces.glb").exists()
    except (OSError, ValueError): return True

# Laydown areas: flat ground either side of the house, the front approach left clear (x0, y0, x1, y1)
CLR = 1 / 12                                                                  # galvanized floor steel stops 1 in short of stone (it sits on duplex seat angles)
HAUNCH = 6.5                                                                  # ft from the wall face: past the rib leaves' haunches at the attic floor
YARDS = {"W": [(-130, -100, -22, 160)], "E": [(134, -100, 242, 160)], "N": [(68, 76, 150, 144)]}
WALL = {54: .9, 36: 1.0, 18: 1.7, 24: 3.0, 12: 5.0}; CROSS = {54: .9, 36: 1.0, 18: 1.7, 24: 3.0, 30: 4.0, 12: 5.0}     # sandstone stock lengths and how much the filler dislikes each. 54 in (owner, 2026-12-22): 1,000 fewer stones, no stacked perpends, and it still fits a rejected block
BLOCK = {36: 1.0, 18: 1.3, 24: 1.6, 12: 6.0}                                                                  # pier blocks, along the pier


class Piece:
    """m: solid in its final place. code: its catalogue type; T: kit inches -> world feet (stones only). axes: final directions
    of the piece's length, height and depth. lie: which of them points up in the pile. part: where it belongs in the finished model."""
    __slots__ = ("m", "kind", "mat", "key", "axes", "lie", "slide", "yard", "code", "T", "part")
    def __init__(s, m, kind, mat, key, axes, lie, slide, yard=None, code=None, T=None, part=None): s.m, s.kind, s.mat, s.key, s.axes, s.lie, s.slide, s.yard, s.code, s.T, s.part = m, kind, mat, key, axes, lie, slide, yard, code, T, part


def seats(x0, y, z):
    """Beside the flue the stone yoke's ends sit in the ribs' crown: there the 12 in block on the yoke's side is left out and the 24 in one stays (2026-12-23). x0, y, z: the block's corner in inches."""
    from .heater import YOKE as Q
    if abs(z / 12 - Q["z"][0]) > .1 or not any(abs(y / 12 - a) < .1 for a, _ in Q["y"]): return None
    if abs(x0 / 12 + 3 - Q["x"][0]) < .1: return (("RL24", 0),)
    if abs(x0 / 12 - Q["x"][1]) < .1: return (("RL24", 12),)


def hits(a, b): return all(a[i] < b[i + 3] - 1e-6 and b[i] < a[i + 3] - 1e-6 for i in range(3))


def M4(R=None, o=(0, 0, 0)): T = np.eye(4); T[:3, :3] = np.eye(3) if R is None else R; T[:3, 3] = o; return T


def quarter(w): return M4([[0, -1, 0], [1, 0, 0], [0, 0, 1]], (w, 0, 0))            # a block turned a quarter round: its length runs inward, its width w along the wall
def turned(a, b): return M4(np.diag([-1., -1., 1.]), (a, b, 0))                     # turned end for end on the same footprint a x b


class Frame:
    """A wall, or one half of the house: u along, n inward (outer walls: from the granite face), z up, inches."""
    def __init__(s, name, o, ex): s.name = name; s.o = np.array(o, float); s.ex = np.array(ex, float); s.ey = np.array((-ex[1], ex[0]), float)
    def at(s, u, n, z): T = np.eye(4); T[:2, 0] = s.ex; T[:2, 1] = s.ey; T[:2, 3] = s.o + u * s.ex + n * s.ey; T[2, 3] = z; return T


def fill(a, b, avoid=(), stock=WALL, lap=9, pref=None, grid=6, stack=40.0, off=.6):
    """Stock lengths that tile [a, b], or None if no combination does. avoid: perpends of the course below; one within `lap`
    of them costs `stack`, so it is used only when nothing else fits. pref: where this course would like its perpends
    (inches modulo one block); one off that lattice costs `off`, which keeps the closers at the ends of a run."""
    n = round((b - a) / grid)
    if n < 0 or abs(a + n * grid - b) > 1e-6: return None
    bad = [any(abs(a + i * grid - j) < lap for j in avoid) for i in range(n + 1)]; best = [None] * (n + 1); best[0] = (0.0, [])
    for i in range(n):
        if best[i] is None: continue
        for l, c in stock.items():
            k = i + round(l / grid)
            if k > n: continue
            v = best[i][0] + c
            if k < n: v += stack if bad[k] else off if pref is not None and round(a + k * grid - pref) % 36 else 0
            if best[k] is None or v < best[k][0] - 1e-9: best[k] = (v, best[i][1] + [l])
    return best[n][1] if best[n] else None


def pier_footings(h):
    """(x0, y0, x1, y1) in inches of the footing under each pier: 96 x 30 in blocks laid across it, one to a row, from the pier's back to 18 in past its nose (at least)."""
    out = []
    for g, side, x0, x1, yi, yo in h.piers:
        x0, x1, d = x0 * 12, x1 * 12, abs(yo - yi) * 12; t = h.pier_back * 12; e = (96 - (x1 - x0)) / 2; m = math.ceil((d + h.tw * 12 - t + 18) / 30 - 1e-9) * 30     # back: the pier's, clear of the cellular glass
        out.append((x0 - e, -t - m, x1 + e, -t) if side == "S" else (x0 - e, h.D * 12 + t, x1 + e, h.D * 12 + t + m))
    return out


SWAP_BOND = {("E", 20): 30, ("W", 20): 30}          # in: where this course wants its joints when the gable lintels are two courses deep, so none stands over another (found by trying every course)


LEGS = (-3,)                                         # the course from which the blocks under the legs of the kitchen arch are split in two (2026-12-24)


class Shell:
    def __init__(self, h, kit=None):
        self.h = h; self.kit = kit or Kit(h); self.P = []; self.J = defaultdict(list); self.stacked = 0; self.own = {}; L, D, t = h.L * 12, h.D * 12, h.tw * 12; c0, c1 = h.p["plan"]["wing"] * 12, h.hall_x[1] * 12; cw = h.p["plan"]["cross_wall"] * 12
        self.F = dict(S=Frame("S", (0, -t), (1, 0)), N=Frame("N", (L, D + t), (-1, 0)), W=Frame("W", (-t, D), (0, -1)), E=Frame("E", (L + t, 0), (0, 1)),
                      CW=Frame("CW", (c0 + cw, 0), (0, 1)), CE=Frame("CE", (c1, D), (0, -1)), HS=Frame("HS", (0, 0), (1, 0)), HN=Frame("HN", (L, D), (-1, 0)))
        self.u = dict(S=lambda x: x, N=lambda x: L - x, W=lambda y: D - y, E=lambda y: y, CW=lambda y: y, CE=lambda y: D - y)
        W = self.kit.W; f = math.radians(W.fall_deg); cf, sf = math.cos(f), math.sin(f); self.BF = M4([[1, 0, 0], [0, cf, sf], [0, -sf, cf]], (0, W.cover + W.groove_w / 2 + .1 * sf, .1 * cf))     # a baffle leans with its kerfs
        self.nb, self.ns, self.t = W.pier_back, W.sand, t                     # pier back and sandstone face, from the skin face; skin face from the inner face
        self.fx = fixes(h); self.swap = SWAP_BOND if "lintel" in self.fx else {}; self.deep = {}; self.cover = defaultdict(list); self.pending = []                     # sandstone laid, by (wall, course): (u0, u1); wall ties waiting for the course above
        self.wall_, self.cross_ = [{**s, **({54: 15., 30: 4.} if self.fx & o else {})} for s, o in ((WALL, {"short"}), (CROSS, {"short", "shortcross"}))]      # 2026-12-23: uneven beds overstress 54 in blocks, so one is used only where nothing else keeps a joint off the joint below
        self.legs = {}; self.footings(); self.steel(); self.walls(); self.cross_walls(); self.ribs(); self.planks(); self.roof(); self.stack()

    def add(self, m, *a, **k): self.P.append(Piece(m, *a, **k))

    def put(self, code, T, key, slide=(0, 0, 2.8), yard=None, part=None):
        """Set catalogue stone `code` with T (kit inches -> world inches)."""
        t = self.kit.types[code]; M = T[:3] / 12; R = T[:3, :3]; ax = dict(x=R[:, 0], y=R[:, 1], z=R[:, 2])
        self.P.append(Piece(self.kit.solid(code).transform(M), t["kind"], t["mat"], key, tuple(tuple(ax[q]) for q in t["pile"]), t["lie"], slide, yard, code, M, part))

    def openings(self, wall):
        """(a, b, sill course, head course, kind) of every opening in a wall, in its frame. An outer opening has its sill
        stone in the course below it; a cross-wall door starts on the floor."""
        out = []
        for o in self.h.openings:
            if o.wall != wall: continue
            a, b = sorted(round(self.u[wall](x * 12)) for x in (o.c - o.w / 2, o.c + o.w / 2)); k0, k1 = round(o.z0 * 12 / 21), round(o.z1 * 12 / 21)
            out.append((a, b, k0 - 1 if wall in "SNWE" else k0, k1, o.kind))
        return sorted(out)

    # ---- footings
    def footings(self):
        h = self.h; F = self.F; z = -216; L, D = round(h.L * 12), round(h.D * 12); key = lambda a: (a, 0, "F")
        o = round(h.tw * 12) - 36; ow = (o - 12, o + 18)                       # outer walls: the same footing as v2 under the sandstone, the cellular glass on its outer row
        for f, u0, u1, rows in [("S", -48, L + 48, ow), ("N", -48, L + 48, ow), ("W", 12, D - 12, ow), ("E", 12, D - 12, ow)]:
            m, rest = divmod(u1 - u0, 54); assert rest in (0, 36), "a strip footing is 54 in blocks and one of 36"
            for i, n in enumerate(rows):                                      # the 36 in block at one end, then at the other: the two rows break joint
                ls = [54] * m + [36] * (rest > 0)
                for u, l in zip(itertools.accumulate([u0] + (ls := ls[::-1] if i else ls)), ls): self.put("FT54" if l == 54 else "FT", F[f].at(u, n, z), key(0), (0, 0, 2.5))
        n = (D - 24 - 36) // 30; assert n * 30 + 36 == D - 24 and n % 2 == 0, "a cross wall stands on 96 in blocks laid across it, 30 in a row, and two of 36 in the middle"
        for f in ("CW", "CE"):                                                # one block across: no joint under the wall (2026-12-22)
            for i in range(n): self.put("FT96", F[f].at(12 + 30 * i + 36 * (i >= n // 2), -36, z) @ quarter(30), key(0), (0, 0, 2.5))
            for v in (-18, 12): self.put("FT", F[f].at(12 + 15 * n, v, z), key(0), (0, 0, 2.5))
        for g in h.frames:                                                    # pads under the mid-depth posts
            for y in (D / 2 - 30, D / 2): self.put("FT", F["HS"].at(g * 12 - 18, y, z), key(0), (0, 0, 2.5))
        for x0, y0, x1, y1 in pier_footings(h):                               # piers stand on the rock, two courses below grade
            for y in np.arange(y0, y1 - 1, 30): self.put("FT96", F["HS"].at(x0, y, -69), key(1), (0, 0, 2.5))

    # ---- steel
    def beam(self, a, b, sec, key, up=(0, 0, 1), slide=(0, 0, 4)):
        """Welded I section from a to b (feet, centre line); `up` is the web direction."""
        s = self.h.p["steel_sections"][sec]; d, bf, tf, tw = (s[q] / 304.8 for q in ("d", "b", "tf", "tw")); a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b - a); x = (b - a) / L; up = np.array(up, float); up -= x * (up @ x); up /= np.linalg.norm(up); y = np.cross(up, x)
        m = union([Manifold.cube((L, bf, tf)).translate((0, -bf / 2, d / 2 - tf)), Manifold.cube((L, bf, tf)).translate((0, -bf / 2, -d / 2)), Manifold.cube((L, tw, d - tf)).translate((0, -tw / 2, -d / 2 + tf / 2))])
        self.add(m.transform(np.c_[x, y, up, a]), "steel", "stainless", key, (tuple(x), tuple(up), tuple(y)), "s", slide, yard="N"); return x

    def ring_beam(self, r0, r1, sec, side=0.0):
        """Curved I section, plumb web, z from 0 to its depth, about the origin. Its flanges run from r0 to r1 (feet), so a well keeps its clear
        radius and the beams that frame in keep their stops. (Until 2026-12-22 these curbs were solid rings: 39 t of steel too much in the bill.) side: plates (mm) at the flanges' edges that box it, so it can twist without giving."""
        s = self.h.p["steel_sections"][sec]; d, tf, tw = (s[q] / 304.8 for q in ("d", "tf", "tw")); rm = (r0 + r1) / 2
        tube = lambda a, b, z0, z1: (Manifold.cylinder(z1 - z0, b, quality=96) - Manifold.cylinder(z1 - z0 + 1, a, quality=96).translate((0, 0, -.5))).translate((0, 0, z0))
        t_ = side / 304.8; return union([tube(r0, r1, 0, tf), tube(r0, r1, d - tf, d), tube(rm - tw / 2, rm + tw / 2, tf / 2, d - tf / 2)] + ([tube(r0, r0 + t_, tf / 2, d - tf / 2), tube(r1 - t_, r1, tf / 2, d - tf / 2)] if side else []))

    def steel(self):
        """Floor steel only (owner, 2026-12-22: the roof stands on stone alone). Beams end in pockets of the jambs and the rib springers (params rib.pocket)
        on duplex shims; posts at mid-depth. Take all of it away and the stone still stands."""
        h = self.h; S = h.p["steel_sections"]; hall = h.hall_lines; e_ = (h.p["rib"]["pocket"]["d"] - h.p["fire"]["beam_gap_in"]) / 12; a_ = attic_seat(h)[1] / 12
        wells = [s_ for s_ in h.stairs if s_.get("style") == "fins"]; rw = lambda s_: s_["well"] + .6
        # main floor: the heater's pit; its stone ring beam carries the beam ends on its outer ledge (heater.beam_stops)
        def runs(g, pit=False):                                                   # a hall beam on grid g stops at the pit; it runs on past the wells (clear_of_wells)
            cut = [HT.beam_stops(g)] if pit and HT.beam_stops(g) else []
            out, y = [], -e_                                                     # (until 2026-12-22 the wells' curbs cut the beams in two, which the calculations never assumed)
            for a_, b_ in cut: out.append((y, a_ + .05)); y = b_ - .05
            return out + [(y, h.D + e_)]
        def trim(g, n0):
            """Hall floor beams just set: the web runs on, the flange on the well's side is coped to the well (calcs: `coped at the stair well`), and
            in the 12 in slot between the rib leaves and the wall chases (HAUNCH) the flanges are cut to 10 in, 1 in clear of the stone each side: galvanized steel must not rust against it."""
            for p in self.P[n0:]:
                for s_ in wells: p.m -= Manifold.cylinder(200, s_["well"], quality=96).translate((*s_["c"], -100))
                for x0, x1 in ((g - 2, g - 5 / 12), (g + 5 / 12, g + 2)):
                    for y0, y1 in ((-3, HAUNCH), (h.D - HAUNCH, h.D + 3)): p.m -= box(x0, y0, -99, x1, y1, 99)
        for i, g in enumerate(h.frames):
            D, B = h.D, h.lv["basement"]
            n0 = len(self.P)
            if g in hall: self.beam((g, a_, h.lv["attic"] - .9), (g, D - a_, h.lv["attic"] - .9), "T1", (1, i, 3))
            else:                                                                 # wings: second and attic floors on B1, posts at mid-depth in the suite party wall
                self.beam((g, -e_, 12.75), (g, D + e_, 12.75), "B1", (1, i, 1)); self.beam((g, a_, h.lv["attic"] - 1.25), (g, D - a_, h.lv["attic"] - 1.25), "B1", (1, i, 3))
                for z0_, z1_ in ((0, 12.3), (14, h.lv["attic"] - 1.7)): self.beam((g, D / 2, z0_), (g, D / 2, z1_), "C1", (1, i, 4), up=(0, 1, 0), slide=(0, 0, 6))
            [self.beam((g, y0_, -1.15), (g, y1_, -1.15), "B2", (1, i, 10 * q)) for q, (y0_, y1_) in enumerate(runs(g, True))]
            if g in hall: trim(g, n0)
            if not HT.under_ring(g, D / 2): self.beam((g, D / 2, B), (g, D / 2, -1.6), "C1", (1, i, 5), up=(0, 1, 0), slide=(0, 0, 6))   # none under the pit: the beams stop on its ring
        for k, s_ in enumerate(wells):                                            # a steel ring curb round each spiral well at the main floor and the attic: set after the hall beams, which run on past it: coped round them
            for j, (z_, sec) in enumerate(((-1.15, "B2"), (h.lv["attic"] - .9, "T1"))):
                d_ = S[sec]["d"] / 304.8; m = self.ring_beam(s_["well"], rw(s_), sec)
                self.add(m.translate((*s_["c"], z_ - d_ / 2)), "steel", "stainless", (1, 93, 2 * k + j), ((1, 0, 0), (0, 1, 0), (0, 0, 1)), "s", (0, 0, 4), yard="N")
        a, b = h.hall_x; f = h.fin; D = h.D; by = (D / 2 - 2.75, D / 2 + 2.75); gx = (a + f + 6, b - f - 6); ye = h.gallery_girder_end
        L_ = HT.LANDING; cx, cy = HT.C; ro = L_["well"] + .6; g1 = S["G1"]["d"] / 304.8
        for j, y in enumerate(by):                                                # bridge girders, wall to wall across the hall: pockets in the cross walls; the south one framed round the oculus
            if abs(y - cy) < ro: e = math.sqrt(ro ** 2 - (y - cy) ** 2) - .05; [self.beam((x0_, y, 12.75), (x1_, y, 12.75), "G1", (1, 90, j + 4 * q)) for q, (x0_, x1_) in enumerate(((a - .6, cx - e), (cx + e, b + .6)))]
            else: self.beam((a - .6, y, 12.75), (b + .6, y, 12.75), "G1", (1, 90, j))
        ring = lambda r0, r1, cut=None: self.ring_beam(r0, r1, "G1", HT.CURB_BOX).translate((cx, cy, 12.75 - g1 / 2)) ^ (cut or box(-1e3, -1e3, -1e3, 1e3, 1e3, 1e3))
        self.add(ring(L_["well"], ro), "steel", "stainless", (1, 94, 0), ((1, 0, 0), (0, 1, 0), (0, 0, 1)), "s", (0, 0, 4), yard="N")          # the oculus's ring curb: the girder stubs frame into it
        self.add(ring(L_["r"] - .68, L_["r"] - .08, box(cx - 9, cy - 9, 0, cx + 9, by[0] - .3, 20)), "steel", "stainless", (1, 94, 1), ((1, 0, 0), (0, 1, 0), (0, 0, 1)), "s", (0, 0, 4), yard="N")   # the landing's curved edge girder
        for k in range(3):                                                        # radial beams from the ring curb to the edge girder
            t = math.radians(225 + 45 * k); self.beam((cx + (ro - .05) * math.cos(t), cy + (ro - .05) * math.sin(t), 12.75), (cx + (L_["r"] - .4) * math.cos(t), cy + (L_["r"] - .4) * math.sin(t), 12.75), "G1", (1, 95, k))
        ea = math.sqrt((L_["r"] - .38) ** 2 - (by[0] - cy) ** 2); ei = math.sqrt((L_["well"] + .3) ** 2 - (by[0] - cy) ** 2)      # four ties between the bridge girders, their ends fixed: they stop the cut south girder,
        for k, x in enumerate((cx - ea, cx - ei, cx + ei, cx + ea)): self.beam((x, by[0], 12.75), (x, by[1], 12.75), "G1", (1, 89, k))            # the ring and the landing from tipping (calcs.grillage, 2026-12-23)
        hw = HT.ATTIC_HOLE + S["T1"]["b"] / 304.8 / 2 + .02                       # attic floor: two trimmers between the hall beams round the chimney's square opening
        for k, y in enumerate((cy - hw, cy + hw)): self.beam((h.frames[3] + .1, y, h.lv["attic"] - .9), (h.frames[4] - .1, y, h.lv["attic"] - .9), "T1", (1, 96, k))
        hx = HT.ATTIC_HOLE + S["G1"]["b"] / 304.8 / 2 + .02                       # and two headers between the trimmers: the floor each side of the opening had nothing to stand on (2026-12-23)
        for k, x in enumerate((cx - hx, cx + hx)): self.beam((x, cy - hw, h.lv["attic"] - .9), (x, cy + hw, h.lv["attic"] - .9), "G1", (1, 88, k))
        WL = h.window_landings                                                    # the window landings (2026-12-20): a header across each reveal on seat angles bolted
        for j, l in enumerate(WL): self.beam((l["bay"][0] + CLR, l["header"], 12.75), (l["bay"][1] - CLR, l["header"], 12.75), "G1", (1, 97, j))   # to its jambs, on the frame line
        for j, x in enumerate(gx): self.beam((x, WL[j]["header"], 12.75), (x, ye, 12.75), "G1", (1, 91, j))               # gallery edge girders, from the header past the bridge to the stair landing's north beam
        for j, l in enumerate(WL):                                                # the landing beam: seat angle on the cross wall, over the gallery girder (moment splice
            for k, (x0_, x1_) in enumerate(((l["wall"] + (CLR if j == 0 else -CLR), gx[j]), (gx[j], l["edge"]))):           # both sides of its web), cantilevered to the open
                self.beam((x0_, l["beam"], 12.75), (x1_, l["beam"], 12.75), "G1", (1, 98, 2 * j + k))                       # edge; the edge member spans from the header
            self.beam((l["edge"], l["header"], 12.75), (l["edge"], l["beam"], 12.75), "G1", (1, 99, j))                       # to the cantilever's tip
        for j, l in enumerate(h.stair_landings):                                  # the stair landings (H walkway, 2026-12-20): two landing beams each, as the window landing's,
            for i, y in enumerate(l["beams"]):                                    # seat angle on the cross wall, over the gallery girder (the north one at its end), cantilevered
                for k, (x0_, x1_) in enumerate(((l["wall"] + (CLR if j == 0 else -CLR), gx[j]), (gx[j], l["member"]))):       # to the edge member under the open edge
                    self.beam((x0_, y, 12.75), (x1_, y, 12.75), "G1", (1, 92, 4 * j + 2 * i + k))
            self.beam((l["member"], l["beams"][0], 12.75), (l["member"], l["beams"][1], 12.75), "G1", (1, 100, j))                 # the edge member, tip to tip; the deck past it and round the well cantilevers on its joists
        # steel is fabricated to fit: where two members meet, the one set later is coped round the other
        S = [p for p in self.P if p.kind == "steel"]; B = [p.m.bounding_box() for p in S]
        for i, p in enumerate(S):
            for q, b in zip(S[:i], B[:i]):
                if hits(B[i], b) and (p.m ^ q.m).volume() > .0005: p.m = max((p.m - q.m).decompose(), key=lambda c: c.volume())

    # ---- outer walls
    def walls(self):
        h = self.h; L, D = round(h.L * 12), round(h.D * 12)
        for f in "SN":
            F = self.F[f]; ops = self.openings(f); fr = sorted(round(self.u[f](g * 12)) for g in h.frames); P = sorted((*sorted(round(self.u[f](x * 12)) for x in q[2:4]), -round(abs(q[5] - q[4]) * 12)) for q in h.piers if q[1] == f); panels = [(p[1], q[0]) for p, q in zip(P, P[1:])]
            def st(a, b):
                mine = [o for o in ops if o[0] >= a and o[1] <= b]; assert all(o[0] - a == b - o[1] in (0, 6) for o in mine), "an opening must fill its panel, or stand 6 in in from each pier"
                def s(k):
                    for _, _, ks, kh, kind in mine:
                        if ks <= k <= kh: return ("door" if kind == "door" else "sill") if k == ks else "head" if k == kh else "open"
                    return "bar" if -1 <= k <= 17 else None
                s.jamb = {k: o[0] - a for o in mine if o[0] > a for k in range(o[2], o[3])}       # an inset opening: granite jamb stubs from its sill course to under its head
                return s
            S = [st(a, b) for a, b in panels]
            Z = [[round(v * 12) for v in z] for z in h.roof_zones]; low = range(12 + round((Z[1][2] - Z[0][2]) / 18), 12)        # courses whose step seats the planks of the lower hall roof
            for i, (u0, u1, nose) in enumerate(P):
                rc = None if f != "S" or not low else ("a", low) if u0 <= Z[1][0] + 6 < u1 else ("b", low) if u0 < Z[1][1] - 6 <= u1 else None
                self.pier(F, u0, u1, nose, S[i - 1] if i else None, S[i] if i < len(S) else None, "a" if i == 0 else "b" if i == len(P) - 1 else None, rc, strut=(u0 + u1) / 2 in fr or None)
            for (a, b), s in zip(panels, S): self.panel(F, a, b, s)
            # sandstone leaf. The long wall has the corner block on even courses where its skin runs past it; the gable has it otherwise. Over each opening a
            # rebated lintel bears 12 in each side: below the springing on the leaf beside the steel chase, at a short springer course (stone.short_springers) in
            # the springer's place. The course under the sill stays whole: the stool of a deep sandstone reveal
            own = {(e, k): k % 2 == 0 and k not in (-2, 18) and (k < 0 or S[-e](k) == "bar") for e in (0, 1) for k in range(-9, 19)}; self.own[f] = own; short = short_springers(h)
            sb = {k + 1 for k in h.p["pier"]["struts"]["PZ"]} - {int(c[2:]) for c in pocketed(h)}             # courses a climbing strut passes with no springer: SB12s on the leaves
            for k in range(-9, 19):
                a, b = [(0 if not own[e, k] else 12 if k >= 0 else -24) for e in (0, 1)]; w = 18 if k in sb else 6 if k <= 10 or k in short else 18
                ex = {(g, d): w == 18 and any(o[2] < k < o[3] and (o[1] == g - 24 if d < 0 else o[0] == g + 24) for o in ops) for g in fr for d in (-1, 1)}   # an inset window 6 in off the leaf or the springer
                X = {g: g if f == "S" else L - g for g in fr}; hall_ = {g: round(X[g] / 12) in [round(q) for q in h.hall_lines] for g in fr}; head = {g: k in short or any(o[3] == k and (o[1] in (g - 18, g - 24) or o[0] in (g + 18, g + 24)) for o in ops) for g in fr}
                ch = []
                for g in fr:                                                  # the jamb behind a frame pier: one 36 in stone, or the rib springer; where lintels run on to it from both sides, a 12 in stone between their ends
                    seat = k == -2 or (k == 6 and not hall_[g])                  # a floor beam lands here: the pad stone; the stone above is notched
                    if w == 18:
                        if k in sb: self.put("SB36n" if k == -1 or (k == 7 and not hall_[g]) else "SB36", F.at(g - 18, self.ns, 21 * k), (k, 0, f), part="sandstone_walls")
                        [self.put("SR6", F.at(g + x, self.ns, 21 * k), (k, 0, f), part="sandstone_walls") for x, d in ((-24, -1), (18, 1)) if ex[g, d]]        # a 6 in bar to the jamb of an inset window
                        ch.append((g - 18 - 6 * ex[g, -1], g + 18 + 6 * ex[g, 1]))
                    elif "lintel" in self.fx and k == 14 and hall_[g] and any(o[3] == 13 for o in ops): self.put("SR36", F.at(g - 18, self.ns, 21 * k), (k, 0, f), part="sandstone_walls"); ch.append((g - 18, g + 18))      # it stands on the ends of two deep hall lintels
                    elif head[g] or seat: self.put("BP12" if seat else "SR12", F.at(g - 6, self.ns, 21 * k), (k, 0, f), part="sandstone_walls"); ch.append((g - 6, g + 6))
                holes = ch + self.lintels(F, ops, k, a, L - b, ch)
                self.leaf(F, k, a, L - b, holes, self.ns, self.wall_, "SC" if k < 0 else "ST" if k == 18 else "SR")
        for f, ends in (("W", (("N", 1), ("S", 0))), ("E", (("S", 1), ("N", 0)))):          # the long-wall corner at each end of a gable
            F = self.F[f]; ops = self.openings(f); self.gable_skin(F, ops)
            for k in range(-9, 36):
                long = [k < 19 and self.own[w][e, k] for w, e in ends]; a, b = (18 * k - 348, 948 - 18 * k) if k >= 19 else (0 if long[0] else -24, D if long[1] else D + 24)
                for u, q in zip((-24, D), long):
                    if q and k >= 0: self.put("SQ24", F.at(u, self.ns, 21 * k), (k, 0, f), part="sandstone_walls"); self.cover[f, k].append((u, u + 24))
                self.leaf(F, k, a, b, self.lintels(F, ops, k, a, b), self.ns, self.wall_, "SC" if k < 0 and not (f == "E" and -8 <= k) else "SR")   # the areaway's skin ties into the east gable's basement courses
        self.areaway(); self.tie_up()

    def lintels(self, F, ops, k, lo, hi, holes=()):
        """Holes of course k of an outer leaf (lo..hi) at its openings, setting a lintel at each head: 12 in bearing each side, or on to the end of
        the leaf where less than a stone would be left. Beside an inset window the bearing runs on to the hole of a short springer (18 in), so the
        lintel is the one over a 6 ft window."""
        out = []
        for a, b, ks, kh, kind in ops:
            if ks < k < kh: out.append((a, b))
            elif k == kh + 1 and (F.name, kh, a) in self.deep: out.append(self.deep[F.name, kh, a])
            elif k == kh:
                gs = [g for g in [a - h1 for h0, h1 in holes if h1 <= a] + [h0 - b for h0, h1 in holes if h0 >= b] if g > 0]; e = min(gs) if gs and min(gs) < 24 else 12
                x0, x1 = a - e, b + e; x0, x1 = (lo if 0 < x0 - lo < 12 else x0), (hi if 0 < hi - x1 < 12 else x1)
                out.append((x0, x1))
                if "lintel" in self.fx:
                    u = (x0 if x1 - x0 == 102 and x0 == lo else x0 + 12, x1 if x1 - x0 == 102 and x1 == hi else x1 - 12); self.deep[F.name, k, a] = u; n_ = f"LR{x1 - x0}" + ("r" if x1 - x0 == 102 and u[0] > x0 else "")
                    for c_, dy in ((n_ + "f", 0), (n_ + "b", 12)) if x1 - x0 == 132 or "halves" in self.fx else ((n_, 0),): self.put(c_, F.at(x0, self.ns + dy, 21 * k), (k, 0, F.name), part="sandstone_walls")
                else: self.put(f"LR{x1 - x0}", F.at(x0, self.ns, 21 * k), (k, 0, F.name), part="sandstone_walls")
                self.cover[F.name, k].append((x0, x1))
        return out

    def tie_up(self):
        """Set each waiting wall tie whose tail finds the sandstone of the course above (a gable's rake courses and openings leave some out)."""
        a = self.kit.W.tie
        for F, u, k in self.pending:
            if any(u0 + 1 <= u and u + a <= u1 - 1 for u0, u1 in self.cover[F.name, k + 1]): self.put("WT", F.at(u, 0, 21 * (k + 1)), (k, 3, F.name), (0, 0, 1.6), part="granite_ties")
        self.pending = []

    def leaf(self, F, k, a, b, holes, n0, stock, pre, part="sandstone_walls"):
        """Fill course k of a sandstone leaf from a to b, leaving the holes open, with stock lengths in bond with the course below."""
        x = a; f = F.name; C_ = self.cover.get((f, k - 1)) if k > 18 else None                 # a stepped course that runs out past the one below ends on a stone of 24 in or more, never on a sliver half off its bed (2026-12-22)
        hang = [q for q, o in ((a + 12, C_ and a < min(c[0] for c in C_) - .1), (b - 12, C_ and b > max(c[1] for c in C_) + .1)) if o]
        for h0, h1 in sorted(holes) + [(b, b)]:
            h0, h1 = max(h0, a), min(h1, b)
            if h0 > x:
                r = fill(x, h0, self.J[f, k - 1] + hang, stock, pref=self.swap.get((f, k), 0 if k % 2 == 0 else 18))
                if r is None: raise ValueError(f"wall {f} course {k}: {x}..{h0} cannot be filled from stock")
                u = x
                for l in r:
                    if l > 12 and any(q0 <= k <= q1 and u < u1 and u + l > u0 for q0, q1, u0, u1 in self.legs.get(f, ())):      # under the arch: two stones a course, the split staggered course by course, so one can be lost
                        w_ = 8 if k % 2 else 16; self.put(f"{pre}{l}x{w_}", F.at(u, n0, 21 * k), (k, 0, f), part=part); self.put(f"{pre}{l}x{24 - w_}", F.at(u, n0 + w_, 21 * k), (k, 0, f), part=part)
                    else: self.put(f"{pre}{l}", F.at(u, n0, 21 * k), (k, 0, f), part=part)
                    self.cover[f, k].append((u, u + l)); u += l
                    if u < h0: self.J[f, k].append(u); self.stacked += any(abs(u - j) < 9 for j in self.J[f, k - 1])
            x = max(x, h1)

    def pier(self, F, u0, u1, nose, left, right, corner, recess=None, strut=None):
        """Plain blocks from the nose back to the sandstone face. left, right: what the skin beside it is at each course
        (None at a corner, where `corner` says on which side the gable skin meets the back of the pier). The top courses
        step back with the roof to seat the planks; a pier shallower than the eave is corbelled out to it in two courses.
        recess ('a' or 'b', courses): the step of these courses stops 6 in short of that side, where the verge legs of the
        lower hall roof hang beside the plank ends. strut: a frame pier, which takes the rib's thrust across the cellular glass on struts."""
        w = u1 - u0; rows0 = [w] if w <= 36 else [36, w - 36]; o = 348 - self.t; nb = self.nb; ke = (nose + o) // 18; prev = []; f = F.name
        def flag(s, k, a):
            if s is None: return [f"c{a}"] if corner == a and k >= -1 else []
            bar = lambda q: s(q) == "bar" or (q in s.jamb and q + 1 in s.jamb)          # a jamb stub but the top one has a baffle at the pier
            return [f"n{a}"] if s(k) == "head" else [a] if bar(k) or bar(k - 1) else []
        for k in range(-2, 18):
            lat = 18 * k - o; e = lat if k >= ke else (nose + 18 * ke - o) / 2 if k == ke - 1 else nose; rec = bool(recess) and k in recess[1]
            cols = fill(0, nb - e - (18 if rec else 0), prev, BLOCK, lap=6); rows = rows0 if k % 2 == 0 else rows0[::-1]; ua = u0
            for i, wx in enumerate(rows):
                d = 0
                for ly in cols:
                    fl = (flag(left, k, "a") if i == 0 else []) + (flag(right, k, "b") if i == len(rows) - 1 else []) if d == 0 else []; T = F.at(ua, nb - d - ly, 21 * k)
                    if len(rows) > 1 and fl in (["a"], ["b"]): fl = ["a", "b"]           # its other side is buried against the next block: one block serves both hands
                    z = "z" if strut is not None and d == 0 and k in self.h.p["pier"]["struts"]["PZ"] else ""      # the back block over a climbing strut's toe
                    if fl or z: self.put(f"G{wx}x{ly}" + "".join(fl) + z, T, (k, 0, f), part="granite_piers")
                    else: self.put(f"G{max(wx, ly)}x{min(wx, ly)}", T @ quarter(wx) if wx < ly else T, (k, 0, f), part="granite_piers")
                    d += ly
                ua += wx
            if rec:                                                                    # the step itself: 36 + 18 in place of the full width
                ua = u0 + (6 if recess[0] == "a" else 0); d = sum(cols); cols = cols + [18]
                for wx in ((36, 18) if k % 2 == 0 else (18, 36)): self.put("G36x18" if wx == 36 else "G18x18", F.at(ua, nb - d - 18, 21 * k), (k, 0, f), part="granite_piers"); ua += wx
            prev = list(np.cumsum(cols)[:-1])
        if strut is not None:                                                          # granite struts across the cellular glass behind a frame pier, two of each kind a course,
            c = (u0 + u1) / 2; S = self.h.p["pier"]["struts"]                         # on the rib leaves either side of the steel chase: level ones in the sandstone's bed
            for l, (xz, xs) in zip((c - 18, c + 6), ZX):                               # rebate, and climbing ones from a toe on the pier to the rebate two courses up
                for k in S["PS"]: self.put("PS", F.at(l + xs, 0, 21 * k), (k - 1, 3, f), (0, 0, 1.6), part="granite_ties")
                for k in S["PZ"]: self.put("PZ", F.at(l + xz, 0, 21 * k), (k - 1, 3, f), (0, 0, 1.6), part="granite_ties")

    def baffle(self, F, u, k): self.put("BFc" if k == 17 and F.name in "SN" else "BF", F.at(u, 0, 21 * k) @ self.BF, (k, 2, F.name), (0, 0, 2.4), part="granite_wall")

    def bars(self, F, a, b, k, lens=None, skew=(False, False), ends=(True, True)):
        """One run of wall bars on course k, in running bond unless the lengths are given, with a baffle in every joint
        (and at each end that meets a pier or another bar), and two ties to each bar. The top course of a long wall is cut to the planks."""
        n = round((b - a) / 36); lens = lens or ([36] * n if k % 2 == 0 else [18] + [36] * (n - 1) + [18]); u = a; top = "c" if k == 17 and F.name in "SN" else ""
        for i, l in enumerate(lens):
            self.put(f"WB{l}" + ("sL" if i == 0 and skew[0] else "sR" if i == len(lens) - 1 and skew[1] else top), F.at(u, 0, 21 * k), (k, 1, F.name), part="granite_wall")
            self.pending += [(F, u + l * q - self.kit.W.tie / 2, k) for q in ((.5,) if l < 12 else (.25, .75))]      # a jamb stub: one tie
            if i or ends[0]: self.baffle(F, u, k)
            if i: self.J[F.name + "g", k].append(u)
            u += l
        if ends[1]: self.baffle(F, b, k)

    def flat_arch(self, F, a, b, k):
        u = a
        for c in ["HVLe", "HK24", "HVRe"] if b - a == 72 else ["HVLe", "HVL", "HK12", "HVR", "HVRe"]: self.put(c, F.at(u, 0, 21 * k), (k, 1, F.name), part="granite_wall"); u += 12 if c == "HK12" else 24

    def sill(self, F, a, b, k, door): self.put(("TH" if door else "SL") + str(b - a), F.at(a, 0, 21 * k), (k, 0, F.name), (0, 0, 1.2), part="granite_sills")

    def panel(self, F, a, b, st):
        """Skin between two piers: a plinth block on the rock outside the cellular glass, then bars, with a sill stone under and a flat arch over each opening."""
        for u in range(a, b, 36): self.put("GP36", F.at(u, 0, -42), (-2, 1, F.name), (0, 0, 2.5), part="granite_wall")
        for k in range(-1, 18):
            s = st(k); j = st.jamb.get(k, 0)
            if s == "bar": self.bars(F, a, b, k)
            elif s == "head": self.flat_arch(F, a, b, k)                              # over an inset opening too: pier to pier, its end voussoirs on the top stubs
            elif j:                                                                   # granite jamb stubs beside an inset opening, with its sill between them
                for u, ends in ((a, (True, False)), (b - j, (False, True))):
                    if k + 1 in st.jamb: self.bars(F, u, u + j, k, [j], ends=ends)
                    else: self.put(f"WJ{j}", F.at(u, 0, 21 * k), (k, 1, F.name), part="granite_wall"); self.pending.append((F, u + j / 2 - self.kit.W.tie / 2, k))
                if s == "sill": self.sill(F, a + j, b - j, k, False)
            elif s in ("sill", "door"): self.sill(F, a, b, k, s == "door")

    def gable_skin(self, F, ops):
        """Full courses to the eaves, then courses that end in a rake bar under the planks, up to the apex stone. The full courses run on 6 in past
        the v2 lattice at each end, to the corner piers' backs: closers of 42 and 24 in."""
        f = F.name; D = round(self.h.D * 12); x0 = round(self.nb - self.t); W = self.kit.W
        aw = [round(v * 12) for v in self.h.areaway["landing"][1::2]] if f == "E" else (0, 0)             # the areaway: skin bars there instead (areaway())
        for u, l in zip(itertools.accumulate([x0, 24] + [36] * 17), [24] + [36] * 17 + [24]):
            if not aw[0] <= u < aw[1]: self.put(f"GP{l}", F.at(u, 0, -42), (-2, 1, f), (0, 0, 2.5), part="granite_wall")
        rake = lambda code, u, k: self.pending.extend((F, u + x - W.tie / 2, k) for x in {"WRL": (36,), "WRR": (12,), "WA60": (24, 36)}[code])     # ties where the rake leaves the back of the bar standing
        for k in range(-1, 36):
            us = 18 * k - 360; lo, hi = (x0, D - x0) if k <= 17 else (us + 48, D - us - 48); key = (k, 1, f)
            if k > 17 and us + 60 >= D - us: self.put("WA60", F.at(us, 0, 21 * k), key, part="granite_wall"); rake("WA60", us, k); continue
            if k > 17: self.put("WRL", F.at(us, 0, 21 * k), key, part="granite_wall"); self.put("WRR", F.at(hi, 0, 21 * k), key, part="granite_wall"); rake("WRL", us, k); rake("WRR", hi, k)
            if hi <= lo: self.baffle(F, lo, k); continue
            x = lo; after_head = False
            for a, b, ks, kh, kind in [o for o in ops if o[2] <= k <= o[3]] + [(hi, hi, k, k, None)]:
                what = None if kind is None else "sill" if k == ks else "head" if k == kh else "open"
                if a > x:
                    e0, e1 = ((x == lo) * (-24 - x0), (a == hi) * (-24 - x0)) if k <= 17 else (0, 0); n = round((a - x - e0 - e1) / 36)       # closers at the corners
                    lens = ([36] * n if k % 2 == 0 else [18] + [36] * (n - 1) + [18]) if k <= 17 else fill(x, a, self.J[f + "g", k - 1], {36: 1.0, 18: 1.7})
                    if k <= 17: lens[0] += e0; lens[-1] += e1
                    self.bars(F, x, a, k, lens, (after_head, what == "head"), (x == lo, a == hi))
                if what == "sill": self.sill(F, a, b, k, False)
                elif what == "head": self.flat_arch(F, a, b, k)
                x = b; after_head = what == "head"

    def areaway(self):
        """The areaway at the east gable (model.House.areaway): the gable's skin carried down to the landing floor over the landing's width (bars on the
        footing, a threshold stone under D22, a flat arch over it, tied into the sandstone's basement courses, which are rebated there), and the lining
        walls of catalogue pier blocks, 24 in thick, on the rock from a course below the landing floor to z 0 (the cap course, 1 1/2 ft over grade)."""
        h = self.h; A = h.areaway; F = self.F["E"]; ops = [o for o in self.openings("E") if o[4] == "door"]; lo, hi = round(A["landing"][1] * 12), round(A["landing"][3] * 12)
        for k in range(-9, -2):
            x = lo; after_head = False
            for a, b, ks, kh, kind in [o for o in ops if o[2] <= k <= o[3]] + [(hi, hi, k, k, None)]:
                what = None if kind is None else "sill" if k == ks else "head" if k == kh else "open"
                if a > x: n = (a - x) // 36; r = [18] * ((a - x) % 36 == 18); self.bars(F, x, a, k, [36] * n + r if k % 2 == 0 else r + [36] * n, (after_head, what == "head"), (False, False))      # nothing stands beside the run's ends: no end baffles
                if what == "sill": self.sill(F, a, b, k, True)
                elif what == "head": self.flat_arch(F, a, b, k)
                x = b; after_head = what == "head"
        self.P = [p for p in self.P if not (p.code == "BF" and p.key[0] == -9 and p.key[2] == "E")]     # the first course stands on the footing: no wash under it to drain, no baffles
        self.bars(F, lo, hi, -2, [36] * ((hi - lo) // 36), ends=(False, False))                         # bars in the plinth's place over the landing, so the bars below lap into a bar
        G = self.F["HS"]; e = round((h.L + h.tw) * 12) + 6                       # the gable's footing runs 6 in past its skin: the lining walls' footings start there
        for nm, w in A["walls"].items():                                           # footings (FT) on the rock under the lining walls, clear of each other at the corners
            x0, y0, x1, y1 = [round(v * 12) for v in w["box"]]
            if x1 - x0 > y1 - y0: [self.put("FT", G.at(u, y0 - 3, -216), (0, 0, "F"), (0, 0, 2.5), part="granite_areaway") for u in range(e, x1 - 18 - (24 if nm == "S" else 0), 36)]
            else: [self.put("FT", G.at(x0 - 3, u, -216) @ quarter(30), (0, 0, "F"), (0, 0, 2.5), part="granite_areaway") for u in range(y0 + 3, y1 - 18, 36)]
        for nm, w in A["walls"].items():
            x0, y0, x1, y1 = [round(v * 12) for v in w["box"]]; along_x = x1 - x0 > y1 - y0; a, b = (x0, x1) if along_x else (y0, y1); th = (y1 - y0) if along_x else (x1 - x0)
            for k in range(-9, 0):
                lens = fill(a, b, self.J["A" + nm, k - 1], {36: 1.0, 24: 1.6}, lap=6, pref=0 if k % 2 == 0 else 18)
                u = a
                for l in lens:
                    T = G.at(u, y0, 21 * k) if along_x else G.at(x0, u, 21 * k) @ quarter(th)
                    self.put(f"G{max(l, th)}x{min(l, th)}", T if along_x or l >= th else G.at(x0, u, 21 * k), (k, 0, "A"), part="granite_areaway"); u += l
                    if u < b: self.J["A" + nm, k].append(u)

    # ---- cross walls
    def cross_walls(self):
        """Plain blocks, a one-piece lintel over every door, pockets for the bridge girders, and the kitchen arch."""
        h = self.h; D = round(h.D * 12); A = self.kit.arch; pockets = [(round(D / 2 + s * 33 - 9), round(D / 2 + s * 33 + 9)) for s in (-1, 1)]
        for f in ("CW", "CE"):
            F = self.F[f]; ops = self.openings(f); arch = next((o for o in ops if o[4] == "arch"), None); self.legs = {f: [(LEGS[0], self.kit.arch["k"][0] - 1, max(0, arch[0] - 36), arch[0]), (LEGS[0], self.kit.arch["k"][0] - 1, arch[1], arch[1] + 36)]} if arch and "legs" in self.fx else {}; doors = [o for o in ops if o[4] != "arch"]; a0 = arch[0] - 36 if arch else None
            for k in range(-9, 36):
                a, b = (0, D) if k <= 18 else (18 * k - 348, 948 - 18 * k); holes = [o[:2] for o in doors if o[2] <= k < o[3]]
                for o in doors:
                    x0 = o[0] - 6; cut_ = "lintel" in self.fx and any(p0 < o[1] + 6 and p1 > x0 for p0, p1 in pockets) and o[3] + 1 in (6, 7)      # the girder's pocket falls in the lintel's upper course
                    if cut_: assert min(p0 for p0, p1 in pockets if p1 > x0) == x0 + 6 and o[1] - o[0] == 36
                    if "lintel" in self.fx and k == o[3] + 1: holes.append((x0, o[1] + 6))
                    if k == o[3]: holes.append((o[0] - 6, o[1] + 6)); self.put(f"LT{o[1] - o[0] + 12}" + "p" * cut_, F.at(o[0] - 6, 0, 21 * k), (k, 0, f), part="sandstone_walls")
                if arch and arch[2] <= k < A["k"][0]: holes.append(arch[:2])
                if arch and A["k"][0] <= k < A["k"][1]: holes.append((a0, a0 + A["width"]))
                if arch and A["cap"] and k == A["k"][1]: holes.append((a0 + A["cap"][0], a0 + A["cap"][1]))        # the stones over the crown stand in this course
                for p0, p1 in pockets if k in (6, 7) else []:
                    if not (arch and a0 <= p0 < a0 + A["width"]) and not any(h0 <= p0 < h1 for h0, h1 in holes): holes.append((p0, p1)); self.put("SP18", F.at(p0, 12, 21 * k), (k, 0, f), part="sandstone_walls")
                self.leaf(F, k, a, b, holes, 0, self.cross_, "SC")
            if arch:
                m, zc = A["centre"]
                for i, q in enumerate(A["angles"]):
                  for c_, y0 in ((("AV16", 0), ("AV8", 16)) if i % 2 else (("AV8", 0), ("AV16", 8))) if "arch" in self.fx else (("AV", 0),): self.put(c_, F.at(a0 + m, y0, zc) @ M4([[math.cos(q), 0, math.sin(q)], [0, 1, 0], [-math.sin(q), 0, math.cos(q)]]), (A["k"][0] + 1 + min(i, len(A["angles"]) - 1 - i), 0, f), part="sandstone_walls")
                for d in A["fill"]:
                    q = np.array(d["poly"]); lo, hi = q.min(0), q.max(0); T = F.at(a0 + hi[0], A["thick"], lo[1]) @ turned(0, 0) if d["flip"] and d["code"].startswith("AF") else F.at(a0 + lo[0], 0, lo[1])
                    if "arch" in self.fx and d["code"] == self.kit.skew:
                        far = d["flip"]; s_ = 8 if far else 16                   # measured from the west face; the foot of the ring that stands on it is split the other way
                        for w_, y0 in ((s_, 0), (24 - s_, s_)): self.put(f"{d['code']}{w_}", F.at(a0 + hi[0], y0 + w_, lo[1]) @ turned(0, 0) if far else F.at(a0 + lo[0], y0, lo[1]), (d["k"], 0, f), part="sandstone_walls")
                        continue
                    self.put(d["code"], T, (d["k"], 0, f), part="sandstone_walls")

    # ---- ribs
    def ribs(self):
        """One solid rib on every frame line. Each half is the same set of stones; the crown blocks over the key carry the ridge plank."""
        K = self.kit; h = self.h; c = 21; lf = K.leaf; D = round(h.D * 12); n = len(K.rib)
        for side in ("HS", "HN"):
            F = self.F[side]
            for j, g in enumerate(h.frames):
                for i, x0 in enumerate(((g if side == "HS" else h.L - g) * 12 - lf / 2,)):
                    for d in K.rib:
                        lo = np.array(d["poly"]).min(0); c_ = d["code"] + ("t" if g in h.hall_lines and d["code"] + "t" in K.types else "")
                        for e_, dx in (("L", 0), ("R", bond_cut(d["order"]))) if c_ + "L" in K.types else (("", 0),): self.put(c_ + e_, F.at(x0 + dx, lo[0], lo[1]), (d["order"], j, i), part="sandstone_ribs")
                    if side == "HS":
                        for k in range(K.rib_info["crown"], 36):
                            for y in range(18 * k - 348, 948 - 18 * k, 36):
                                w_ = bond_cut(n + k)
                                for c_, dx in seats(x0, y, c * k) or (((f"RL{w_}", 0), (f"RL{36 - w_}", w_)) if "rib" in self.fx else (("RL36", 0),)): self.put(c_, F.at(x0 + dx, y, c * k), (n + k, j, i), part="sandstone_ribs")

    # ---- roof
    def bays(self):
        """Plank bays (x0, x1, hall?) in inches: verge to rib, rib to rib, rib to cross wall."""
        h = self.h; e = h.roof_zones[0][0] * 12 + 6; xs = [e] + sorted(round(g * 12) for g in h.frames + list(h.cross_lines)) + [h.L * 12 - e]; c0, c1 = (round(v * 12) for v in h.cross_lines)
        return [(round(a), round(b), c0 <= a and b <= c1) for a, b in zip(xs, xs[1:])]

    def planks(self):
        """One plank per course per bay, seated level on the stepped piers, ribs and walls. The lowest is granite: it is the eave soffit."""
        h = self.h; K = self.kit; R = K.R; g = R.gap; B = self.bays(); zu = lambda y: h.z_plank(0) * 12 + h.tan * y; hall0 = round((h.roof_zones[1][2] - h.roof_zones[0][2]) * 12 / 18)        # the hall eave is this many courses lower on the south
        jb = round((372 - h.ins[1] * 12) / 18) if h.p["roof"].get("eave_break_in") else None   # the warm row whose outer bed is the glass line: cut back for the eave break
        (c0, c1), (p0, p1) = [(round(v * 12) for v in q) for q in (h.cross_lines, (h.roof_zones[1][0] + .5, h.roof_zones[1][1] - .5))]                    # p: 6 in inside the edge of the lower hall roof, behind its verge leg
        for side in ("HS", "HN"):
            F = self.F[side]; row = {}
            for j in range(13 + (hall0 if side == "HS" else 0), 37):
                y = 18 * j - 372; low = j < 13                                   # low: only the hall roof reaches down here, from pier face to pier face
                for a, b, hall in B:
                    if low and not hall: continue
                    end = "L" if a == B[0][0] else "R" if b == B[-1][1] else ""; first = j == (13 + hall0 if hall and side == "HS" else 13); a, b = (p0 if low and a == c0 else a), (p1 if low and b == c1 else b); n = b - a
                    hand = end or ("L" if low and a == p0 else "R" if low and b == p1 else "")
                    gran = first or (low and bool(hand))                               # granite where a plank is the eave soffit or ends at the side of the lower hall roof
                    code = f"E{n}{hand}" + ("k" if n == 183 else "") if gran else f"P{'H' if hall else ''}{n}" + (("p" if j <= 18 else "g") + end if end else hand) + ("c" if j == jb else "")
                    self.put(code, F.at(a + g / 2, y, zu(y)), (j, a, side), (0, 0, 3.0), part="granite_roof_" + side[1] if gran else "sandstone_planks")
                    kx = [a + g / 2 + x for x in K.keys[code.rstrip("k") if gran else code.rstrip("c")]]; row.setdefault(j, []).append((a, b))
                    if not first:                                              # the wedges across its lower bed; those in its ends come with its neighbour
                        c_ = 0 if j != jb else h.p["roof"]["eave_break_hall_in" if hall else "eave_break_in"]
                        for x in kx: self.put(K.key_types[c_], F.at(x, y, zu(y)), (j, a, side, 1), (0, 0, 1.6), part="deck_keys")
                    if any(q[1] == a for q in row[j][:-1]): self.put("DT", F.at(a - g / 2, y, zu(y)), (j, a, side, 1), (0, 1.2, 0) if side == "HS" else (0, -1.2, 0), part="deck_keys")
        for a, b, hall in B:
            code = f"RP{b - a}"; T = self.F["HS"].at(a + g / 2, h.D * 6 - 6 + g / 2, 21 * 36) @ (turned(b - a - g, 12 - g) if b == B[-1][1] else np.eye(4))       # the east gable's is turned end for end: its cut end is at the verge
            self.put(code, T, (36.5, a, "R"), (0, 0, 3.0), part="sandstone_planks" if K.types[code]["mat"] == "sandstone" else "granite_ridge")

    def roof(self):
        """Roof bars on the 18 in plan course. Each lies on the land of the bar below and its heel sits in a plank rebate; its
        lip covers the bar to its right, so a course is laid from the right; the wing eave course laps on to the hall course
        beside it in the same way. Verge bars carry a leg over the plank ends: at the gables, and at the sides of the lower
        hall roof up to the wing eave. The top course has no leg; at a gable it runs on to the ridge line."""
        h = self.h; K = self.kit; R = K.R; ROOF = M4(roof_axes(K.R)[:, :3]); Z = [[round(v * 12) for v in z] for z in h.roof_zones]; x0, x1 = Z[0][0], Z[-1][1]; e = Z[0][2]; top = round((h.D * 6 - e) / 18) - 2
        pre = dict(field="R", eave="RE", ridge="RR")
        if K.bay: self.bay_bars(ROOF, e)
        for side in () if K.bay else ("HS", "HN"):
            F = self.F[side]; low = round((Z[1][2] - e) / 18) if side == "HS" else 0
            for j in range(low, top + 1):
                if j == top: runs = [(x0, x1, "ridge")]
                elif j < 0: runs = [(Z[1][0], Z[1][1], "eave" if j == low else "field")]
                elif j == 0: runs = [(a, b, "eave" if (ys == e or side == "HN") else "field") for a, b, ys, _ in Z] if side == "HS" and low else [(x0, x1, "eave")]
                else: runs = [(x0, x1, "field")]
                y = e + 18 * j; z = h.z_top(y / 12) * 12; off = x0 if j % 2 == 0 else x0 + 18
                for a, b, kind in runs:
                    x = a; va, vb = a == x0 or j < 0, b == x1 or j < 0; N = []         # is that end of the run a verge? Otherwise it laps on to the next run
                    while x < b: N.append(min((off - x) % 36 or 36, b - x)); x += N[-1]
                    if va and N[0] == 18 and len(N) > 1: N[:2] = [54]                      # no half bars at a verge: one bar and a half, which stands on its two plates like any other
                    if vb and N[-1] == 18 and len(N) > 1: N[-2:] = [54]
                    x = a
                    for n in N:
                        sq = "L" if x == a and va else "R" if x + n == b and vb else ""
                        leg = "" if not sq else "v" if j >= 0 or j <= -4 else "vS" if j == -2 else "vS3" if j == -3 else ""     # below the wing eave the legs stop where the wing planks begin (the deep roof reaches them two courses down)
                        code = pre[kind] + {36: "F", 18: "H", 54: "J"}[n] + sq + leg + ("T" if leg and kind == "field" and j == top - 1 else "")
                        if kind == "eave" and x + n == b and not vb and low < 0: code += "j"       # its lip lies on the hall roof, which has courses below this one
                        self.put(code, F.at(x, y, z) @ ROOF, (j, -x, side), (0, 0, 3.0), part="granite_roof_" + side[1])
                        for q, yf, _, fl in strut_rows(R, kind):                                # two plates under each bar, a row more under an eave bar
                            self.put("RTr" if kind == "ridge" else "RTu" if q < 0 else "RTd", F.at(x + strut_x(R, n, sq, bool(leg))[(q + 1) // 2], y + yf - R.strut / 2, z + fl), (j, -x, side), (0, 0, 2.0), part="granite_struts")
                        x += n
                        if not (sq == "R"): self.put("RBr" if kind == "ridge" or j + 1 < top and x < x1 and (x - x0 - 18 * ((j + 1) % 2)) % 36 == 0 else "RB", F.at(x, y, z) @ ROOF, (j, -x, side, 2), (0, 0, 2.4), part="roof_strips")
        SAD = M4([[0, 0, 1], [1, 0, 0], [0, 1, 0]]); x = x0
        if getattr(K, "ridge_strip", None):
            w_, z0_, _ = K.ridge_strip; u = x0 + 63; ue = x1 - 63                 # between the bars at the gables, which meet on the ridge line themselves
            while u < ue: l = min(36, ue - u); self.put(f"RZ{l}", self.F["HS"].at(u, h.D * 6 - w_ / 2, h.ridge * 12 + z0_), (top, -u, "HS"), (0, 0, 3.0), part="granite_struts"); u += l
        while x < x1: self.put("SDa" if x == x0 else "SD" if x1 - x > 18 else "SD18", self.F["HS"].at(x, h.D * 6, h.ridge * 12) @ SAD, (-x, 0, "R"), (0, 0, 3.5), part="granite_ridge"); x += 36


    def bay_bars(self, ROOF, e):
        """The roof of bay-long bars (stone.bay_layout): the same parts as roof(). A two-course bar is keyed to its upper course, whose plank holds its plate B."""
        h = self.h; R = self.kit.R
        rows = {c: {k: strut_rows(two_course(R) if c == 2 else R, k) for k in (("field",) if c == 2 else ("field", "eave", "ridge"))} for c in (1, 2)}
        for q in self.kit.bay:
            side, x, y, n, c, kind = q["side"], q["x"], q["y"], q["n"], q["courses"], q["kind"]; F = self.F[side]; j = (y - e) // 18 + c - 1; z = h.z_top(y / 12) * 12
            self.put(q["code"], F.at(x, y, z) @ ROOF, (j, -x, side), (0, 0, 3.0), part="granite_roof_" + side[1])
            for s, yf, _, fl in rows[c][kind]:
                for s_, u in q["legs"]:
                    if s_ == s: self.put("RTr" if kind == "ridge" else ("RTA" if s < 0 else "RTB") if c == 2 else "RTu" if s < 0 else "RTd", F.at(x + u, y + yf - R.strut / 2, z + fl), (j, -x, side), (0, 0, 2.0), part="granite_struts")
            if q["sq"] != "R": self.put("RBr" if kind == "ridge" else "RBD" if c == 2 else "RB", F.at(x + n, y, z) @ ROOF, (j, -x - n, side, 2), (0, 0, 2.4), part="roof_strips")

    def stack(self):
        """The heater's stack astride the ridge (rockhouse.heater): granite courses on the flue shell, two of them widened to
        lap over the cut roof stones like a verge leg, four posts and a cap. Stone only: no steel holds it. The roof stones it displaces are trimmed
        round it on site (they keep their codes; `trimmed` counts them) and their cut ends bear on the stack's corbel course."""
        h = self.h; S = HT.STACK; x0, x1 = S["x"]; y0, y1 = S["y"]; rt = max(p.m.bounding_box()[5] for p in self.P if p.part == "granite_ridge"); top = HT.stack_top(rt); O = box(x0 - .02, y0 - .02, S["z0"] - .01, x1 + .02, y1 + .02, top + 5)
        roof = ("sandstone_planks", "granite_roof_S", "granite_roof_N", "granite_ridge", "granite_struts", "roof_strips", "deck_keys"); keep = []; self.trimmed = 0; self.cut_on_site = []
        jt = max(p.key[0] for p in self.P if p.part in ("granite_roof_S", "granite_roof_N")); yt = min(p.m.bounding_box()[1] for p in self.P if p.part == "granite_roof_S" and p.key[0] == jt) - .05
        OT = box(x0 - .02, yt, S["z0"] - .01, x1 + .02, h.D - yt, top + 5)          # the top course stops at the stack's sides: a closer stone fills the 12 in left in front of the stack (2026-12-22)
        for p in self.P:
            b = p.m.bounding_box(); O_ = OT if p.part in ("granite_roof_S", "granite_roof_N") and p.key[0] == jt else O
            if p.part in roof and hits(b, O_.bounding_box()) and (p.m ^ O_).volume() > 1e-4:
                p.m = p.m - O_; self.trimmed += 1
                if p.m.is_empty() or p.m.volume() < .05: continue
                self.cut_on_site.append(p)
            keep.append(p)
        self.P = keep; fw, fd = S["flue"][0] / 12 / 2, S["flue"][1] / 12 / 2; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; flue = box(cx - fw, cy - fd, S["z0"] - 1, cx + fw, cy + fd, top + 5); c = 1.75
        # beds: 21 in courses up to the roof; HAT_A and HAT_B, two stones of the stack itself, lap the roof (see below); one course above them
        D = h.D; e, ey = S["lap"]; lift = h.ridge_top - h.ridge; zA, zB, zC = h.z_top(y0) - .75, h.z_top(y0) + 1.4, h.ridge_top + .95; k = 0
        n = math.ceil((zA - S["z0"]) / c); Zs = [S["z0"] + (zA - S["z0"]) * i / n for i in range(n + 1)]
        core = lambda a, b: box(x0, y0, a, x1, y1, b) - flue
        def lay_(m, j=0): self.add(m, "granite_stack", "granite", (100 + k, j, "R"), ((1, 0, 0), (0, 1, 0), (0, 0, 1)), "n", (0, 0, 3.5), yard="N", part="granite_stack")
        for a, b in zip(Zs, Zs[1:]): lay_(core(a, b)); k += 1
        from .scene import prism_x
        # closers (2026-12-22, concepts/roof_water): the stack takes the top course's upstand away, so its bed joint was open straight through to the cut round the
        # stack. One stone each side, the stack's width, sits on the wash of the course below, its face in the plane of the roof and its back against the stack
        K_ = self.kit.R
        for sd in ("S", "N"):
            tf = math.tan(math.radians(K_.fall_deg)); yn = yt + .05; zw = lambda y: h.z_top(yn) + (y - yn) * tf + .004; yb = yn + .22                # a wedge: its bed the 10 degree wash, its nose blunt
            m = prism_x([(yb, zw(yb)), (yb, h.z_top(yb)), (y0 - .002, h.z_top(y0)), (y0 - .002, zw(y0))], x0 + .01, x1 - .01)
            if sd == "N": m = m.mirror((0, 1, 0)).translate((0, D, 0))
            for p in self.P:
                if p.part in roof and hits(p.m.bounding_box(), m.bounding_box()): m = m - p.m
            m = max(m.decompose(), key=lambda q: q.bounding_box()[5]); self.add(m, "granite_stack", "granite", (100 + k, 2 if sd == "S" else 3, "R"), ((1, 0, 0), (0, 1, 0), (0, 0, 1)), "n", (0, 0, 3.5), yard="N", part="granite_stack")
        # No collar (owner, 2026-12-22): a loose ring round the stack leaves an upright joint that the rain on the stack's faces runs straight into. The stack's own
        # stones lap the roof instead: A down the two slopes, B over the cut ends of the ridge saddle. Both stand on the stack alone, S["play"] clear of the roof.
        # In the cut ends, under B's lap, a gutter takes what blows in and empties on the slope under A
        ov = [p for p in self.P if (p.part in roof or p.part == "granite_stack") and hits(p.m.bounding_box(), (x0 - e, y0 - ey - .1, zA - .6, x1 + e, y1 + ey + .1, zC))]; ys = 2.1; nk = 1.05; gx, gw, gd = S["gutter"]
        for p in ov:
            if p.part != "granite_ridge": continue
            v0_ = p.m.volume()
            for u in (x0 - e - .02, x1):                                            # the saddle's overhanging feet are sawn off plumb beside the stack: under them ran a tunnel along the ridge for the rain
                for v_, w_ in ((0, D / 2 - nk), (D / 2 + nk, D)): p.m = p.m - box(u, v_, 0, u + e + .02, w_, 99)
            for u in (x0 - gx - gw, x1 + gx): p.m = p.m - prism_x([(D / 2 - ys - .3, h.z_top(D / 2 - ys - .3) + lift - gd), (D / 2, h.ridge_top - gd), (D / 2 + ys + .3, h.z_top(D / 2 - ys - .3) + lift - gd), (D / 2 + ys + .3, h.ridge_top + 1), (D / 2 - ys - .3, h.ridge_top + 1)], u, u + gw)
            if p.m.volume() < v0_ - 1e-6 and not any(p is q for q in self.cut_on_site): self.cut_on_site.append(p)
        clear = [q for p in ov if p.part != "granite_stack" or p.key[1] in (2, 3) for q in (p.m, p.m.translate((0, 0, S["play"] / 2)), p.m.translate((0, 0, S["play"])))]
        t1, t0, kf = 1.0, .8, .04                                                   # A's lap: thick at the stack, thinner at its foot; a drip kerf under each lap
        A = core(zA, zB); wd = .85; yb_ = D / 2 - ys - .06 - wd      # wd: 10 in of stone past the saddle's end; the rain takes 3.4 in of it in 10,000 years
        for sd in (0, 1):
            m = prism_x([(y0 - ey, h.z_top(y0 - ey) - .1), (y0, h.z_top(y0) - .1), (y0, h.z_top(y0) + t1), (y0 - ey, h.z_top(y0 - ey) + t0)], x0 - e, x1 + e) - prism_x([(y0 - ey + .12, h.z_top(y0 - ey + .12) - 1), (y0 - ey + .12 + kf, h.z_top(y0 - ey + .12 + kf) - 1), (y0 - ey + .12 + kf, h.z_top(y0 - ey + .12 + kf) + S["play"] + kf), (y0 - ey + .12, h.z_top(y0 - ey + .12) + S["play"] + kf)], x0 - e + .3, x1 + e - .3)
            for u, w in ((x0 - e, x0), (x1, x1 + e)): m = m + prism_x([(y0 - .3, h.z_top(y0 - .3) - .1), (D / 2, h.ridge - .1), (D / 2, zB), (yb_, zB), (yb_ - .1, h.z_top(yb_ - .1) + t0)], u, w)      # its cheeks close the flank up to the saddle's end and B
            A = A + (m if sd == 0 else m.mirror((0, 1, 0)).translate((0, D, 0)))
        yb = yb_; low = lambda y: max(h.z_top(y) + lift - .06, zB); B = core(zB, zC); yl = D / 2 - nk - S["play"]
        for xa, xb, w0, w1 in ((x0 - e, x0, -.12, 0), (x1, x1 + e, 0, -.12)):        # the two shoulders, their tops falling 1 1/2 in outward
            m = prism_x([(yb, zB), (yl, zB), (yl, h.ridge_top - .06 - (D / 2 - yl) * h.tan), (D / 2, h.ridge_top - .06), (D - yl, h.ridge_top - .06 - (D / 2 - yl) * h.tan), (D - yl, zB), (D - yb, zB), (D - yb, zC), (yb, zC)], xa, xb); nn = math.hypot(w1 - w0, xb - xa); m = m.trim_by_plane(((w1 - w0) / nn, 0, -(xb - xa) / nn), ((w1 - w0) * xa - (xb - xa) * (zC + w0 - .1)) / nn)
            B = B + m
        for q in clear: A = A - q; B = B - q
        for p in ov:                                                               # A comes down after the saddle: nothing of it under the saddle's end
            if p.part == "granite_ridge": A = A - box(*p.m.bounding_box()[:2], zA - 1, *p.m.bounding_box()[3:5], zB + 1).__xor__(prism_x([(D / 2 - nk - S["play"], 0), (D / 2 + nk + S["play"], 0), (D / 2 + nk + S["play"], 99), (D / 2 - nk - S["play"], 99)], x0 - e - 1, x1 + e + 1)) + core(zA, zB)
        B = B - A; big = lambda m: max(m.decompose(), key=lambda q: q.volume())      # crumbs left by the sawing
        A, B = big(A), big(B); cy = D / 2      # each in two halves, their joints crossed: A's is under B, B's stands over A and the flue
        lay_(A.trim_by_plane((0, -1, 0), -cy)); lay_(A.trim_by_plane((0, 1, 0), cy), 1); k += 1; lay_(B.trim_by_plane((-1, 0, 0), -cx)); lay_(B.trim_by_plane((1, 0, 0), cx), 1); k += 1; lay_(core(zC, top)); k += 1
        for px in (x0 + .1, x1 - .6):
            for py in (y0 + .1, y1 - .6): self.add(box(px, py, top, px + .5, py + .5, top + S["posts"]), "granite_stack", "granite", (101 + k, 0, "R"), ((1, 0, 0), (0, 1, 0), (0, 0, 1)), "n", (0, 0, 3.5), yard="N", part="granite_stack")
        o = S["cap_over"]; self.add(box(x0 - o, y0 - o, top + S["posts"], x1 + o, y1 + o, top + S["posts"] + S["cap"]), "granite_stack", "granite", (102 + k, 0, "R"), ((1, 0, 0), (0, 1, 0), (0, 0, 1)), "n", (0, 0, 3.5), yard="N", part="granite_stack")
        self.stack_top = top


# ---------------------------------------------------------------- order, yards, export
PHASE = {"footing": (.0, .05, .030), "steel": (.045, .185, .045), "wall": (.18, .60, .034), "sandstone_rib": (.585, .69, .036), "roof": (.675, .92, .034), "granite_ridge": (.915, .95, .035), "granite_stack": (.95, .965, .04), "granite_sill": (.945, .985, .030)}   # start, end, flight time of one piece
GROUP = dict.fromkeys(("sandstone_wall", "granite_wall", "granite_pier", "granite_head", "granite_baffle", "granite_tie"), "wall") | dict.fromkeys(("sandstone_plank", "granite_plank", "granite_key", "granite_strut", "granite_strip", "granite_roof", "granite_eave", "granite_verge"), "roof")
# within one course: sandstone, pier blocks, granite bars and flat arches, baffles, then the ties (and the boards) before the next course of sandstone traps them.
# A roof bar follows the plank that holds its struts, 14 courses up; its struts just before it
STEP = {"granite_key": .3, "granite_pier": .2, "granite_wall": .5, "granite_head": .5, "granite_baffle": .7, "granite_tie": .8, "granite_strut": 14.4, "granite_strip": 14.45, "granite_roof": 14.5, "granite_eave": 14.5, "granite_verge": 14.5}
KINDS = ("steel", "granite_stack", "granite_ridge", "granite_sill", "granite_head", "granite_baffle", "granite_tie", "granite_strut", "granite_strip", "granite_key", "granite_eave", "granite_verge", "granite_roof", "granite_plank", "sandstone_plank", "granite_wall", "granite_pier", "sandstone_wall", "sandstone_rib", "footing")


def schedule(P):
    """Start time and flight time of every piece, 0..1 over the whole build."""
    c = np.array([np.add(p.m.bounding_box()[:3], p.m.bounding_box()[3:]) / 2 for p in P]); t0, dur = np.zeros(len(P)), np.zeros(len(P)); H = House(); around = np.arctan2((c[:, 1] - H.D / 2) / (H.D / 2 + 4), (c[:, 0] - H.L / 2) / 60)
    for g, (a, b, d) in PHASE.items():
        I = [i for i, p in enumerate(P) if GROUP.get(p.kind, p.kind) == g]
        if g == "wall": key = lambda i: (P[i].key[0] + STEP.get(P[i].kind, 0), around[i])
        elif g == "roof": key = lambda i: (P[i].key[0] + STEP.get(P[i].kind, 0), P[i].key[1])          # planks west to east; bars from the right, so each lip comes down on its neighbour
        elif g == "steel": key = lambda i: (P[i].key[0], P[i].key[1], P[i].key[2])
        elif g == "footing": key = lambda i: (P[i].key[0], around[i])
        else: key = lambda i: (P[i].key[0], c[i, 0])
        I.sort(key=key); dur[I] = d; t0[I] = np.linspace(a, b - d, len(I))
    return t0, dur, c


def quat(R):
    w = math.sqrt(max(0, 1 + R[0, 0] + R[1, 1] + R[2, 2])) / 2
    if w > 1e-3: return np.array([(R[2, 1] - R[1, 2]) / (4 * w), (R[0, 2] - R[2, 0]) / (4 * w), (R[1, 0] - R[0, 1]) / (4 * w), w])
    v, U = np.linalg.eigh((R + R.T) / 2); a = U[:, np.argmax(v)]; return np.r_[a, 0]


def lay(P, t0, c, ground):
    """Stacks in the yards: the piece needed first is on top. Returns pile centres and rotations (final -> pile)."""
    pos = np.zeros((len(P), 3)); Rs = np.zeros((len(P), 3, 3)); ext = np.zeros((len(P), 3)); mid = np.zeros((len(P), 3)); V = [np.asarray(p.m.to_mesh().vert_properties)[:, :3] for p in P]
    for i, p in enumerate(P):
        A = dict(zip("usn", (np.array(a, float) for a in p.axes))); sg = -1 if p.lie[0] == "-" else 1; up = p.lie[-1]; z = A[up] * sg; x = A["u"]; y = np.cross(z, x); R = np.array([x, y, z]); Rs[i] = R; q = (V[i] - c[i]) @ R.T; ext[i] = np.ptp(q, 0); mid[i] = (q.min(0) + q.max(0)) / 2
    tall = {"granite_stack": 6, "granite_tie": 2.5, "granite_strut": 5, "granite_strip": 2.5, "granite_key": 5, "sandstone_wall": 12.4, "granite_wall": 11, "granite_pier": 12.4, "granite_roof": 11.5, "granite_eave": 9, "granite_verge": 9, "sandstone_plank": 11, "granite_plank": 9, "sandstone_rib": 7, "steel": 5, "footing": 8.2, "granite_ridge": 6, "granite_sill": 5, "granite_head": 9, "granite_baffle": 2.5}
    Y = {k: [[r, r[0], r[1], 0] for r in v] for k, v in YARDS.items()}; full = 0
    def cell(yard, w, d):
        for s in Y[yard]:
            r, x, y, dep = s
            if x + w > r[2]: x, y, dep = r[0], y + dep, 0
            if y + max(d, dep) > r[3]: continue
            s[1:] = [x + w, y, max(dep, d)]; return x + w / 2, y + d / 2
        return None
    bucket = lambda i, big: (-int(3.99 * min(ext[i, 0] / big, 1)), -round(ext[i, 1] * 1.5))          # like sizes together, so nothing big stands on something small
    for yard in "NWE":
        for kind in KINDS:
            I = [i for i, p in enumerate(P) if p.kind == kind and (p.yard or ("N" if kind in ("granite_ridge", "granite_sill", "granite_baffle") else "W" if c[i, 0] < 56 else "E")) == yard]
            if kind == "steel": big = 1; I.sort(key=lambda i: (-round(ext[i, 0] / 3), -t0[i]))
            else: big = np.percentile(ext[I, 0], 90) if I else 0; I.sort(key=lambda i: (bucket(i, big), -t0[i]))          # short closers go in their own stacks
            for s in Y[yard]: s[1], s[2], s[3] = s[0][0], s[2] + s[3] + (1.5 if s[3] else 0), 0
            at = None; stack = []
            def flush():
                nonlocal full
                if not stack: return
                w, d = max(ext[j, 0] for j in stack) + .9, max(ext[j, 1] for j in stack) + (.5 if kind == "steel" else .8); o = cell(yard, w, d)
                if o is None: full += len(stack); o = (YARDS[yard][0][0] + 5, YARDS[yard][0][1] + 5)
                z = ground(*o) + .25
                for n, j in enumerate(stack): rng = (hash((j * 7919) % 1009) % 100 / 100 - .5) * .18; target = np.array([o[0] + rng, o[1] + rng * .6, z + ext[j, 2] / 2]); pos[j] = target - mid[j]; z += ext[j, 2] + .06
                stack.clear()
            for i in I:
                hgt = sum(ext[j, 2] + .06 for j in stack)
                if stack and (hgt + ext[i, 2] > tall[kind] or (kind != "steel" and bucket(i, big) != bucket(stack[0], big))): flush()
                stack.append(i)
            flush()
    return pos, Rs, full, V


def write_exr(path, a):
    """Uncompressed 32-bit float RGBA."""
    h, w, _ = a.shape; S = lambda t: t.encode() + b"\0"; ch = b"".join(S(c) + struct.pack("<iB3xii", 2, 0, 1, 1) for c in "ABGR") + b"\0"; at = lambda n, t, d: S(n) + S(t) + struct.pack("<i", len(d)) + d; bx = struct.pack("<4i", 0, 0, w - 1, h - 1)
    hd = struct.pack("<ii", 20000630, 2) + at("channels", "chlist", ch) + at("compression", "compression", b"\0") + at("dataWindow", "box2i", bx) + at("displayWindow", "box2i", bx) + at("lineOrder", "lineOrder", b"\0") + at("pixelAspectRatio", "float", struct.pack("<f", 1)) + at("screenWindowCenter", "v2f", struct.pack("<ff", 0, 0)) + at("screenWindowWidth", "float", struct.pack("<f", 1)) + b"\0"
    row = 8 + w * 16; off = len(hd) + 8 * h
    with open(path, "wb") as f: f.write(hd); f.write(struct.pack(f"<{h}Q", *[off + i * row for i in range(h)])); [f.write(struct.pack("<ii", i, w * 16) + a[i, :, ::-1].T.astype("<f4").tobytes()) for i in range(h)]


def ground_height():
    f = ROOT / "out/landscape/terrain_near.glb"
    if not f.exists(): return lambda x, y: -1.6
    from scipy.spatial import cKDTree
    b = f.read_bytes(); n = struct.unpack("<I", b[12:16])[0]; j = json.loads(b[20:20 + n]); B = b[28 + n:]; V = []
    for m in j["meshes"]:
        for p in m["primitives"]: a = j["accessors"][p["attributes"]["POSITION"]]; v = j["bufferViews"][a["bufferView"]]; q = np.frombuffer(B, "<f4", a["count"] * 3, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, 3) / .3048; V.append(np.c_[q[:, 0], -q[:, 2], q[:, 1]])
    V = np.vstack(V); T = cKDTree(V[:, :2]); return lambda x, y: float(V[T.query((x, y), 6)[1], 2].max())


def rock(h):
    """The hole the house stands in: bedrock bench with the basement and the pier trenches cut out."""
    m = box(-17, -28, -24, h.L + 17, h.D + 25, -2.0) - box(-5, -5, -18, h.L + 5, h.D + 5, 5)
    A = h.areaway; m -= union([box(*A["landing"][:2], -16.0, *A["landing"][2:], 5), box(*A["stair"]["rect"][:2], -16.0, A["stair"]["rect"][2], A["outline"][3], 5)] + [box(*w["box"][:2], -16.0, *w["box"][2:], 5) for w in A["walls"].values()])   # the areaway
    for x0, y0, x1, y1 in pier_footings(h): m -= box(x0 / 12 - .3, y0 / 12 - .3, -69 / 12, x1 / 12 + .3, y1 / 12 + .3, 5)
    return m


def flat(m):
    """Triangles with hard edges: vertices split by face normal."""
    q = m.to_mesh(); v = np.asarray(q.vert_properties)[:, :3].astype(float); f = np.asarray(q.tri_verts).astype(int); n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); a = np.linalg.norm(n, axis=1); ok = a > 1e-9; f, n = f[ok], n[ok] / a[ok, None]
    k = np.c_[f.reshape(-1), np.repeat((n * 500).round().astype(int), 3, 0)]; _, first, inv = np.unique(k, axis=0, return_index=True, return_inverse=True); return v[k[first, 0]], np.repeat(n, 3, 0)[first], inv.reshape(-1, 3)


def shades(P, c):
    """Same granite shade as the finished house: match each block to the nearest stone in the baked model. The interlocked
    stones of the all-stone roof are joined there (75 lumps for 2,064 roof stones: patches of one colour, 2026-12-22), so then each keeps its own random shade."""
    f = ROOT / "out/lightmaps/house_lm.glb"; rng = np.random.default_rng(5); r = rng.choice(4, len(P), p=[.38, .24, .14, .24])
    if not f.exists(): return r
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components; from scipy.spatial import cKDTree
    b = f.read_bytes(); n = struct.unpack("<I", b[12:16])[0]; j = json.loads(b[20:20 + n]); B = b[28 + n:]; C, K = {"granite": [], "granite_roof": []}, {"granite": [], "granite_roof": []}
    def acc(i): a = j["accessors"][i]; v = j["bufferViews"][a["bufferView"]]; k = {"SCALAR": 1, "VEC3": 3}[a["type"]]; return np.frombuffer(B, {5126: "<f4", 5125: "<u4", 5123: "<u2"}[a["componentType"]], a["count"] * k, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, k)
    for m in j["meshes"]:
        for p in m["primitives"]:
            s = j["materials"][p["material"]]["name"][2:]; base = s[:-2]
            if base not in C or s[-2] != "_": continue
            q = acc(p["attributes"]["POSITION"]) / .3048; q = np.c_[q[:, 0], -q[:, 2], q[:, 1]]; t = acc(p["indices"]).astype(int).reshape(-1, 3); _, w = np.unique((q * 100).round().astype(int), axis=0, return_inverse=True); w = w.ravel(); e = w[t]; k = w.max() + 1
            _, lab = connected_components(coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 2]])), shape=(k, k)), directed=False); L = lab[w]; lo = np.full((L.max() + 1, 3), 1e9); hi = -lo; np.minimum.at(lo, L, q); np.maximum.at(hi, L, q); ok = lo[:, 0] < 1e8; C[base].append(((lo + hi) / 2)[ok]); K[base].append(np.full(ok.sum(), "abcd".index(s[-1])))
    for base in C:
        I = [i for i, p in enumerate(P) if p.mat == base]
        if I and sum(map(len, C[base])) > len(I) / 2: r[I] = np.concatenate(K[base])[cKDTree(np.vstack(C[base])).query(c[I])[1]]
    return r


def sawn_sandstone(n=1024):
    """Plain sawn sandstone, tileable: grain, faint bedding, a few iron stains. The finished-wall photo has joints in it, so it can't be used on single blocks."""
    from PIL import Image; from scipy.ndimage import gaussian_filter
    rng = np.random.default_rng(3); g = lambda sy, sx: (lambda a: (a - a.mean()) / a.std())(gaussian_filter(rng.normal(size=(n, n)), (sy, sx), mode="wrap")); grain, mid, bed, cloud, iron = g(.8, .8), g(5, 8), g(7, 90), g(70, 80), g(40, 55)
    v = 1 + .08 * grain + .03 * mid + .012 * bed + .045 * cloud; w = np.clip(iron - 1.6, 0, 1)[..., None] * .25; rgb = np.array([.69, .59, .455]) * v[..., None]; rgb = rgb * (1 - w) + rgb * np.array([.92, .72, .52]) * w
    h = .9 * grain + .5 * mid + .1 * bed; dx, dy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * .09, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * .09; N = np.dstack([-dx, dy, np.ones_like(h)]); N /= np.linalg.norm(N, axis=2, keepdims=True)
    from .photo_textures import pale; rgb = pale(rgb)
    Image.fromarray((np.clip(rgb, 0, 1) * 255).astype("u1")).save(OUT / "P_sawn.jpg", quality=93); Image.fromarray(((N * .5 + .5) * 255).astype("u1")).save(OUT / "P_sawn_n.png"); Image.fromarray((np.clip(.86 + .05 * grain, 0, 1) * 255).astype("u1")).save(OUT / "P_sawn_r.jpg", quality=93)


HEAD = dict(marks="marks.exr", one_granite="granite_even")      # one_granite: every granite that shows takes this photo, the roof untinted (owner, 2026-12-25)


def marks(P):
    """marks.exr: rejects.MARKS texels a piece, COLS pieces to a row, as data.exr is laid out: tone and marks (rejects.texels) of the roof's stones, metres,
    x east, y north, z up. The rest have tone 1 1 1, w 0: they keep their slot's photo."""
    D = np.zeros((math.ceil(len(P) / COLS), COLS * rejects.MARKS, 4), "f4"); D[:, 0::rejects.MARKS, :3] = 1
    for i, A in rejects.roof_v2(P).items(): rejects.texels(D, i // COLS, i % COLS * rejects.MARKS, A)
    return D


def main():
    sys.path.insert(0, str(ROOT / "landscape")); import glb
    h = House(); s = Shell(h); P = s.P; t0, dur, c = schedule(P); pos, Rs, full, V = lay(P, t0, c, ground_height()); sh = shades(P, c); OUT.mkdir(parents=True, exist_ok=True); N = len(P); M = {}; M2 = np.diag([1., -1., 1.])
    D = np.zeros((math.ceil(N / COLS), COLS * 4, 4), "f4")
    for i, p in enumerate(P):
        v, n, f = flat(p.m); slot = p.mat + ("_" + "abcd"[sh[i]] if p.mat in ("granite", "granite_roof") else ""); M.setdefault(f"P_{slot}", glb.Mesh()).add(f"V_{slot}", v, n, np.tile((i % COLS, i // COLS + 2), (len(v), 1)), (1, 1, 1, 1), f)
        R = M2 @ Rs[i] @ M2; far = np.linalg.norm(pos[i] - c[i]); g = lambda q: np.array(q, float) * (1, -1, 1) * .3048; r, k = i // COLS, i % COLS * 4
        D[r, k] = (*g(c[i]), t0[i]); D[r, k + 1] = (*g(pos[i]), dur[i]); D[r, k + 2] = quat(R); D[r, k + 3] = (*g(p.slide), (6 + .10 * far) * .3048)
    tri = glb.write(OUT / "pieces.glb", M, .3048); v, n, f = flat(rock(h)); a = abs(n); uv = np.where((a[:, 2] > .5)[:, None], v[:, :2], np.where((a[:, 0] > .5)[:, None], v[:, 1:], v[:, ::2])); glb.write(OUT / "rock.glb", {"P_rock": glb.Mesh().add("V_rock", v, n, uv * .3048, (1, 1, 1, 1), f)}, .3048); sawn_sandstone(); write_exr(OUT / "data.exr", D)
    C = Counter(p.kind for p in P); vol = Counter()
    for p in P: vol[p.mat] += p.m.volume()
    write_exr(OUT / "marks.exr", marks(P))
    json.dump(dict(**HEAD, source=fingerprint(), source_files=list(SOURCES), count=N, cols=COLS, rows=D.shape[0], kinds=C, types=len({p.code for p in P if p.code}), stacked_perpends=s.stacked, volume_cf={k: round(v) for k, v in vol.items()}, yards=YARDS, phases=PHASE), open(OUT / "pieces.json", "w"), indent=1); np.savez(OUT / "check.npz", pos=pos, c=c, R=Rs, t0=t0, dur=dur); print(N, "pieces", tri, "triangles", dict(C), "no room for", full); return P, pos, Rs, c, t0


if __name__ == "__main__":
    if "--if-stale" in sys.argv and not stale(): print("pieces up to date"); sys.exit()
    main()
