"""Every stone and steel piece of the shell as its own solid, with the order it is set in and where it waits before that.

  uv run python -m rockhouse.pieces      -> out/pieces/{pieces.glb, data.exr, pieces.json}

Granite wall and roof blocks come from stone.block(), the same solid as the shop drawings: laps, gutters and dovetail keys
included. Sandstone is cut into courses with a pocket for every key. Order follows the setting notes on sheet A-502: one
sandstone course, then the granite course it carries, all round; the roof from both eaves up to the ridge.
World axes are the model's: feet, x east, y north, z up. data.exr holds four texels per piece in Unreal axes and metres."""
import json
import math
import struct
import sys
import itertools
from collections import Counter, defaultdict
import numpy as np
from manifold3d import CrossSection, Manifold, OpType
from .model import House, ROOT
from .scene import Scene, box, prism_x, union
from .stone import Joint, _ccw, _key, block, key_pos, profile

OUT = ROOT / "out" / "pieces"; COLS = 128
# Laydown areas: flat ground either side of the house, the front approach left clear (x0, y0, x1, y1)
YARDS = {"W": [(-130, -100, -22, 160)], "E": [(134, -100, 242, 160)], "N": [(68, 72, 150, 140)]}


class Piece:
    """m: solid in its final place. axes: final directions of the piece's length, height and depth. lie: which of them points up in the pile."""
    __slots__ = ("m", "kind", "mat", "key", "axes", "lie", "slide", "yard")
    def __init__(s, m, kind, mat, key, axes, lie, slide, yard=None): s.m, s.kind, s.mat, s.key, s.axes, s.lie, s.slide, s.yard = m, kind, mat, key, axes, lie, slide, yard


def place(m, u, s, n, o):
    """Local block (inches: u along, s up, n inward) -> world feet."""
    return m.transform(np.c_[np.array(u, float) / 12, np.array(s, float) / 12, np.array(n, float) / 12, np.array(o, float)])


def hits(a, b): return all(a[i] < b[i + 3] - 1e-6 and b[i] < a[i + 3] - 1e-6 for i in range(3))


def solids(m, least=.04):
    """Cutting at a window can split a block; keep the parts big enough to handle."""
    return [] if m.is_empty() else [c for c in m.decompose() if c.volume() > least]


class Runs:
    """Blocks of one joint type along a course. The ends of a run are plain, so no gutter or lap is left open to the weather; a closer under a foot long is made part of its neighbour."""
    def __init__(s, J): s.J, s.memo = J, {}; s.rear = J.slope * (J.lip + J.gap) + J.lap + J.gap
    def one(s, width, ul, ur):
        k = (round(width, 3), ul and round(ul, 3), ur and round(ur, 3))
        if k not in s.memo:
            J = s.J; m = block(J, width, left=ul is None, right=ur is None); K = union([_key(J, cu, s.rear, grow=.25, up=J.course) for cu in key_pos(J, width)])
            if ul: c = Manifold.cube((400, 400, 400)).translate((ul, -200, -200)); m, K = m ^ c, K ^ c
            s.memo[k] = m, K
        return s.memo[k]
    def lay(s, a0, a1, shift, anchor=None):
        """(start in feet, block, keyway) for a run from a0 to a1; `shift` moves the bond back by that much. With an anchor, a
        joint of the unshifted course falls on it (kit rule: runs are laid out from the middle of their bay, so openings on
        the half-block grid cut whole or half blocks only)."""
        w = s.J.width / 12; a = a0 - shift if anchor is None else anchor - math.ceil((anchor - a0) / w) * w - shift
        while a > a0 + .01: a -= w
        if a + w - a0 < 1 and a1 - a0 > w + 1: a -= w                          # no sliver at the start either: a long first block, cut back
        first = True
        while a < a1 - .05:
            rest = a1 - a; last = rest < w + 1; width = (rest if last else 2 * w if first and a + w - a0 < 1 else w) * 12
            yield a, *s.one(width, (a0 - a) * 12 if a < a0 + .01 else None, width if last else None); a += width / 12; first = False


class Shell:
    def __init__(self, h):
        self.h = h; self.sc = Scene(h); self.P = []; self.JW, self.JR = Joint(h, "wall"), Joint(h, "roof"); self.keys_w = {}; self.keys_r = {}
        self.cut = [(c.bounding_box(), c) for c in self.sc.cuts.decompose()]; self.jambs = [(b, box(*b)) for bb, _ in self.cut for b in [(bb[0] - .15, -self.h.ts, bb[2] - .15, bb[3] + .15, self.h.D + self.h.ts, bb[5] + .15)]]; self.footings(); self.steel(); self.granite(); self.sandstone(); self.ribs(); self.roof(); self.planks(); self.trim(); self.resolve()

    def add(self, m, *a, **k):
        for c in solids(m): self.P.append(Piece(c, *a, **k))

    def stop(self, m):
        """Keys and laps that reach into the sandstone end 2 in short of an opening, so the door and window reveals are plain stone."""
        for bb, c in self.jambs:
            if not m.is_empty() and hits(m.bounding_box(), bb): m = m - c
        return m

    def fit(self, m):
        """Cut to the openings and the roof underside."""
        b = m.bounding_box()
        for bb, c in self.cut:
            if hits(b, bb): m = m - c
        return m ^ self.sc.under if b[5] > self.h.z_plank(min(b[1], self.h.D - b[4])) - .01 else m

    def resolve(self):
        """Where two pieces still share space (sills, ridge, corners), notch the one set first around the one that must keep its shape."""
        rank = {"steel": 0, "granite_sill": 1, "granite_ridge": 2, "granite_eave": 3, "granite_roof": 4, "granite_wall": 5, "granite_pier": 6, "granite_verge": 7}; B = [p.m.bounding_box() for p in self.P]; cell = defaultdict(list)
        for i, b in enumerate(B):
            for k in itertools.product(*[range(int(b[a] // 5), int(b[a + 3] // 5) + 1) for a in range(3)]): cell[k].append(i)
        order = lambda i: (rank.get(self.P[i].kind, 9), i); cut = defaultdict(list)
        for a, b in {(a, b) for L in cell.values() for a, b in itertools.combinations(L, 2) if hits(B[a], B[b])}:
            if (self.P[a].m ^ self.P[b].m).volume() > .001: hi, lo = sorted((a, b), key=order); cut[lo].append(hi)
        for lo, his in sorted(cut.items(), key=lambda t: order(t[0])):
            p = self.P[lo]; b = B[lo]; m = p.m - union([self.P[q].m for q in his]); big = solids(m, .08); p.m = union(big) if big else None
        self.P = [p for p in self.P if p.m is not None]

    # ---- walls
    def faces(self):
        h = self.h; t, s, L, D = h.tw, h.ts, h.L, h.D
        return [("S", (1, 0, 0), (0, 1, 0), (0, -t), -t, L + t), ("N", (1, 0, 0), (0, -1, 0), (0, D + t), -t, L + t), ("W", (0, 1, 0), (1, 0, 0), (-t, 0), -s, D + s), ("E", (0, 1, 0), (-1, 0, 0), (L + t, 0), -s, D + s)]

    def granite(self):
        h, J = self.h, self.JW; g0 = h.wall_z0; R = Runs(J); w, c = J.width / 12, J.course / 12
        for f, u, n, (fx, fy), A0, A1 in self.faces():
            top = h.z_plank(h.D / 2) if f in "WE" else h.z_plank(-h.ts); k = 0; run = 0 if u[0] else 1
            segs = [(max(x0, A0), min(x1, A1), m) for x0, x1, m in h.bays_x] if f in "SN" else [(A0, A1, h.D / 2)]
            while g0 + k * c < top:
                for a, B, K in (q for a0, a1, m in segs for q in R.lay(a0, a1, w / 2 if k % 2 else 0, m)):
                    o = [fx, fy, g0 + k * c]; o[run] += a; m = self.stop(self.fit(place(B, u, (0, 0, 1), n, o)))
                    if not m.is_empty() and m.volume() > .04: self.add(m, "granite_wall", "granite", (k, 1, f), (u, (0, 0, 1), n), "n", (0, 0, 2.8)); self.keys_w.setdefault((f, k), []).append(self.stop(place(K, u, (0, 0, 1), n, o)))
                k += 1
        for g, side, x0, x1, yi, yo in h.piers:
            a, b = sorted((yi, yo)); gap, bed = .01, .004                       # the pier stones bear on each other: no daylight through a joint
            xs = [x0, x1] if x1 - x0 <= 3.01 else [x0, (x0 + x1) / 2, x1]       # wide end piers: two stones side by side (reject-block size)
            for k in range(int((34 - g0) / c) + 1):
                y = a - (1.75 if k % 2 else 0)
                while y < b - .01:
                    y0, y1 = max(y, a), min(y + 3.5, b) - gap
                    for u0, u1 in zip(xs, xs[1:]):
                        if y1 - y0 > .05: self.add(box(u0, y0, g0 + k * c, u1 - (gap if u1 < x1 else 0), y1, g0 + (k + 1) * c - bed) ^ self.sc.under, "granite_pier", "granite", (k, 1, side), ((1, 0, 0), (0, 0, 1), (0, 1, 0)), "s", (0, 0, 2.8))
                    y += 3.5

    def sandstone(self):
        """Backing courses. Beds sit at the tops of the keys, so each course can be set before the granite that hooks into it."""
        h, J = self.h, self.JW; c, w = J.course / 12, J.width / 12; rear = J.slope * (J.lip + J.gap) + J.lap + J.gap; g0 = h.wall_z0 + (rear + 1 + J.key_h - J.course) / 12; zb = h.lv["basement"] - 2; k0 = math.floor((zb - g0) / c); gap = .02
        s, D, L = h.ts - .5 / 12, h.D, h.L; c0, c1 = h.p["plan"]["wing"], h.hall_x[1]; cw = h.p["plan"]["cross_wall"]
        runs = [("S", 0, -s, L + s, -s, 0), ("N", 0, -s, L + s, D, D + s), ("W", 1, 0, D, -s, 0), ("E", 1, 0, D, L, L + s), ("CW", 1, 0, D, c0, c0 + cw), ("CE", 1, 0, D, c1, c1 + cw)]
        for f, run, a0, a1, d0, d1 in runs:
            top = h.z_plank(D / 2) if run else h.z_plank(0); k = k0
            anchors = [(x0, x1, m) for x0, x1, m in h.bays_x] if not run else [(-1e9, 1e9, D / 2)]
            while g0 + k * c < top:
                z0, z1 = max(g0 + k * c, zb), g0 + (k + 1) * c - gap; keys = union(self.keys_w.get((f, k), []) + self.keys_w.get((f, k - 1), []))
                for b0, b1, m in anchors:
                  lo, hi = max(a0, b0), min(a1, b1); a = m - math.ceil((m - lo) / w) * w - (0 if k % 2 else w / 2)
                  while a > lo + .01: a -= w
                  while a < hi - .02:
                    u0, u1 = max(a, lo), min(a + w, hi) - gap
                    if hi - (a + w) < .9 and a + w < hi: u1 = hi - gap; a += w      # no sandstone sliver at a run end
                    if u1 - u0 > .1:
                        m = self.fit(box(u0, d0, z0, u1, d1, z1) if not run else box(d0, u0, z0, d1, u1, z1))
                        if not keys.is_empty(): m = m - keys
                        for bb, q in self.chase:
                            if hits(m.bounding_box(), bb): m = m - q
                        self.add(m, "sandstone_wall", "sandstone", (k, 0, f), ((1, 0, 0), (0, 0, 1), (0, 1, 0)) if not run else ((0, 1, 0), (0, 0, 1), (1, 0, 0)), "s", (0, 0, 2.8))
                    a += w
                k += 1

    def footings(self):
        h = self.h; z0, z1 = -18, -16.02; g = .03
        D, L = h.D, h.L
        def strip(x0, y0, x1, y1, a, b, kind="footing"):
            along_x = x1 - x0 > y1 - y0; lo, hi = (x0, x1) if along_x else (y0, y1); n = max(1, round((hi - lo) / 3)); st = (hi - lo) / n
            c0, c1 = (y0, y1) if along_x else (x0, x1); rows = max(1, math.ceil((c1 - c0) / 3.0 - .01)); cw = (c1 - c0) / rows
            for j in range(rows):
                for i in range(n):
                    q0, q1 = lo + i * st, lo + (i + 1) * st - g; r0, r1 = c0 + j * cw, c0 + (j + 1) * cw - (g if j < rows - 1 else 0)
                    self.add(box(q0, r0, a, q1, r1, b) if along_x else box(r0, q0, a, r1, q1, b), kind, "granite_smooth", (a, 0, "F"), ((1, 0, 0), (0, 0, 1), (0, 1, 0)) if along_x else ((0, 1, 0), (0, 0, 1), (1, 0, 0)), "s", (0, 0, 2.5))
        strip(-3.75, -3.75, L + 3.75, 1.25, z0, z1); strip(-3.75, D - 1.25, L + 3.75, D + 3.75, z0, z1)
        W = h.p["plan"]["wing"]; xa, xb = h.hall_x
        for a, b in ((-3.75, 1.25), (W - 1.5, W + 3.5), (xb - 1.5, xb + 3.5), (L - 1.25, L + 3.75)): strip(a, 1.25, b, D - 1.25 - g, z0, z1)
        for q in h.piers: y0, y1 = sorted((q[4], q[5])); strip(q[2] - 1, y0 - (1 if q[1] == "S" else 0), q[3] + 1, y1 + (1 if q[1] == "N" else 0), -4.5, -2.52)
        for x in h.frames: strip(x - 1.5, D / 2 - 1.5, x + 1.5, D / 2 + 1.5, z0, z1)               # pads under the mid-depth posts

    # ---- steel
    def beam(self, a, b, sec, key, up=(0, 0, 1), slide=(0, 0, 4)):
        """Welded I section from a to b (feet, centre line); `up` is the web direction."""
        s = self.h.p["steel_sections"][sec]; d, bf, tf, tw = (s[q] / 304.8 for q in ("d", "b", "tf", "tw")); a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b - a); x = (b - a) / L; up = np.array(up, float); up -= x * (up @ x); up /= np.linalg.norm(up); y = np.cross(up, x)
        m = union([Manifold.cube((L, bf, tf)).translate((0, -bf / 2, d / 2 - tf)), Manifold.cube((L, bf, tf)).translate((0, -bf / 2, -d / 2)), Manifold.cube((L, tw, d - tf)).translate((0, -tw / 2, -d / 2 + tf / 2))])
        self.add(m.transform(np.c_[x, y, up, a]), "steel", "stainless", key, (tuple(x), tuple(up), tuple(y)), "s", slide, yard="N"); return x

    def steel(self):
        h = self.h; S = h.p["steel_sections"]; hall = h.hall_lines; off = lambda q: S[q]["d"] / 304.8 / 2; cs = math.cos(h.pitch); self.chase = []
        for i, g in enumerate(h.frames):
            R = "R2" if g in hall else "R1"; rd = off(R) + .04
            for side in (0, 1):
                Y = (lambda v: v) if not side else (lambda v: h.D - v); sg = -1 if side else 1; yc = -1.29
                z = lambda v: h.z_plank(v) - rd / cs; self.beam((g, Y(yc), -16), (g, Y(yc), z(yc) - .9), "C1", (0, i, side), up=(0, 1, 0), slide=(0, 0, 6)); self.beam((g, Y(yc - .6), z(yc - .6)), (g, Y(h.D / 2 - .03), z(h.D / 2 - .03)), R, (2, i, side), slide=(0, 0, 5))
                y0, y1 = sorted((Y(-2.05), Y(.2))); c = box(g - .46, y0, -17, g + .46, y1, 60); self.chase.append((c.bounding_box(), c))
            D, B = h.D, h.lv["basement"]
            if g in hall: self.beam((g, -.9, h.lv["attic"] - .9), (g, D + .9, h.lv["attic"] - .9), "T1", (1, i, 3))
            else:                                                                 # wings: second and attic floors on B1, posts at mid-depth in the suite party wall
                self.beam((g, -.9, 12.75), (g, D + .9, 12.75), "B1", (1, i, 1)); self.beam((g, -.9, h.lv["attic"] - 1.25), (g, D + .9, h.lv["attic"] - 1.25), "B1", (1, i, 3))
                for z0_, z1_ in ((0, 12.3), (14, h.lv["attic"] - 1.7)): self.beam((g, D / 2, z0_), (g, D / 2, z1_), "C1", (1, i, 4), up=(0, 1, 0), slide=(0, 0, 6))
            self.beam((g, -.9, -1.15), (g, D + .9, -1.15), "B2", (1, i, 0)); self.beam((g, D / 2, B), (g, D / 2, -1.6), "C1", (1, i, 5), up=(0, 1, 0), slide=(0, 0, 6))
            for dx in (-.2, .2): self.add(Manifold.cylinder(h.D + 1.6, S["TR"]["bar_d"] / 609.6, quality=12).transform(np.array([[1, 0, 0, g + dx], [0, 0, 1, -.8], [0, 1, 0, h.p["steel_tie_z"]]], float)), "steel", "stainless", (3, i, 0), ((0, 1, 0), (0, 0, 1), (1, 0, 0)), "s", (0, 0, 4), yard="N")
        a, b = h.hall_x; f = h.fin; D = h.D; by = (D / 2 - 2.75, D / 2 + 2.75); gx = (a + f + 6, b - f - 6); tip = D / 2 + h.GALLERY_TIP
        for j, y in enumerate(by): self.beam((a - .6, y, 12.75), (b + .6, y, 12.75), "G1", (1, 90, j))                  # bridge girders, wall to wall across the hall
        for j, x in enumerate(gx): self.beam((x, -.9, 12.75), (x, tip, 12.75), "G1", (1, 91, j))                         # gallery edge girders, south wall to the bridge
        for y in by:
            for x in (a - .65, b - .05): c = box(x, y - .4, 11.8, x + .7, y + .4, 13.7); self.chase.append((c.bounding_box(), c))

    # ---- roof
    def to_roof(self, side):
        """(n, s) in feet -> (y, z): n inward from the weather face, s up the slope from the wing eave line."""
        h = self.h; cs, sn = math.cos(h.pitch), math.sin(h.pitch); z0 = h.z_top(-12.5)
        def W(n, s): y = -12.5 + s * cs + n * sn; return (y if side == "S" else h.D - y, z0 + s * sn - n * cs)
        d = 1 if side == "S" else -1; return W, (0, d * cs, sn), (0, d * sn, -cs)

    def cells(self): return [(a, b, side, ys if side == "S" else self.h.D - yn) for a, b, ys, yn in self.h.roof_zones for side in "SN"]

    def half(self, side): m = self.h.D / 2; e = self.h.D + 60; return prism_x([(-60, -40), (m, -40), (m, 120), (-60, 120)] if side == "S" else [(m, -40), (e, -40), (e, 120), (m, 120)], -20, self.h.L + 30)

    def roof(self):
        h, J = self.h, self.JR; R = Runs(J); w, c, gap, T = J.width / 12, J.course / 12, J.gap / 12, J.t / 12; cs = math.cos(h.pitch); top = (h.D / 2 + 12.5) / cs; p = [(n / 12, q / 12) for n, q in profile(J)]
        for side in "SN":
            W, s_, n_ = self.to_roof(side); H = self.half(side); Z = [(a, b, (e + 12.5) / cs) for a, b, sd, e in self.cells() if sd == side]; first = [math.ceil((e - .06) / c) for *_, e in Z]; up = tuple(3.2 * v for v in s_); ax = ((1, 0, 0), s_, n_)
            for k in range(-6, int(top / c) + 1):
                open_ = [(a, b) for (a, b, e), f in zip(Z, first) if k > f or (k == f and abs(k * c - e) > 9)]
                run = []
                for a, b in sorted((a, b) for (a, b, e), f in zip(Z, first) if k > f): run = run[:-1] + [(run[-1][0], b)] if run and abs(run[-1][1] - a) < .01 else run + [(a, b)]
                for lo, hi in run:
                    for x, B, K in R.lay(lo, hi, w / 2 if k % 2 else 0, h.L / 2):
                        y, z = W(0, k * c); m = place(B, (1, 0, 0), s_, n_, (x, y, z))
                        if (k + 2.6) * c > top: m = m ^ H
                        if not m.is_empty() and m.volume() > .05: self.add(m, "granite_roof", "granite_roof", (k, 1, side), ax, "n", up); self.keys_r.setdefault((side, k), []).append(place(K, (1, 0, 0), s_, n_, (x, y, z)))
            for (a, b, e), f in zip(Z, first):                                  # R2 eave blocks: the first course with a solid nose, and the leg that covers the plank ends
                s0 = f * c; x = a
                while x < b - .05:
                    x1 = min(x + w, b) - gap; nose = prism_x([W(0, e), W(T, e), W(T, s0 + 1.5), W(0, s0 + 1.5)], x, x1) + prism_x([W(1.1, s0), W(T, s0), W(T, s0 + 27.3 / 12), W(1.1, s0 + 27.3 / 12)], x, x1) + prism_x([W(n, s0 + q) for n, q in p], x, x1) + prism_x([W(T - .01, e), W(33.5 / 12, e), W(33.5 / 12, e + .53), W(T - .01, e + .53)], x, x1)
                    self.add(nose, "granite_eave", "granite_roof", (f, 0, side), ax, "n", tuple(2.6 * v for v in (0, s_[1] * 0, 1))); x += w
                for xe, lo in ((a, a), (b, b - .5)):                            # verge legs at the gables and where the hall eave runs lower
                    nb = [q for q in Z if (q[1] == xe if xe == a else q[0] == xe)]
                    if nb and nb[0][2] <= e: continue
                    hi = nb[0][2] if nb else top; sq = e + .53
                    while sq < hi - .05:
                        t1 = min(sq + 2.5, hi) - gap; self.add(prism_x([W(T + .01, sq), W(33.5 / 12, sq), W(33.5 / 12, t1), W(T + .01, t1)], lo, lo + .5) ^ H, "granite_verge", "granite_roof", (sq / c, 2, side), ax, "n", up); sq += 2.5

    def planks(self):
        h, J = self.h, self.JR; cs = math.cos(h.pitch); c = J.course / 12; top = (h.D / 2 + 12.5) / cs; rear = J.slope * (J.lip + J.gap) + J.lap + J.gap; s00 = (rear + 1 + J.key_h - J.course) / 12; gap = .02; X0 = min(z[0] for z in h.roof_zones); X1 = max(z[1] for z in h.roof_zones)
        for x0, x1, side, ye in self.cells():
            W, s_, n_ = self.to_roof(side); H = self.half(side); e = (ye + 12.5) / cs + .6; i0 = .56 if x0 == X0 or not x1 == X1 else 0; i1 = .56 if x1 == X1 or not x0 == X0 else 0
            xs = [x0 + i0] + [g for g in sorted(set(h.frames + list(h.cross_lines) + [0, h.L])) if x0 + i0 + 1 < g < x1 - i1 - 1] + [x1 - i1]; k = math.floor((e - s00) / c)
            while s00 + k * c < top + 1.5:
                a, b = max(s00 + k * c, e), s00 + (k + 1) * c - gap; keys = union(self.keys_r.get((side, k), []) + self.keys_r.get((side, k - 1), []))
                if b - a > .2:
                    for u0, u1 in zip(xs, xs[1:]):
                        m = prism_x([W(19 / 12, a), W(33 / 12, a), W(33 / 12, b), W(19 / 12, b)], u0, u1 - gap) ^ H
                        if not keys.is_empty(): m = m - keys
                        self.add(m, "sandstone_plank", "sandstone", (k, 0, side), ((1, 0, 0), s_, n_), "-n", tuple(-3.0 * v for v in n_))
                k += 1

    def ribs(self, n=15):
        """Two 13 in leaves beside every steel frame, cut square to the curve."""
        h = self.h; D = h.D; N = 60; y = np.linspace(0, D, N * 2 + 1); pts = [(v, h.rib_intrados(v)) for v in y]; full = CrossSection([_ccw(pts + [(D, h.z_plank(D)), (D / 2, h.z_plank(D / 2)), (0, h.z_plank(0))])]); cuts = np.linspace(0, len(y) - 1, 2 * n + 2).round().astype(int); V = []
        def ray(i): a, b = np.array(pts[max(i - 1, 0)]), np.array(pts[min(i + 1, len(pts) - 1)]); t = (b - a) / np.linalg.norm(b - a); o = np.array(pts[i]); q = np.array((-t[1], t[0])); return o - q * .5, o + q * 22
        for i0, i1 in zip(cuts, cuts[1:]):
            a, b = ray(i0), ray(i1); a = a if i0 else (np.array((-.1, 26)), np.array((-.1, 90))); b = b if i1 < len(y) - 1 else (np.array((D + .1, 26)), np.array((D + .1, 90)))
            V.append((full ^ CrossSection([_ccw([a[0], b[0], b[1], a[1]])]), (i0 + i1) / 2 / (len(y) - 1)))
        for j, g in enumerate(h.frames):
            for lf, (a, b) in enumerate(((g - 1.5, g - 5 / 12), (g + 5 / 12, g + 1.5))):
                for poly, q in V:
                    m = Manifold.extrude(poly, b - a).transform(np.array([[0, 0, 1, a], [1, 0, 0, 0], [0, 1, 0, 0]], float)); self.add(m, "sandstone_rib", "sandstone", (1 - abs(q - .5) * 2, j, lf), ((0, 1, 0), (1, 0, 0), (0, 0, 1)), "s", (0, 0, 2.8))

    def trim(self):
        """Ridge saddles and window sills."""
        h = self.h; cs, sn = math.cos(h.pitch), math.sin(h.pitch); T = 11.25 / 12; Lr = 22 / 12; zr = h.ridge; m = h.D / 2; pr = [(m, zr + T / cs)]; gap = self.JR.gap / 12
        for sg in (1, -1):
            for d, n in ([(Lr, T), (Lr, .04)] if sg > 0 else [(0, .04), (Lr, .04), (Lr, T)]): pr.append((m + sg * (d * cs + n * sn), zr - d * sn + n * cs))
        x = h.roof_zones[0][0] - .03; end = h.roof_zones[-1][1] + .03
        while x < end - .05: self.add(prism_x(pr, x, min(x + 3.0, end + gap) - gap), "granite_ridge", "granite_roof", (x, 0, "R"), ((1, 0, 0), (0, 0, 1), (0, 1, 0)), "s", (0, 0, 3.5)); x += 3.0
        self.sc.windows()
        for c in self.sc.parts["granite_sills"][1].decompose(): self.add(c, "granite_sill", "granite_smooth", (c.bounding_box()[2], 0, "T"), ((1, 0, 0), (0, 0, 1), (0, 1, 0)), "s", (0, -3.0 if c.bounding_box()[1] < 10 else 3.0, .02))


# ---------------------------------------------------------------- order, yards, export
PHASE = {"footing": (.0, .05, .030), "steel": (.045, .185, .045), "wall": (.18, .60, .034), "sandstone_rib": (.585, .69, .036), "roof": (.675, .92, .034), "granite_ridge": (.915, .95, .035), "granite_sill": (.945, .985, .030)}   # start, end, flight time of one piece


def schedule(P):
    """Start time and flight time of every piece, 0..1 over the whole build."""
    c = np.array([np.add(p.m.bounding_box()[:3], p.m.bounding_box()[3:]) / 2 for p in P]); t0, dur = np.zeros(len(P)), np.zeros(len(P)); H = House(); around = np.arctan2((c[:, 1] - H.D / 2) / (H.D / 2 + 4), (c[:, 0] - H.L / 2) / 60)
    grp = lambda p: "wall" if p.kind in ("sandstone_wall", "granite_wall", "granite_pier") else "roof" if p.kind in ("sandstone_plank", "granite_roof", "granite_eave", "granite_verge") else p.kind
    for g, (a, b, d) in PHASE.items():
        I = [i for i, p in enumerate(P) if grp(p) == g]
        if g == "wall": key = lambda i: (P[i].key[0] + (0 if P[i].key[1] == 0 else 1.0), around[i])
        elif g == "roof": key = lambda i: (P[i].key[0] + (0 if P[i].kind == "sandstone_plank" else .9 if P[i].kind != "granite_eave" else .5), c[i, 0])
        elif g == "steel": key = lambda i: (P[i].key[0], P[i].key[1], P[i].key[2])
        elif g == "sandstone_rib": key = lambda i: (round(P[i].key[0], 3), c[i, 0])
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
    tall = {"sandstone_wall": 12.4, "granite_wall": 11, "granite_pier": 12.4, "granite_roof": 11.5, "granite_eave": 9, "granite_verge": 6, "sandstone_plank": 11, "sandstone_rib": 7, "steel": 5, "footing": 8.2, "granite_ridge": 6, "granite_sill": 3}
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
        for kind in ("steel", "granite_ridge", "granite_sill", "granite_eave", "granite_verge", "granite_roof", "sandstone_plank", "granite_wall", "granite_pier", "sandstone_wall", "sandstone_rib", "footing"):
            I = [i for i, p in enumerate(P) if p.kind == kind and (p.yard or ("N" if kind in ("granite_ridge", "granite_sill") else "W" if c[i, 0] < 56 else "E")) == yard]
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
    for q in h.piers: y0, y1 = sorted((q[4], q[5])); m -= box(q[2] - 1.3, y0 - 1.3, -4.5, q[3] + 1.3, y1 + 1.3, 5)
    return m


def flat(m):
    """Triangles with hard edges: vertices split by face normal."""
    q = m.to_mesh(); v = np.asarray(q.vert_properties)[:, :3].astype(float); f = np.asarray(q.tri_verts).astype(int); n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); a = np.linalg.norm(n, axis=1); ok = a > 1e-9; f, n = f[ok], n[ok] / a[ok, None]
    k = np.c_[f.reshape(-1), np.repeat((n * 500).round().astype(int), 3, 0)]; _, first, inv = np.unique(k, axis=0, return_index=True, return_inverse=True); return v[k[first, 0]], np.repeat(n, 3, 0)[first], inv.reshape(-1, 3)


def shades(P, c):
    """Same granite shade as the finished house: match each block to the nearest stone in the baked model."""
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
        if I and C[base]: r[I] = np.concatenate(K[base])[cKDTree(np.vstack(C[base])).query(c[I])[1]]
    return r


def sawn_sandstone(n=1024):
    """Plain sawn sandstone, tileable: grain, faint bedding, a few iron stains. The finished-wall photo has joints in it, so it can't be used on single blocks."""
    from PIL import Image; from scipy.ndimage import gaussian_filter
    rng = np.random.default_rng(3); g = lambda sy, sx: (lambda a: (a - a.mean()) / a.std())(gaussian_filter(rng.normal(size=(n, n)), (sy, sx), mode="wrap")); grain, mid, bed, cloud, iron = g(.8, .8), g(5, 8), g(7, 90), g(70, 80), g(40, 55)
    v = 1 + .08 * grain + .03 * mid + .012 * bed + .045 * cloud; w = np.clip(iron - 1.6, 0, 1)[..., None] * .25; rgb = np.array([.69, .59, .455]) * v[..., None]; rgb = rgb * (1 - w) + rgb * np.array([.92, .72, .52]) * w
    h = .9 * grain + .5 * mid + .1 * bed; dx, dy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * .09, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * .09; N = np.dstack([-dx, dy, np.ones_like(h)]); N /= np.linalg.norm(N, axis=2, keepdims=True)
    Image.fromarray((np.clip(rgb, 0, 1) * 255).astype("u1")).save(OUT / "P_sawn.jpg", quality=93); Image.fromarray(((N * .5 + .5) * 255).astype("u1")).save(OUT / "P_sawn_n.png"); Image.fromarray((np.clip(.86 + .05 * grain, 0, 1) * 255).astype("u1")).save(OUT / "P_sawn_r.jpg", quality=93)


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
    json.dump(dict(count=N, cols=COLS, rows=D.shape[0], kinds=C, volume_cf={k: round(v) for k, v in vol.items()}, yards=YARDS, phases=PHASE), open(OUT / "pieces.json", "w"), indent=1); np.savez(OUT / "check.npz", pos=pos, c=c, R=Rs, t0=t0, dur=dur); print(N, "pieces", tri, "triangles", dict(C), "no room for", full); return P, pos, Rs, c, t0


if __name__ == "__main__": main()
