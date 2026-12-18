"""Solid geometry for Blender, built from the model with manifold3d. Units: feet. Writes out/scene/*.npz + model.json
The stone shell is the loose pieces of rockhouse.pieces joined into parts: every wall, pier, rib, plank and roof part is
catalogue stones in place, so what is drawn is what is built. Interior, glass and ground come from the model."""
import math
import shutil
import numpy as np
from manifold3d import Manifold, CrossSection
from .model import House, ROOT
from .stone import Joint, _ccw, block, backing, _xf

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
        self.h = h; self.parts = {}; self.under = self._under_roof(); self.cuts = self._openings(); self._shell = None

    def pieces(self, *parts, faces=None):
        """Union of the loose pieces that belong to the named parts (and, if given, to walls with these face letters)."""
        if self._shell is None:
            from .pieces import Shell
            self._shell = Shell(self.h)
        return union([p.m for p in self._shell.P if p.part in parts and (faces is None or p.key[2] in faces)])

    def add(self, name, mat, m):
        if not m.is_empty(): self.parts[name] = (mat, m)

    def _under_roof(self):
        h = self.h; z = h.z_plank
        D = h.D; return prism_x([(-60, -30), (D + 60, -30), (D + 60, z(-60)), (D / 2, z(D / 2)), (-60, z(-60))], -20, h.L + 20)

    def arch_cut(self, o, x0, x1, grow=0.0):
        w, z1 = o.w / 2 + grow, o.z1 + grow; sp = 8.0; r = z1 - sp; R = (w * w + r * r) / (2 * r); a0 = math.asin(w / R)
        pts = [(o.c - w, -.01), (o.c + w, -.01)] + [(o.c + R * math.sin(a0 - 2 * a0 * i / 24), z1 - R + R * math.cos(a0 - 2 * a0 * i / 24)) for i in range(25)]
        return prism_x(pts, x0, x1)

    def cut(self, o, g=0.0):
        """The air an opening cuts through its wall, grown g along the wall and up (and down, for a window sill)."""
        h = self.h; w = o.w / 2 + g; z0 = o.z0 - (g if o.kind in ("window", "bigwindow") else 0); z1 = o.z1 + g
        if o.wall == "S": return box(o.c - w, -h.tw - 1, z0, o.c + w, 1.5, z1)
        if o.wall == "N": return box(o.c - w, h.D - 1.5, z0, o.c + w, h.D + h.tw + 1, z1)
        if o.wall == "W": return box(-h.tw - 1, o.c - w, z0, 1.5, o.c + w, z1)
        if o.wall == "E": return box(h.L - 1.5, o.c - w, z0, h.L + h.tw + 1, o.c + w, z1)
        x0 = h.p["plan"]["wing"] if o.wall == "CW" else h.hall_x[1]; x1 = x0 + 2
        return self.arch_cut(o, x0 - 1.2, x1 + 1.2, g) if o.kind == "arch" else box(x0 - 1.2, o.c - w, z0, x1 + 1.2, o.c + w, z1)

    def _openings(self): return union([self.cut(o) for o in self.h.openings])

    # ---------------------------------------------------------------- stone
    def stone(self):
        """Sandstone walls with the cross walls, the granite skin with its plinth, heads and baffles by wall, piers, roof
        slopes (bars and the granite eave planks), ridge saddles, planks and ribs."""
        P = self.pieces
        self.add("sandstone_walls", "sandstone", P("sandstone_walls")); self.add("granite_wall_SN", "granite", P("granite_wall", faces="SN"))
        self.add("granite_gable_W", "granite", P("granite_wall", faces="W")); self.add("granite_gable_E", "granite", P("granite_wall", faces="E"))
        self.add("granite_piers", "granite", P("granite_piers")); self.add("granite_roof_S", "granite_roof", P("granite_roof_S")); self.add("granite_roof_N", "granite_roof", P("granite_roof_N"))
        self.add("granite_ridge", "granite_roof", P("granite_ridge")); self.add("sandstone_planks", "sandstone", P("sandstone_planks")); self.add("sandstone_ribs", "sandstone", P("sandstone_ribs"))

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
    def loft(R):
        """Closed solid through rings of points R (n rings x k points, all wound the same way, each ring convex): sweeps and glass panels."""
        from manifold3d import Mesh
        R = np.asarray(R, float); n, k = R.shape[:2]; e = k * (n - 1)
        F = [tri for i in range(n - 1) for j in range(k) for tri in ((k * i + j, k * i + k + j, k * i + k + (j + 1) % k), (k * i + j, k * i + k + (j + 1) % k, k * i + (j + 1) % k))]
        F += [(0, j, j + 1) for j in range(1, k - 1)] + [(e, e + j + 1, e + j) for j in range(1, k - 1)]
        for FF in (F, [f[::-1] for f in F]):
            try: m = Manifold(Mesh(vert_properties=R.reshape(-1, 3).astype(np.float32), tri_verts=np.array(FF, np.uint32)))
            except Exception: continue
            if not m.is_empty() and m.volume() > 0: return m
        return Manifold()

    @staticmethod
    def frames(P):
        """Unit plan tangents and left normals along the points P."""
        P = np.asarray(P, float); t = np.gradient(P[:, :2], axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; return t, np.c_[-t[:, 1], t[:, 0]]

    @staticmethod
    def sweep(P, w, hh, k=0):
        """A w x hh rectangle (or, with k, a k-sided ellipse) swept along the points P (horizontal frames): rails, caps, shoes and stringers."""
        P = np.asarray(P, float); nr = Scene.frames(P)[1]
        Q = [(su * w / 2, sv * hh / 2) for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))] if not k else [(w / 2 * math.cos(a), hh / 2 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, k, endpoint=False)]
        return Scene.loft([[(p[0] + u * q[0], p[1] + u * q[1], p[2] + v) for u, v in Q] for p, q in zip(P, nr)])

    @staticmethod
    def sector(c, r0, r1, t0, t1, z0, z1, k=8):
        """Annular sector (angles in radians) between heights z0 and z1."""
        t = np.linspace(t0, t1, k); P = np.r_[np.c_[c[0] + r1 * np.cos(t), c[1] + r1 * np.sin(t)], np.c_[c[0] + r0 * np.cos(t[::-1]), c[1] + r0 * np.sin(t[::-1])]]
        return Manifold.extrude(CrossSection([_ccw(P)]), z1 - z0).translate((0, 0, z0))

    # Glass guards (ASSUMED, to confirm against OBC 9.8.8): 1070 mm (3'-6") above floor edges (gallery, bridge, openings; House.GUARD) and 900 mm (3'-0") above
    # the nosing line on stairs (stair "guard"); handrail 865-965 mm above the nosings (9.8.7.4). Laminated tempered glass about 3/4 in (2 x 10 mm plies, SGP
    # interlayer) so a broken ply still stands; 0.75 kN/m on the cap or handrail and 1.0 kN point loads (4.1.5.14). Gaps between panels stay under 4 in.
    GLASS_T, GLASS_GAP, PANEL, SHOE, CAP, RAIL_Z, RAIL_OFF = .055, .03, 4.5, (.18, .3), (.11, .1), 2.92, .27

    @staticmethod
    def glass_guard(P, zf, H=3.5, mount="shoe", drop=1.0, cap=True, hand=0.0, fix=(), zmin=None, end=(.03, .03), ext=(0, 0), sink=0.0, shoe=None, walk=None):
        """Frameless laminated glass guard along the plan polyline P [(x, y), ...] (straight edge, a stair's run or a sampled helix). zf(s) is the walking
        surface at plan length s from P[0] (floor level, or the nosing line on a stair); the guard stands to zf(s) + H. Panels about PANEL ft long with
        GLASS_GAP gaps, trimmed end ft from the ends; curved polylines give curved panels. walk(s), if given, is the walking line the height and handrail
        are measured from when zf is only the mounting line (a stringer top).
        mount "shoe": panels stand in a low bronze base shoe on the walking surface (floor edges; raked on top of a stair stringer).
        mount "face": panels hang drop ft below the walking line (not below zmin), held by bronze point fittings at fix [(s, z), ...] into tread ends.
        cap: slim bronze cap channel on the top edge (floor guards). hand: a 1 1/2 in bronze handrail on stand-off brackets through the glass, its centre
        hand ft left (+) or right (-) of the direction of P (stairs). ext: shoe and cap run on past each end (to close corners).
        Returns (glass, metal, rail): lists of Manifolds for the "glass" material, the shoe/cap/fittings and the handrail."""
        P = np.asarray(P, float)[:, :2]; L_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; Lg = L_[-1]
        if Lg < .3: return [], [], []
        T, G, gp = Scene.GLASS_T, Scene.GLASS_GAP, Scene.PANEL
        def at(S):                                                                   # points at plan lengths S, with P's own vertices kept between them
            S = np.unique(np.r_[S, L_[(L_ > min(S)) & (L_ < max(S))]]); return np.c_[np.interp(S, L_, P[:, 0]), np.interp(S, L_, P[:, 1])], S
        def ends(a, b):                                                              # P run on along its end tangents
            Q, S = at([0, Lg]); t0, t1 = (Q[1] - Q[0]) / np.linalg.norm(Q[1] - Q[0]), (Q[-1] - Q[-2]) / np.linalg.norm(Q[-1] - Q[-2])
            return np.vstack([Q[:1] - a * t0][:a > 0] + [Q] + [Q[-1:] + b * t1][:b > 0]), np.r_[[S[0] - a][:a > 0], S, [S[-1] + b][:b > 0]]
        zs = lambda S, f=zf: np.array([f(min(max(x, 0), Lg)) for x in S]); zw = lambda S: zs(S, walk or zf); gl, mt, rl = [], [], []
        s0, s1 = end[0], Lg - end[1]; n = max(1, round((s1 - s0 + G) / (gp + G))); pl = (s1 - s0 - (n - 1) * G) / n
        lo = (lambda S: zs(S) + .03) if mount == "shoe" else (lambda S: np.maximum(zs(S) - drop, -1e9 if zmin is None else zmin))
        top = lambda S: zw(S) + H - (.07 if cap else 0)                             # into the cap channel
        for i in range(n):
            Q, S = at(np.linspace(s0 + i * (pl + G), s0 + i * (pl + G) + pl, 2)); nr = Scene.frames(Q)[1]; zb, zt = lo(S), top(S)
            gl.append(Scene.loft([[(*(q - u * T / 2 * m), z) for u, z in ((-1, b), (1, b), (1, t), (-1, t))] for q, m, b, t in zip(Q, nr, zb, zt)]))
        Q, S = ends(*ext); z = zs(S)
        sw, sh = shoe or Scene.SHOE
        if mount == "shoe": mt.append(Scene.sweep(np.c_[Q, z + (sh - sink) / 2], sw, sh + sink))
        if cap: mt.append(Scene.sweep(np.c_[Q, zw(S) + H - Scene.CAP[1] / 2], Scene.CAP[0], Scene.CAP[1]))
        for s, zz in fix:                                                            # point fittings: a 2 in disc each side of the glass, bolted through
            Q, _ = at([max(s - .01, 0), min(s + .01, Lg)]); q = Q.mean(0); m = Scene.frames(Q)[1].mean(0); m /= np.linalg.norm(m)
            mt.append(Scene.sweep([(*(q - m * (T / 2 + .045)), zz), (*(q + m * (T / 2 + .045)), zz)], .17, .17, k=12))
        if hand:
            Q, S = at(np.linspace(0, Lg, max(2, int(Lg / .4) + 1))); nr = Scene.frames(Q)[1]; zr = zw(S) + Scene.RAIL_Z
            rl.append(Scene.sweep(np.c_[Q + hand * nr, zr], .125, .125, k=10))
            for i in range(n):                                                       # two stand-off brackets a panel, through the glass
                for f in (.25, .75):
                    s = s0 + i * (pl + G) + f * pl; Q, S = at([max(s - .01, 0), min(s + .01, Lg)]); q = Q.mean(0); m = Scene.frames(Q)[1].mean(0); m /= np.linalg.norm(m); zz = (walk or zf)(s) + Scene.RAIL_Z - .03
                    rl.append(Scene.sweep([(*(q - m * np.sign(hand) * (T / 2 + .03)), zz), (*(q + m * (hand - np.sign(hand) * .03)), zz)], .055, .055, k=8))
        return gl, mt, rl

    def stair(self, s):
        """Treads, structure and glass guards of one stair from model.stairs: (treads, structure, glass, shoe and fittings, handrail)."""
        T, ST, GL, MT, RL = [], [], [], [], []; n, rise, z0, z1, H = s["n"], s["rise"], s["z0"], s["z1"], s["guard"]
        left = lambda P, q: math.copysign(1, (P[1][0] - P[0][0]) * (q[1] - P[0][1]) - (P[1][1] - P[0][1]) * (q[0] - P[0][0]))   # +1: q lies left of P's start
        def guard(P, zf, q, **k):                                                    # q: a point on the stair, so the handrail goes on its side of the glass
            g, m, r = self.glass_guard(P, zf, k.pop("H", H), hand=self.RAIL_OFF * left(P, q), **k); GL.extend(g); MT.extend(m); RL.extend(r)
        def helix(c, ang, r, rm):                                                     # glass just outside the tread ends, on a fitting into every tread
            u = np.linspace(0, n - 1, 8 * n); P = [(c[0] + r * math.cos(ang(x)), c[1] + r * math.sin(ang(x))) for x in u]; k = abs(ang(1) - ang(0)) * r
            guard(P, lambda q: z0 + rise + q / k * rise, (c[0] + rm * math.cos(ang(0)), c[1] + rm * math.sin(ang(0))), mount="face", cap=False, zmin=z0 + .02, end=(.03, .25),
                  fix=[((i + .5) * k, z0 + (i + 1) * rise - .1) for i in range(n - 1)])
        if s["kind"] == "curved":
            c, r0, r1 = s["c"], s["r0"], s["r1"]; a0, a1 = math.radians(s["a0"]), math.radians(s["a1"]); da = (a1 - a0) / (n - 1)
            ang = (lambda i: a0 + i * da) if s["turn"] == "ccw" else (lambda i: a1 - i * da)            # angle at the start of tread i, climbing
            ov = da * .12
            for i in range(n - 1):
                zt = z0 + (i + 1) * rise; ta, tb = sorted((ang(i), ang(i + 1))); ta, tb = (ta - ov, tb) if s["turn"] == "cw" else (ta, tb + ov)
                T.append(self.sector(c, r0, r1, ta, tb, zt - .2, zt)); ST.append(self.sector(c, (r0 + r1) / 2 - .35, (r0 + r1) / 2 + .35, min(ang(i), ang(i + 1)), max(ang(i), ang(i + 1)) + .002, zt - .85, zt - .2))
            for r in (r0 - .075, r1 + .075): helix(c, ang, r, (r0 + r1) / 2)
        elif s["kind"] == "spiral":
            c, r = s["c"], s["r"]; da = 2 * math.pi / s["per_turn"]
            ST.append(Manifold.cylinder(z1 - z0 + 3.2, .3, quality=24).translate((c[0], c[1], z0)))
            for i in range(n - 1):
                zt = z0 + (i + 1) * rise; T.append(self.sector(c, .25, r, i * da, (i + 1.12) * da, zt - .17, zt))
            helix(c, lambda x: x * da, r + .075, r * .62)
        else:
            x0, y0, x1, y1 = s["rect"]; run = s["run"]; d = s["down"]; ax = 1 if d[1] == "y" else 0; lo, hi = (y0, y1) if ax else (x0, x1)
            bottom = hi if d[0] == "+" else lo; sg = -1 if d[0] == "+" else 1                                # climbing from the bottom end goes this way
            a, b = ((x0 + .15, x1 - .15) if ax else (y0 + .15, y1 - .15))                                     # treads stop at the stringers' inner faces
            for i in range(n - 1):
                zt = z0 + (i + 1) * rise; u0, u1 = sorted((bottom + sg * i * run, bottom + sg * (i + 1) * run)); u0 -= .1 * (sg < 0); u1 += .1 * (sg > 0)
                T.append(box(a, u0, zt - .2, b, u1, zt) if ax else box(u0, a, zt - .2, u1, b, zt))
            far = bottom + sg * (n - 1) * run; Lr = (n - 1) * run
            for w0 in ((x0, x0 + .15), (x1 - .15, x1)) if ax else ((y0, y0 + .15), (y1 - .15, y1)):            # two plate stringers
                pts = [(bottom - sg * .3, z0 - .1), (bottom, z0 - .1), (far, z1 - .3), (far, z1 - .05), (far - sg * .4, z1 - .05), (bottom, z0 + .6), (bottom - sg * .3, z0 + .6)]
                pr = CrossSection([_ccw([(u, z) for u, z in pts])]); m = Manifold.extrude(pr, w0[1] - w0[0])
                ST.append(_xf(m, np.array([[0, 0, 1, w0[0]], [1, 0, 0, 0], [0, 1, 0, 0]], float)) if ax else _xf(m, np.array([[1, 0, 0, 0], [0, 0, 1, w0[0]], [0, 1, 0, 0]], float)))
            mid = ((x0 + x1) / 2, (bottom + far) / 2) if ax else ((bottom + far) / 2, (y0 + y1) / 2)
            for v in ((x0 + .075, x1 - .075) if ax else (y0 + .075, y1 - .075))[:2 if s.get("floating") else 1]:   # glass in a raked shoe on the stringer top
                P = [(v, u) if ax else (u, v) for u in (bottom, far - sg * .4, far)]                              # the stringer top rakes, then runs level .4 ft
                guard(P, lambda q: z0 + .6 + min(q / (Lr - .4), 1) * (z1 - .65 - z0), mid, walk=lambda q: z0 + rise + q * rise / run, cap=False, shoe=(.15, .25))
        return union(T), union(ST), union(GL), union(MT), union(RL)

    def rib_casings(self, RB, win, Z):
        """Where a stone rib springs into a finished room below the attic, a hollow drywall casing boxes its haunch in: from just inside
        the window frames up to the ceiling, its soffit sloped c + t under the stone, hollow c clear of it. Ribs that spring from bare
        stone piers (the hall's glass wall) and the hall's north ribs, in the exposed sandstone, stay bare. Returns (casings, their outer solids)."""
        h = self.h; D = h.D; c, t, yi = .08, .05, .41; K, O = [], []
        def hull(m, d, xs=None):
            V = np.asarray(m.to_mesh().vert_properties)[:, :3]; g = (-d, d); P = (V[:, None] + np.array([(i, j, k) for i in ((0,) if xs else g) for j in g for k in g])[None]).reshape(-1, 3)
            return Manifold.hull_points(np.r_[np.c_[np.full(len(P), xs[0]), P[:, 1:]], np.c_[np.full(len(P), xs[1]), P[:, 1:]]] if xs else P)
        for g_ in h.frames:
            for sd in (0, 1):
                yy = (lambda a_, b_: (a_, b_)) if sd == 0 else (lambda a_, b_: (D - b_, D - a_)); py = .3 if sd == 0 else D - .3
                zc = max([Z[r.level] + r.ceiling for r in h.rooms if r.level in ("main", "second") and r.finish == "finished" and Z[r.level] < 20 < Z[r.level] + r.ceiling
                          for q in r.rects if q[0] < g_ + 1.5 and q[2] > g_ - 1.5 and (q[1] <= h.fin + .01 if sd == 0 else q[3] >= D - h.fin - .01)], default=None)
                if zc is None or not (win ^ box(g_ - .05, py - .05, 21, g_ + .05, py + .05, 21.1)).is_empty() or h.hall_x[0] < g_ < h.hall_x[1]: continue     # hall ribs stay bare (owner, 2026-12-18)
                y0, y1 = yy(0, D / 2); Rp = RB ^ box(g_ - 2, y0, Z["second"], g_ + 2, y1, zc + .5)
                if Rp.is_empty(): continue
                bb = Rp.bounding_box(); xs = (bb[0] - c - t, bb[3] + c + t); y0, y1 = yy(yi, D / 2); out = hull(Rp, c + t, xs) ^ box(xs[0], y0, 0, xs[1], y1, zc)
                K.append(out - hull(Rp, c)); O.append(out)
        return union(K), union(O)

    # ---------------------------------------------------------------- exposed sandstone (owner, 2026-12-18)
    JOINT, SKIN, BED = .03, .04, .03                  # ft: joint between dressed faces (3/8 in), raked this deep (1/2 in) to a lime mortar bed this thick

    def bare_air(self, g=0.0):
        """Room air the sandstone is left bare to, grown g: {room: [solids]}. The great hall and entry (all four walls, floor to the 24 ft ceiling, the
        galleries' back walls and the open frame chases between the twin ribs included), the attic rec room the spiral stairs rise into (all four
        walls, to the roof) and the theater lobby's cross wall beside the west stair; with every opening through those faces, so its reveals are stone too. Outer basement walls keep their insulated lining."""
        h = self.h; a, b = h.hall_x; D, f, lv = h.D, h.fin, h.lv; B = lv["basement"]
        R = {"Great hall": [box(a - g, -g, lv["main"] - g, b + g, D + g, lv["hall_ceiling"] + g)] + [box(x - .5 - g, y0, lv["main"] - g, x + .5 + g, y1, lv["hall_ceiling"] + g) for x in h.hall_lines
              for y0, y1 in ((-h.ts - .01, 0), (D, D + h.ts + .01))], "Rec room": [box(a - g, -g, lv["attic"] - g, b + g, D + g, lv["attic"] + 40)],
             "Theater lobby": [box(a - g, f - g, B - g, a + f, D - f + g, B + h.p["levels"]["ceiling"] + g)]}
        for o, r in [(o, r) for o in h.openings for r, M in R.items() if not (self.cut(o, .05) ^ M[0]).is_empty()]: R[r].append(self.cut(o, g))
        return R

    def bare(self, o):
        """True for an outer-wall opening through the bare hall walls: its frame is set in the stone reveal, not in the finish zone."""
        return o.wall in ("S", "N") and o.level in ("main", "second") and self.h.hall_x[0] < o.c < self.h.hall_x[1]

    def bare_faces(self):
        """Exposed sandstone as dressed ashlar: (faces, mortar, the stone behind). Every sandstone stone (wall or rib) within SKIN of bare air keeps
        that layer as its own solid, shrunk JOINT / 2 all round, so the joints are real and fall where the stones of rockhouse.pieces meet; behind the
        faces a BED-thick mortar layer shows in the joints; the walls and ribs lose both layers. Each face is one mesh island (per-stone texture offset)."""
        A1, A2 = (union([m for v in self.bare_air(g).values() for m in v]) for g in (self.SKIN, self.SKIN + self.BED)); bA = A2.bounding_box(); FC = []
        for p in self._shell.P:
            if p.part not in ("sandstone_walls", "sandstone_ribs"): continue
            b = p.m.bounding_box()
            if not all(b[i] < bA[i + 3] and bA[i] < b[i + 3] for i in range(3)): continue
            c = np.array([(b[i] + b[i + 3]) / 2 for i in range(3)]); sz = np.array([b[i + 3] - b[i] for i in range(3)]); k = (sz - self.JOINT) / sz
            m = (p.m.translate(tuple(-c)).scale(tuple(k)).translate(tuple(c)) ^ A1)
            if not m.is_empty() and m.volume() > 1e-5: FC.append(m)
        SW, RB = (self.parts[n][1] for n in ("sandstone_walls", "sandstone_ribs")); X = A2 - A1
        return union(FC), union([SW ^ X, RB ^ X]), (SW - A2, RB - A2)

    def expose(self):
        """Replace the bare sandstone faces by dressed stones (call after everything that is cut round the stone)."""
        FC, MO, (SW, RB) = self.bare_faces(); self.add("sandstone_ashlar", "ashlar", FC); self.add("sandstone_joints", "mortar", MO)
        self.parts["sandstone_walls"] = ("sandstone", SW); self.parts["sandstone_ribs"] = ("sandstone", RB)

    def bare_areas(self):
        """Exposed sandstone face area (sq ft) by room and face, from the face layer: {room: {face: area}}; outer walls are S, N, gables none."""
        h = self.h; a, b = h.hall_x; out = {}; FC = self.parts["sandstone_ashlar"][1] if "sandstone_ashlar" in self.parts else self.bare_faces()[0]; t = self.SKIN - self.JOINT / 2
        for r, M in self.bare_air().items():
            z0, z1 = M[0].bounding_box()[2], min(M[0].bounding_box()[5], 70)
            for nm, q in (("N", box(a - 1, h.D - .01, z0, b + 1, h.D + .2, z1)), ("S", box(a - 1, -.2, z0, b + 1, .01, z1)), ("CW", box(a - .2, -.01, z0, a + .01, h.D + .01, z1)), ("CE", box(b - .01, -.01, z0, b + .2, h.D + .01, z1))):
                v = (FC ^ q).volume() / t
                if v > 1: out.setdefault(r, {})[nm] = round(v)
        return out

    def interior(self):
        h = self.h; f = h.fin; W = h.p["plan"]["wing"]; a, b = h.hall_x; lv = h.lv; B, A = lv["basement"], lv["attic"]; L, D = h.L, h.D; e = .015
        Z = {"basement": B, "main": lv["main"], "second": lv["second"], "attic": A}
        win = self.cuts + box(h.glass["x0"], -.5, h.glass["z0"] - .28, h.glass["x1"], 1.2, h.glass["z1"])
        RB, PL = [self.parts[n][1] if n in self.parts else self.pieces(n) for n in ("sandstone_ribs", "sandstone_planks")]      # nothing finished passes through stone
        CS, CO = self.rib_casings(RB, win, Z); self.add("rib_casings", "drywall", CS); cut = RB + CO
        def liner(x0, x1, z0, z1): return box(x0, 0, z0, x1, D, z1) - box(x0 + f, f, z0 - 1, x1 - f, D - f, z1 + 1)
        th_y = next(r for r in h.rooms if r.name == "Movie theater").rects[0][3] + .1
        wings = ((0, W), (b + 2, L)); attic = lambda m: m ^ self.under
        Dw = [liner(x0, x1, z, z + 12) for x0, x1 in wings for z in (0, 14)] + [attic(liner(x0, x1, A, A + 9)) for x0, x1 in wings]          # hall, entry and rec room: bare sandstone (bare_air)
        Dw += [liner(0, W, B, B + 12), liner(a, b, B, B + 12) - box(56.25, -1, B - 1, b + 1, D + 1, 0) - box(a - 1, f, B - 1, a + f, D - f, B + 13)]
        th = liner(0, W, B, B + 12) ^ box(-1, -1, B - 1, W + 1, th_y, 0); self.add("theater_walls", "theater_wall", th - win)
        self.add("drywall_shell", "drywall", union(Dw) - win - box(-1, -1, B - 1, W + 1, th_y, -1) - cut - PL)
        for lvl, z0 in Z.items():
            P = union([box(p.x0, p.y0, z0, p.x1, p.y1, z0 + 12) for p in h.partitions if p.level == lvl])
            if lvl == "attic": P = attic(union([box(p.x0, p.y0, z0, p.x1, p.y1, z0 + 30) for p in h.partitions if p.level == lvl]))
            C = union([box(d.x - d.w / 2, d.y - .6, z0 - .1, d.x + d.w / 2, d.y + .6, z0 + d.h) if d.axis == "x" else box(d.x - .6, d.y - d.w / 2, z0 - .1, d.x + .6, d.y + d.w / 2, z0 + d.h) for d in h.doors if d.level == lvl])
            self.add(f"partitions_{lvl}", "drywall", P - C - cut)
            T = []
            for d in h.doors:
                if d.level != lvl: continue
                c = .3; ax = (lambda u0, u1, v0, v1, z_0, z_1: box(d.x + u0, d.y + v0, z_0, d.x + u1, d.y + v1, z_1)) if d.axis == "x" else (lambda u0, u1, v0, v1, z_0, z_1: box(d.x + v0, d.y + u0, z_0, d.x + v1, d.y + u1, z_1))
                for s_ in (-1, 1): T.append(ax(s_ * d.w / 2 - (.04 if s_ > 0 else c), s_ * d.w / 2 + (c if s_ > 0 else .04), -.31, .31, z0, z0 + d.h + c))
                T.append(ax(-d.w / 2 - c, d.w / 2 + c, -.31, .31, z0 + d.h - .04, z0 + d.h + c))
            self.add(f"door_trim_{lvl}", "oak", union(T) - cut)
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
        # stair wells: a stair passes up through the floor above it and through any ceiling hung within 4.5 ft below that floor
        well = union([m.translate((0, 0, -2.5)) for v in holes.values() for m in v] + [m for v in holes.values() for m in v])
        SW = self.parts["sandstone_walls"][1] if "sandstone_walls" in self.parts else self.pieces("sandstone_walls")
        self.add("floor_flags", "flags", union(FL["flags"]) - RB); self.add("floor_oak", "oak_floor", union(FL["oak_floor"]) - RB); self.add("floor_theater", "carpet", union(FL["carpet"])); self.add("thresholds", "flags", union(TH) - SW)
        # ceilings: flat in the rooms, one at 24 ft over the hall; the attic shows the sandstone planks and ribs
        CE, DK = [], []
        for r in h.rooms:
            if r.level == "attic" and r.name == "Corridor": CE += [box(*self._grown(q, "attic")[:2], A + r.ceiling, *self._grown(q, "attic")[2:], A + r.ceiling + .1) for q in r.rects]
            if r.level == "attic" or r.finish != "finished" or r.name == "Movie theater": continue
            for q in r.rects:
                g = self._grown(q, r.level)
                if r.level == "second" and q[0] >= a and q[2] <= b: DK.append(box(g[0], g[1], 12.1, g[2], g[3], 13.83)); continue          # gallery and bridge decks
                if r.ceiling >= 20: continue
                z = Z[r.level] + r.ceiling; CE.append(box(g[0], g[1], z, g[2], g[3], z + .1))
        CE.append(box(a, 0, lv["hall_ceiling"], b, D, lv["hall_ceiling"] + .1) - union(holes["attic"]))
        self.add("ceilings", "ceiling", union(CE) - well - cut); self.add("ceiling_theater", "dark_panel", box(0, 0, B + 12, W, th_y, B + 12.1))
        deck = union(DK); self.add("gallery_deck_under", "drywall", deck)
        grow = union([box(*(np.array(m.bounding_box()[:3]) - (.2, .2, .2)), *(np.array(m.bounding_box()[3:]) + (.2, .2, .2))) for m in DK])
        self.add("gallery_fascia", "oak", (grow - union([box(*(np.array(m.bounding_box()[:3]) - (0, 0, 1)), *(np.array(m.bounding_box()[3:]) + (0, 0, 1))) for m in DK])) ^ box(a, 0, 11.9, b, D, 14.02))
        # glass guards round the H, and round the attic stair opening
        hx0, hx1 = a + f, b - f; g = 6.0; tip = D / 2 + h.GALLERY_TIP; by0, by1 = D / 2 - 3, D / 2 + 3
        cs = [s for s in h.stairs if s["kind"] == "curved"]; at = next(s for s in h.stairs if s["name"] == "Attic stair")
        land = [(s["c"][0] - s["r1"], s["c"][0] - s["r0"]) if s["turn"] == "ccw" else (s["c"][0] + s["r0"], s["c"][0] + s["r1"]) for s in cs]
        E2 = [((hx0 + g, f), (hx0 + g, by0)), ((hx0 + g, by1), (hx0 + g, tip)), ((hx1 - g, f), (hx1 - g, by0)), ((hx1 - g, by1), (hx1 - g, tip)),
              ((hx0 + g, by0), (hx1 - g, by0)), ((hx0 + g, by1), (at["rect"][0], by1)), ((at["rect"][2], by1), (hx1 - g, by1)),
              ((max(land[0][1], hx0), tip), (hx0 + g, tip)), ((hx1 - g, tip), (min(land[1][0], hx1), tip))]
        x0, y0, x1, y1 = at["rect"]; EA = [((x0 - .05, y0 - .05), (x1 + .05, y0 - .05)), ((x0 - .05, y0 - .05), (x0 - .05, y1 - 3)), ((x1 + .05, y0 - .05), (x1 + .05, y1 - 3))]
        GL, MT = [], []
        for E_, z in ((E2, lv["second"]), (EA, A)):
            ends = [p for e_ in E_ for p in e_]
            for p0, p1 in E_:                                                       # shoe and cap run on through corners shared with another edge
                q = self.glass_guard([p0, p1], lambda s_, z=z: z, h.GUARD, ext=tuple(.09 if sum(math.dist(p, x) < .01 for x in ends) > 1 else 0 for p in (p0, p1))); GL += q[0]; MT += q[1]
        self.add("bannister_glass", "glass", union(GL)); self.add("bannister_bronze", "bronze", union(MT))
        # stairs
        for s in h.stairs:
            nm = s["name"].lower().replace(" ", "_"); T, ST, GL, MT, RL = self.stair(s)
            self.add(f"{nm}_treads", "oak", T); self.add(f"{nm}_structure", "black_steel" if s["kind"] != "spiral" else "stainless", ST)
            self.add(f"{nm}_glass", "glass", GL); self.add(f"{nm}_bronze", "bronze", MT); self.add(f"{nm}_rail", "bronze", RL)
        # steel and joists left showing in the unfinished basement; posts at mid-depth carry the floor beams
        sb = h.p["steel_sections"]["B2"]; d, bf = sb["d"] / 304.8, sb["b"] / 304.8; BM = []
        for g_ in [x for x in h.frames if x > 56.25]:
            BM += [box(g_ - bf / 2, 0, -.27, g_ + bf / 2, D, -.17), box(g_ - bf / 2, 0, -.17 - d, g_ + bf / 2, D, -.07 - d), box(g_ - .03, 0, -.1 - d, g_ + .03, D, -.2), box(g_ - .25, D / 2 - .25, B, g_ + .25, D / 2 + .25, -.17 - d)]
        self.add("steel_beams_basement", "stainless", union(BM) - well); J = []
        for x0, x1 in ((56.25, b), (b + 2, L)):
            for k in range(1, int(D / 1.333) + 1): J.append(box(x0, k * 1.333 - .06, -.95, x1, k * 1.333 + .06, -.18))
        self.add("joists_basement", "lumber", union(J) - well)

    def windows(self):
        h = self.h; F, G = [], []; w = .2
        for o in h.openings:
            if o.wall not in "SN" or o.kind == "bigwindow": continue
            y0, y1 = (.05, .4) if o.wall == "S" else (h.D + .05, h.D + .4) if self.bare(o) else (h.D - .4, h.D - .05); a, b, z0, z1 = o.c - o.w / 2, o.c + o.w / 2, o.z0, o.z1   # set in the stone reveal where the wall is bare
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
        for o in h.openings:
            if o.wall not in "WE": continue
            x0, x1 = (.05, .4) if o.wall == "W" else (h.L - .4, h.L - .05); a, b, z0, z1 = o.c - o.w / 2, o.c + o.w / 2, o.z0, o.z1
            fr = box(x0, a, z0, x1, b, z1) - box(x0 - 1, a + w, z0 + w, x1 + 1, b - w, z1 - w); m = (a + b) / 2; fr += box(x0, m - .1, z0, x1, m + .1, z1) + box(x0, a, z0 + 2.4, x1, b, z0 + 2.6)
            F.append(fr); xm = (x0 + x1) / 2; G.append(box(xm - .02, a + .1, z0 + .05, xm + .02, b - .1, z1 - .1))
        g = h.glass; Z0, Z1, yg = g["z0"], g["z1"], g["y"]; fr, gb, e = [], [], .04             # e: frame let into a rebate in the pier
        for a, b in h.glass_bays:
            fr += [box(a - e, yg - .16, Z0 - .28, a + .14, yg + .18, Z1 + e), box(b - .14, yg - .16, Z0 - .28, b + e, yg + .18, Z1 + e), box(a, yg - .16, Z0 - .28, b, yg + .18, Z0 + .07), box(a, yg - .16, Z1 - .18, b, yg + .18, Z1 + e)]
            fr += [box(a + k * (b - a) / 3 - .1, yg - .2, Z0, a + k * (b - a) / 3 + .1, yg + .2, Z1) for k in (1, 2)] + [box(a, yg - .14, z - .08, b, yg + .16, z + .08) for z in (8, 15.25)]; gb.append(box(a, yg - .02, Z0, b, yg + .02, Z1))
        self.add("window_frames", "bronze", union(F + fr)); self.add("glass", "glass", union(G)); self.add("glass_big", "glass", union(gb))
        self.add("granite_sills", "granite_smooth", self.pieces("granite_sills"))            # one-piece sills and thresholds through the wall
        D_ = h.D; fd = next(o for o in h.openings if o.id == "D01"); md = next(o for o in h.openings if o.id == "D02")
        y = D_ + .45 if self.bare(fd) else D_                                                  # front door leaves stand in their frame
        self.add("door_front_L", "oak_door", box(fd.c - 3.0, y - .35, .05, fd.c - .03, y - .15, 8.0)); self.add("door_front_R", "oak_door", box(fd.c + .03, y - .35, .05, fd.c + 3.0, y - .15, 8.0))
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
        """One wall bar and one roof bar with the sandstone they sit on (inches -> feet) for the exploded shot."""
        for kind in ("roof", "wall"):
            J = Joint(self.h, kind)
            for nm, m in (("block", block(J)), ("backing", backing(J))): self.add(f"detail_{kind}_{nm}", "detail", m.scale((1 / 12,) * 3))

    def save(self):
        shutil.rmtree(OUT, ignore_errors=True); OUT.mkdir(parents=True)
        for n, (mat, m) in self.parts.items():
            q = m.to_mesh(); np.savez_compressed(OUT / f"{n}.npz", v=np.asarray(q.vert_properties)[:, :3].astype("f4"), f=np.asarray(q.tri_verts).astype("i4"), mat=mat)
        d = self.h.export(ROOT / "out" / "model.json"); d["bare"] = [dict(room=r, air=[[round(float(v), 3) for v in m.bounding_box()] for m in M]) for r, M in self.bare_air().items()]
        (ROOT / "out" / "model.json").write_text(__import__("json").dumps(d, indent=1))


def build():
    h = House(); s = Scene(h); s.stone(); s.interior(); s.windows(); s.expose(); s.ground(); s.detail(); s.save(); return s


if __name__ == "__main__":
    s = build()
    for n, (mat, m) in s.parts.items(): print(f"{n:28s} {mat:14s} tris {m.num_tri():7d} vol {m.volume():10.1f}")
