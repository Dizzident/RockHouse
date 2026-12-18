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
        D = h.D; return prism_x([(-60, -30), (D + 60, -30), (D + 60, z(-60)), (D / 2, z(D / 2)), (-60, z(-60))], -20, h.L + 20)

    def arch_cut(self, o, x0, x1, grow=0.0):
        w, z1 = o.w / 2 + grow, o.z1 + grow; sp = 8.0; r = z1 - sp; R = (w * w + r * r) / (2 * r); a0 = math.asin(w / R)
        pts = [(o.c - w, -.01), (o.c + w, -.01)] + [(o.c + R * math.sin(a0 - 2 * a0 * i / 24), z1 - R + R * math.cos(a0 - 2 * a0 * i / 24)) for i in range(25)]
        return prism_x(pts, x0, x1)

    def _openings(self):
        h = self.h; C = []
        for o in h.openings:
            if o.wall == "S": C.append(box(o.c - o.w / 2, -h.tw - 1, o.z0, o.c + o.w / 2, 1.5, o.z1))
            elif o.wall == "N": C.append(box(o.c - o.w / 2, h.D - 1.5, o.z0, o.c + o.w / 2, h.D + h.tw + 1, o.z1))
            elif o.wall == "W": C.append(box(-h.tw - 1, o.c - o.w / 2, o.z0, 1.5, o.c + o.w / 2, o.z1))
            elif o.wall == "E": C.append(box(h.L - 1.5, o.c - o.w / 2, o.z0, h.L + h.tw + 1, o.c + o.w / 2, o.z1))
            else:
                x0 = h.p["plan"]["wing"] if o.wall == "CW" else h.hall_x[1]; x1 = x0 + 2
                C.append(self.arch_cut(o, x0 - 1.2, x1 + 1.2) if o.kind == "arch" else box(x0 - 1.2, o.c - o.w / 2, o.z0, x1 + 1.2, o.c + o.w / 2, o.z1))
        return union(C)

    # ---------------------------------------------------------------- stone
    def blocks(self, axis, a0, a1, z0, z1, d0, d1, bw, hh=2.0, g=0.375 / 12, anchor=None):
        """Running-bond blocks on a wall plane. axis 'x': wall runs along x, d = y range; axis 'y': along y, d = x range.
        anchor: a joint of the first course falls there (the kit lays every run out from the middle of its bay)."""
        L = []; k = 0; z = z0
        while z < z1 - .01:
            a = a0 - (bw / 2 if k % 2 else 0)
            if anchor is not None: a = anchor - math.ceil((anchor - a0) / bw) * bw - (bw / 2 if k % 2 else 0)
            while a < a1 - .01:
                u0, u1 = max(a, a0), min(a + bw, a1) - g
                if u1 - u0 > .05:
                    L.append(box(u0, d0, z, u1, d1, min(z + hh, z1) - g) if axis == "x" else box(d0, u0, z, d1, u1, min(z + hh, z1) - g))
                a += bw
            z += hh; k += 1
        return union(L)

    def stone(self):
        h = self.h; s, t, L, D = h.ts, h.tw, h.L, h.D; g0 = h.wall_z0; B = h.lv["basement"]; bw, hh = h.half_block * 2, h.course
        ring = box(-s, -s, B - 2, L + s, D + s, 62) - box(0, 0, B - 3, L, D, 63)
        c0, c1 = h.p["plan"]["wing"], h.hall_x[1]
        ring += box(c0, -.1, B - 2, c0 + 2, D + .1, 62) + box(c1, -.1, B - 2, c1 + 2, D + .1, 62)
        self.add("sandstone_walls", "sandstone", (ring ^ self.under) - self.cuts)
        top = 62; gr = []
        for d0, d1 in ((-t, -s), (D + s, D + t)):
            for x0, x1, m in h.bays_x: gr.append(self.blocks("x", max(x0, -t), min(x1, L + t), g0, 34, d0, d1, bw, hh, anchor=m))
        self.add("granite_wall_SN", "granite", (union(gr) ^ self.under) - self.cuts)
        self.add("granite_gable_W", "granite", (self.blocks("y", -s, D + s, g0, top, -t, -s, bw, hh, anchor=D / 2) ^ self.under) - self.cuts)
        self.add("granite_gable_E", "granite", (self.blocks("y", -s, D + s, g0, top, L + s, L + t, bw, hh, anchor=D / 2) ^ self.under) - self.cuts)
        P = []
        for g, side, x0, x1, yi, yo in h.piers:
            a, b = sorted((yi, yo)); P.append(self.blocks("y", a, b, g0, 34, x0, x1, 3.5, hh))
        self.add("granite_piers", "granite", union(P) ^ self.under)
        # roof courses from the true block profile
        J = Joint(h, "roof"); R = []; p = [(n / 12, q / 12) for n, q in profile(J)]; cs, sn = math.cos(h.pitch), math.sin(h.pitch); gap = J.gap / 12
        cells = []
        for (x0, x1, ys, yn) in h.roof_zones: cells += [(x0, x1, "S", ys), (x0, x1, "N", yn)]
        slope_len = (h.D / 2 + 12.5) / cs
        for side in "SN":
            for k in range(-4, 60):
                s0 = k * J.course / 12                                   # distance up-slope from the wing eave line
                zones = [(x0, x1) for x0, x1, sd, ye in cells if sd == side and s0 * cs - 12.5 + .01 >= (ye if side == "S" else D - ye) - .05]
                if s0 > slope_len or not zones: continue
                lo, hi = min(z[0] for z in zones), max(z[1] for z in zones); bw = J.width / 12; x = lo - (bw / 2 if k % 2 else 0)
                # (n, s) -> (y, z): weather plane passes z_top; n inward
                def W(n, s_):
                    y = -12.5 + s_ * cs + n * sn; z = h.z_top(-12.5) + s_ * sn - n * cs
                    return (y if side == "S" else D - y, z)
                poly = [W(n, s0 + q) for n, q in p]
                while x < hi - .02:
                    u0, u1 = max(x, lo), min(x + bw, hi) - gap
                    if u1 - u0 > .1: R.append((side, prism_x(poly, u0, u1)))
                    x += bw
        for (x0, x1, side, ye) in cells:                                 # R2 eave blocks: solid nose to the eave line
            e = ((ye if side == "S" else D - ye) + 12.5) / cs; s0 = math.ceil((e - .06) / (J.course / 12)) * J.course / 12; T_ = J.t / 12
            q = [(0, e), (T_, e), (T_, s0 + 1.5), (0, s0 + 1.5)]
            def W(n, s_):
                y = -12.5 + s_ * cs + n * sn; z = h.z_top(-12.5) + s_ * sn - n * cs
                return (y if side == "S" else D - y, z)
            x = x0
            while x < x1 - .02: R.append((side, prism_x([W(*t) for t in q], x, min(x + J.width / 12, x1) - gap))); x += J.width / 12
            q = [(T_ - .01, e), (33.5 / 12, e), (33.5 / 12, e + .53), (T_ - .01, e + .53)]; x = x0             # leg covering the plank ends
            while x < x1 - .02: R.append((side, prism_x([W(*t) for t in q], x, min(x + J.width / 12, x1) - gap))); x += J.width / 12
            nb = [z for z in h.roof_zones if z[0] == x1 or z[1] == x0]
            for xe, lo in ((x0, x0), (x1, x1 - .5)):                     # verge legs at gables and where the hall eave runs lower
                nx_ = [z for z in h.roof_zones if (z[1] == xe if xe == x0 else z[0] == xe)]; ye2 = None if not nx_ else (nx_[0][2] if side == "S" else D - nx_[0][3]); my = ye if side == "S" else D - ye
                if ye2 is not None and ye2 <= my: continue
                top = slope_len if ye2 is None else (ye2 + 12.5) / cs; sq = e + .53
                while sq < top - .05: R.append((side, prism_x([W(*t) for t in ((T_ - .01, sq), (33.5 / 12, sq), (33.5 / 12, min(sq + 2.5, top) - gap), (T_ - .01, min(sq + 2.5, top) - gap))], lo, lo + .5))); sq += 2.5
        half = [prism_x([(-40, -40), (D / 2, -40), (D / 2, 120), (-40, 120)], -20, L + 30), prism_x([(D / 2, -40), (D + 44, -40), (D + 44, 120), (D / 2, 120)], -20, L + 30)]
        S_ = union([r for sd, r in R if sd == "S"]) ^ half[0]; N_ = union([r for sd, r in R if sd == "N"]) ^ half[1]       # each slope stops at the ridge
        self.add("granite_roof_S", "granite_roof", S_); self.add("granite_roof_N", "granite_roof", N_)
        # ridge saddles
        T = 11.25 / 12; Lr = 22 / 12; zr = h.ridge; pr = [(D / 2, zr + T / cs)]
        for sg in (1, -1):
            q = [(Lr, T), (Lr, .04)] if sg > 0 else [(Lr, .04), (Lr, T)]
            pr += [(D / 2 + sg * (d * cs + n * sn), zr - d * sn + n * cs) for d, n in q]
        x = h.roof_zones[0][0] - .03; rd = []
        while x < h.roof_zones[-1][1] - .02: rd.append(prism_x(pr, x, min(x + 4.5, h.roof_zones[-1][1] + .03 + gap) - gap)); x += 4.5
        self.add("granite_ridge", "granite_roof", union(rd))
        # planks (soffit) and ribs
        z = h.z_plank; PK = []
        for x0, x1, side, ye in cells:
            e = ((ye if side == "S" else D - ye) + 12.5) / cs + .6
            def W(n, s_):
                y = -12.5 + s_ * cs + n * sn; zz = h.z_top(-12.5) + s_ * sn - n * cs
                return (y if side == "S" else D - y, zz)
            ends = [z_[0] for z_ in h.roof_zones] + [z_[1] for z_ in h.roof_zones]; i0 = .56 if x0 == min(ends) else 0; i1 = .56 if x1 == max(ends) else 0
            if x0 != min(ends) and x1 != max(ends): i0 = i1 = .56                                     # hall zone: its lower edge is also covered
            PK.append(prism_x([W(19 / 12, e), W(33 / 12, e), W(33 / 12, slope_len + 4), W(19 / 12, slope_len + 4)], x0 + i0, x1 - i1) ^ half[0 if side == "S" else 1])
        self.add("sandstone_planks", "sandstone", union(PK))
        n = 60; rib = [(i * D / n, h.rib_intrados(i * D / n)) for i in range(n + 1)] + [(D, z(D)), (D / 2, z(D / 2)), (0, z(0))]; RB = []
        for g in h.frames:
            for a, b in ((g - 1.5, g - 5 / 12), (g + 5 / 12, g + 1.5)): RB.append(prism_x(rib, a, b))
        self.add("sandstone_ribs", "sandstone", union(RB) ^ box(-5, -1, h.lv["attic"] + .1, L + 8, D + 1, 90))

    # ---------------------------------------------------------------- interior
    FLAGS = ("Great hall", "Entry", "Kitchen", "Mudroom", "Pantry", "Laundry", "Powder", "Corridor", "Ensuite", "Attic bath", "Wine cellar",
             "Service stair", "Cellar stair", "Storage", "Vestibule")

    def _grown(self, r, level):
        """A room rectangle grown to the stone faces it stands within a finish of, and halfway across the partitions it shares."""
        h = self.h; f = h.fin; W = h.p["plan"]["wing"]; a, b = h.hall_x
        X = [0, W, W + 2, a, b, b + 2, h.L]; Y = [0, h.D]; q = list(r)
        others = [s for R in h.rooms if R.level == level for s in R.rects if list(s) != list(r)]
        for i, (faces, sg) in enumerate(((X, -1), (Y, -1), (X, 1), (Y, 1))):
            v = q[i]; near = [x for x in faces if 0 <= (v - x) * -sg <= f + .02]
            if near: q[i] = near[0]; continue
            ax = i % 2; lo, hi = q[1 - ax], q[3 - ax]
            for s in others:
                gap = (s[(i + 2) % 4] - v) * -sg
                if 0 < gap <= .6 and s[1 - ax] < hi - .01 and s[3 - ax] > lo + .01: q[i] = v - sg * gap / 2; break
        return q

    @staticmethod
    def sweep(P, w, hh):
        """A w x hh rectangle swept along the points P (horizontal frames): handrails and stringers on curved and straight stairs."""
        from manifold3d import Mesh
        P = np.asarray(P, float); n = len(P); t = np.gradient(P[:, :2], axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; nr = np.c_[-t[:, 1], t[:, 0]]
        V = [(p[0] + su * q[0] * w / 2, p[1] + su * q[1] * w / 2, p[2] + sv * hh / 2) for p, q in zip(P, nr) for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        F = [tri for i in range(n - 1) for k in range(4) for tri in ((4 * i + k, 4 * i + 4 + k, 4 * i + 4 + (k + 1) % 4), (4 * i + k, 4 * i + 4 + (k + 1) % 4, 4 * i + (k + 1) % 4))]
        e = 4 * (n - 1); F += [(0, 1, 2), (0, 2, 3), (e, e + 2, e + 1), (e, e + 3, e + 2)]
        for FF in (F, [f[::-1] for f in F]):
            try: m = Manifold(Mesh(vert_properties=np.array(V, np.float32), tri_verts=np.array(FF, np.uint32)))
            except Exception: continue
            if not m.is_empty() and m.volume() > 0: return m
        return Manifold()

    @staticmethod
    def sector(c, r0, r1, t0, t1, z0, z1, k=8):
        """Annular sector (angles in radians) between heights z0 and z1."""
        t = np.linspace(t0, t1, k); P = np.r_[np.c_[c[0] + r1 * np.cos(t), c[1] + r1 * np.sin(t)], np.c_[c[0] + r0 * np.cos(t[::-1]), c[1] + r0 * np.sin(t[::-1])]]
        return Manifold.extrude(CrossSection([_ccw(P)]), z1 - z0).translate((0, 0, z0))

    def guard(self, p0, p1, z, H=3.5, posts=6.0):
        """Bannister on a straight edge at floor level z: balusters, posts, bottom bar (steel) and an oak rail."""
        (x0, y0), (x1, y1) = p0, p1; Lg = math.hypot(x1 - x0, y1 - y0)
        if Lg < .3: return [], [], []
        u = ((x1 - x0) / Lg, (y1 - y0) / Lg); pt = lambda s: (x0 + u[0] * s, y0 + u[1] * s)
        def bar(s0, s1, w, z0, z1):
            (a0, b0), (a1, b1) = pt(s0), pt(s1); return box(min(a0, a1) - w / 2, min(b0, b1) - w / 2, z0, max(a0, a1) + w / 2, max(b0, b1) + w / 2, z1)
        BL = [bar(s, s, .055, z + .25, z + H - .1) for s in np.arange(.2, Lg - .1, .375)] + [bar(0, Lg, .06, z + .18, z + .25)]
        PO = [bar(s, s, .16, z, z + H - .1) for s in np.linspace(0, Lg, max(2, round(Lg / posts) + 1))]
        return BL, PO, [bar(-.06, Lg + .06, .26, z + H - .14, z + H)]

    def stair(self, s):
        """Treads, structure and rails of one stair from model.stairs."""
        T, ST, RL, BL = [], [], [], []; n, rise, z0, z1 = s["n"], s["rise"], s["z0"], s["z1"]
        if s["kind"] == "curved":
            c, r0, r1 = s["c"], s["r0"], s["r1"]; a0, a1 = math.radians(s["a0"]), math.radians(s["a1"]); da = (a1 - a0) / (n - 1)
            ang = (lambda i: a0 + i * da) if s["turn"] == "ccw" else (lambda i: a1 - i * da)            # angle at the start of tread i, climbing
            ov = da * .12
            for i in range(n - 1):
                zt = z0 + (i + 1) * rise; ta, tb = sorted((ang(i), ang(i + 1))); ta, tb = (ta - ov, tb) if s["turn"] == "cw" else (ta, tb + ov)
                T.append(self.sector(c, r0, r1, ta, tb, zt - .2, zt)); ST.append(self.sector(c, (r0 + r1) / 2 - .35, (r0 + r1) / 2 + .35, min(ang(i), ang(i + 1)), max(ang(i), ang(i + 1)) + .002, zt - .85, zt - .2))
            for r in (r0 + .12, r1 - .12):
                q = [(c[0] + r * math.cos(ang(i)), c[1] + r * math.sin(ang(i)), z0 + i * rise + 3.0) for i in np.linspace(0, n - 1, 6 * n)]
                q = [(x, y, z0 + 3.0 + (t / (n - 1)) * (z1 - z0)) for (x, y, _), t in zip(q, np.linspace(0, n - 1, 6 * n))]; RL.append(self.sweep(q, .22, .14))
                for i in range(n - 1):
                    t = (ang(i) + ang(i + 1)) / 2; x, y = c[0] + r * math.cos(t), c[1] + r * math.sin(t); zt = z0 + (i + 1) * rise
                    BL.append(box(x - .03, y - .03, zt, x + .03, y + .03, z0 + 3.0 + ((i + .5) / (n - 1)) * (z1 - z0) - .07))
        elif s["kind"] == "spiral":
            c, r = s["c"], s["r"]; da = 2 * math.pi / s["per_turn"]
            ST.append(Manifold.cylinder(z1 - z0 + 3.2, .3, quality=24).translate((c[0], c[1], z0)))
            for i in range(n - 1):
                zt = z0 + (i + 1) * rise; T.append(self.sector(c, .25, r, i * da, (i + 1.12) * da, zt - .17, zt))
                t = (i + .5) * da; x, y = c[0] + (r - .12) * math.cos(t), c[1] + (r - .12) * math.sin(t); BL.append(box(x - .03, y - .03, zt, x + .03, y + .03, zt + 2.9))
            q = [(c[0] + (r - .12) * math.cos(t * da), c[1] + (r - .12) * math.sin(t * da), z0 + rise + 3.0 + t * rise) for t in np.linspace(0, n - 1.5, 10 * n)]; RL.append(self.sweep(q, .2, .12))
        else:
            x0, y0, x1, y1 = s["rect"]; run = s["run"]; d = s["down"]; ax = 1 if d[1] == "y" else 0; lo, hi = (y0, y1) if ax else (x0, x1)
            bottom = hi if d[0] == "+" else lo; sg = -1 if d[0] == "+" else 1                                # climbing from the bottom end goes this way
            for i in range(n - 1):
                zt = z0 + (i + 1) * rise; u0, u1 = sorted((bottom + sg * i * run, bottom + sg * (i + 1) * run)); u0 -= .1 * (sg < 0); u1 += .1 * (sg > 0)
                T.append(box(x0, u0, zt - .2, x1, u1, zt) if ax else box(u0, y0, zt - .2, u1, y1, zt))
            far = bottom + sg * (n - 1) * run
            for w0 in ((x0, x0 + .15), (x1 - .15, x1)) if ax else ((y0, y0 + .15), (y1 - .15, y1)):            # two plate stringers
                pts = [(bottom - sg * .3, z0 - .1), (bottom, z0 - .1), (far, z1 - .3), (far, z1 - .05), (far - sg * .4, z1 - .05), (bottom, z0 + .6), (bottom - sg * .3, z0 + .6)]
                pr = CrossSection([_ccw([(u, z) for u, z in pts])]); m = Manifold.extrude(pr, w0[1] - w0[0])
                ST.append(_xf(m, np.array([[0, 0, 1, w0[0]], [1, 0, 0, 0], [0, 1, 0, 0]], float)) if ax else _xf(m, np.array([[1, 0, 0, 0], [0, 0, 1, w0[0]], [0, 1, 0, 0]], float)))
            sides = (x0 + .1, x1 - .1) if s.get("floating") else ((x0 + .1,) if ax else (y0 + .1,))
            for v in sides:
                q = [(v, bottom + sg * t, z0 + 3.0 + (t / ((n - 1) * run)) * (z1 - z0)) if ax else (bottom + sg * t, v, z0 + 3.0 + (t / ((n - 1) * run)) * (z1 - z0)) for t in np.linspace(0, (n - 1) * run, 12)]
                RL.append(self.sweep(q, .2, .12))
                for i in range(n - 1):
                    u = bottom + sg * (i + .5) * run; zt = z0 + (i + 1) * rise; zr = z0 + 3.0 + ((i + .5) / (n - 1)) * (z1 - z0)
                    BL.append(box(v - .03, u - .03, zt, v + .03, u + .03, zr - .07) if ax else box(u - .03, v - .03, zt, u + .03, v + .03, zr - .07))
        return union(T), union(ST), union(RL), union(BL)

    def interior(self):
        h = self.h; f = h.fin; W = h.p["plan"]["wing"]; a, b = h.hall_x; lv = h.lv; B, A = lv["basement"], lv["attic"]; L, D = h.L, h.D; e = .015
        Z = {"basement": B, "main": lv["main"], "second": lv["second"], "attic": A}
        win = self.cuts + box(h.glass["x0"], -.5, h.glass["z0"] - .28, h.glass["x1"], 1.2, h.glass["z1"])
        def liner(x0, x1, z0, z1): return box(x0, 0, z0, x1, D, z1) - box(x0 + f, f, z0 - 1, x1 - f, D - f, z1 + 1)
        th_y = next(r for r in h.rooms if r.name == "Movie theater").rects[0][3] + .1
        wings = ((0, W), (b + 2, L)); attic = lambda m: m ^ self.under
        Dw = [liner(x0, x1, z, z + 12) for x0, x1 in wings for z in (0, 14)] + [attic(liner(x0, x1, A, A + 9)) for x0, x1 in wings] + [liner(a, b, 0, lv["hall_ceiling"]), attic(liner(a, b, A, A + 9))]
        Dw += [liner(0, W, B, B + 12), liner(a, b, B, B + 12) - box(56.25, -1, B - 1, b + 1, D + 1, 0)]
        th = liner(0, W, B, B + 12) ^ box(-1, -1, B - 1, W + 1, th_y, 0); self.add("theater_walls", "theater_wall", th - win)
        self.add("drywall_shell", "drywall", union(Dw) - win - box(-1, -1, B - 1, W + 1, th_y, -1))
        for lvl, z0 in Z.items():
            P = union([box(p.x0, p.y0, z0, p.x1, p.y1, z0 + 12) for p in h.partitions if p.level == lvl])
            if lvl == "attic": P = attic(union([box(p.x0, p.y0, z0, p.x1, p.y1, z0 + 30) for p in h.partitions if p.level == lvl]))
            C = union([box(d.x - d.w / 2, d.y - .6, z0 - .1, d.x + d.w / 2, d.y + .6, z0 + d.h) if d.axis == "x" else box(d.x - .6, d.y - d.w / 2, z0 - .1, d.x + .6, d.y + d.w / 2, z0 + d.h) for d in h.doors if d.level == lvl])
            self.add(f"partitions_{lvl}", "drywall", P - C)
            T = []
            for d in h.doors:
                if d.level != lvl: continue
                c = .3; ax = (lambda u0, u1, v0, v1, z_0, z_1: box(d.x + u0, d.y + v0, z_0, d.x + u1, d.y + v1, z_1)) if d.axis == "x" else (lambda u0, u1, v0, v1, z_0, z_1: box(d.x + v0, d.y + u0, z_0, d.x + v1, d.y + u1, z_1))
                for s_ in (-1, 1): T.append(ax(s_ * d.w / 2 - (.04 if s_ > 0 else c), s_ * d.w / 2 + (c if s_ > 0 else .04), -.31, .31, z0, z0 + d.h + c))
                T.append(ax(-d.w / 2 - c, d.w / 2 + c, -.31, .31, z0 + d.h - .04, z0 + d.h + c))
            self.add(f"door_trim_{lvl}", "oak", union(T))
        # floors: one slab per room, by finish; holes where stairs pass through
        holes = {lv_: [] for lv_ in Z}
        for s in h.stairs:
            up = s["levels"][-1]
            if s["kind"] == "spiral": holes[up].append(Manifold.cylinder(4, s["r"] + .25, quality=48).translate((s["c"][0], s["c"][1], Z[up] - 2)))
            elif s["kind"] == "straight": x0, y0, x1, y1 = s["rect"]; holes[up].append(box(x0 - .05, y0 - .05, Z[up] - 2, x1 + .05, y1 + .05, Z[up] + 2))
        FL = {"flags": [], "oak_floor": [], "carpet": []}; TH = []
        for r in h.rooms:
            z = Z[r.level]; m = "carpet" if r.name == "Movie theater" else "flags" if r.name in self.FLAGS or r.finish != "finished" else "oak_floor"
            for q in r.rects: g = self._grown(q, r.level); FL[m].append(box(g[0], g[1], z - .17, g[2], g[3], z) - union(holes[r.level]))
        for d in h.doors:
            z = Z[d.level]; TH.append(box(d.x - d.w / 2, d.y - .3, z - .17, d.x + d.w / 2, d.y + .3, z + e) if d.axis == "x" else box(d.x - .3, d.y - d.w / 2, z - .17, d.x + .3, d.y + d.w / 2, z + e))
        for o in h.openings:
            if o.wall in ("CW", "CE") and o.kind in ("xdoor", "arch"): x0 = W if o.wall == "CW" else b; TH.append(box(x0 - f - .02, o.c - o.w / 2, o.z0 - .17, x0 + 2 + f + .02, o.c + o.w / 2, o.z0 + e))
            elif o.kind == "door": TH.append(box(o.c - o.w / 2 + .02, D - f - .02, o.z0 - .2, o.c + o.w / 2 - .02, D + h.tw - .02, o.z0 + e))
        self.add("floor_flags", "flags", union(FL["flags"])); self.add("floor_oak", "oak_floor", union(FL["oak_floor"])); self.add("floor_theater", "carpet", union(FL["carpet"])); self.add("thresholds", "flags", union(TH))
        # ceilings: flat in the rooms, one at 24 ft over the hall; the attic shows the sandstone planks and ribs
        CE, DK = [], []
        for r in h.rooms:
            if r.level == "attic" or r.finish != "finished" or r.name == "Movie theater": continue
            for q in r.rects:
                g = self._grown(q, r.level)
                if r.level == "second" and q[0] >= a and q[2] <= b: DK.append(box(g[0], g[1], 12.1, g[2], g[3], 13.83)); continue          # gallery and bridge decks
                if r.ceiling >= 20: continue
                z = Z[r.level] + r.ceiling; CE.append(box(g[0], g[1], z, g[2], g[3], z + .1))
        CE.append(box(a, 0, lv["hall_ceiling"], b, D, lv["hall_ceiling"] + .1) - union(holes["attic"]))
        self.add("ceilings", "ceiling", union(CE)); self.add("ceiling_theater", "dark_panel", box(0, 0, B + 12, W, th_y, B + 12.1))
        deck = union(DK); self.add("gallery_deck_under", "drywall", deck)
        grow = union([box(*(np.array(m.bounding_box()[:3]) - (.2, .2, .2)), *(np.array(m.bounding_box()[3:]) + (.2, .2, .2))) for m in DK])
        self.add("gallery_fascia", "oak", (grow - union([box(*(np.array(m.bounding_box()[:3]) - (0, 0, 1)), *(np.array(m.bounding_box()[3:]) + (0, 0, 1))) for m in DK])) ^ box(a, -1, 11.9, b, D + 1, 14.02))
        # bannisters round the H, and round the attic stair opening
        hx0, hx1 = a + f, b - f; g = 6.0; tip = D / 2 + h.GALLERY_TIP; by0, by1 = D / 2 - 3, D / 2 + 3
        cs = [s for s in h.stairs if s["kind"] == "curved"]; at = next(s for s in h.stairs if s["name"] == "Attic stair")
        land = [(s["c"][0] - s["r1"], s["c"][0] - s["r0"]) if s["turn"] == "ccw" else (s["c"][0] + s["r0"], s["c"][0] + s["r1"]) for s in cs]
        E2 = [((hx0 + g, f), (hx0 + g, by0)), ((hx0 + g, by1), (hx0 + g, tip)), ((hx1 - g, f), (hx1 - g, by0)), ((hx1 - g, by1), (hx1 - g, tip)),
              ((hx0 + g, by0), (hx1 - g, by0)), ((hx0 + g, by1), (at["rect"][0], by1)), ((at["rect"][2], by1), (hx1 - g, by1)),
              ((max(land[0][1], hx0), tip), (hx0 + g, tip)), ((hx1 - g, tip), (min(land[1][0], hx1), tip))]
        x0, y0, x1, y1 = at["rect"]; EA = [((x0 - .05, y0 - .05), (x1 + .05, y0 - .05)), ((x0 - .05, y0 - .05), (x0 - .05, y1 - 3)), ((x1 + .05, y0 - .05), (x1 + .05, y1 - 3))]
        BL, PO, RA = [], [], []
        for E_, z in ((E2, lv["second"]), (EA, A)):
            for p0, p1 in E_: q = self.guard(p0, p1, z); BL += q[0]; PO += q[1]; RA += q[2]
        self.add("bannister_balusters", "black_steel", union(BL)); self.add("bannister_posts", "black_steel", union(PO)); self.add("bannister_rail", "oak", union(RA))
        # stairs
        for s in h.stairs:
            nm = s["name"].lower().replace(" ", "_"); T, ST, RL, BL = self.stair(s)
            self.add(f"{nm}_treads", "oak", T); self.add(f"{nm}_structure", "black_steel" if s["kind"] != "spiral" else "stainless", ST); self.add(f"{nm}_rail", "oak", RL); self.add(f"{nm}_balusters", "black_steel", BL)
        # steel and joists left showing in the unfinished basement; posts at mid-depth carry the floor beams
        sb = h.p["steel_sections"]["B2"]; d, bf = sb["d"] / 304.8, sb["b"] / 304.8; BM = []
        for g_ in [x for x in h.frames if x > 56.25]:
            BM += [box(g_ - bf / 2, 0, -.27, g_ + bf / 2, D, -.17), box(g_ - bf / 2, 0, -.17 - d, g_ + bf / 2, D, -.07 - d), box(g_ - .03, 0, -.1 - d, g_ + .03, D, -.2), box(g_ - .25, D / 2 - .25, B, g_ + .25, D / 2 + .25, -.17 - d)]
        self.add("steel_beams_basement", "stainless", union(BM)); J = []
        for x0, x1 in ((56.25, b), (b + 2, L)):
            for k in range(1, int(D / 1.333) + 1): J.append(box(x0, k * 1.333 - .06, -.95, x1, k * 1.333 + .06, -.18))
        self.add("joists_basement", "lumber", union(J))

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
        for o in h.openings:
            if o.wall not in "WE": continue
            x0, x1 = (.05, .4) if o.wall == "W" else (h.L - .4, h.L - .05); a, b, z0, z1 = o.c - o.w / 2, o.c + o.w / 2, o.z0, o.z1
            fr = box(x0, a, z0, x1, b, z1) - box(x0 - 1, a + w, z0 + w, x1 + 1, b - w, z1 - w); m = (a + b) / 2; fr += box(x0, m - .1, z0, x1, m + .1, z1) + box(x0, a, z0 + 2.4, x1, b, z0 + 2.6)
            F.append(fr); xm = (x0 + x1) / 2; G.append(box(xm - .02, a + .1, z0 + .05, xm + .02, b - .1, z1 - .1))
            fall = math.tan(math.radians(10)); sg_ = 1 if o.wall == "W" else -1; xx = (lambda v: v) if sg_ > 0 else (lambda v: h.L - v)
            sill = prism_x([(xx(-.01), z0 - .6), (xx(-.01), z0 + .02), (xx(-.4), z0 + .02), (xx(-3.8), z0 - 3.4 * fall), (xx(-3.8), z0 - .75), (xx(-3.5), z0 - .75)], a + .02, b - .02)
            S_.append(_xf(sill, np.array([[0, 1, 0, 0], [1, 0, 0, 0], [0, 0, 1, 0]], float)))
        g = h.glass; Z0, Z1, yg = g["z0"], g["z1"], g["y"]; fr, gb, e = [], [], .04             # e: frame let into a rebate in the pier
        for a, b in h.glass_bays:
            fr += [box(a - e, yg - .16, Z0 - .28, a + .14, yg + .18, Z1 + e), box(b - .14, yg - .16, Z0 - .28, b + e, yg + .18, Z1 + e), box(a, yg - .16, Z0 - .28, b, yg + .18, Z0 + .07), box(a, yg - .16, Z1 - .18, b, yg + .18, Z1 + e)]
            fr += [box(a + k * (b - a) / 3 - .1, yg - .2, Z0, a + k * (b - a) / 3 + .1, yg + .2, Z1) for k in (1, 2)] + [box(a, yg - .14, z - .08, b, yg + .16, z + .08) for z in (8, 15.25)]; gb.append(box(a, yg - .02, Z0, b, yg + .02, Z1))
        self.add("window_frames", "bronze", union(F + fr)); self.add("glass", "glass", union(G)); self.add("glass_big", "glass", union(gb))
        z0 = h.glass["z0"]
        for a, b in h.glass_bays: S_.append(prism_x([(-.01, z0 - .6), (-.01, z0 + .22), (-.4, z0 + .22), (-3.8, z0 - .38), (-3.8, z0 - .8)], a + .02, b - .02))
        self.add("granite_sills", "granite_smooth", union(S_))
        D_ = h.D; fd = next(o for o in h.openings if o.id == "D01"); md = next(o for o in h.openings if o.id == "D02")
        self.add("door_front_L", "oak_door", box(fd.c - 3.0, D_ - .35, .05, fd.c - .03, D_ - .15, 8.0)); self.add("door_front_R", "oak_door", box(fd.c + .03, D_ - .35, .05, fd.c + 3.0, D_ - .15, 8.0))
        self.add("door_mud", "oak_door", box(md.c - 1.5, D_ - .35, .05, md.c + 1.5, D_ - .15, 8.0))

    def ground(self):
        h = self.h; g = h.lv["grade"]
        outer = box(-16, -27, g - .6, h.L + 16, h.D + 24, g - .02) - box(-h.tw - .02, -h.tw - .02, g - 2, h.L + h.tw + .02, h.D + h.tw + .02, g + 2)
        self.add("apron", "flags_out", outer); self.add("walk", "flags_out", box(49, h.D + 24, g - .6, 63, h.D + 120, g - .03))
        D = h.D; gx = h.glass; self.add("porch", "flags_out", box(gx["x0"], -17.5, g - .3, gx["x1"], -3.5, g + .9))
        fd = next(o for o in h.openings if o.id == "D01"); md = next(o for o in h.openings if o.id == "D02"); y = D + 3.4
        self.add("entry_steps", "granite_smooth", union([box(fd.c - fd.w / 2, y, g - .3, fd.c + fd.w / 2, y + 3.6, g + 1.35), box(fd.c - fd.w / 2, y + 3.6, g - .3, fd.c + fd.w / 2, y + 4.8, g + .9),
                                                        box(fd.c - fd.w / 2, y + 4.8, g - .3, fd.c + fd.w / 2, y + 6, g + .45), box(md.c - md.w / 2, y, g - .3, md.c + md.w / 2, y + 2.6, g + 1.35),
                                                        box(md.c - md.w / 2, y + 2.6, g - .3, md.c + md.w / 2, y + 3.8, g + .7)]))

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
