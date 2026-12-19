"""Limit analysis (Heyman, no-tension) of the stone rib + wall + pier with ALL STEEL REMOVED.
A thrust line inside the stone proves stability (safe theorem). The geometric safety factor is the
largest factor by which every section can be shrunk about its centre while a thrust line still fits.

The house as designed is checked on its real joints (stone.rib_stones): the plumb crown joint, the ring joints square to
the soffit, and every course bed down to the rock. Concept A (owner, 2026-12-18) puts 6 in of cellular glass between the
sandstone and the granite pier, so there are two leaves: the rib with the sandstone wall (A), and the pier (B). They meet
only at the pier struts (params pier.struts: bed courses, two granite struts each), which carry a compression N_s >= 0 of
at most their long-term bearing capacity, and the climbing struts, hooked at both ends (2026-12-19), a tension down to their hook capacity:
they bond the two leaves. Nothing else crosses. The thrust line of A has to stay inside the sandstone at
every bed (less the bed rebate) and that of B inside the pier; the strut forces are unknowns of the same linear programme.
The planks seated on the pier steps load B, the rest A. The granite skin stands on its own plinth: only its horizontal
inertia and the wind on it reach A, through the ties. A house that is not on the kit lattice (design studies) keeps a
continuous rib with vertical cuts and one composite wall."""
import math
import numpy as np
from scipy.optimize import linprog
from ..model import House, FT
from ..stone import granite_weights, rib_stones, on_lattice, pier_edge, zstrut_tension, Joint

N = 40


class Arch:
    def __init__(self, h: House, trib_ft, s_depth, n_depth, erode_mm=0.0, snow=(0.0, 0.0), wind=0.0, ah=0.0, gamma_d=1.0, win=0.4, stones=None, struts=None, strut_mpa=None, hooked=True):
        """snow: (south, north) kPa on plan. wind: net horizontal kPa on north->south faces. ah: horizontal accel (g).
        stones: cut the rib on its real joints (default: if the house is on the kit lattice). struts: {kind: bed courses} or [(course, kind[, kN])]
        (default params pier.struts); PS lies level in the bed joint, PZ climbs one course from a toe under the pier's next block to a head in the
        sandstone's bed rebate. strut_mpa: their bearing stress limit (default the sandstone's long-term limit, 0.2 fc). hooked: the climbing struts'
        foot and head also carry tension (stone.zstrut_tension), so they bond the two leaves (2026-12-19); False: compression only; a number: that
        tension, kN, a strut."""
        self.h, self.b = h, trib_ft * FT; self.kit = on_lattice(h) if stones is None else stones
        self.er = erode_mm / 1000
        m = h.p["materials"]; self.gs, self.gg = m["sandstone"]["gamma"], m["granite"]["gamma"]
        self.snow, self.wind, self.ah, self.gd, self.win = snow, wind, ah, gamma_d, win
        self.depth = {"S": s_depth, "N": n_depth}
        W = h.p["stone_unit"]["wall"]; sig = (strut_mpa if strut_mpa is not None else m["sandstone"]["fc"] * m["long_term_stress_ratio"]) * 1000      # kPa
        S = h.p["pier"].get("struts", {}) if struts is None else struts; S = [(k, kind) for kind, ks in S.items() for k in ks] if isinstance(S, dict) else list(S)
        self.struts = S if self.kit else []; I = .0254; self.th, self.toe, self.head, self.cap, self.lo = [], [], [], [], []
        tz = 2 * (zstrut_tension(Joint(h, "wall"), m)["T"] if hooked is True else float(hooked or 0)) if W.get("foot") else 0.0      # two hooked climbing struts a course: they also pull
        for q in self.struts:                                                            # (course, kind[, kN]): toe on the pier, head in the sandstone, metres
            k, kind = q[:2]
            if kind == "PS": t, hd, area = (-h.pier_back * FT, (21 * k + W["tie"] / 2) * I), (-(h.ts * 12 - W["tie_in"]) * I, (21 * k + W["tie"] / 2) * I), W["tie"]
            else: rw = W["tie_in"] + W["play"]; t, hd, area = ((-h.pier_back * 12 - W["toe"] / 2) * I, (21 * k + .5) * I), ((-h.ts * 12 + rw / 2) * I, (21 * (k + W["rise"]) + W["tie"] + W["lug_h"] / 2) * I), rw     # the stepped head bears on the whole rebate ceiling
            self.lo.append(-tz if kind == "PZ" else 0.0); self.toe.append(t); self.head.append(hd); self.th.append(math.atan2(hd[1] - t[1], hd[0] - t[0])); self.cap.append(q[2] if len(q) > 2 else 2 * W["strut_w" if kind == "PS" else "zstrut_w"] * area * I * I * sig)
        self.y_back = -h.pier_back; self.y_a = -(h.ts - (W["tie_in"] + W["play"]) / 12); self.n_max = max(self.cap, default=0)     # ft: pier back; sandstone bed outside the rebate
        self.loads = {}; self.cuts = {}
        for side in "SN": (self._build_kit if self.kit else self._build)(side)

    def _build_kit(self, side):
        """Loads and cuts of one half from the catalogue stones. Feet for places, kN for loads, like _build.
        A load is (y, z, out, down, tag, rank): a ring joint carries the roof beyond its head and the rib stones of higher rank;
        the bed under wall course k carries the planks seated above it (plank j sits on course j - 1) and every stone above."""
        h, b, r = self.h, self.b, self.h.p["roof"]; c = math.cos(h.pitch); gw = granite_weights(h); sg = 1 if side == "S" else -1
        St, Jn, info = rib_stones(h); pd = self.depth[side]; hall = pd > h.p["pier"]["depth"] + 1e-9; a = h.D / 2; yo = -(h.tw + pd); eave = yo - (r["overhang"] if hall else r.get("wing_overhang", r["overhang"]))
        t_pl = r.get("plank_hall_in", r["plank_in"]) if b > h.bay("wing") * FT + 1e-9 else r["plank_in"]; j0 = math.ceil((eave * 12 + 372) / 18 - 1e-9); y_pl = (18 * j0 - 372) / 12      # first plank: granite, the eave soffit
        w_gran = (r["granite_in"] / 12 * FT * gw["roof_factor"] - self.er) * self.gg / c + r.get("cg_in", 0) / 12 * FT * h.p["thermal"]["cg"].get("gamma", 0) / c      # the roof's cellular glass rides with the granite
        sn = self.snow[0 if side == "S" else 1]; L = []; ys = np.linspace(eave, a, 200)
        for y0, y1 in zip(ys[:-1], ys[1:]):
            y = (y0 + y1) / 2; dy = (y1 - y0) * FT; g = 0 if y < y_pl else self.gg if y < y_pl + 1.5 else self.gs; dead = (t_pl / 12 * FT * gw["plank_factor"] * g / c + w_gran) * b * dy
            wd = self.wind * b * dy * h.tan * 0.5                                    # wind: pressure on the windward (north) slope, suction on the south: both push south
            L.append((y * FT, (h.z_plank(y) + h.roof_dz / 2) * FT, wd * sg + self.ah * dead * sg, self.gd * dead + sn * b * dy, "roof", 0))
        for y, v, g in ((eave + .75, gw["eave"], self.gg), (a - .5, gw["ridge"] / 2, self.gg), (a - .25, gw["ridge_plank"] / 2, self.gs)):      # eave bar extra, half the saddle, half the ridge plank
            W = v * FT ** 2 * g * b; L.append((y * FT, (h.z_plank(y) + h.roof_dz) * FT, self.ah * W * sg, self.gd * W, "roof", 0))
        lf = 2 * h.p["rib"]["leaf_in"] / 12 * FT; n = len(St)
        def stone(q, rank):
            q = np.array(q, float) / 12; x, y = q[:, 0], q[:, 1]; cr = x * np.roll(y, -1) - np.roll(x, -1) * y; A = cr.sum() / 2; cy = ((x + np.roll(x, -1)) * cr).sum() / (6 * A); cz = ((y + np.roll(y, -1)) * cr).sum() / (6 * A)
            W = abs(A) * FT ** 2 * lf * self.gs; L.append((cy * FT, cz * FT, self.ah * W * sg, self.gd * W, "rib", rank))
        for d in St: stone(d["poly"], d["order"])
        for k in range(info["crown"], 36): stone([(18 * k - 348, 21 * k), (a * 12, 21 * k), (a * 12, 21 * k + 21), (18 * k - 348, 21 * k + 21)], n)     # level courses over the crown, half to each side
        self.loads[side] = L; cuts = []; k0 = int(St[0]["code"][2:]); nose = (yo + self.er / FT) * 12
        for i in range(n - 1, n - 1 - sum(1 for d in St if d["code"][:2] in ("RK", "RW", "RC")), -1): cuts.append(("v", i, tuple(np.array(Jn[i][0]) / 12), tuple(np.array(Jn[i][1]) / 12)))
        for k in range(k0 + len([d for d in St if d["code"][:2] == "RS"]), round(h.lv["rock"] * 12 / 21) - 1, -1):
            yi = Jn[k - 1 - k0][0][0] if k > k0 else 0.0; cuts.append(("h", k, (yi / 12, 21 * k / 12), (max(nose, 18 * k - 348) / 12, 21 * k / 12)))
        if self.struts:                                                                # the sandstone stops at the bed rebate; the pier is its own leaf
            cuts = [c if c[0] == "v" else ("h", c[1], c[2], (self.y_a, c[3][1])) for c in cuts]
            cuts += [("p", k, (self.y_back, 21 * k / 12), (max(nose, 18 * k - 348) / 12, 21 * k / 12)) for k in range(17, round(h.lv["rock"] * 12 / 21) - 1, -1) if 18 * k - 348 < self.y_back * 12]
        self.cuts[side] = cuts; self.pw = h.p["pier"]["width"] * FT; self.yo = getattr(self, "yo", {}); self.yo[side] = yo; self.k0 = k0; self.n = n

    def _build(self, side):
        h, b, r = self.h, self.b, self.h.p["roof"]
        c = math.cos(h.pitch)
        w_plank = r["plank_in"] / 12 * FT * self.gs / c
        gw = granite_weights(h); w_gran = (r["granite_in"] / 12 * FT * gw["roof_factor"] - self.er) * self.gg / c + r.get("cg_in", 0) / 12 * FT * h.p["thermal"]["cg"].get("gamma", 0) / c
        sn = self.snow[0 if side == "S" else 1]
        rib_w = 2 * h.p["rib"]["leaf_in"] / 12 * FT
        pd, o = self.depth[side], r["overhang"]
        a = h.D / 2
        yo = -(h.tw + pd)                       # pier nose (in "distance from inner face" coordinates, outward negative)
        L = []                                  # (y, z, Fy_out, Fz_down, tag) ; y in metres inward positive
        ys = np.linspace(yo - o, a, 160)
        for y0, y1 in zip(ys[:-1], ys[1:]):
            y = (y0 + y1) / 2; dy = (y1 - y0) * FT
            dead = (w_plank + w_gran) * b * dy; s = sn * b * dy
            zc = h.z_plank(y) + h.roof_dz / 2
            # wind: pressure normal to slope on windward (north), suction on leeward (south), pushes toward south
            wd = self.wind * b * dy * h.tan * 0.5
            out = wd if side == "S" else -wd
            L.append((y * FT, zc * FT, out + self.ah * dead * (1 if side == "S" else -1), self.gd * dead + s, "roof"))
            if y > 0:
                rw = (h.z_plank(y) - h.rib_intrados(y)) * FT * rib_w * self.gs * dy
                L.append((y * FT, (h.z_plank(y) + h.rib_intrados(y)) / 2 * FT, self.ah * rw * (1 if side == "S" else -1), self.gd * rw, "rib"))
        for y, v in ((yo - o + .75, gw["eave"]), (a - .5, gw["ridge"] / 2)):                                # eave block extra, half the ridge saddle
            W = v * FT ** 2 * self.gg * b; L.append((y * FT, (h.z_plank(y) + h.roof_dz) * FT, self.ah * W * (1 if side == "S" else -1), self.gd * W, "roof"))
        self.loads[side] = L
        pw = h.p["pier"]["width"] * FT
        # vertical cuts in the rib, then horizontal cuts in wall + pier
        cuts = []
        for y in np.linspace(a, 0, N): cuts.append(("v", y, (y, h.rib_intrados(y)), (y, h.z_plank(y))))
        base = h.lv["rock"]
        for z in np.linspace(h.p["rib"]["spring_z"], base, N):
            yout = max(yo + self.er / FT, (z - r["plank_z0"]) / h.tan)
            cuts.append(("h", z, (0.0, z), (yout, z)))
        self.cuts[side] = cuts
        self.pw = pw; self.yo = getattr(self, "yo", {}); self.yo[side] = yo

    def _courses_above(self, side, k, leaf=None):
        """Wall and pier above the bed under course k, course by course (metres, kN). Between frames: the sandstone leaf and
        the granite bars in front of it, less the windows. At the frame: the pier out to its stepped edge; behind it the
        sandstone with the 12 in steel chase, and from the springing up the rib springers, which are already in the loads.
        leaf 'A' (sandstone) or 'B' (pier) when the cellular glass parts them: the skin's weight then goes to its own plinth and only
        its inertia and the wind on it reach the sandstone, through the ties; the pier takes the wind on its own face."""
        h, b = self.h, self.b; out = []; W = h.p["stone_unit"]["wall"]; gw = granite_weights(h); sg = 1 if side == "S" else -1; yo = self.yo[side]; nose = (yo + self.er / FT) * 12; ts = h.ts * 12; c = W["course"] / 12 * FT
        skin = W["t"] / 12 * FT * gw["wall_factor"]; bay = (b - self.pw) * (1 - self.win); slot = h.p["rib"]["slot_in"] / 12 * FT
        def add(y0, y1, z0, w, g):
            if y1 > y0: Wt = (y1 - y0) / 12 * FT * c * w * g; out.append(((y0 + y1) / 24 * FT, (z0 + 10.5) / 12 * FT, self.ah * Wt * sg, self.gd * Wt))
        A, B = leaf != "B", leaf != "A"; pb = -h.pier_back * 12 if leaf else -ts
        for m in range(max(k, round(h.lv["rock"] * 12 / 21)), 19):
            z0 = 21 * m; top = m == 18                                              # the wall head is coped under the planks: half a course
            if A: add(-ts, 0, z0, bay * (.5 if top else 1), self.gs)
            if not top and A: Wt = skin * c * bay * self.gg; out.append((-(ts + W["cavity"] + W["t"] / 2) / 12 * FT, (z0 + 10.5) / 12 * FT, self.ah * Wt * sg, 0.0 if leaf else self.gd * Wt))
            if not top and B: add(max(nose, pier_edge(yo * 12, m)), pb, z0, self.pw, self.gg)
            if m < self.k0 and A: add(-ts, 0, z0, self.pw - slot, self.gs)
        if self.wind:
            hgt = max(h.z_plank(yo) - 21 * k / 12, 0); F = self.wind * 0.6 * b * hgt * FT * (1 if not leaf else self.pw / b if leaf == "B" else 1 - self.pw / b); out.append((yo * FT, (21 * k / 12 + hgt / 2) * FT, F * sg, 0.0))
        return out

    def _wall_above(self, side, z):
        """weight & moment pieces of ring wall + pier above level z (metres, kN)."""
        h, b = self.h, self.b; out = []
        top = lambda y: h.z_plank(y)
        yo = self.yo[side]
        ys = np.linspace(yo + self.er / FT, 0, 60)
        for y0, y1 in zip(ys[:-1], ys[1:]):
            y = (y0 + y1) / 2; hgt = top(y) - z
            if hgt <= 0: continue
            dy = (y1 - y0) * FT
            ring = y > -h.tw
            g = self.gs if y > -h.ts else self.gg
            width = self.pw + ((b - self.pw) * (1 - self.win) if ring else 0)
            W = hgt * FT * dy * width * g
            out.append((y * FT, (z + hgt / 2) * FT, self.ah * W * (1 if side == "S" else -1), self.gd * W))
        # wind on wall / pier faces above z
        if self.wind:
            hgt = max(top(yo) - z, 0)
            F = self.wind * 0.6 * b * hgt * FT
            out.append((yo * FT, (z + hgt / 2) * FT, F if side == "S" else -F, 0.0))
        return out

    def _forces(self, side, cut):
        kind, v, I, O = cut
        if self.kit:
            if kind == "v": return [l[:4] for l in self.loads[side] if (l[0] >= O[0] * FT - 1e-9 if l[4] == "roof" else l[5] > v)]
            yb = self.y_back * FT if self.struts else -1e9; y0 = (18 * v - 354) / 12 * FT
            # the planks on the pier steps load the pier with their weight; their sideways pull (wind, earthquake) stays in the interlocked deck, which is held by the rib and the sandstone
            if kind == "p": return [(l[0], l[1], 0.0, l[3]) for l in self.loads[side] if l[4] == "roof" and y0 <= l[0] < yb] + self._courses_above(side, v, "B")
            return [l[:4] for l in self.loads[side] if (l[0] >= max(y0, yb) if l[4] == "roof" else l[5] >= v - self.k0)] + [(l[0], l[1], l[2], 0.0) for l in self.loads[side] if l[4] == "roof" and y0 <= l[0] < yb] + self._courses_above(side, v, "A" if self.struts else None)
        if kind == "v": return [l[:4] for l in self.loads[side] if l[0] >= v * FT]
        z = v
        ymin = (z - self.h.p["roof"]["plank_z0"]) / self.h.tan
        return [l[:4] for l in self.loads[side] if l[0] >= ymin * FT] + self._wall_above(side, z)

    def _coef(self, side, cut, P):
        """Moment about P (outward positive) per unit of each unknown: crown H, V, M, then the strut forces of the south and north halves.
        A strut at or above the bed pushes the pier out and the sandstone in; the pier leaf has no crown."""
        s = 1 if side == "S" else -1; za = self.h.z_plank(self.h.D / 2) * FT; ya = self.h.D / 2 * FT; n = len(self.struts)
        c = [0.0, 0.0, 0.0] if cut[0] == "p" else [za - P[1], -(ya - P[0]) * s, 1.0]; st = [0.0] * (2 * n)
        if cut[0] != "v":                                                              # each strut pushes the pier out (and down) along its axis, the sandstone back
            for i, (t, th) in enumerate(zip(self.toe, self.th)):
                if self._above(i, cut): st[i + (0 if side == "S" else n)] = (math.cos(th) * (t[1] - P[1]) - math.sin(th) * (t[0] - P[0])) * (1 if cut[0] == "p" else -1)
        return c + st

    def _above(self, i, cut):
        """Does strut i act on the free body above this bed? On the pier where its toe is, on the sandstone where its head is."""
        return (self.toe if cut[0] == "p" else self.head)[i][1] > cut[2][1] * FT + 1e-6

    def _rows(self, shrink):
        """Constraints on the unknowns (crown H, V, M and the strut forces): moment about each end of every cut must have opposite sign."""
        A, B = [], []
        for side in "SN":
            for cut in self.cuts[side]:
                F = self._forces(side, cut)
                I, O = np.array(cut[2]) * FT, np.array(cut[3]) * FT
                mid = (I + O) / 2; I, O = mid + (I - mid) * shrink, mid + (O - mid) * shrink
                for P, sign in ((I, 1), (O, -1)):
                    # moment, positive = tends to rotate the free body outward over P (outward = -y); inner end >= 0, outer end <= 0
                    m0 = sum(fy * (z - P[1]) - fz * (y - P[0]) for y, z, fy, fz in F)
                    A.append([-sign * q for q in self._coef(side, cut, P)]); B.append(sign * m0)
        return np.array(A, float), np.array(B, float)

    def solve(self, shrink, obj=None):
        A, B = self._rows(shrink); n = 2 * len(self.struts); obj = list(obj or (1, 0, 0)) + [0] * (A.shape[1] - len(obj or (1, 0, 0)))
        cap = list(zip(self.lo, self.cap)); return linprog(obj, A_ub=A, b_ub=B, bounds=[(0, None), (None, None), (None, None)] + cap * 2, method="highs")

    def gsf(self):
        if self.solve(1.0).status != 0: return 0.0, None
        lo, hi = 0.0, 1.0
        for _ in range(22):
            m = (lo + hi) / 2
            if self.solve(m).status == 0: hi = m
            else: lo = m
        return 1 / hi, self.solve(hi * 1.0005)

    def width(self, cut):
        """Stone the thrust bears on across a cut, metres: the two rib leaves, or the pier from the springing down."""
        if cut[0] == "p": return self.pw
        if cut[0] == "h" and self.struts and cut[1] <= self.k0:                         # the sandstone beside the steel chase, the load spreading at 60 degrees
            w0 = self.pw - self.h.p["rib"]["slot_in"] / 12 * FT; return min(w0 + 2 * math.tan(math.radians(30)) * 21 * (self.k0 - cut[1]) * .0254, w0 + (self.b - self.pw) * (1 - self.win))   # below the springing (EN 1996-1-1 6.1.3), at most the wall it carries
        return 2 * self.h.p["rib"]["leaf_in"] / 12 * FT if cut[0] == "v" or (self.kit and cut[1] > self.k0) else self.pw

    def line(self, x):
        """Thrust line points (feet) and resultant at base for solution x."""
        H, V, M = x[:3]; x = np.asarray(x); res = {}; n = len(self.struts)
        for side in "SN":
            s = 1 if side == "S" else -1; pts = []; Ns = x[3:3 + n] if side == "S" else x[3 + n:3 + 2 * n]
            for cut in self.cuts[side]:
                F = self._forces(side, cut); I, O = np.array(cut[2]) * FT, np.array(cut[3]) * FT
                mom = lambda P: float(np.dot(self._coef(side, cut, P), x)) + sum(fy * (z - P[1]) - fz * (y - P[0]) for y, z, fy, fz in F)
                mi, mo = mom(I), mom(O); t = mi / (mi - mo) if abs(mi - mo) > 1e-9 else .5
                X = I + t * (O - I); on = [i for i in range(n) if cut[0] != "v" and self._above(i, cut)]; nh = sum(Ns[i] * math.cos(self.th[i]) for i in on); nv = sum(Ns[i] * math.sin(self.th[i]) for i in on)
                hz = (nh if cut[0] == "p" else H - nh) + sum(f[2] for f in F); vz = sum(f[3] for f in F) + (nv if cut[0] == "p" else V * s - nv)
                pts.append((X[0] / FT, X[1] / FT, hz, vz, t))
            res[side] = pts
        return res

    def strut_forces(self, x):
        """kN per strut course (two struts), south half: {kind course: N}."""
        return {f"{q[1]}{q[0]}": v for q, v in zip(self.struts, np.asarray(x)[3:3 + len(self.struts)])}


def run(h=None):
    h = h or House(); c = h.p["climate"]; S = 0.8 * c["Ss"] + c["Sr"]
    w = c["q50"] * 2.0
    ero, up = [h.p["weathering"][k] * h.p["weathering"]["years"] / 1000 for k in ("design", "upper")]
    out = []
    nd = h.p["pier"]["depth"]                                                          # the north piers (v2 ran them at 7.0 ft, the wing depth then)
    for name, trib, sd, win in (("Wing rib", h.bay("wing"), h.p["pier"]["depth"], .35), ("Hall rib", h.bay("hall"), h.p["pier"]["hall_depth"], .6)):
        for case, kw in (("Self-weight", {}), ("+ full snow", dict(snow=(S, S))), ("+ snow one side", dict(snow=(S, 0))),
                         ("+ 1/50 wind x1.4", dict(wind=1.4 * w, gamma_d=.9)), ("Seismic 0.15 g", dict(ah=.15)),
                         ("Self-weight, eroded 87 mm", dict(erode_mm=ero)), ("Snow one side, eroded 87 mm", dict(erode_mm=ero, snow=(S, 0))),
                         ("Wind x1.4, eroded 87 mm", dict(erode_mm=ero, wind=1.4 * w, gamma_d=.9)), ("Self-weight, eroded 250 mm", dict(erode_mm=up))):
            a = Arch(h, trib, sd, nd, win=win, **kw); g, sol = a.gsf()
            d = dict(rib=name, case=case, gsf=g)
            if sol is not None:
                ln = a.line(sol.x); b = ln["S"][-1]; d.update(H=sol.x[0], Hb=b[2], Vb=b[3], yb=b[0], tb=b[4], line=ln, struts=a.strut_forces(sol.x), n_max=a.n_max)
            out.append(d)
    return out


if __name__ == "__main__":
    for d in run(): print(f'{d["rib"]:9s} {d["case"]:30s} GSF={d["gsf"]:.2f}', "" if "H" not in d else f'H={d["H"]:.0f} kN pier base H={d["Hb"]:.0f} V={d["Vb"]:.0f} kN at y={d["yb"]:.2f} ft struts', {k: round(v) for k, v in d.get("struts", {}).items()})
