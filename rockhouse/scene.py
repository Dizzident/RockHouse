"""Solid geometry for Blender, built from the model with manifold3d. Units: feet. Writes out/scene/*.npz + model.json"""
import math
import shutil
import numpy as np
from manifold3d import Manifold, CrossSection
from .model import House, ROOT
from .stone import Joint, profile, _ccw, block, backing, _xf

OUT = ROOT / "out" / "scene"


def box(x0, y0, z0, x1, y1, z1):
    return Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def union(L):
    L = [m for m in L if not m.is_empty()]
    return Manifold.batch_boolean(L, __import__("manifold3d").OpType.Add) if L else Manifold()


def prism_x(poly_yz, x0, x1):
    """Extrude a (y, z) polygon along x."""
    m = Manifold.extrude(CrossSection([_ccw(poly_yz)]), x1 - x0)                 # (y, z, x)
    return _xf(m, np.array([[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0]], float))


class Scene:
    def __init__(self, h):
        self.h = h; self.parts = {}; self.under = self._under_roof(); self.cuts = self._openings()

    def add(self, name, mat, m):
        if not m.is_empty(): self.parts[name] = (mat, m)

    def _under_roof(self):
        h = self.h; z = h.z_plank
        return prism_x([(-60, -30), (96, -30), (96, z(-60)), (18, z(18)), (-60, z(-60))], -20, h.L + 20)

    def arch_cut(self, o, x0, x1, grow=0.0):
        w, z1 = o.w / 2 + grow, o.z1 + grow; sp = 8.0; r = z1 - sp; R = (w * w + r * r) / (2 * r); a0 = math.asin(w / R)
        pts = [(o.c - w, -.01), (o.c + w, -.01)] + [(o.c + R * math.sin(a0 - 2 * a0 * i / 24), z1 - R + R * math.cos(a0 - 2 * a0 * i / 24)) for i in range(25)]
        return prism_x(pts, x0, x1)

    def _openings(self):
        h = self.h; C = []
        for o in h.openings:
            if o.wall == "S": C.append(box(o.c - o.w / 2, -h.tw - 1, o.z0, o.c + o.w / 2, 1.5, o.z1))
            elif o.wall == "N": C.append(box(o.c - o.w / 2, h.D - 1.5, o.z0, o.c + o.w / 2, h.D + h.tw + 1, o.z1))
            else:
                x0 = h.p["plan"]["wing"] if o.wall == "CW" else h.hall_x[1]; x1 = x0 + 2
                C.append(self.arch_cut(o, x0 - 1.2, x1 + 1.2) if o.kind == "arch" else box(x0 - 1.2, o.c - o.w / 2, o.z0, x1 + 1.2, o.c + o.w / 2, o.z1))
        return union(C)

    # ---------------------------------------------------------------- stone
    def blocks(self, axis, a0, a1, z0, z1, d0, d1, bw, hh=2.0, g=0.375 / 12):
        """Running-bond blocks on a wall plane. axis 'x': wall runs along x, d = y range; axis 'y': along y, d = x range."""
        L = []; k = 0; z = z0
        while z < z1 - .01:
            a = a0 - (bw / 2 if k % 2 else 0)
            while a < a1 - .01:
                u0, u1 = max(a, a0), min(a + bw, a1) - g
                if u1 - u0 > .05:
                    L.append(box(u0, d0, z, u1, d1, min(z + hh, z1) - g) if axis == "x" else box(d0, u0, z, d1, u1, min(z + hh, z1) - g))
                a += bw
            z += hh; k += 1
        return union(L)

    def stone(self):
        h = self.h; s, t, L, D = h.ts, h.tw, h.L, h.D; g0 = h.lv["grade"] - .5; B = h.lv["basement"]
        ring = box(-s, -s, B - 2, L + s, D + s, 62) - box(0, 0, B - 3, L, D, 63)
        c0, c1 = h.p["plan"]["wing"], h.hall_x[1]
        ring += box(c0, -.1, B - 2, c0 + 2, D + .1, 62) + box(c1, -.1, B - 2, c1 + 2, D + .1, 62)
        self.add("sandstone_walls", "sandstone", (ring ^ self.under) - self.cuts)
        top = 62; gr = []
        for a, b in (((-t, L + t), (-t, -s)), ((-t, L + t), (D + s, D + t))): gr.append(self.blocks("x", a[0], a[1], g0, 34, b[0], b[1], 4.5))
        self.add("granite_wall_SN", "granite", (union(gr) ^ self.under) - self.cuts)
        self.add("granite_gable_W", "granite", self.blocks("y", -s, D + s, g0, top, -t, -s, 4.5) ^ self.under)
        self.add("granite_gable_E", "granite", self.blocks("y", -s, D + s, g0, top, L + s, L + t, 4.5) ^ self.under)
        P = []
        for g, side, x0, x1, yi, yo in h.piers:
            a, b = sorted((yi, yo)); P.append(self.blocks("y", a, b, g0, 34, x0, x1, 3.5))
        self.add("granite_piers", "granite", union(P) ^ self.under)
        # roof courses from the true block profile
        J = Joint(h, "roof"); R = []; p = [(n / 12, q / 12) for n, q in profile(J)]; cs, sn = math.cos(h.pitch), math.sin(h.pitch); gap = J.gap / 12
        cells = []
        for (x0, x1, ys, yn) in h.roof_zones: cells += [(x0, x1, "S", ys), (x0, x1, "N", yn)]
        slope_len = (h.D / 2 + 12.5) / cs
        for side in "SN":
            for k in range(-4, 60):
                s0 = k * J.course / 12                                   # distance up-slope from the wing eave line
                zones = [(x0, x1) for x0, x1, sd, ye in cells if sd == side and s0 * cs - 12.5 + .01 >= (ye if side == "S" else 36 - ye) - .05]
                if s0 > slope_len or not zones: continue
                lo, hi = min(z[0] for z in zones), max(z[1] for z in zones); bw = J.width / 12; x = lo - (bw / 2 if k % 2 else 0)
                # (n, s) -> (y, z): weather plane passes z_top; n inward
                def W(n, s_):
                    y = -12.5 + s_ * cs + n * sn; z = h.z_top(-12.5) + s_ * sn - n * cs
                    return (y if side == "S" else 36 - y, z)
                poly = [W(n, s0 + q) for n, q in p]
                while x < hi - .02:
                    u0, u1 = max(x, lo), min(x + bw, hi) - gap
                    if u1 - u0 > .1: R.append((side, prism_x(poly, u0, u1)))
                    x += bw
        for (x0, x1, side, ye) in cells:                                 # R2 eave blocks: solid nose to the eave line
            e = ((ye if side == "S" else 36 - ye) + 12.5) / cs; s0 = math.ceil((e - .06) / (J.course / 12)) * J.course / 12; T_ = J.t / 12
            q = [(0, e), (T_, e), (T_, s0 + 1.5), (0, s0 + 1.5)]
            def W(n, s_):
                y = -12.5 + s_ * cs + n * sn; z = h.z_top(-12.5) + s_ * sn - n * cs
                return (y if side == "S" else 36 - y, z)
            x = x0
            while x < x1 - .02: R.append((side, prism_x([W(*t) for t in q], x, min(x + J.width / 12, x1) - gap))); x += J.width / 12
            q = [(T_ - .01, e), (33.5 / 12, e), (33.5 / 12, e + .53), (T_ - .01, e + .53)]; x = x0             # leg covering the plank ends
            while x < x1 - .02: R.append((side, prism_x([W(*t) for t in q], x, min(x + J.width / 12, x1) - gap))); x += J.width / 12
            nb = [z for z in h.roof_zones if z[0] == x1 or z[1] == x0]
            for xe, lo in ((x0, x0), (x1, x1 - .5)):                     # verge legs at gables and where the hall eave runs lower
                nx_ = [z for z in h.roof_zones if (z[1] == xe if xe == x0 else z[0] == xe)]; ye2 = None if not nx_ else (nx_[0][2] if side == "S" else 36 - nx_[0][3]); my = ye if side == "S" else 36 - ye
                if ye2 is not None and ye2 <= my: continue
                top = slope_len if ye2 is None else (ye2 + 12.5) / cs; sq = e + .53
                while sq < top - .05: R.append((side, prism_x([W(*t) for t in ((T_ - .01, sq), (33.5 / 12, sq), (33.5 / 12, min(sq + 2.5, top) - gap), (T_ - .01, min(sq + 2.5, top) - gap))], lo, lo + .5))); sq += 2.5
        half = [prism_x([(-40, -40), (18, -40), (18, 90), (-40, 90)], -20, 140), prism_x([(18, -40), (80, -40), (80, 90), (18, 90)], -20, 140)]
        S_ = union([r for sd, r in R if sd == "S"]) ^ half[0]; N_ = union([r for sd, r in R if sd == "N"]) ^ half[1]       # each slope stops at the ridge
        self.add("granite_roof_S", "granite_roof", S_); self.add("granite_roof_N", "granite_roof", N_)
        # ridge saddles
        T = 11.25 / 12; Lr = 22 / 12; zr = h.ridge; pr = [(18, zr + T / cs)]
        for sg in (1, -1):
            q = [(Lr, T), (Lr, .04)] if sg > 0 else [(Lr, .04), (Lr, T)]
            pr += [(18 + sg * (d * cs + n * sn), zr - d * sn + n * cs) for d, n in q]
        x = h.roof_zones[0][0] - .03; rd = []
        while x < h.roof_zones[-1][1] - .02: rd.append(prism_x(pr, x, min(x + 4.5, h.roof_zones[-1][1] + .03 + gap) - gap)); x += 4.5
        self.add("granite_ridge", "granite_roof", union(rd))
        # planks (soffit) and ribs
        z = h.z_plank; PK = []
        for x0, x1, side, ye in cells:
            e = ((ye if side == "S" else 36 - ye) + 12.5) / cs + .6
            def W(n, s_):
                y = -12.5 + s_ * cs + n * sn; zz = h.z_top(-12.5) + s_ * sn - n * cs
                return (y if side == "S" else 36 - y, zz)
            ends = [z_[0] for z_ in h.roof_zones] + [z_[1] for z_ in h.roof_zones]; i0 = .56 if x0 == min(ends) else 0; i1 = .56 if x1 == max(ends) else 0
            if x0 != min(ends) and x1 != max(ends): i0 = i1 = .56                                     # hall zone: its lower edge is also covered
            PK.append(prism_x([W(19 / 12, e), W(33 / 12, e), W(33 / 12, slope_len + 4), W(19 / 12, slope_len + 4)], x0 + i0, x1 - i1) ^ half[0 if side == "S" else 1])
        self.add("sandstone_planks", "sandstone", union(PK))
        n = 40; rib = [(i * 36 / n, h.rib_intrados(i * 36 / n)) for i in range(n + 1)] + [(36, z(36)), (18, z(18)), (0, z(0))]; RB = []
        for g in h.frames:
            for a, b in ((g - 1.5, g - 5 / 12), (g + 5 / 12, g + 1.5)): RB.append(prism_x(rib, a, b))
        self.add("sandstone_ribs", "sandstone", union(RB) ^ box(-5, -1, 28.1, 120, 37, 70))

    # ---------------------------------------------------------------- interior
    def interior(self):
        h = self.h; f = h.fin; W = h.p["plan"]["wing"]; a, b = h.hall_x; lv = h.lv; B = lv["basement"]; st = h.stair
        win = self.cuts + box(h.glass["x0"], -.5, h.glass["z0"] - .28, h.glass["x1"], 1.2, h.glass["z1"])
        def liner(x0, x1, z0, z1): return box(x0, 0, z0, x1, h.D, z1) - box(x0 + f, f, z0 - 1, x1 - f, h.D - f, z1 + 1)
        D = [liner(0, W, 0, 12), liner(0, W, 14, 26), liner(b + 2, h.L, 0, 12), liner(b + 2, h.L, 14, 26), liner(a, b, 0, 26), liner(0, W, B, -2), liner(a, b, B, -2) - box(56.25, -1, B - 1, b + 1, 40, 0)]
        th = liner(0, W, B, -2) ^ box(-1, -1, B - 1, W + 1, 24.6, 0); self.add("theater_walls", "theater_wall", th - win); self.add("drywall_shell", "drywall", union(D) - win - box(-1, -1, B - 1, W + 1, 24.6, -1))
        for lvl, z0 in (("basement", B), ("main", 0), ("second", 14)):
            P = union([box(p.x0, p.y0, z0, p.x1, p.y1, z0 + 12) for p in h.partitions if p.level == lvl])
            C = union([box(d.x - d.w / 2, d.y - .6, z0 - .1, d.x + d.w / 2, d.y + .6, z0 + d.h) if d.axis == "x" else box(d.x - .6, d.y - d.w / 2, z0 - .1, d.x + .6, d.y + d.w / 2, z0 + d.h) for d in h.doors if d.level == lvl])
            self.add(f"partitions_{lvl}", "drywall", P - C)
            T = []
            for d in h.doors:
                if d.level != lvl: continue
                c = .3; ax = (lambda u0, u1, v0, v1, z_0, z_1: box(d.x + u0, d.y + v0, z_0, d.x + u1, d.y + v1, z_1)) if d.axis == "x" else (lambda u0, u1, v0, v1, z_0, z_1: box(d.x + v0, d.y + u0, z_0, d.x + v1, d.y + u1, z_1))
                for s_ in (-1, 1): T.append(ax(s_ * d.w / 2 - (.04 if s_ > 0 else c), s_ * d.w / 2 + (c if s_ > 0 else .04), -.31, .31, z0, z0 + d.h + c))
                T.append(ax(-d.w / 2 - c, d.w / 2 + c, -.31, .31, z0 + d.h - .04, z0 + d.h + c))
            self.add(f"door_trim_{lvl}", "oak", union(T))
        hole = box(st["x0"], st["y0"], -3, st["x1"], st["y1"], 1)
        hole2 = box(st["x0"] - .01, 20, 11, st["x1"] + .2, st["y1"], 15)
        e = .015                                                          # thresholds stand 3/16 in proud, so no two floors share a plane
        oak = [box(0, 0, 13.83, W, 36, 14), box(b + 2, 0, 13.83, h.L, 36, 14), box(a, 26, 13.83, b, 36, 14) - hole2]
        self.add("floor_second", "oak_floor", union(oak)); self.add("floor_main_flags", "flags", union([box(a, 0, -.17, b, 36, 0), box(94, 0, -.17, h.L, 36, 0), box(76, 25.2, -.17, 94, 36, 0)]) - hole)
        self.add("floor_main_oak", "oak_floor", union([box(0, 0, -.17, W, 36, 0), box(76, 0, -.17, 94, 25.2, 0)])); self.add("thresholds", "flags", union([box(W - f - .02, 31.5, -.17, a + f + .02, 34.5, e), box(b - f - .02, 3, -.17, b + 2 + f + .02, 23, e), box(39.52, 36.01, -.2, 72.48, 39.48, e), box(1.52, 36.01, -.2, 7.48, 39.48, e), box(W - f - .02, 31.5, 13.83, a + f + .02, 34.5, 14 + e), box(b - f - .02, 31.5, 13.83, b + 2 + f + .02, 34.5, 14 + e), box(W - f - .02, 1.2, B - .17, a + f + .02, 4.8, B + e), box(b - f - .02, 31.5, B - .17, b + 2 + f + .02, 34.5, B + e)]))
        self.add("floor_basement_unfinished", "flags", box(56, 0, B - .17, b, 36, B) + box(b + 2, 0, B - .17, h.L, 36, B) + box(0, 25, B - .17, W, 36, B)); self.add("floor_basement_lobby", "oak_floor", box(a, 0, B - .17, 56, 36, B)); self.add("floor_theater", "carpet", box(0, 0, B - .17, W, 25, B))
        # ceilings
        self.add("ceilings", "ceiling", union([box(0, 0, 12, W, 36, 12.1), box(b + 2, 0, 12, h.L, 36, 12.1), box(0, 0, 26, W, 36, 26.1), box(b + 2, 0, 26, h.L, 36, 26.1), box(a, 0, 24, b, 26, 24.1), box(a, 25.9, 24, b, 26, 26.1), box(a, 26, 26, b, 36, 26.1), box(st["x1"] + .2, 26, 12, b, 36, 12.1), box(a, 31, 12, b, 36, 12.1)])); self.add("ceiling_theater", "dark_panel", box(0, 0, -2, W, 25, -1.9)); self.add("ceiling_lobby", "ceiling", box(a, 0, -2, 56, 36, -1.9) - hole)
        self.add("gallery_fascia", "oak", box(st["x1"] + .2, 25.8, 11.9, b - f, 26, 14.02) + box(st["x1"], 26, 11.9, st["x1"] + .2, 31, 14.02) + box(st["x0"], 30.97, 11.9, st["x1"] + .2, 31.15, 14.02))
        self.add("gallery_deck_under", "drywall", box(st["x1"] + .2, 26, 12.1, b - f, 35.3, 13.8))
        # steel beams visible in the unfinished basement
        s = h.p["steel_sections"]["B2"]; d, bf = s["d"] / 304.8, s["b"] / 304.8; BM = []
        for g in (62, 85, 94, 103): BM += [box(g - bf / 2, 0, -.27, g + bf / 2, 36, -.17), box(g - bf / 2, 0, -.17 - d, g + bf / 2, 36, -.07 - d), box(g - .03, 0, -.1 - d, g + .03, 36, -.2)]
        self.add("steel_beams_basement", "stainless", union(BM)); J = []
        for x0, x1 in ((56.25, 74), (76, 112)):
            for k in range(1, 27): J.append(box(x0, k * 1.333 - .06, -.95, x1, k * 1.333 + .06, -.18))
        self.add("joists_basement", "lumber", union(J))
        # stairs
        for nm, z0 in (("main", 0), ("basement", B)):
            T = [box(st["x0"], y0 - .08, z0 + t - .12, st["x1"], y1, z0 + t) for y0, y1, t in st["steps"]]; self.add(f"stair_treads_{nm}", "oak", union(T))
            Rz = [box(st["x0"], y0, z0 + t - st["rise"], st["x1"], y0 + .06, z0 + t - .1) for y0, y1, t in st["steps"]] + [box(st["x0"], st["y1"] - .02, z0 + 14 - st["rise"], st["x1"], st["y1"] + .04, z0 + 13.9)]
            self.add(f"stair_risers_{nm}", "drywall", union(Rz)); S = st["steps"]
            up = [(S[0][0] - .1, z0)] + [(y0 - .1, z0 + t + .05) for y0, y1, t in S] + [(st["y1"], z0 + 14)]
            low = [(st["y1"], z0 + 12.6)] + [(y1, z0 + t - 1.15) for y0, y1, t in reversed(S)] + [(S[0][0] + 1.2, z0)]
            self.add(f"stair_stringer_{nm}", "oak", prism_x(up + low, st["x1"] - .02, st["x1"] + .14))
            rl = [(y0 + .4 if y1 - y0 < 1.2 else y0 + .2, z0 + t + 3.0) for y0, y1, t in S]; rl = [p for p in rl]
            lm = S[11]; i = 12; rl.insert(i, (lm[1] - .3, z0 + lm[2] + 3.0)); rail = rl + [(y, z_ - .22) for y, z_ in reversed(rl)]
            self.add(f"stair_rail_{nm}", "oak", prism_x(rail, st["x1"] - .06, st["x1"] + .16))
            bl = []
            for y0, y1, t in S:
                n = max(2, round((y1 - y0) / .4))
                for k in range(n):
                    y = y0 + (k + .5) * (y1 - y0) / n; bl.append(box(st["x1"] + .02, y - .03, z0 + t - .1, st["x1"] + .08, y + .03, z0 + t + 2.85))
            self.add(f"stair_balusters_{nm}", "black_steel", union(bl))
        # bannister
        x0, x1 = st["x1"] + .12, b - f; BL = [box(x, 26.08, 14.25, x + .055, 26.135, 17.4) for x in np.arange(x0 + .2, x1, .375)] + [box(x0 - .03, y, 14.25, x0 + .025, y + .055, 17.4) for y in np.arange(26.2, 31, .375)]
        PO = [box(x - .08, 26.02, 14, x + .08, 26.19, 17.4) for x in np.linspace(x0, x1 - .1, 9)] + [box(x0 - .08, 30.9, 14, x0 + .08, 31.07, 17.4)]
        self.add("bannister_balusters", "black_steel", union(BL + [box(x0, 26.06, 14.18, x1, 26.15, 14.25), box(x0 - .04, 26.1, 14.18, x0 + .04, 31, 14.25)])); self.add("bannister_posts", "black_steel", union(PO)); self.add("bannister_rail", "oak", box(x0 - .13, 25.97, 17.36, x1, 26.23, 17.5) + box(x0 - .13, 26, 17.36, x0 + .13, 31.1, 17.5))

    def windows(self):
        h = self.h; F, G, S_ = [], [], []; w = .2
        for o in h.openings:
            if o.wall not in "SN" or o.kind == "bigwindow": continue
            y0, y1 = (.05, .4) if o.wall == "S" else (h.D - .4, h.D - .05); a, b, z0, z1 = o.c - o.w / 2, o.c + o.w / 2, o.z0, o.z1
            fr = box(a, y0, z0, b, y1, z1) - box(a + w, y0 - 1, z0 + (w if o.kind == "window" else 0), b - w, y1 + 1, z1 - w)
            if o.kind == "window":
                for k in range(1, 3 if o.w > 8 else 2): x = a + k * o.w / (3 if o.w > 8 else 2); fr += box(x - .1, y0, z0, x + .1, y1, z1)
                if o.level == "second": fr += box(a, y0, o.z0 + 2.4, b, y1, o.z0 + 2.6)
            elif o.w > 8:
                for x in (o.c - 3.1, o.c + 3.1): fr += box(x - .1, y0, 0, x + .1, y1, z1)
                fr += box(a, y0, 8.0, b, y1, 8.2)
            else: fr += box(o.c + 1.5, y0, 0, o.c + 1.7, y1, z1) + box(a, y0, 8.0, b, y1, 8.2) + box(o.c - 1.7, y0, 0, o.c - 1.5, y1, z1)
            F.append(fr); ym = (y0 + y1) / 2; pane = box(a + .1, ym - .02, z0 + .05, b - .1, ym + .02, z1 - .1)
            if o.kind == "door": pane = pane - box(o.c - (3.1 if o.w > 8 else 1.6), ym - 1, -1, o.c + (3.1 if o.w > 8 else 1.6), ym + 1, 8.1)
            G.append(pane)
            fall = math.tan(math.radians(10)); s = 1 if o.wall == "S" else -1; yy = (lambda v: v) if s > 0 else (lambda v: h.D - v)
            if o.kind == "window": S_.append(prism_x([(yy(-.01), z0 - .6), (yy(-.01), z0 + .02), (yy(-.4), z0 + .02), (yy(-3.8), z0 - 3.4 * fall), (yy(-3.8), z0 - .75), (yy(-3.5), z0 - .75)], a + .02, b - .02))
        g = h.glass; Z0, Z1, yg = g["z0"], g["z1"], g["y"]; fr, gb, e = [], [], .04             # e: frame let into a rebate in the pier
        for a, b in h.glass_bays:
            fr += [box(a - e, yg - .16, Z0 - .28, a + .14, yg + .18, Z1 + e), box(b - .14, yg - .16, Z0 - .28, b + e, yg + .18, Z1 + e), box(a, yg - .16, Z0 - .28, b, yg + .18, Z0 + .07), box(a, yg - .16, Z1 - .18, b, yg + .18, Z1 + e)]
            fr += [box(a + k * (b - a) / 3 - .1, yg - .2, Z0, a + k * (b - a) / 3 + .1, yg + .2, Z1) for k in (1, 2)] + [box(a, yg - .14, z - .08, b, yg + .16, z + .08) for z in (8, 15.25)]; gb.append(box(a, yg - .02, Z0, b, yg + .02, Z1))
        self.add("window_frames", "bronze", union(F + fr)); self.add("glass", "glass", union(G)); self.add("glass_big", "glass", union(gb))
        for c in (44, 56, 68): S_.append(prism_x([(-.01, -.6), (-.01, .22), (-.4, .22), (-3.8, -.38), (-3.8, -.8)], c - 4.48, c + 4.48))
        self.add("granite_sills", "granite_smooth", union(S_))
        self.add("door_front_L", "oak_door", box(53.0, 35.65, .05, 55.97, 35.85, 8.0)); self.add("door_front_R", "oak_door", box(56.03, 35.65, .05, 59.0, 35.85, 8.0)); self.add("door_mud", "oak_door", box(3.0, 35.65, .05, 6.0, 35.85, 8.0))

    def ground(self):
        h = self.h; g = h.lv["grade"]
        outer = box(-16, -27, g - .6, h.L + 16, h.D + 24, g - .02) - box(-h.tw - .02, -h.tw - .02, g - 2, h.L + h.tw + .02, h.D + h.tw + .02, g + 2)
        self.add("apron", "flags_out", outer); self.add("walk", "flags_out", box(49, h.D + 24, g - .6, 63, h.D + 120, g - .03))
        self.add("porch", "flags_out", box(39.5, -17.5, g - .3, 72.5, -3.5, g + .9)); self.add("entry_steps", "granite_smooth", union([box(51.5, 39.4, g - .3, 60.5, 43, g + 1.35), box(51.5, 43, g - .3, 60.5, 44.2, g + .9), box(51.5, 44.2, g - .3, 60.5, 45.4, g + .45), box(1.5, 39.4, g - .3, 7.5, 42, g + 1.35), box(1.5, 42, g - .3, 7.5, 43.2, g + .7)]))

    def detail(self):
        """True interlocking blocks (inches -> feet) for the exploded shot."""
        for kind in ("roof", "wall"):
            J = Joint(self.h, kind)
            for nm, m in (("block", block(J)), ("backing", backing(J, depth=14 if kind == "roof" else 20))): self.add(f"detail_{kind}_{nm}", "detail", m.scale((1 / 12,) * 3))

    def save(self):
        shutil.rmtree(OUT, ignore_errors=True); OUT.mkdir(parents=True)
        for n, (mat, m) in self.parts.items():
            q = m.to_mesh(); np.savez_compressed(OUT / f"{n}.npz", v=np.asarray(q.vert_properties)[:, :3].astype("f4"), f=np.asarray(q.tri_verts).astype("i4"), mat=mat)
        self.h.export(ROOT / "out" / "model.json")


def build():
    h = House(); s = Scene(h); s.stone(); s.interior(); s.windows(); s.ground(); s.detail(); s.save(); return s


if __name__ == "__main__":
    s = build()
    for n, (mat, m) in s.parts.items(): print(f"{n:28s} {mat:14s} tris {m.num_tri():7d} vol {m.volume():10.1f}")
