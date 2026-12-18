"""Limit analysis (Heyman, no-tension) of the stone rib + wall + pier with ALL STEEL REMOVED.
A thrust line inside the stone proves stability (safe theorem). The geometric safety factor is the
largest factor by which every section can be shrunk about its centre while a thrust line still fits."""
import math
import numpy as np
from scipy.optimize import linprog
from ..model import House, FT
from ..stone import granite_weights

N = 40


class Arch:
    def __init__(self, h: House, trib_ft, s_depth, n_depth, erode_mm=0.0, snow=(0.0, 0.0), wind=0.0, ah=0.0, gamma_d=1.0, win=0.4):
        """snow: (south, north) kPa on plan. wind: net horizontal kPa on north->south faces. ah: horizontal accel (g)."""
        self.h, self.b = h, trib_ft * FT
        self.er = erode_mm / 1000
        m = h.p["materials"]; self.gs, self.gg = m["sandstone"]["gamma"], m["granite"]["gamma"]
        self.snow, self.wind, self.ah, self.gd, self.win = snow, wind, ah, gamma_d, win
        self.depth = {"S": s_depth, "N": n_depth}
        self.loads = {}; self.cuts = {}
        for side in "SN": self._build(side)

    def _build(self, side):
        h, b, r = self.h, self.b, self.h.p["roof"]
        c = math.cos(h.pitch)
        w_plank = r["plank_in"] / 12 * FT * self.gs / c
        gw = granite_weights(h); w_gran = (r["granite_in"] / 12 * FT * gw["roof_factor"] - self.er) * self.gg / c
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
        if kind == "v": return [l[:4] for l in self.loads[side] if l[0] >= v * FT]
        z = v
        ymin = (z - self.h.p["roof"]["plank_z0"]) / self.h.tan
        return [l[:4] for l in self.loads[side] if l[0] >= ymin * FT] + self._wall_above(side, z)

    def _rows(self, shrink):
        """Constraints on apex unknowns (H, V, M): moment about each end of every cut must have opposite sign."""
        A, B = [], []
        za = self.h.z_plank(self.h.D / 2) * FT; ya = self.h.D / 2 * FT
        for side in "SN":
            s = 1 if side == "S" else -1
            for cut in self.cuts[side]:
                F = self._forces(side, cut)
                I, O = np.array(cut[2]) * FT, np.array(cut[3]) * FT
                mid = (I + O) / 2; I, O = mid + (I - mid) * shrink, mid + (O - mid) * shrink
                for P, sign in ((I, 1), (O, -1)):
                    # moment, positive = tends to rotate the half-arch outward over P ... outward = -y
                    # apex force on this half: H outward at (ya, za), V*s down, couple M
                    mh = (za - P[1]); mv = -(ya - P[0]) * s; mm = 1.0   # crown couple is symmetric in outward-positive terms
                    m0 = sum(fy * (z - P[1]) - fz * (y - P[0]) for y, z, fy, fz in F)
                    # inner end: resultant must fall outside I (moment outward >= 0); outer end: <= 0
                    A.append([-sign * mh, -sign * mv, -sign * mm]); B.append(sign * m0)
        return np.array(A, float), np.array(B, float)

    def solve(self, shrink, obj=(1, 0, 0)):
        A, B = self._rows(shrink)
        return linprog(obj, A_ub=A, b_ub=B, bounds=[(0, None), (None, None), (None, None)], method="highs")

    def gsf(self):
        if self.solve(1.0).status != 0: return 0.0, None
        lo, hi = 0.0, 1.0
        for _ in range(22):
            m = (lo + hi) / 2
            if self.solve(m).status == 0: hi = m
            else: lo = m
        return 1 / hi, self.solve(hi * 1.0005)

    def line(self, x):
        """Thrust line points (feet) and resultant at base for solution x."""
        H, V, M = x; za = self.h.z_plank(self.h.D / 2) * FT; ya = self.h.D / 2 * FT; res = {}
        for side in "SN":
            s = 1 if side == "S" else -1; pts = []
            for cut in self.cuts[side]:
                F = self._forces(side, cut); I, O = np.array(cut[2]) * FT, np.array(cut[3]) * FT
                mom = lambda P: H * (za - P[1]) - V * s * (ya - P[0]) + M + sum(fy * (z - P[1]) - fz * (y - P[0]) for y, z, fy, fz in F)
                mi, mo = mom(I), mom(O); t = mi / (mi - mo) if abs(mi - mo) > 1e-9 else .5
                X = I + t * (O - I)
                pts.append((X[0] / FT, X[1] / FT, H + sum(f[2] for f in F), sum(f[3] for f in F) + V * s, t))
            res[side] = pts
        return res


def run(h=None):
    h = h or House(); c = h.p["climate"]; S = 0.8 * c["Ss"] + c["Sr"]
    w = c["q50"] * 2.0
    ero, up = [h.p["weathering"][k] * h.p["weathering"]["years"] / 1000 for k in ("design", "upper")]
    out = []
    for name, trib, sd, win in (("Wing rib", h.bay("wing"), h.p["pier"]["depth"], .35), ("Hall rib", h.bay("hall"), h.p["pier"]["hall_depth"], .6)):
        for case, kw in (("Self-weight", {}), ("+ full snow", dict(snow=(S, S))), ("+ snow one side", dict(snow=(S, 0))),
                         ("+ 1/50 wind x1.4", dict(wind=1.4 * w, gamma_d=.9)), ("Seismic 0.15 g", dict(ah=.15)),
                         ("Self-weight, eroded 87 mm", dict(erode_mm=ero)), ("Snow one side, eroded 87 mm", dict(erode_mm=ero, snow=(S, 0))),
                         ("Wind x1.4, eroded 87 mm", dict(erode_mm=ero, wind=1.4 * w, gamma_d=.9)), ("Self-weight, eroded 250 mm", dict(erode_mm=up))):
            a = Arch(h, trib, sd, 7.0, win=win, **kw); g, sol = a.gsf()
            d = dict(rib=name, case=case, gsf=g)
            if sol is not None:
                ln = a.line(sol.x); b = ln["S"][-1]; d.update(H=sol.x[0], Hb=b[2], Vb=b[3], yb=b[0], tb=b[4], line=ln)
            out.append(d)
    return out


if __name__ == "__main__":
    for d in run(): print(f'{d["rib"]:9s} {d["case"]:30s} GSF={d["gsf"]:.2f}', "" if "H" not in d else f'H={d["H"]:.0f} kN base V={d["Vb"]:.0f} kN at y={d["yb"]:.2f} ft')
