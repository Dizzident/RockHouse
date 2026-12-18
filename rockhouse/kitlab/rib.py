"""Can the stone rib be one ring of pieces that fit a reject block, or even of identical voussoirs, and keep its
stone-only safety factor?

The v2 rib is a diaphragm 3 to 15 ft deep under a parabolic soffit; rockhouse.calcs.thrust proves it with vertical cuts
through the full depth, and v2 cuts it into pieces up to 12 ft long. Two ways of cutting it smaller are tested here:

  Soffit  the v2 soffit kept, one ring of wedges with joints square to it, 57 in deep or as deep as the planks allow;
  Ring    a two-centred arch (one circular arc per side), so that every voussoir is the same wedge, with level-coursed
          spandrel above it that only weighs on it.

The analysis is the repo's own (thrust.Arch: same loads, same wall and pier cuts, same linear program). Only the rib cuts
change, from vertical cuts to the ring's joints, so the thrust line has to stay inside one ring: stacking two rings
would let them slide on each other. Feet and kN, like thrust.py."""
import math
import numpy as np
from ..calcs import thrust
from ..model import FT
from . import plan as P

GW = dict(roof_factor=1.0504, ridge=4.2015, eave=2.7216)      # MEASURED: rockhouse.stone.granite_weights on v2
CASES = (("Self-weight", {}), ("+ full snow", dict(snow=(3.2, 3.2))), ("+ snow one side", dict(snow=(3.2, 0))),
         ("+ 1/50 wind x1.4", dict(wind=1.4, gamma_d=.9)), ("Self-weight, eroded 250 mm", dict(erode_mm=250.0)))
RIBS = (("Wing rib", 10.0, 7.0, .35), ("Hall rib", 13.0, 14.0, .6))      # name, tributary ft, south pier depth ft, window share (v2 thrust.run)
BASE = {"Wing rib": [2.469, 2.396, 2.353, 2.131, 2.354], "Hall rib": [2.117, 2.079, 2.043, 2.430, 2.016]}   # MEASURED: thrust.run(v2), same cases


class Shell:
    """Stand-in for rockhouse.model.House with exactly what thrust.Arch reads, from the v2 snapshot."""
    def __init__(self, intrados=None, spring_z=20.0, plank_z0=35.5):
        self.D, self.ts, self.tw, self.tan = P.D / 12, P.TS / 12, (P.TS + P.TG) / 12, P.TAN; self.pitch = P.PITCH
        self.roof_dz = (P.PLANK_T + P.ROOF_CAV + P.ROOF_T) / 12 / math.cos(P.PITCH); self.lv = dict(rock=P.LEVELS["rock"] / 12)
        self.p = dict(materials=dict(sandstone=dict(gamma=P.GAMMA["sandstone"]), granite=dict(gamma=P.GAMMA["granite"])),
                      roof=dict(plank_in=P.PLANK_T, granite_in=P.ROOF_T, overhang=2.0, plank_z0=plank_z0),
                      rib=dict(leaf_in=P.RIB["leaf"], spring_z=spring_z), pier=dict(width=3.0))
        self._in = intrados

    def z_plank(self, y): return self.p["roof"]["plank_z0"] + self.tan * min(y, self.D - y)

    def rib_intrados(self, y):
        if self._in: return self._in(min(y, self.D - y))
        y = min(y, self.D - y); a = self.D / 2; P0, P1, P2 = (0.0, 20.0), (12.0, 54.0), (a, self.z_plank(a) - 12.0)      # v2 bezier
        A, B, C = P0[0] - 2 * P1[0] + P2[0], 2 * (P1[0] - P0[0]), P0[0] - y
        t = -C / B if abs(A) < 1e-9 else (-B + math.sqrt(max(B * B - 4 * A * C, 0))) / (2 * A)
        return (1 - t) ** 2 * P0[1] + 2 * t * (1 - t) * P1[1] + t * t * P2[1]


class Ring:
    """One side of a two-centred arch: intrados a circular arc of radius R from the springing (0, zs) to the crown
    (a, zc); constant radial depth d. Feet."""
    def __init__(self, R, zs, zc, d, a=P.D / 24):
        self.R, self.zs, self.zc, self.d, self.a = R, zs, zc, d, a; m = np.array([a / 2, (zs + zc) / 2]); c = np.array([a, zc - zs]); L = np.linalg.norm(c)
        if R < L / 2: raise ValueError("radius too small")
        self.c = m + math.sqrt(R * R - L * L / 4) * np.array([c[1], -c[0]]) / L                 # centre: beyond the centreline, below the chord
        self.t0 = math.atan2(zs - self.c[1], 0 - self.c[0]); self.t1 = math.atan2(zc - self.c[1], a - self.c[0])
        if self.t0 < self.t1: self.t0 += 2 * math.pi                                            # springing is counter-clockwise of the crown

    def pt(self, t, r): return self.c + r * np.array([math.cos(t), math.sin(t)])
    def intrados(self, y): return self.c[1] + math.sqrt(max(self.R ** 2 - (y - self.c[0]) ** 2, 0))
    def arc(self): return self.R * abs(self.t0 - self.t1)

    def joints(self, n=thrust.N):
        """Radial joints from crown to springing as (intrados point, extrados point); the crown joint is the vertical one."""
        J = []
        for t in np.linspace(self.t1, self.t0, n):
            I, O = self.pt(t, self.R), self.pt(t, self.R + self.d)
            if O[0] > self.a: O = np.array([self.a, self.c[1] + math.sqrt((self.R + self.d) ** 2 - (self.a - self.c[0]) ** 2)]); I = np.array([self.a, self.zc]) if I[0] > self.a - 1e-9 else I
            J.append((I, O))
        return J

    def clear(self, h):
        """Least height of the plank underside above the ring's extrados (must be >= 0 for the ring to fit under the roof)."""
        return min(h.z_plank(O[0]) - O[1] for I, O in self.joints(80))


class Soffit(Ring):
    """Ring that keeps the v2 soffit (a parabola: quadratic bezier from the springing through the control point to the
    crown) with joints square to it. Its depth is d, or less where the roof planks are closer than that."""
    def __init__(self, d, pts=((0.0, 20.0), (12.0, 54.0), (P.D / 24, 35.5 + P.TAN * P.D / 24 - 12.0)), a=P.D / 24):
        self.d, self.a, self.zs, self.R = d, a, pts[0][1], float("inf"); self.pts = [np.array(q, float) for q in pts]; self.zc = pts[2][1]

    def at(self, t):
        P0, P1, P2 = self.pts; return (1 - t) ** 2 * P0 + 2 * t * (1 - t) * P1 + t * t * P2, 2 * (1 - t) * (P1 - P0) + 2 * t * (P2 - P1)

    def intrados(self, y):
        P0, P1, P2 = self.pts; A, B, C = P0[0] - 2 * P1[0] + P2[0], 2 * (P1[0] - P0[0]), P0[0] - y
        t = -C / B if abs(A) < 1e-9 else (-B + math.sqrt(max(B * B - 4 * A * C, 0))) / (2 * A)
        return float(self.at(t)[0][1])

    def arc(self, n=2000):
        q = np.array([self.at(t)[0] for t in np.linspace(0, 1, n)]); return float(np.linalg.norm(np.diff(q, axis=0), axis=1).sum())

    def joint(self, t, gap=0.0):
        I, T = self.at(t); nrm = np.array([-T[1], T[0]]) / np.linalg.norm(T); d = self.d
        if nrm[0] > 0: nrm = np.array([0.0, 1.0])                                  # past the crown of the parabola: plumb joint
        den = nrm[1] - P.TAN * nrm[0]; h0 = 35.5                                    # plank underside is z = h0 + TAN * y
        if den > 1e-9: d = min(d, (h0 + P.TAN * I[0] - gap - I[1]) / den)
        return I, I + max(d, 0.05) * nrm

    def joints(self, n=thrust.N): return [self.joint(t) for t in np.linspace(1, 0, n)]

    def clear(self, h): return min(h.z_plank(O[0]) - O[1] for I, O in self.joints(80))

    def voussoirs(self, unit=30.0):
        """One side cut into wedges of equal soffit length (at most `unit` inches): [(polygon in inches, depth ft at each joint)]."""
        n = math.ceil(self.arc() * 12 / unit); ts = np.linspace(0, 1, 4001); q = np.array([self.at(t)[0] for t in ts])
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]); cut = np.interp(np.linspace(0, s[-1], n + 1), s, ts); out = []
        for t0, t1 in zip(cut[:-1], cut[1:]):
            (I0, O0), (I1, O1) = self.joint(t0), self.joint(t1); out.append((12 * np.array([I0, I1, O1, O0]), (float(np.linalg.norm(O0 - I0)), float(np.linalg.norm(O1 - I1)))))
        return out


class RingArch(thrust.Arch):
    """thrust.Arch with the rib cuts replaced by ring joints (ring=None reproduces thrust.Arch on the v2 shell)."""
    def __init__(self, h, trib_ft, s_depth, n_depth, ring=None, **kw):
        self.ring = ring; super().__init__(h, trib_ft, s_depth, n_depth, stones=False, **kw)       # stones=False: the cuts come from _build below, not from the built kit

    def _build(self, side):                                    # as thrust.Arch._build, with GW in place of stone.granite_weights(h)
        h, b, r = self.h, self.b, self.h.p["roof"]; c = math.cos(h.pitch)
        w_plank = r["plank_in"] / 12 * FT * self.gs / c; w_gran = (r["granite_in"] / 12 * FT * GW["roof_factor"] - self.er) * self.gg / c
        sn = self.snow[0 if side == "S" else 1]; rib_w = 2 * h.p["rib"]["leaf_in"] / 12 * FT; pd, o = self.depth[side], r["overhang"]; a = h.D / 2
        yo = -(h.tw + pd); L = []; ys = np.linspace(yo - o, a, 160); sg = 1 if side == "S" else -1
        for y0, y1 in zip(ys[:-1], ys[1:]):
            y = (y0 + y1) / 2; dy = (y1 - y0) * FT; dead = (w_plank + w_gran) * b * dy; s = sn * b * dy; zc = h.z_plank(y) + h.roof_dz / 2
            wd = self.wind * b * dy * h.tan * 0.5; out = wd if side == "S" else -wd
            L.append((y * FT, zc * FT, out + self.ah * dead * sg, self.gd * dead + s, "roof"))
            if y > 0:
                rw = (h.z_plank(y) - h.rib_intrados(y)) * FT * rib_w * self.gs * dy
                L.append((y * FT, (h.z_plank(y) + h.rib_intrados(y)) / 2 * FT, self.ah * rw * sg, self.gd * rw, "rib"))
        for y, v in ((yo - o + .75, GW["eave"]), (a - .5, GW["ridge"] / 2)):
            W = v * FT ** 2 * self.gg * b; L.append((y * FT, (h.z_plank(y) + h.roof_dz) * FT, self.ah * W * sg, self.gd * W, "roof"))
        self.loads[side] = L; cuts = []
        if self.ring is None:
            for y in np.linspace(a, 0, thrust.N): cuts.append(("v", y, (y, h.rib_intrados(y)), (y, h.z_plank(y))))
        else:
            for I, O in self.ring.joints(): cuts.append(("v", float(O[0]), tuple(I), tuple(O)))       # free body = everything crown-side of the joint's extrados end
        for z in np.linspace(h.p["rib"]["spring_z"], h.lv["rock"], thrust.N):
            cuts.append(("h", z, (0.0, z), (max(yo + self.er / FT, (z - r["plank_z0"]) / h.tan), z)))
        self.cuts[side] = cuts; self.pw = h.p["pier"]["width"] * FT; self.yo = getattr(self, "yo", {}); self.yo[side] = yo


def gsf(ring=None, cases=CASES, ribs=RIBS):
    """{rib: [gsf per case]} and, for the first case, the worst ratio of shear to normal force across a rib joint."""
    out = {}; slide = {}
    for name, trib, sd, win in ribs:
        h = Shell(ring.intrados if ring else None, ring.zs if ring else 20.0); g = []
        for i, (case, kw) in enumerate(cases):
            a = RingArch(h, trib, sd, 7.0, ring=ring, win=win, **kw); f, sol = a.gsf(); g.append(f)
            if i == 0 and sol is not None:
                worst = 0.0
                for (kind, v, I, O), (y, z, H, V, t) in zip(a.cuts["S"], a.line(sol.x)["S"]):
                    if kind != "v": continue
                    d = np.array(O) - np.array(I); d /= np.linalg.norm(d); F = np.array([H, V])       # thrust across the joint: outward H, down V
                    tang = abs(F @ d); norm = abs(F @ np.array([d[1], -d[0]]))
                    worst = max(worst, tang / max(norm, 1e-9))
                slide[name] = worst
        out[name] = g
    return out, slide


def v2_intrados(y):
    return Shell().rib_intrados(y)


def quantities(ring, unit=30.0, n=400):
    """Ring geometry in kit terms: voussoir count and size, areas of ring and spandrel fill per rib (both sides, one
    leaf), how far the intrados drops below the v2 curve, and how far the springing joint reaches into the wall."""
    h = Shell(); ys = np.linspace(0, ring.a, n); dy = ys[1] - ys[0]; mid = (ys[:-1] + ys[1:]) / 2
    dia = 2 * sum((h.z_plank(y) - ring.intrados(y)) * dy for y in mid); v2 = 2 * sum((h.z_plank(y) - v2_intrados(y)) * dy for y in mid)
    J = ring.joints(200); area = 0.0
    for (I0, O0), (I1, O1) in zip(J[:-1], J[1:]):                     # ring area by quadrilaterals between successive joints
        q = np.array([I0, O0, O1, I1]); area += abs(sum(q[i][0] * q[(i + 1) % 4][1] - q[(i + 1) % 4][0] * q[i][1] for i in range(4))) / 2
    nv = math.ceil(ring.arc() * 12 / unit); lin = ring.arc() * 12 / nv; lex = lin * (ring.R + ring.d) / ring.R
    drop = max(v2_intrados(y) - ring.intrados(y) for y in ys); rise = max(ring.intrados(y) - v2_intrados(y) for y in ys)
    O = ring.joints(3)[-1][1]
    return dict(voussoirs_per_side=nv, voussoir_in=(round(lin, 2), round(lex, 2), round(ring.d * 12, 1), P.RIB["leaf"]), ring_ft2=2 * area, diaphragm_ft2=dia, fill_ft2=dia - 2 * area,
                v2_diaphragm_ft2=v2, drop_ft=drop, rise_ft=rise, springer_reach_ft=-float(O[0]), springer_top_ft=float(O[1]), clear_ft=ring.clear(h))


def table(ring=None, seismic=True):
    """Rows (rib, case, gsf) for the v2 diaphragm (ring=None) or a ring, over CASES plus the repo's seismic case."""
    cases = CASES + ((("Seismic 0.15 g", dict(ah=.15)),) if seismic else ())
    g, s = gsf(ring, cases=cases); return [(rib, c[0], g[rib][i]) for rib in g for i, c in enumerate(cases)], s


def fill_courses(ring, course=P.COURSE / 12, leaf=P.RIB["leaf"] / 12, bar=P.BLOCK / 12):
    """Level-coursed spandrel above the ring, one side of one leaf: [(z, y outer, y inner, pieces, mitred)]. The outer end
    of each course is square (the stepped top that seats the planks); the inner end is mitred to the extrados unless
    the course runs through over the crown."""
    h = Shell(); J = ring.joints(400); ex = sorted((float(O[1]), float(O[0])) for I, O in J)          # extrados as (z, y)
    zs, ys = np.array([e[0] for e in ex]), np.array([e[1] for e in ex]); out = []
    k = math.ceil(zs.min() / course)
    while k * course < h.z_plank(ring.a) - 1e-6:
        z = k * course; top = z + course; yo = max((top - h.p["roof"]["plank_z0"]) / h.tan, 0.0)       # where the course top meets the plank line
        ye = ring.a if z + course / 2 > zs.max() else float(np.interp(z + course / 2, zs, ys))
        if ye - yo > 0.25 and ye > 0: out.append((z, yo, ye, math.ceil((ye - max(yo, 0)) / bar), ye < ring.a - 1e-6))
        k += 1
    return out


KIT = Soffit(4.75)                  # recommended: v2 soffit kept, one ring of wedges 57 in deep (less where the roof is closer)
SAME = Ring(70, 18, 52, 4.75)       # identical voussoirs that keep the v2 margin: needs a 2.5 ft spandrel, so more stone and a lower soffit
SAME2 = Ring(70, 20, 54, 4.75)      # identical voussoirs with the v2 springing: less stone, the spandrel thins to 6 in, margin 1.93


def check(ring=KIT, floor=2.0):
    """Self-check: this code reproduces thrust.run on the v2 diaphragm, and the kit ring keeps the safety factor."""
    g0, _ = gsf(None, cases=CASES[:1], ribs=RIBS[1:]); ok0 = abs(g0["Hall rib"][0] - BASE["Hall rib"][0]) < 0.01
    g, s = gsf(ring); worst = min(min(v) for v in g.values()); v2 = min(min(v) for v in BASE.values()); deep = max(x for _, dep in ring.voussoirs(26.0) for x in dep) * 12
    return [("rib: v2 diaphragm reproduced (hall, self-weight)", round(g0["Hall rib"][0], 3), BASE["Hall rib"][0], ok0),
            ("rib: kit ring, least safety factor over the non-seismic cases (v2: %.2f)" % v2, round(worst, 3), floor, worst >= floor),
            ("rib: kit ring, shear / normal force on the worst joint", round(max(float(v) for v in s.values()), 2), 0.6, max(s.values()) < 0.6),
            ("rib: deepest wedge (in) against the long side of the envelope", round(deep, 1), P.ENVELOPE[0], deep + 2 * P.REJECT_KERF <= P.ENVELOPE[0])]


def scan(grid=None, verbose=False):
    """Rings that fit under the roof, ranked by their least safety factor over the cases and both ribs."""
    grid = grid or [(R, zs, zc, d) for R in (27, 30, 34, 40, 50) for zs in (16.0, 18.0, 20.0) for zc in (44.0, 47.0, 50.0) for d in (3.0, 4.0, 4.75)]
    res = []
    for R, zs, zc, d in grid:
        try: r = Ring(R, zs, zc, d)
        except ValueError: continue
        if r.clear(Shell()) < 0: continue
        g, s = gsf(r, cases=CASES[:3]); m = min(min(v) for v in g.values()); res.append((m, R, zs, zc, d, g, s))
        if verbose: print(f"R {R:4.0f} spring {zs:4.1f} crown {zc:4.1f} depth {d:4.2f}: min GSF {m:.2f}", flush=True)
    return sorted(res, key=lambda x: -x[0])


def report():
    out = []; h = Shell()
    for name, ring in (("v2 diaphragm, vertical cuts through the full depth (rockhouse.calcs.thrust)", None),
                       ("kit: one ring of wedges on the v2 soffit, 57 in deep or to the planks", KIT),
                       ("identical voussoirs, R 70 ft, springing 18 ft, crown 52 ft, 57 in deep", SAME),
                       ("identical voussoirs, R 70 ft, springing 20 ft (as v2), crown 54 ft, 57 in deep", SAME2)):
        rows, slide = table(ring); out.append(name)
        for rib in ("Wing rib", "Hall rib"): out.append("   %-9s " % rib + "  ".join("%s %.2f" % (c[:22], g) for r, c, g in rows if r == rib))
        if ring is None: continue
        f = fill_courses(ring); q = quantities(ring); worst = max(float(v) for v in slide.values())
        if isinstance(ring, Soffit):
            V = ring.voussoirs(26.0); d = [x for _, dep in V for x in dep]
            out.append("   %d wedges per side, each a different pair of joint angles; depth %.2f to %.2f ft; soffit unchanged; worst joint shear/normal %.2f; "
                       "level courses above the ring per side: %d" % (len(V), min(d), max(d), worst, len(f)))
        else:
            out.append("   %d identical voussoirs per side, %s in; ring %.0f ft2 + spandrel %.0f ft2 against the v2 diaphragm %.0f ft2 (%+.0f%% stone); soffit up to %.1f ft below v2; "
                       "spandrel at least %.2f ft; worst joint shear/normal %.2f; spandrel courses per side %d, %d of them mitred to the ring" % (
                           q["voussoirs_per_side"], q["voussoir_in"], q["ring_ft2"], q["fill_ft2"], q["v2_diaphragm_ft2"], 100 * (q["diaphragm_ft2"] / q["v2_diaphragm_ft2"] - 1),
                           q["drop_ft"], q["clear_ft"], worst, len(f), sum(1 for c in f if c[4])))
    return "\n".join(out)


if __name__ == "__main__":
    print(report())
