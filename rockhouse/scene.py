"""Solid geometry for Blender, built from the model with manifold3d. Units: feet. Writes out/scene/*.npz + model.json
The stone shell is the loose pieces of rockhouse.pieces joined into parts: every wall, pier, rib, plank and roof part is
catalogue stones in place, so what is drawn is what is built. Interior, glass and ground come from the model."""
import math
import shutil
import numpy as np
from manifold3d import Manifold, CrossSection, Mesh
from .model import House, ROOT
from . import heater as HT, rejects
from .stone import Joint, _ccw, block, backing, _xf

OUT = ROOT / "out" / "scene"


def box(x0, y0, z0, x1, y1, z1):
    return Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def union(L):
    L = [m for m in L if not m.is_empty()]
    return Manifold.batch_boolean(L, __import__("manifold3d").OpType.Add) if L else Manifold()


def settle(m):
    """Evaluate a lazy CSG result now, so later operations start from a plain mesh instead of carrying (and re-running) its whole operand tree."""
    m.num_vert(); return m


def prism_x(poly_yz, x0, x1):
    """Extrude a (y, z) polygon along x."""
    m = Manifold.extrude(CrossSection([_ccw(poly_yz)]), x1 - x0)                 # (y, z, x)
    return _xf(m, np.array([[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0]], float))


class Scene:
    def __init__(self, h):
        self.h = h; self.parts = {}; self.under = self._under_roof(); self.cuts = self._openings(); self._shell = None

    def shell(self):
        if self._shell is None:
            from .pieces import Shell
            self._shell = Shell(self.h)
        return self._shell

    def pieces(self, *parts, faces=None):
        """Union of the loose pieces that belong to the named parts (and, if given, to walls with these face letters)."""
        return union([p.m for p in self.shell().P if p.part in parts and (faces is None or p.key[2] in faces)])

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
        self.add("granite_stack", "granite", P("granite_stack"))                    # the heater's stack astride the ridge (pieces.Shell.stack)
        self.add("granite_areaway", "granite", P("granite_areaway"))                # the areaway's lining walls at the east gable (pieces.Shell.areaway)

    # ---------------------------------------------------------------- interior
    FLAGS = ("Great hall", "Entry", "Kitchen", "Mudroom", "Pantry", "Powder", "Corridor", "Ensuite", "Wine cellar",
             "Storage", "Vestibule", "Lounge, bar and wine wall", "Tasting room")       # the basement lounge and the round room: granite flags (owner 2026-12-20)

    def _grown(self, r, level):
        """A room rectangle grown to the stone faces it stands within a finish of, and halfway across the partitions it shares
        (an edge grows only where the strip it gains is clear of every other room: interior() floors what is left under partitions)."""
        h = self.h; f = max(h.fin, h.fin_x); W = h.p["plan"]["wing"]; a, b = h.hall_x
        X = [0, W, W + 2, a, b, b + 2, h.L]; Y = [0, h.D]; q = list(r)
        others = [s for R in h.rooms if R.level == level for s in R.rects if list(s) != list(r)]
        for i, (faces, sg) in enumerate(((X, -1), (Y, -1), (X, 1), (Y, 1))):
            v = q[i]; near = [x for x in faces if 0 <= (v - x) * -sg <= f + .02]
            if near: q[i] = near[0]; continue
            ax = i % 2; lo, hi = q[1 - ax], q[3 - ax]
            for s in others:
                gap = (s[(i + 2) % 4] - v) * sg                                      # the neighbour's facing edge, beyond v
                if 0 < gap <= .6 and s[1 - ax] < hi - .01 and s[3 - ax] > lo + .01:
                    u0, u1 = sorted((v, v + sg * gap / 2)); st = [u0, lo, u1, hi] if ax == 0 else [lo, u0, hi, u1]
                    if not any(t[0] < st[2] - .01 and t[2] > st[0] + .01 and t[1] < st[3] - .01 and t[3] > st[1] + .01 for t in others): q[i] = v + sg * gap / 2
                    break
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
        mount "shoe": panels stand in a low brushed-stainless base shoe on the walking surface (floor edges; raked on top of a stair stringer).
        mount "face": panels hang drop ft below the walking line (not below zmin), held by stainless point fittings at fix [(s, z), ...] into tread ends.
        cap: slim stainless cap channel on the top edge (floor guards). hand: a 1 1/2 in brushed-stainless handrail on stand-off brackets through the glass, its centre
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
        """Treads, structure and glass guards of one stair from model.stairs: (treads, structure, glass, shoe and fittings, handrail). Spirals: see fins()."""
        T, ST, GL, MT, RL = [], [], [], [], []; n, rise, z0, z1, H = s["n"], s["rise"], s["z0"], s["z1"], s["guard"]
        left = lambda P, q: math.copysign(1, (P[1][0] - P[0][0]) * (q[1] - P[0][1]) - (P[1][1] - P[0][1]) * (q[0] - P[0][0]))   # +1: q lies left of P's start
        def guard(P, zf, q, **k):                                                    # q: a point on the stair, so the handrail goes on its side of the glass
            g, m, r = self.glass_guard(P, zf, k.pop("H", H), hand=self.RAIL_OFF * left(P, q), **k); GL.extend(g); MT.extend(m); RL.extend(r)
        x0, y0, x1, y1 = s["rect"]; run = s["run"]; d = s["down"]; ax = 1 if d[1] == "y" else 0; lo, hi = (y0, y1) if ax else (x0, x1)
        bottom = hi if d[0] == "+" else lo; sg = -1 if d[0] == "+" else 1                                # climbing from the bottom end goes this way
        a, b = ((x0 + .13, x1 - .13) if ax else (y0 + .13, y1 - .13))                                     # treads run .02 into the stringers (no shared faces)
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

    def fins(self, s):
        """"Floating fins" spiral (model.FINS): dark flamed-granite fins clamped on a brushed-stainless newel, their tips hung from 13 rods (one on each
        fin joint line, through the lapped corners of two fins) to a crown ring on spokes from the newel head; a brushed-stainless anti-slip insert
        with a carborundum grit line behind every nosing; a frameless glass helix outside the fins on a point fixing into every fin end, with a handrail
        on pins inside it. The floor and approach fins at each floor run out to the well; the glass, handrail and rods stop there (the step-off).
        Returns {part suffix: (material, solid)}."""
        from .model import spiral_fins
        c, n, rise, z0, z1 = s["c"], s["n"], s["rise"], s["z0"], s["z1"]; t = 1 if s["turn"] == "ccw" else -1; th = 360 / s["per_turn"]; fin, lap = s["fin"], s["lap"]
        Fs = spiral_fins(s); R = math.radians; r_in = s["post"] + .02; Z = {k: self.h.lv[k] for k in s["levels"]}
        T, IN, GR, ST, GL, MT, RL = [], [], [], [], [], [], []
        for f in Fs:
            ro = s["r"] if f["kind"] == "tread" else s["well"] - .09; a, b = sorted((f["a0"], f["a1"] + t * lap)); z = f["z"]
            T.append(self.sector(c, r_in, ro, R(a), R(b), z - fin, z, 12))
            ST.append(Manifold.cylinder(.23, s["post"] + .11, quality=32).translate((c[0], c[1], z - fin - .23)))                   # clamp collar under the fin
            u = (math.cos(R(f["a0"])), math.sin(R(f["a0"]))); v = (-u[1] * t, u[0] * t)                                          # nosing edge, and into the fin
            ins = []                                                                                                              # 35 mm insert let into a groove 32 mm behind the nosing, an 8 mm grit line let into it, 1.5 mm proud
            for wd, dz0, dz1 in ((.115, -.013, 0.0), (.026, -.009, .005)):
                d = .105 + .0575; p0, p1 = r_in + .25, ro - .4
                Q = [(c[0] + r * u[0] + (d + e) * v[0], c[1] + r * u[1] + (d + e) * v[1]) for r, e in ((p0, -wd / 2), (p1, -wd / 2), (p1, wd / 2), (p0, wd / 2))]
                ins.append(Manifold.extrude(CrossSection([_ccw(Q)]), dz1 - dz0).translate((0, 0, z + dz0)))
            T[-1] -= ins[0]; IN.append(ins[0] - ins[1]); GR.append(ins[1])
        top = s["ring_z"]; ST.append(Manifold.cylinder(top + .35 - z0, s["post"], quality=32).translate((c[0], c[1], z0)))      # newel, on its own footing
        ST.append(Manifold.cylinder(.06, s["post"] + .04, quality=32).translate((c[0], c[1], top + .35)))                        # cap
        ST.append(self.sector(c, s["rod_r"] - .1, s["rod_r"] + .1, 0, 2 * math.pi, top - .25, top, 96))                        # crown ring
        sp = s["spoke"]; bz = top - .25                                               # four tapered spokes from the newel head, flat underneath (2026-12-23: the 2 x 3 in ones yielded under the stair's own weight; calcs.stairs)
        for j in range(4):
            a = s["a1st"] + 45 + 90 * j; P = [(s["post"] * .5, bz), (s["rod_r"] - .05, bz), (s["rod_r"] - .05, bz + sp["tip"]), (s["post"], bz + sp["root"]), (s["post"] * .5, bz + sp["root"])]
            ST.append(Manifold.extrude(CrossSection([_ccw(P)]), sp["w"]).translate((0, 0, -sp["w"] / 2)).rotate((90, 0, 0)).rotate((0, 0, a)).translate((*c, 0)))
        for f in Fs:                                                                  # seats: the floor and approach fins stand on brackets of the wells' ring curbs, and hold up the rods cut at the step-off
            if f["kind"] in ("floor", "approach", "top"): ST.append(self.sector(c, s["seat"], s["well"], *sorted((R(f["a0"] + t * 3), R(f["a1"] - t * 3))), f["z"] - fin - .06, f["z"] - fin, 6))
        gaps = {k: v for k, v in s["gaps"].items()}
        def blocked(a, zb, zt):                                                       # a rod segment through a step-off (its gap, 7 ft 3 in over the floor)
            return any(any(lo - 4 <= a + 360 * m <= hi + 4 for m in range(-8, 9)) and zb < Z[lv] + 7.25 and zt > Z[lv] + rise for lv, (lo, hi) in gaps.items())
        for j in range(s["per_turn"]):                                                # 13 rods, one on each joint line
            a = Fs[0]["a0"] + t * (j * th + lap / 2); P = (c[0] + s["rod_r"] * math.cos(R(a)), c[1] + s["rod_r"] * math.sin(R(a)))
            hit = sorted(f["z"] for f in Fs if any(min(f["a0"], f["a1"] + t * lap) <= a + 360 * m <= max(f["a0"], f["a1"] + t * lap) for m in range(-8, 9)))
            sta = [(z - fin, z) for z in hit] + [(top - .25, top - .25)]; cur = sta[0][0]
            for (b0, b1), (c0, c1) in zip(sta, sta[1:]):
                if blocked(a, b1, c0):
                    if b1 - cur > .01: ST.append(Manifold.cylinder(b1 - cur, s["rod"], quality=10).translate((*P, cur)))
                    cur = c0
            if top - .25 - cur > .01: ST.append(Manifold.cylinder(top - .25 - cur, s["rod"], quality=10).translate((*P, cur)))
        # glass helix with its handrail, in spans between the step-offs; a point fixing into every fin end
        zn = lambda a: z0 + rise * (1 + (a - Fs[0]["a0"]) * t / th)                 # pitch line (through the nosings) at climbing angle a
        ps = s["per_storey"]; g0 = Fs[0]["a0"] - t * th; spans = []                  # the same gaps as model.stairs "gaps", on the climb
        for i in range(1, len(s["levels"])): spans.append((g0, Fs[ps * i - 2]["a0"] - t * 2)); g0 = Fs[ps * i - 1]["a1"] + t * (lap + 2)
        gr = s["glass_r"]
        for A, B in spans:
            if abs(B - A) < 5: continue
            As = np.linspace(A, B, max(2, int(abs(B - A) / 1.5) + 1)); P = [(c[0] + gr * math.cos(R(a)), c[1] + gr * math.sin(R(a))) for a in As]
            ang = lambda q, A=A: A + t * math.degrees(q / gr)
            fx = [((f["am"] - A) * t * math.pi / 180 * gr, f["z"] - fin / 2) for f in Fs if f["kind"] == "tread" and 0 < (f["am"] - A) * t < abs(B - A)]
            g, m, r = self.glass_guard(P, lambda q, ang=ang: zn(ang(q)), s["guard"] + .12, mount="face", drop=1.3, cap=False, hand=t * (gr - s["rail_r"]), fix=fx, zmin=z0 + .02, end=(.03, .03))
            GL += g; MT += m; RL += r
        return {"treads": ("granite_tread", union(T)), "antislip": ("brushed_steel", union(IN)), "grit": ("carborundum", union(GR)), "structure": ("brushed_steel", union(ST)),
                "glass": ("glass", union(GL)), "fixings": ("brushed_steel", union(MT)), "rail": ("brushed_steel", union(RL))}

    def rib_casings(self, RB, win, Z):
        """Where a stone rib springs into a finished room below the attic, a hollow drywall casing boxes its haunch in: from just inside
        the wall face up to the ceiling, its soffit sloped c + t under the stone, hollow c clear of it. Ribs that spring from bare
        stone piers (the hall's glass wall) and the hall's north ribs, in the exposed sandstone, stay bare. Returns (casings, their outer solids)."""
        h = self.h; D = h.D; c, t, yi = .08, .05, h.fin; K, O = [], []                # from the room face: the frames stand out in the insulation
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

    def attic_showers(self, RB, PL):
        """The attic baths' built-in showers (model.attic_baths): stud piers under the rib haunches and the wet wall (attic_shower_backing), and the
        porcelain tiles on every shower wall (attic_shower_lining; build_scene draws the joints), the niche lined too (owner, 2026-12-25: plainer attic and basement). Both stand ATTIC_GAP clear of the rib stone and stop under
        the planks; neither touches the stone."""
        h = self.h; e = h.ATTIC_GAP; BK, LN = [], []
        top = self.under.translate((0, 0, -e)) - PL
        for b in h.attic_baths:
            x0, x1 = min(q[0] for q in b["backing"]) - 1, max(q[3] for q in b["backing"]) + 1; reg = box(x0, b["yf"] - 2, b["z"] - 1, x1, h.D + 1, b["z"] + 12)
            R = RB ^ reg; Rg = union([R] + [R.translate(d) for d in ((e, 0, 0), (-e, 0, 0), (0, 0, -e), (0, -e, 0))])       # the stone, grown by the gap
            N = box(*b["niche"]); t = b["niche_t"]; Ng = box(b["niche"][0] - t, b["yb"], b["niche"][2] - t, b["niche"][3] + t, b["niche"][4] + t, b["niche"][5] + t)
            BK.append(union([box(*q) for q in b["backing"]]) - Rg - Ng); LN.append(union([box(*q) for q in b["lining"]]) - Rg - N + ((Ng - N) ^ box(x0, b["yb"] + h.ATTIC_LINING, 0, x1, h.D, 99)))
        self.add("attic_shower_backing", "drywall", settle(union(BK) ^ top)); self.add("attic_shower_lining", "porc_wall", settle(union(LN) ^ top))

    # ---------------------------------------------------------------- exposed sandstone (owner, 2026-12-18)
    JOINT, SKIN, BED = .03, .04, .03                  # ft: joint between dressed faces (3/8 in), raked this deep (1/2 in) to a lime mortar bed this thick

    def bare_air(self, g=0.0):
        """Room air the sandstone is left bare to, grown g: {room: [solids]}. The cross walls of the great hall and entry (floor to the 24 ft ceiling, the
        galleries' back walls included) and of the attic rec room the spiral stairs rise into (to the roof), with the hall ribs; in the basement the cross
        walls the two stairs come down beside (the west wall of the theater lobby and lounge, the lounge's east wall behind the bar); with every doorway through those faces, so
        its reveals are stone too; on the main floor the arch wall's east side, facing the kitchen, dining and family rooms. With the insulation outside the stone (owner, 2026-12-18) the outer walls of the hall and rec room are bare as well,
        and every outer opening of the house has a deep sandstone reveal to its frame ("Reveals")."""
        h = self.h; a, b = h.hall_x; D, f, lv = h.D, h.fin, h.lv; B = lv["basement"]
        R = {"Great hall": [box(a - g, -g, lv["main"] - g, b + g, D + g, lv["hall_ceiling"] + g)], "Rec room": [box(a - g, -g, lv["attic"] - g, b + g, D + g, lv["attic"] + 40)],
             "Lobby and lounge": [box(a - g, f - g, B - g, a + f, D - f + g, B + h.p["levels"]["ceiling"] + g)], "Lounge east": [box(b - f, 25.25 - g, B - g, b + g, D - f + g, B + h.p["levels"]["ceiling"] + g)],
             "Dining and family": [box(b + 2 - g, f - g, lv["main"] - g, b + 2 + h.fin_x, D - f + g, lv["main"] + h.p["levels"]["ceiling"] + g)]}      # the arch wall's kitchen side (owner, 2026-12-22)
        for o, r in [(o, r) for o in h.openings if o.wall in ("CW", "CE") for r, M in R.items() if not (self.cut(o, .05) ^ M[0]).is_empty()]: R[r].append(self.cut(o, g))
        R["Reveals"] = self.reveals(g)
        return R

    # ---------------------------------------------------------------- the insulation between the granite skin and the sandstone (owner, 2026-12-18)
    def envelope(self):
        """Concept A: cellular glass boards between the granite skin and the sandstone (cavity_insulation: from the footing to the wall head, on
        behind the piers, round every opening to its frame, down the basement walls to the footing), and between the granite roof and the planks
        (roof_insulation). The ties, the pier struts and the roof struts (granite_ties, granite_struts) are the only stone that crosses them.
        All of it lies inside the walls and the roof: in the audit and the drawings, not rendered."""
        h = self.h; L, D = h.L, h.D; i0, i1 = h.ins; B = h.p["thermal"].get("base", {}); zb = -15.75 if B else h.lv["rock"]; zt = h.z_plank(-i1) + 1   # down to the footings
        T = self.pieces("granite_ties"); RS = self.pieces("granite_struts"); self.add("roof_keys", "granite_hidden", self.pieces("deck_keys", "roof_strips")); G = self.pieces("granite_piers", "granite_wall", "granite_sills")
        shell = (box(-i1, -i1, zb, L + i1, D + i1, zt + 30) - box(-i0, -i0, zb - 1, L + i0, D + i0, zt + 31)) ^ (self.under + box(-20, -20, zb - 1, L + 20, D + 20, h.lv["grade"]))
        if B:                                                                            # 2026-12-19: thicker below the rock bench, wrapped over the footings' outer toes and down their faces
            it = i0 + B["wall_cg_in"] / 12; zk = B["thick_below"]; fo = h.tw + .5; ft = B["wall_cg_in"] / 12      # footing toe 6 in past the skin face
            ring = lambda a, z0, z1: box(-a, -a, z0, L + a, D + a, z1)
            shell += (ring(it, zb, zk) - ring(i0, zb - 1, zk + 1))
            if B.get("foot_wrap"): shell += (ring(fo, -15.75, -15.75 + ft) - ring(it, -16, -14)) + (ring(fo + ft, -18.0, -15.75 + ft) - ring(fo, -19, -14))
        big = union([self.cut(o, .3) for o in h.openings if o.kind == "bigwindow"])        # the glass wall's frames are let into the piers and sit below the sill line
        if B: G = G + union([p.m for p in self._shell.P if p.kind == "steel" or (p.kind == "footing" and p.m.bounding_box()[2] < h.lv["rock"])]) + self.pieces("sandstone_planks", "granite_ridge")   # the footings, the steel (the floors'), the planks
        cg = settle(shell - self.cuts - big - G - T); self.add("cavity_insulation", "insulation", cg)
        r = h.p["roof"]; c = math.cos(h.pitch); t0, t1 = r["plank_in"] / 12 / c, (r["plank_in"] + r["cg_in"]) / 12 / c; R = []        # roof: on the planks, under the bars' cavity
        for x0, x1, ys, yn in h.roof_zones:                                              # eave to eave over each roof, the verges past the gables
            Y = [ys + h.LEG, D / 2, yn - h.LEG]; prof = lambda dz: [(y, h.z_plank(y) + dz) for y in Y]; R.append(prism_x(prof(t0) + prof(t1)[::-1], x0, x1))
        R = union(R)
        PL = self.pieces("sandstone_planks"); RB = self.pieces("granite_roof_S", "granite_roof_N", "granite_ridge")
        S_ = HT.STACK; self.add("roof_insulation", "insulation", settle(R - PL - RB - RS - self.pieces("granite_stack") - box(S_["x"][0] - .02, S_["y"][0] - .02, S_["z0"], S_["x"][1] + .02, S_["y"][1] + .02, 99))); 
        if getattr(self._shell.kit, "ridge_strip", None):                                # at the gables, where the bars leave no room for the ridge strips: the cavity over the crest packed with glass
            X = [p.m.bounding_box() for p in self._shell.P if (p.code or "").startswith("RZ")]; a, b = min(q[0] for q in X), max(q[3] for q in X); Y = (D / 2 - .5, D / 2, D / 2 + .5); t2 = t1 + 1.5 / 12 / c; pr_ = [(y, h.z_plank(y) + t1 - .01) for y in Y] + [(y, h.z_plank(y) + t2) for y in Y][::-1]
            self.add("ridge_packing", "insulation", settle(prism_x(pr_, h.roof_zones[0][0] + .6, a) + prism_x(pr_, b, h.roof_zones[-1][1] - .6) - RB - RS - PL))
        self.add("granite_ties", "granite_hidden", T); self.add("granite_struts", "granite_hidden", RS)   # less the stack and its flue
        bk = r.get("eave_break_in", 0) / 12; g = h.p["stone_unit"]["roof"]["gap"] / 12; E = []
        if bk:                                                                           # the eave break: the joint between the warm plank row over each long wall and the cold row outside it
            for k, (x0, x1, ys, yn) in enumerate(h.roof_zones):
                b_ = r.get("eave_break_hall_in", r["eave_break_in"]) / 12 if k == 1 else bk; y0, y1 = -(30 + g * 12) / 12, -(30 - b_ * 12) / 12
                E.append(prism_x([(y0, h.z_plank(y0) - .02), (y1, h.z_plank(y1) - .02), (y1, h.z_plank(y1) + t0), (y0, h.z_plank(y0) + t0)], x0, x1))
            E += [e.mirror((0, 1, 0)).translate((0, D, 0)) for e in E]
            self.add("eave_break_insulation", "insulation", settle(union(E) - PL - RB - RS - G - self.pieces("sandstone_walls")))
        if B:                                                                            # under the basement floor: glass on drained gravel on the rock, between the walls' faces
            z0 = h.lv["basement"] - 2 + B["gravel_in"] / 12; F = box(0, 0, z0, L, D, z0 + B["slab_cg_in"] / 12)
            S = self._shell; cut = union([p.m for p in S.P if p.kind in ("sandstone_wall", "steel", "footing") and p.m.bounding_box()[2] < z0 + 2 and p.m.bounding_box()[5] > z0 - .1])
            HS = HT.solids(D / 2 - 3); cut = cut + HT.footprint_solid(HS)                                      # the heater's round wall and hearth pier stand on the rock through it
            self.add("floor_insulation", "insulation", settle(F - cut - union([box(x - .42, y - .42, z0 - 1, x + .42, y + .42, z0 + 3) for x, y in h.relief])))

    def reveals(self, g=0.0):
        """The air of every outer opening's reveal through the sandstone, from the room face out to the frame in the insulation plane, grown g."""
        h = self.h; i0 = h.ts; f = h.fin; out = []
        for o in h.openings:
            w = o.w / 2 + g; z0 = o.z0 - (g if o.kind in ("window", "bigwindow") else 0); z1 = o.z1 + g
            if o.wall == "S": out.append(box(o.c - w, -i0 - g, z0, o.c + w, f + g, z1))
            elif o.wall == "N": out.append(box(o.c - w, h.D - f - g, z0, o.c + w, h.D + i0 + g, z1))
            elif o.wall == "W": out.append(box(-i0 - g, o.c - w, z0, f + g, o.c + w, z1))
            elif o.wall == "E": out.append(box(h.L - f - g, o.c - w, z0, h.L + i0 + g, o.c + w, z1))
        return out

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
        SW, RB = (self.parts[n][1] for n in ("sandstone_walls", "sandstone_ribs")); X = A2 - A1; a, b = self.h.hall_x; J = self.JOINT / 2
        for x0, y0 in [(x0, self.h.D / 2 + s_ * 2.75 - .75) for x0 in (a - 1, b, b + 1) for s_ in (-1, 1)]:      # bridge girder pockets (pieces.cross_walls): packed with a dressed
            V = box(x0 + J, y0 + J, 10.5 + J, x0 + 1 - J, y0 + 1.5 - J, 12.08) - SW - RB                         # stone under the girder to the deck soffit (by the arch: the void left)
            if V.volume() > .01: FC.append(V)
        return union(FC), union([SW ^ X, RB ^ X]), (SW - A2, RB - A2)

    def expose(self):
        """Replace the bare sandstone faces by dressed stones (call after everything that is cut round the stone)."""
        FC, MO, (SW, RB) = self.bare_faces(); self.add("sandstone_ashlar", "ashlar", FC); self.add("sandstone_joints", "mortar", MO)
        self.parts["sandstone_walls"] = ("sandstone", SW); self.parts["sandstone_ribs"] = ("sandstone", RB)

    def bare_areas(self):
        """Exposed sandstone face area (sq ft) by room and face, from the face layer: {room: {face: area}}; outer walls are S, N, gables none."""
        h = self.h; a, b = h.hall_x; out = {}; FC = self.parts["sandstone_ashlar"][1] if "sandstone_ashlar" in self.parts else self.bare_faces()[0]; t = self.SKIN - self.JOINT / 2
        for r, M in self.bare_air().items():
            x0, y0, z0, x1, y1, z1 = M[0].bounding_box(); z1 = min(z1, 70); M0 = box(x0 - .3, y0 - .3, z0, x1 + .3, y1 + .3, z1)
            for nm, q in (("N", box(a - 1, h.D - .01, z0, b + 1, h.D + .2, z1)), ("S", box(a - 1, -.2, z0, b + 1, .01, z1)), ("CW", box(a - .2, -.01, z0, a + .01, h.D + .01, z1)), ("CE", box(b - .01, -.01, z0, b + .2, h.D + .01, z1)), ("CE east", box(b + 1.8, -.01, z0, b + 2.01, h.D + .01, z1))):
                v = (FC ^ q ^ M0).volume() / t
                if v > 1: out.setdefault(r, {})[nm] = round(v)
        return out

    def interior(self):
        h = self.h; f = h.fin; W = h.p["plan"]["wing"]; a, b = h.hall_x; lv = h.lv; B, A = lv["basement"], lv["attic"]; L, D = h.L, h.D; e = .015
        Z = {"basement": B, "main": lv["main"], "second": lv["second"], "attic": A}
        win = self.cuts + box(h.glass["x0"], -.5, h.glass["z0"] - .28, h.glass["x1"], 1.2, h.glass["z1"])
        RB, PL = [self.parts[n][1] if n in self.parts else self.pieces(n) for n in ("sandstone_ribs", "sandstone_planks")]      # nothing finished passes through stone
        CS, CO = self.rib_casings(RB, win, Z); self.add("rib_casings", "drywall", CS); cut = RB + CO
        fx = h.fin_x; edge = lambda x: f if x in (0, L) else fx                         # outer walls: a finish and service layer on the bare stone; cross walls as before
        def liner(x0, x1, z0, z1): return box(x0, 0, z0, x1, D, z1) - box(x0 + edge(x0), f, z0 - 1, x1 - edge(x1), D - f, z1 + 1)
        th_y = next(r for r in h.rooms if r.name == "Movie theater").rects[0][3] + .1
        wings = ((0, W), (b + 2, L)); attic = lambda m: m ^ self.under
        Dw = [liner(x0, x1, z, z + 12) for x0, x1 in wings for z in (0, 14)]; Dw[2] = Dw[2] - box(b + 1, f, -1, b + 2 + fx, D - f, 13)       # the arch wall's kitchen side is bare
        Dw += [attic(liner(x0, x1, A, A + 9)) for x0, x1 in wings]          # hall, entry and rec room: bare sandstone (bare_air)
        Dw += [liner(0, W, B, B + 12), liner(a, b, B, B + 12) - box(56.25, -1, B - 1, b + 1, 25.25, 0) - box(a - 1, f, B - 1, a + fx, D - f, B + 13) - box(b - fx, 25.25, B - 1, b + 1, D - f, B + 13)]   # storage east of the lobby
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
            if s["kind"] == "spiral": [holes[l_].append(Manifold.cylinder(4, s["well"], quality=120).translate((s["c"][0], s["c"][1], Z[l_] - 2))) for l_ in s["levels"][1:]]   # every floor it passes
            elif s["kind"] == "straight": x0, y0, x1, y1 = s["rect"]; holes[up].append(box(x0 - .05, y0 - .05, Z[up] - 2, x1 + .05, y1 + .05, Z[up] + 2))
        FL = {"flags": [], "oak_floor": [], "carpet": [], "porc_floor": []}; TH = []
        for r in h.rooms:
            z = Z[r.level]; m = "carpet" if r.name == "Movie theater" else "porc_floor" if r.name == "Attic bath" else "flags" if r.name in self.FLAGS or r.finish != "finished" else "oak_floor"
            for q in r.rects: g = self._grown(q, r.level); FL[m].append(box(g[0], g[1], z - .17, g[2], g[3], z) - union(holes[r.level]))
        for l in h.window_landings:                                                  # a window landing's floor runs on through the reveal, jamb to jamb, to the window frame
            FL["oak_floor"].append(box(*l["reveal"][:2], Z["second"] - .17, *l["reveal"][2:], Z["second"]))
        for lvl, z in Z.items():                                                     # the slab under partitions no room grew across (T junctions, mixed edges)
            under = union([box(p.x0, p.y0, z - .17, p.x1, p.y1, z) for p in h.partitions if p.level == lvl])
            FL["flags"].append(under - union([m for v in FL.values() for m in v]) - union(holes[lvl]))
        for d in h.doors:
            z = Z[d.level]; TH.append(box(d.x - d.w / 2, d.y - .3, z - .12, d.x + d.w / 2, d.y + .3, z + e) if d.axis == "x" else box(d.x - .3, d.y - d.w / 2, z - .12, d.x + .3, d.y + d.w / 2, z + e))   # bedded in the floor slab: no face shared with its underside
        for o in h.openings:
            if o.wall in ("CW", "CE") and o.kind in ("xdoor", "arch"): x0 = W if o.wall == "CW" else b; TH.append(box(x0 - h.fin_x - .02, o.c - o.w / 2, o.z0 - .12, x0 + 2 + h.fin_x + .02, o.c + o.w / 2, o.z0 + e))
            elif o.kind == "door" and o.wall == "W": TH.append(box(-h.ts + .01, o.c - o.w / 2 + .02, o.z0 - .2, f + .02, o.c + o.w / 2 - .02, o.z0 + e))
            elif o.kind == "door" and o.wall == "E": TH.append(box(L - f - .02, o.c - o.w / 2 + .02, o.z0 - .2, L + h.ts - .01, o.c + o.w / 2 - .02, o.z0 + e))
            elif o.kind == "door": TH.append(box(o.c - o.w / 2 + .02, D - f - .02, o.z0 - .2, o.c + o.w / 2 - .02, D + h.ts - .01, o.z0 + e))     # the reveal floor, to the sandstone edge
        # stair wells: a stair passes up through the floor above it and through any ceiling hung within 4.5 ft below that floor
        well = union([m.translate((0, 0, -2.5)) for v in holes.values() for m in v] + [m for v in holes.values() for m in v])
        SW = self.parts["sandstone_walls"][1] if "sandstone_walls" in self.parts else self.pieces("sandstone_walls")
        zb = Z["basement"]; ld = lambda e, dz: union([box(x - .5 - e, y - .5 - e, zb - h.p["thermal"]["base"]["lid_in"] / 12 - dz, x + .5 + e, y + .5 + e, zb + (1 if e else 0)) for x, y in h.relief])
        self.add("relief_lids", "granite_smooth", ld(0, 0)); RB = RB + ld(.02, .02)          # loose lids over the flood relief shafts
        self.add("floor_flags", "flags", union(FL["flags"]) - RB); self.add("floor_oak", "oak_floor", union(FL["oak_floor"]) - RB); self.add("floor_theater", "carpet", union(FL["carpet"])); self.add("floor_porc", "porc_floor", union(FL["porc_floor"]) - RB); self.add("thresholds", "flags", union(TH) - SW)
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
        DK += [box(*l["reveal"][:2], 12.1, *l["reveal"][2:], 13.83) for l in h.window_landings]       # and its deck, through the reveal to the spandrel panel
        CE.append(box(a, 0, lv["hall_ceiling"], b, D, lv["hall_ceiling"] + .1) - union(holes["attic"]))
        self.add("ceilings", "ceiling", union(CE) - well - cut); self.add("ceiling_theater", "dark_panel", box(0, 0, B + 12, W, th_y, B + 12.1))
        self.attic_showers(RB, PL)
        deck = union(DK) - union(holes["second"]); self.add("gallery_deck_under", "drywall", deck)
        grow = union([box(*(np.array(m.bounding_box()[:3]) - (.2, .2, .2)), *(np.array(m.bounding_box()[3:]) + (.2, .2, .2))) for m in DK])
        self.add("gallery_fascia", "oak", ((grow - union([box(*(np.array(m.bounding_box()[:3]) - (0, 0, 1)), *(np.array(m.bounding_box()[3:]) + (0, 0, 1))) for m in DK])) ^ box(a, 0, 11.9, b, D, 14.02)) - well)
        # spiral wells: lined from the ceiling below to the floor above (no hollow between floors shows), oak round the gallery tips like their fascia
        LN, LG = [], []
        for s in [s for s in h.stairs if s.get("style") == "fins"]:
            ring = lambda z0_, z1_, r0, r1, s=s: self.sector(s["c"], s["well"] + r0, s["well"] + r1, 0, 2 * math.pi, z0_, z1_, 120)
            for l_ in s["levels"][1:]:
                if l_ == "second": LG.append(ring(11.9, Z[l_], -.04, 0) ^ grow); continue
                zb = Z[l_] - (h.lv["attic"] - lv["hall_ceiling"]) if l_ == "attic" else B + 12            # ceiling under it: a face to the floor top, a curb ring behind it
                LN += [ring(zb, Z[l_], -.04, 0), ring(zb + .1, Z[l_] - .17, 0, .5)]
        self.add("well_linings", "drywall", union(LN)); self.add("gallery_well_fascia", "oak", union(LG))
        # glass guards at the open floor edges (model.floor_guards): round the H, the gallery tips and the spiral wells, open where the stairs step off
        GL, MT = [], []
        for lv_, E_ in h.floor_guards.items():
            z = Z[lv_]; ends = [p for e_ in E_ for p in (e_[0], e_[-1])]
            for P in E_:                                                            # shoe and cap run on through corners shared with another edge
                q = self.glass_guard(P, lambda s_, z=z: z, h.GUARD, ext=tuple(.09 if sum(math.dist(p, x) < .01 for x in ends) > 1 else 0 for p in (P[0], P[-1]))); GL += q[0]; MT += q[1]
        self.add("bannister_glass", "glass", union(GL)); self.add("bannister_metal", "brushed_steel", union(MT))
        # stairs
        for s in h.stairs:
            nm = s["name"].lower().replace(" ", "_")
            if s["kind"] == "spiral":
                for k, (mat, m) in self.fins(s).items(): self.add(f"{nm}_{k}", mat, m)
                continue
            T, ST, GL, MT, RL = self.stair(s)
            self.add(f"{nm}_treads", "oak", T); self.add(f"{nm}_structure", "black_steel", ST)
            self.add(f"{nm}_glass", "glass", GL); self.add(f"{nm}_fixings", "brushed_steel", MT); self.add(f"{nm}_rail", "brushed_steel", RL)
        # steel and joists left showing in the unfinished basement; posts at mid-depth carry the floor beams
        sb = h.p["steel_sections"]["B2"]; d, bf = sb["d"] / 304.8, sb["b"] / 304.8; BM = []
        for g_ in [x for x in h.frames if x > 56.25]:
            BM += [box(g_ - bf / 2, 0, -.27, g_ + bf / 2, D, -.17), box(g_ - bf / 2, 0, -.17 - d, g_ + bf / 2, D, -.07 - d), box(g_ - .03, 0, -.1 - d, g_ + .03, D, -.2), box(g_ - .3, D / 2 - .3, B, g_ + .3, D / 2 + .3, -.17 - d)]       # posts stand .05 proud of a partition on the post line
        bare = box(56.25, -1, B - 1, b, 24.75, 1) + box(b + 2, -1, B - 1, L + 1, D + 1, 1)        # only over the unfinished rooms: storage and mechanical
        self.add("steel_beams_basement", "stainless", (union(BM) - well) ^ bare); J = []
        for x0, x1 in ((56.25, b), (b + 2, L)):
            for k in range(1, int(D / 1.333) + 1): J.append(box(x0, k * 1.333 - .06, -.95, x1, k * 1.333 + .06, -.18))
        self.add("joists_basement", "lumber", (union(J) - well) ^ bare)
        self.heater()

    def heater(self):
        """The masonry heater (rockhouse.heater.solids) and what it changes round it: the pit out of the hall floor, the lobby ceiling and the
        storage joists; the piers and ring beam out of the basement partitions; the oculus out of the bridge; the openings in the hall ceiling
        (a shadow gap round the collar) and the attic floor. The stack is shell stone (pieces.Shell.stack). Every heater part is named heater_*:
        the audit checks them on their own (i)."""
        c = HT.C; cx, cy = c; P = self.parts; L = HT.LANDING; B = HT.BASIN; PT = HT.PIT
        cyl = lambda r, z0, z1, q=192: Manifold.cylinder(z1 - z0, r, quality=q).translate((cx, cy, z0))
        def cut(name, M):
            if name in P: mat, m = P[name]; P[name] = (mat, settle(m - M))
        for n in ("floor_flags", "floor_oak", "thresholds", "ceilings"): cut(n, cyl(PT["r_rim"] + .01, B["ring_z"][0] - .5, .5))
        for n in ("joists_basement", "steel_beams_basement"): cut(n, cyl(B["ledge"][1] + .05, B["ring_z"][0] - .5, .5))
        S = HT.solids(self.h.D / 2 - 3)
        FP = HT.footprint_solid(S)                                                   # the round wall (its stone and joints, as one solid) and the hearth pier
        cut("partitions_basement", FP + cyl(B["ledge"][1] + .05, B["ring_z"][0] - .05, 0))
        for n in ("floor_flags", "floor_oak"): cut(n, FP)                                # they stand on the rock through the basement floor (2026-12-19)
        cut("ceilings", cyl(HT.CEIL_HOLE, HT.CEIL - .1, HT.CEIL + .2)); sq = HT.ATTIC_HOLE
        q = HT.REC["a"] + HT.FLUE_BORDER                                              # the wood stops 4 in from the flue shell; a granite border fits the shell with a 1/4 in shadow gap (2026-12-23)
        for n in ("floor_oak", "floor_flags"): cut(n, box(cx - q, cy - q, 27.5, cx + q, cy + q, 28.2))
        h0 = self.h.D / 2 - 3; wr = L["well"]
        for n in ("floor_oak", "gallery_deck_under", "gallery_fascia"): cut(n, cyl(wr + (L["ring"] if n == "floor_oak" else .03), 11.0, 14.5))
        cut("gallery_fascia", cyl(L["r"] + .05, 11.0, 14.5) ^ box(cx - 9, h0 - .5, 11, cx + 9, h0 + .01, 15))
        for n, (mat, m) in S.items(): self.add(n, mat, settle(m))

    def services(self):
        """Building services (rockhouse.services, sized by rockhouse.calcs.mep): the plant, chases, trunk runs, terminals and the site equipment.
        Simple boxes; what the floors and the stone hide is kept (the audit checks it, j). The risers, slots and toe-kick grilles are cut out of the
        floors and joists they pass; the sleeve stones out of the cellular glass they cross (each sleeve carries its own insulated liner)."""
        from . import services as SV
        from .calcs.mep import run
        P = self.parts; fit = {z["zone"] for z in run(self.h)["fancoils"]}
        def cut(name, M):
            if name in P and not M.is_empty(): mat, m = P[name]; P[name] = (mat, settle(m - M))
        cyl = lambda cx, cy, r, z0, z1: Manifold.cylinder(z1 - z0, r, quality=24).translate((cx, cy, z0))
        plant = [box(*q["box"]) if "box" in q else cyl(*q["cyl"], *q["z"]) for q in SV.PLANT]
        hidden = [box(*f["box"]) for z, f in SV.FANCOIL_SPOTS.items() if z in fit] + [box(*u["box"]) for u in SV.CELLAR["units"].values()]; grilles = [box(*f["grille"]) for z, f in SV.FANCOIL_SPOTS.items() if z in fit and f["grille"]]
        self.add("services_plant", "painted_steel", union(plant + [box(*q["box"]) for q in SV.PANELS])); self.add("services_fancoils", "painted_steel", union(hidden))
        seg = {k: [box(*b[:6]) for r in SV.RUNS if (r["kind"] == "duct") == (k == "duct") for b in SV.segments(r)] for k in ("duct", "pipe")}
        self.add("services_ducts", "duct", union(seg["duct"])); self.add("services_pipes", "painted_steel", union(seg["pipe"]))
        self.add("services_chases", "drywall", union([box(c["box"][0], c["box"][1], z0, c["box"][2], c["box"][3], z1) for c in SV.CHASES.values() for z0, z1 in c["z"]]))
        slots = [box(x0, y0, z - .25, x1, y1, z - .01) for x0, y0, x1, y1, z in SV.SLOTS]; self.add("services_slots", "stainless", union(slots)); self.add("services_grilles", "black_steel", union(grilles))
        up = union([box(b[0] - .02, b[1] - .02, b[2], b[3] + .02, b[4] + .02, b[5]) for r in SV.RUNS for b in SV.segments(r) if b[6] == 2])
        holes = up + union([box(x0 - .01, y0 - .01, z - .3, x1 + .01, y1 + .01, z + .05) for x0, y0, x1, y1, z in SV.SLOTS] + [box(g[0] - .01, g[1] - .01, g[2] - .2, g[3] + .01, g[4] + .01, .05) for g in [f["grille"] for z, f in SV.FANCOIL_SPOTS.items() if z in fit and f["grille"]] if g[5] <= 0 <= g[5] + .1])
        for n in ("floor_flags", "floor_oak", "floor_theater", "floor_porc", "thresholds", "joists_basement", "ceilings"): cut(n, holes)
        cut("cavity_insulation", union([box(*q["box"]) for q in SV.SLEEVES]))
        S = SV.SITE; g = self.h.lv["grade"]; st = S["snorkels"]
        eq = [box(*S[k]["box"][:2], g - .5 if k != "pedestal" else g, *S[k]["box"][2:], g + S[k]["h"]) for k in ("generator", "ess", "service", "pedestal")]
        t = S["propane"]["box"]; rr = (t[3] - t[1]) / 2; eq.append(Manifold.cylinder(t[2] - t[0], rr, quality=24).rotate((0, 90, 0)).translate((t[0], (t[1] + t[3]) / 2, g + .6 + rr)))
        eq.append(cyl(*S["well"]["c"], S["well"]["r"], g, g + 1.0)); trim = []
        for k in ("generator", "ess", "service"):                                        # louvres, door seams and a lid: they read as machines, not as white boxes
            x0, y0, x1, y1 = S[k]["box"]; z1 = g + S[k]["h"]; n = round((x1 - x0) / 2.5); w = (x1 - x0) / n; eq.append(box(x0 - .12, y0 - .12, z1, x1 + .12, y1 + .12, z1 + .12)); trim.append(box(x0 - .02, y0 - .02, g, x1 + .02, y1 + .02, g + .3))
            for i in range(n):
                a = x0 + i * w
                for y, s in ((y0, -1), (y1, 1)):
                    f = lambda u0, u1, v0, v1, d: box(u0, min(y, y + s * d), v0, u1, max(y, y + s * d), v1)
                    if i: trim.append(f(a - .02, a + .02, g + .3, z1 - .05, .015))
                    trim += [f(a + .35, a + w - .35, z, z + .07, .05) for z in np.arange(z1 - min(2.2, S[k]["h"] * .5), z1 - .35, .17)]; trim.append(f(a + .12, a + .2, g + S[k]["h"] * .32, g + S[k]["h"] * .42, .08))
        self.add("site_equipment", "painted_steel", union(eq)); self.add("site_equipment_trim", "black_steel", union(trim))
        self.add("site_pads", "flags_out", union([box(*S[k]["pad"][:2], g - .5, *S[k]["pad"][2:], g) for k in ("generator", "ess", "service")] + [box(t[0] + 1, t[1] - .2, g - .5, t[0] + 3, t[3] + .2, g + .6), box(t[2] - 3, t[1] - .2, g - .5, t[2] - 1, t[3] + .2, g + .6)]))
        self.add("site_granite", "granite_smooth", union([box(*q["box"][:2], g, *q["box"][2:], q["top"]) - box(q["box"][0] + .4, q["box"][1] + .4, g - 1, q["box"][2] - .4, q["box"][3] - .4, q["top"] - .8) for q in st] + [box(*S["vent"]["box"][:2], g, *S["vent"]["box"][2:], g + S["vent"]["h"])]))

    def liner(self, o, t=.02):
        """The frame's return: a liner (1/4 in bronze at D22; a 3/4 in oak board, t .06, at the maker's frames) on the jambs and head of an outer opening, from the frame's room face over the cellular glass to
        LINER past the sandstone's outer face, so the open ends of the sandstone's bed rebates (the ties' slot, sawn the bar's length) and the glass's
        edge are not seen from the room. The rest of the reveal is bare sandstone."""
        h = self.h; d = h.win_d - .175; e = h.ts - self.LINER; a, b, z0, z1 = o.c - o.w / 2, o.c + o.w / 2, o.z0, o.z1
        if o.wall in "SN":
            y0, y1 = (-d, -e) if o.wall == "S" else (h.D + e, h.D + d); return box(a, y0, z0, a + t, y1, z1) + box(b - t, y0, z0, b, y1, z1) + box(a, y0, z1 - t, b, y1, z1)
        x0, x1 = (-d, -e) if o.wall == "W" else (h.L + e, h.L + d); return box(x0, a, z0, x1, a + t, z1) + box(x0, b - t, z0, x1, b, z1) + box(x0, a, z1 - t, x1, b, z1)

    LINER = .45                                                                     # ft past the sandstone's outer face: its bed rebate is 4 3/8 in deep

    def windows(self):
        """Every window and the glazed frames round D01 and D02 come from a maker's range (owner, 2026-12-25: windows from a maker's range): light oak
        inside, dark aluminium cladding on the outer face, one casement a window with an oak sash and a lever handle, an oak board on jambs and head.
        The areaway door D22 and the great hall's tall windows keep duplex frames. From outside no oak shows (owner, 2026-12-26): the sash is clad too,
        and the dark runs in to the glazing unit's room face, so only the bead's thin edge is oak behind the glass."""
        h = self.h; G, MU, OUT_, IN, LN, HD, F, RL = [], [], [], [], [], [], [], {"x": [], "y": []}; W = h.p["windows"]; w, sa, m2 = W["frame"], W["sash"], W["mull"] / 2; gi = -.124
        def at(o, u0, u1, v0, v1, z0, z1):                                            # u along the wall (plan coordinate), v outward from the glass's mid plane
            s = -1 if o.wall in "SW" else 1; m = {"S": -h.win_d, "N": h.D + h.win_d, "W": -h.win_d, "E": h.L + h.win_d}[o.wall]; p, q = sorted((m + s * v0, m + s * v1))
            return box(u0, p, z0, u1, q, z1) if o.wall in "SN" else box(p, u0, z0, q, u1, z1)
        for o in h.openings:
            if o.kind == "bigwindow" or o.wall not in "SNWE": continue
            a, b, z0, z1 = o.c - o.w / 2, o.c + o.w / 2, o.z0, o.z1; bar = lambda u0, u1, zb, zt: at(o, u0, u1, -.175, .175, zb, zt)   # in the plane of the cellular glass
            pane = at(o, a + .1, b - .1, gi, .02, z0 + .05, z1 - .1)            # the glazing unit, 1 3/4 in (triple), its room face at gi
            if o.kind == "door" and o.level == "basement":                              # the areaway door (D22): a stainless frame, an insulated pair of leaves
                F.append(bar(a, b, z0, z1) - at(o, a + .2, b - .2, -1, 1, z0 - 1, z1 - .2) + self.liner(o)); continue
            LN.append(self.liner(o, .06)); R = RL["x" if o.wall in "SN" else "y"]                 # R: where the oak lies flat (rails, head boards), so its grain runs along
            rail = lambda u0, u1, zb, zt: R.append(at(o, u0, u1, -1, 1, zb, zt)); rail(a + .06, b - .06, z1 - .06, z1)
            if o.kind == "door":                                                       # D01, D02: the leaves stand between sidelights under a light; the bars' inner edges stay on the leaves' edges
                half = 3.0 if o.w > 8 else 1.5
                fr = bar(a, b, z0, z1) - at(o, a + w, b - w, -1, 1, z0 - 1, z1 - w) + bar(a, b, 8.0, 8.0 + 2 * m2)
                for s in (-1, 1): fr += bar(*sorted((o.c + s * half, o.c + s * (half + 2 * m2))), z0, z1)
                pane = pane - at(o, o.c - half - .1, o.c + half + .1, -1, 1, -1, 8.1); rail(a + w, b - w, z1 - w, z1 - .06)
                for u0, u1 in ((a + w, o.c - half - 2 * m2), (o.c - half, o.c + half), (o.c + half + 2 * m2, b - w)): rail(u0, u1, 8.0, 8.0 + 2 * m2)
            else:
                n = 3 if o.w > 8 else 2; C = [a + k * o.w / n for k in range(1, n)]; tr = o.level == "second" or o.wall in "WE"; zm = z0 + 2.5
                fr = bar(a, b, z0, z1) - at(o, a + w, b - w, -1, 1, z0 + w, z1 - w)
                for x in C: fr += bar(x - m2, x + m2, z0, z1)
                if tr: fr += bar(a, b, zm - m2, zm + m2)
                rail(a + w, b - w, z0, z0 + w); rail(a + w, b - w, z1 - w, z1 - .06)
                if tr: [rail(u0, u1, zm - m2, zm + m2) for u0, u1 in zip([a + w] + [x + m2 for x in C], [x - m2 for x in C] + [b - w])]
                # the casement: the right-hand light seen from the room, or, where a partition ends on the window, the one on the bedroom's side
                L_ = list(zip([a + w] + [x + m2 for x in C], [x - m2 for x in C] + [b - w])); l0, l1 = L_[0 if o.wall in "SE" else -1]
                for _, x0, x1 in [m for m in h.mullions if m[0] == o.id]:
                    y = h.fin + .1 if o.wall == "S" else h.D - h.fin - .1
                    for x, side in ((x0 - .1, [q for q in L_ if sum(q) / 2 < x0]), (x1 + .1, [q for q in L_ if sum(q) / 2 > x1])):
                        if side and any("bedroom" in r.name.lower() and r.level == o.level and any(q[0] <= x <= q[2] and q[1] <= y <= q[3] for q in r.rects) for r in h.rooms): l0, l1 = side[-1] if x < x0 else side[0]
                zb, zt = (zm + m2 if tr else z0 + w), z1 - w
                fr += at(o, l0, l1, -.205, -.015, zb, zt) - at(o, l0 + sa, l1 - sa, -1, 1, zb + sa, zt - sa)      # the sash, 3/8 in proud of the frame
                fr += at(o, l0, l1, .02, .155, zb, zt) - at(o, l0 + sa, l1 - sa, -1, 1, zb + sa, zt - sa)             # its cladding, the sash's whole width outside, 1/4 in back of the frame's
                rail(l0 + sa, l1 - sa, zb, zb + sa); rail(l0 + sa, l1 - sa, zt - sa, zt)
                u = l1 - sa / 2 if (l0 + l1) / 2 < o.c else l0 + sa / 2; zh = h.lv[o.level] + 3.75              # the handle on the stile next to the mullion
                if not (zb + sa + .25 <= zh <= zt - sa - .25): zh = (zb + zt) / 2
                HD.append(at(o, u - .035, u + .035, -.235, -.2, zh + .13, zh + .26) + at(o, u - .022, u + .022, -.29, -.23, zh + .17, zh + .22) + at(o, u - .025, u + .025, -.315, -.28, zh - .2, zh + .22))
            for _, m0, m1 in [m for m in h.mullions if m[0] == o.id]:                 # a partition dies into a solid mullion from the room face to the frame
                y0, y1 = (-h.win_d - .175, -h.win_d + .175) if o.wall == "S" else (h.D + h.win_d - .175, h.D + h.win_d + .175)
                yr = (y1 - .02, h.fin) if o.wall == "S" else (h.D - h.fin, y0 + .02); MU.append(box(m0, yr[0] + (.02 if o.wall == "S" else 0), z0 + .01, m1, yr[1] - (.02 if o.wall == "N" else 0), z1 - .01)); pane = pane - box(m0, -1, z0 - 1, m1, h.D + 1, z1 + 1)
            clad = at(o, a - 1, b + 1, gi, 1, z0 - 1, z1 + 1); OUT_.append(fr ^ clad); IN.append(fr - clad); G.append(pane)
        DL = []
        for o in h.openings:
            if o.wall == "E" and o.kind == "door":
                a, b, z0, z1 = o.c - o.w / 2, o.c + o.w / 2, o.z0, o.z1; m = (a + b) / 2; xw = h.L + h.win_d
                DL += [box(xw - .09, a + .22, z0 + .05, xw + .09, m - .015, z1 - .22), box(xw - .09, m + .015, z0 + .05, xw + .09, b - .22, z1 - .22)]
        g = h.glass; Z0, Z1, yg = g["z0"], g["z1"], g["y"]; fr, gb, e = [], [], .04             # e: frame let into a rebate in the pier
        SP = {(x0, x1): (z0, z1) for _, x0, x1, z0, z1 in h.spandrels}; sp = []                  # a window landing's floor runs to a stainless panel in the glass plane
        for a, b in h.glass_bays:
            fr += [box(a - e, yg - .16, Z0 - .28, a + .14, yg + .18, Z1 + e), box(b - .14, yg - .16, Z0 - .28, b + e, yg + .18, Z1 + e), box(a, yg - .16, Z0 - .28, b, yg + .18, Z0 + .07), box(a, yg - .16, Z1 - .18, b, yg + .18, Z1 + e)]
            fr += [box(a + k * (b - a) / 3 - .1, yg - .2, Z0, a + k * (b - a) / 3 + .1, yg + .2, Z1) for k in (1, 2)] + [box(a, yg - .14, z - .08, b, yg + .16, z + .08) for z in ((8,) if (a, b) in SP else (8, 15.25))]
            mu = union([box(a + k * (b - a) / 3 - .1, yg - .2, Z0, a + k * (b - a) / 3 + .1, yg + .2, Z1) for k in (1, 2)])
            band = box(a + .14, yg - .12, SP[a, b][0], b - .14, yg + .2, SP[a, b][1]) - mu if (a, b) in SP else Manifold(); sp.append(band); gb.append(box(a, yg - .02, Z0, b, yg + .02, Z1) - band)   # flush with the mullions' room face
        self.add("window_frames", "bronze", union(F + fr)); self.add("window_frames_out", "bronze", union(OUT_)); IN, LN = union(IN), union(LN) - union(MU); R = union(RL["x"] + RL["y"]); self.add("window_frames_in", "oak", IN - R); self.add("window_liners", "oak", LN - R)
        for k, q in RL.items(): self.add(f"window_frames_in_{k}", "oak", IN ^ union(q)); self.add(f"window_liners_{k}", "oak", LN ^ union(q))
        self.add("window_handles", "brushed_steel", union(HD)); self.add("glass", "glass", union(G)); self.add("glass_big", "glass", union(gb)); self.add("spandrels", "stainless", union(sp)); self.add("window_mullions", "stainless", union(MU))
        self.add("granite_sills", "granite_smooth", self.pieces("granite_sills"))            # one-piece sills and thresholds through the wall
        D_ = h.D; fd = next(o for o in h.openings if o.id == "D01"); md = next(o for o in h.openings if o.id == "D02")
        yd = D_ + h.win_d - .1                                                             # the leaves hang in the frames, in the insulation plane
        self.add("door_front_L", "oak_door", box(fd.c - 3.0, yd, .05, fd.c - .03, yd + .2, 8.0)); self.add("door_front_R", "oak_door", box(fd.c + .03, yd, .05, fd.c + 3.0, yd + .2, 8.0))
        self.add("door_mud", "oak_door", box(-h.win_d - .1, md.c - 1.5, .05, -h.win_d + .1, md.c + 1.5, 8.0)); self.add("door_areaway", "stainless", union(DL))

    def ground(self):
        h = self.h; g = h.lv["grade"]
        A = h.areaway; ao = A["outline"]
        outer = box(-16, -27, g - .6, h.L + 16, h.D + 24, g - .02) - box(-h.tw - .02, -h.tw - .02, g - 2, h.L + h.tw + .02, h.D + h.tw + .02, g + 2) - box(ao[0] - .02, ao[1] - .02, g - 2, ao[2] + .02, A["walls"]["N"]["box"][3] + .02, g + 2) - box(A["walls"]["W"]["box"][0] - .02, ao[1], g - 2, ao[2] + .02, ao[3] + .02, g + 2)      # paved beside the stair, up to the house
        self.areaway()
        self.add("apron", "flags_out", outer); self.add("walk", "flags_out", union([box(49, h.D + 24, g - .6, 63, h.D + 120, g - .03)] + [box(*r[:2], g - .6, *r[2:], g - .03) for r in h.winter_walk]))
        D = h.D; gx = h.glass; nose = h.tw + h.p["pier"]["hall_depth"]; self.add("porch", "flags_out", box(gx["x0"], -nose - .5, g - .3, gx["x1"], -h.tw - .5, g + .9))
        fd = next(o for o in h.openings if o.id == "D01"); md = next(o for o in h.openings if o.id == "D02"); y = D + 3.4
        self.add("entry_steps", "granite_smooth", union([box(fd.c - fd.w / 2, y, g - .3, fd.c + fd.w / 2, y + 3.6, g + 1.35), box(fd.c - fd.w / 2, y + 3.6, g - .3, fd.c + fd.w / 2, y + 4.8, g + .9),
                                                        box(fd.c - fd.w / 2, y + 4.8, g - .3, fd.c + fd.w / 2, y + 6, g + .45), box(D - y - 2.6, md.c - md.w / 2, g - .3, D - y, md.c + md.w / 2, g + 1.35),
                                                        box(D - y - 3.8, md.c - md.w / 2, g - .3, D - y - 2.6, md.c + md.w / 2, g + .7)]))

    def areaway(self):
        """The areaway at the east gable (model.House.areaway; its lining walls and the gable's skin there are stone of the kit, pieces.Shell.areaway):
        granite flags on gravel at the basement floor with a trench drain at the door, a solid granite stair up to grade, and a frameless glass guard
        in a brushed-stainless shoe on the walls' tops to 3 ft 6 in over grade, its panels over the landing lifting out for a crane."""
        h = self.h; A = h.areaway; z = A["z"]; x0, y0, x1, y1 = A["landing"]; S = A["stair"]; sx0, sy0, sx1, sy1 = S["rect"]; dr = A["drain"]
        self.add("areaway_floor", "flags_out", box(x0 + .27, y0, z - .5, x1, y1, z) - box(dr[0], dr[1], z - .6, dr[2], dr[3], z + 1))
        self.add("areaway_drain", "black_steel", box(dr[0], dr[1], z - .45, dr[2], dr[3], z - .03))
        self.add("areaway_steps", "granite_smooth", union([box(sx0, a, z - .5, sx1, b + .05, t) for a, b, t in S["treads"]]
                                                                 + [box(sx0, sy1, z - .5, sx1, A["outline"][3], S["z1"])]))     # the top step 6 in over grade, out to the walls' ends
        W = A["walls"]; c = lambda k, i: (W[k]["box"][i] + W[k]["box"][i + 2]) / 2; top = A["cap"]; H = A["rail"] - top
        runs = [[(W["S"]["box"][0], c("S", 1)), (c("E", 0), c("S", 1)), (c("E", 0), W["E"]["box"][3])], [(W["N"]["box"][0], c("N", 1)), (c("W", 0), c("N", 1)), (c("W", 0), W["W"]["box"][3])]]
        GL, MT = [], []
        for P in runs: q = self.glass_guard(P, lambda s_: top, H); GL += q[0]; MT += q[1]
        self.add("areaway_guard_glass", "glass", union(GL)); self.add("areaway_guard_metal", "brushed_steel", union(MT))

    def detail(self):
        """One wall bar and one roof bar with the sandstone they sit on (inches -> feet) for the exploded shot."""
        for kind in ("roof", "wall"):
            J = Joint(self.h, kind)
            for nm, m in (("block", block(J)), ("backing", backing(J))): self.add(f"detail_{kind}_{nm}", "detail", m.scale((1 / 12,) * 3))

    def roof_stones(self):
        """The roof's stones side by side, not joined as in parts: every one an island of the mesh, its own corners, so that it has its own tone and marks
        (rj, rockhouse/rejects.py) and export_viewer can open the joints round it. part -> v (feet), f, rj."""
        if not any(n in self.parts for n in rejects.PARTS): return {}
        P = self.shell().P; F = rejects.roof_v2(P); out = {}
        for n in rejects.PARTS:
            V, T, R, at = [], [], [], 0
            for i, p in enumerate(P):
                if p.part != n: continue
                q = p.m.to_mesh(); v = np.asarray(q.vert_properties)[:, :3].astype("f4"); V.append(v); T.append(np.asarray(q.tri_verts).astype("i4") + at); at += len(v)
                R.append(np.broadcast_to(rejects.values(F[i]), (len(v), len(rejects.ATTRS), 3)))
            if V: out[n] = dict(v=np.vstack(V), f=np.vstack(T), rj=np.vstack(R))
        return out

    def save(self):
        shutil.rmtree(OUT, ignore_errors=True); OUT.mkdir(parents=True); stones = self.roof_stones()
        for n, (mat, m) in self.parts.items():
            if mat in ("insulation", "granite_hidden"): continue                     # inside the walls and the roof: in the audit and the drawings, not rendered
            if n in stones: np.savez_compressed(OUT / f"{n}.npz", mat=mat, **stones[n]); continue
            q = m.to_mesh(); np.savez_compressed(OUT / f"{n}.npz", v=np.asarray(q.vert_properties)[:, :3].astype("f4"), f=np.asarray(q.tri_verts).astype("i4"), mat=mat)
        d = self.h.export(ROOT / "out" / "model.json"); d["bare"] = [dict(room=r, air=[[round(float(v), 3) for v in m.bounding_box()] for m in M]) for r, M in self.bare_air().items()]
        (ROOT / "out" / "model.json").write_text(__import__("json").dumps(d, indent=1))


def build():
    h = House(); s = Scene(h); s.stone(); s.envelope(); s.interior(); s.windows(); s.expose(); s.services(); s.ground(); s.detail(); s.save(); return s


if __name__ == "__main__":
    s = build()
    for n, (mat, m) in s.parts.items(): print(f"{n:28s} {mat:14s} tris {m.num_tri():7d} vol {m.volume():10.1f}")
