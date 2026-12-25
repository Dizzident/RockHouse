"""Concept A envelope (owner, 2026-12-18): granite skin | drained gap | cellular glass | sandstone, bare inside; cellular glass on the roof planks.
Thermal (ISO 6946 U with the ties and the air-gap allowance, surface temperatures and RH limits, Glaser, linear and point bridges by finite volumes),
the skin's ties and stability, the roof struts and the drying of the sandstone's construction moisture. SI units inside (m, W, K, Pa, kN);
the finite-volume solvers follow docs/research/insulated_interlock_calc.py, set to this house's geometry and params.

    uv run python -m rockhouse.calcs.envelope          # prints the results
"""
import math
from functools import lru_cache
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as sl
from ..model import House, FT
from ..stone import roof_bars

IN = 0.0254
# The owner's accepted risk (2026-12-18), the same words in the README, the calculation report, sheet A-502 and docs/research/insulated_interlock.md
RISK = ("Accepted risk: cellular glass insulation. Cellular glass has been made since 1942: about an 84-year record, not 10,000 years. "
        "It can fail by frost on wet cut-cell faces, by slow alkaline dissolution of the glass if it stays wet, and by crushing and creep under load. "
        "If it fails the house gets colder; the structure is unaffected, because no structural load passes through the glass (only the loose ridge strips stand on it, about 19 kPa): the skin stands on its own land, and the ties, "
        "the pier struts and the roof struts are stone. Remedy: the skin comes down course by course and the boards are replaced. "
        "Fallback: pumice gravel or perlite fill behind a stone screen (concept B), or the interior lining. The owner accepted this risk on 2026-12-18.")


def es(t):
    """Saturation vapour pressure (Pa) over water, or over ice below 0 C (Magnus, as EN ISO 13788)."""
    return 611.2 * math.exp(17.62 * t / (243.12 + t)) if t >= 0 else 611.2 * math.exp(22.46 * t / (272.62 + t))


class P:
    """The numbers the calcs need, from params (inches turned to metres)."""
    def __init__(s, h):
        c = h.p["thermal"]; W = h.p["stone_unit"]["wall"]; r = h.p["roof"]; s.h = h; s.c = c
        s.ti, s.to = c["t_in"], h.p["climate"]["t_min"]; s.dT = s.ti - s.to; s.kg, s.ks, s.kc = c["k_granite"], c["k_sandstone"], c["cg"]["k"]
        s.ts = h.ts * FT; s.tg = W["t"] * IN; s.gap = W["drain"] * IN; s.cg = (W["cavity"] - W["drain"]) * IN; s.pb = (W["t"] + W["cavity"] - W["pier_back"]) * IN   # CG behind a pier
        s.tie = W["tie"] * IN; s.bar = W["width"] * IN * W["course"] * IN; s.course = W["course"] * IN
        b = c.get("base", {}); s.cg_bg = b.get("wall_cg_in", W["cavity"] - W["drain"]) * IN; s.slab_cg = b.get("slab_cg_in", 0.0) * IN; s.gravel = b.get("gravel_in", 0.0) * IN
        s.z_thick = b.get("thick_below", h.lv["rock"]) * FT; s.wrap = b.get("foot_wrap", False); s.brk = r.get("eave_break_in", 0.0) * IN; s.brk_h = r.get("eave_break_hall_in", r.get("eave_break_in", 0.0)) * IN; s.rgap = h.p["stone_unit"]["roof"]["gap"] * IN
        rs = r["bay"] if roof_bars(h) == "bay" else r
        s.cg_r = r["cg_in"] * IN; s.plank = r["plank_in"] * IN; s.plank_hall = r.get("plank_hall_in", r["plank_in"]) * IN; s.strut = rs["strut_in"] * IN; s.strut_A = s.strut * rs.get("strut_w", rs["strut_in"]) * IN; s.rbar = W["width"] * IN * r["course"] * FT


# ---------------------------------------------------------------------------------------------------------------- finite volumes
def fv2d(K, bcs, h, ti):
    """Steady 2-D conduction on square cells h (m). K (nx, ny): conductivity, 0 = adiabatic void, negative codes = air or ground regions with
    bcs {code: (R surface, T)}. Returns cell T (nan off the solid) and the heat from code -1."""
    s = K > 0; n = int(s.sum()); idx = -np.ones(K.shape, int); idx[s] = np.arange(n); R_, C_, V_ = [], [], []; dg = np.zeros(n); b = np.zeros(n); q = []
    for di, dj in ((1, 0), (0, 1)):
        I, J = np.nonzero(s[:K.shape[0] - di, :K.shape[1] - dj] & s[di:, dj:]); g = 1 / (.5 / K[I, J] + .5 / K[I + di, J + dj]); a, e = idx[I, J], idx[I + di, J + dj]
        R_ += [a, e]; C_ += [e, a]; V_ += [-g, -g]; np.add.at(dg, a, g); np.add.at(dg, e, g)
    for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        I, J = np.nonzero(s); II, JJ = I + di, J + dj; ok = (II >= 0) & (II < K.shape[0]) & (JJ >= 0) & (JJ < K.shape[1]); I, J, II, JJ = I[ok], J[ok], II[ok], JJ[ok]
        for code, (R, T) in bcs.items():
            m = K[II, JJ] == code; g = h / (.5 * h / K[I[m], J[m]] + R); a = idx[I[m], J[m]]; np.add.at(dg, a, g); np.add.at(b, a, g * T)
            if code == -1: q.append((a, g))
    M = sp.csr_matrix((np.concatenate(V_), (np.concatenate(R_), np.concatenate(C_))), shape=(n, n)) + sp.diags(dg)
    T = sl.spsolve(M.tocsc(), b); TT = np.full(K.shape, np.nan); TT[s] = T
    return TT, sum(float(np.sum(g * (ti - T[a]))) for a, g in q)


def point_chi(p, a, k_tie, d_ins, gap, outer, k_out, A_trib, h=.0025):
    """Point transmittance (W/K) of one stone tie or strut of equivalent radius a crossing d_ins of cellular glass (and gap, open to the drained
    cavity) from the sandstone to an outer leaf `outer` m thick of conductivity k_out: axisymmetric finite volumes over its tributary area.
    Returns (chi, U clear, coldest room face C)."""
    Rc = math.sqrt(A_trib / math.pi); rf = np.r_[np.linspace(0, a, max(2, int(round(a / h))) + 1), np.linspace(a, Rc, int(math.ceil((Rc - a) / h)) + 1)[1:]]; nr = len(rf) - 1; rc = (rf[:-1] + rf[1:]) / 2; dr = np.diff(rf)
    L = [("s", p.ts, p.ks), ("i", d_ins, p.kc)] + ([("g", gap, 0.0)] if gap > 0 else []) + [("o", outer, k_out)]; zf = [0.0]
    for _, t, _ in L: zf += list(np.linspace(zf[-1], zf[-1] + t, max(2, int(round(t / h))) + 1)[1:])
    zf = np.array(zf); zc = (zf[:-1] + zf[1:]) / 2; dz = np.diff(zf); E = np.cumsum([0] + [t for _, t, _ in L]); Rv, Rsi, Rse = p.c["R_vent"], p.c["Rsi"], p.c["R_vent"] if gap > 0 else p.c["Rse"]
    def solve(tie):
        K = np.zeros((nr, len(zc)))
        for (_, t, k), z0, z1 in zip(L, E[:-1], E[1:]): K[:, (zc > z0) & (zc < z1)] = k
        if tie: K[np.ix_(rc < a, (zc > E[1] - .01) & (zc < E[-2] + .01))] = k_tie        # 1 cm into each leaf
        s = K > 0; n = int(s.sum()); idx = -np.ones(K.shape, int); idx[s] = np.arange(n); I, J = np.meshgrid(np.arange(nr), np.arange(len(zc)), indexing="ij")
        rows, cols, vals = [], [], []; dg = np.zeros(n); bb = np.zeros(n)
        def link(i1, j1, i2, j2, G): a1, a2 = idx[i1, j1], idx[i2, j2]; rows.extend([a1, a2]); cols.extend([a2, a1]); vals.extend([-G, -G]); np.add.at(dg, a1, G); np.add.at(dg, a2, G)
        m = s[:-1] & s[1:]; i, j = I[:-1][m], J[:-1][m]; link(i, j, i + 1, j, 2 * np.pi * rf[i + 1] * dz[j] / (dr[i] / 2 / K[i, j] + dr[i + 1] / 2 / K[i + 1, j]))
        m = s[:, :-1] & s[:, 1:]; i, j = I[:, :-1][m], J[:, :-1][m]; link(i, j, i, j + 1, np.pi * (rf[i + 1] ** 2 - rf[i] ** 2) / (dz[j] / 2 / K[i, j] + dz[j + 1] / 2 / K[i, j + 1]))
        Ar = np.pi * (rf[1:] ** 2 - rf[:-1] ** 2)
        def bc(i, j, A, d, R, T): G = A / (d / K[i, j] + R); np.add.at(dg, idx[i, j], G); np.add.at(bb, idx[i, j], G * T); return G
        i = np.arange(nr); G0 = bc(i, 0 * i, Ar, dz[0] / 2, Rsi, p.ti); bc(i, 0 * i + len(zc) - 1, Ar, dz[-1] / 2, Rse, p.to)
        for d in (-1, 1):
            jj = J + d; ok = s & (jj >= 0) & (jj < len(zc)); vo = np.zeros_like(s); vo[ok] = ~s[I[ok], jj[ok]]; i, j = I[vo], J[vo]; bc(i, j, Ar[i], dz[j] / 2, Rv, p.to)
        m = s[:-1] & ~s[1:]; i, j = I[:-1][m], J[:-1][m]; bc(i, j, 2 * np.pi * rf[i + 1] * dz[j], dr[i] / 2, Rv, p.to)
        Mx = sp.csr_matrix((np.concatenate([np.atleast_1d(v) for v in vals]), (np.concatenate([np.atleast_1d(v) for v in rows]), np.concatenate([np.atleast_1d(v) for v in cols]))), shape=(n, n)) + sp.diags(dg)
        T = sl.spsolve(Mx.tocsc(), bb); TT = np.full(K.shape, np.nan); TT[s] = T; return float(np.sum(G0 * (p.ti - TT[:, 0]))), TT
    q1, T1 = solve(True); q0, _ = solve(False)
    return (q1 - q0) / p.dT, q0 / p.dT / A_trib, float(np.nanmin(T1[:, 0]))


# ---------------------------------------------------------------------------------------------------------------- the 1-D wall and roof
def wall_U(p):
    """ISO 6946: Rsi | sandstone | cellular glass | ventilated layer (granite ignored, R_vent). Returns R_T, U0, dU air gaps (Annex F)."""
    R_ins = p.cg / p.kc; RT = p.c["Rsi"] + p.ts / p.ks + R_ins + p.c["R_vent"]; return RT, 1 / RT, p.c["cg"]["dU_gaps"] * (R_ins / RT) ** 2


def roof_U(p, hall=False, dU=None):
    """Rsi up | sandstone plank | cellular glass | ventilated cavity (granite ignored). Returns R_T, U0, dU air gaps."""
    R_ins = p.cg_r / p.kc; RT = p.c["Rsi_up"] + (p.plank_hall if hall else p.plank) / p.ks + R_ins + p.c["R_vent"]; return RT, 1 / RT, (p.c["cg"]["dU_gaps"] if dU is None else dU) * (R_ins / RT) ** 2


@lru_cache(maxsize=None)
def channel_psi(w, d, cg, res=8):
    """Extra conductance per length of a drained channel w wide and d deep (in) cut in the outer face of the cellular glass, over its conductivity:
    2-D finite volumes, the channel's faces at the outdoor temperature."""
    n, m = int(12 * res), int(round(cg * res)); s = np.ones((n, m), bool); s[:int(round(w / 2 * res)), :int(round(d * res))] = False; ix = -np.ones((n, m), int); N = int(s.sum()); ix[s] = np.arange(N); D = np.zeros(N); b = np.zeros(N); R, C = [], []
    for a, c in (((slice(0, -1), slice(None)), (slice(1, None), slice(None))), ((slice(None), slice(0, -1)), (slice(None), slice(1, None)))):
        q = s[a] & s[c]; i, j = ix[a][q], ix[c][q]; R += [i, j]; C += [j, i]; np.add.at(D, i, 1); np.add.at(D, j, 1)
        for u, v in ((a, c), (c, a)): np.add.at(D, ix[u][s[u] & ~s[v]], 2)
    np.add.at(D, ix[:, 0][ix[:, 0] >= 0], 2); np.add.at(D, ix[:, -1], 2); np.add.at(b, ix[:, -1], 2.0)
    T = sl.spsolve((sp.csr_matrix((-np.ones(sum(map(len, R))), (np.concatenate(R), np.concatenate(C))), shape=(N, N)) + sp.diags(D)).tocsc(), b); return 2 * (float((2 * (1 - T[ix[:, -1]])).sum()) - n / m)


def tsi(p, U, rsi, Rsi=None):
    """Inner surface temperature for a U that includes Rsi (0.13, or Rsi_up for the roof), with rsi in its place."""
    Rsi = p.c["Rsi"] if Rsi is None else Rsi; return p.ti - p.dT * rsi / (1 / U - Rsi + rsi)


def rh(p, t): return es(t) / es(p.ti)


def glaser(p, rh_in, rh_out=.9):
    """Steady Glaser profile (EN ISO 13788, one month) through the wall, room side out: interfaces [(name, t, pv, psat)] and the highest indoor RH
    with no interstitial condensation. The cellular glass is vapour tight, so the sandstone sees the room's vapour pressure all through."""
    L = [("sandstone", p.ts, p.ks, p.ts * p.c["mu_sandstone"]), ("cellular glass", p.cg, p.kc, p.c["cg"]["sd_m"])]; RT = wall_U(p)[0]
    t, sd, pts = p.ti - p.dT * p.c["Rsi"] / RT, 0.0, []
    for n, d, k, s_ in L: pts.append((sd, t, n)); t -= p.dT * d / k / RT; sd += s_
    pts.append((sd, t, "drained gap")); po = rh_out * es(p.to)
    def ok(r):
        pi = r * es(p.ti); H = [(0.0, pi)] + [(s_, es(t_)) for s_, t_, _ in pts] + [(sd + 1e-6, po)]; C = []
        for q in H:
            while len(C) >= 2 and (C[-1][0] - C[-2][0]) * (q[1] - C[-2][1]) - (C[-1][1] - C[-2][1]) * (q[0] - C[-2][0]) <= 0: C.pop()
            C.append(q)
        return len(C) == 2
    lo, hi = 0.0, 1.0
    for _ in range(40): m = (lo + hi) / 2; lo, hi = (m, hi) if ok(m) else (lo, m)
    pv = rh_in * es(p.ti); return [(n, t_, min(pv, es(t_)) if s_ < p.ts * p.c["mu_sandstone"] + 1e-9 else po, es(t_)) for s_, t_, n in pts], lo


# ---------------------------------------------------------------------------------------------------------------- 2-D sections
def reveal(p, h=.005):
    """Plan section at a window jamb: the frame (U_w as a slab) in the middle of the cellular glass, the glass returned to it, a bare sandstone
    reveal to the room. Returns psi (W/mK) against the 1-D wall and window, and the coldest jamb face (C)."""
    w = p.c["window"]; ns, ni, ng, ngr, nw = (int(round(x / h)) for x in (p.ts, p.cg, p.gap, p.tg, w["depth_m"])); depth = ns + ni + ng + ngr; ny = depth + 2
    ho, wl = int(round(.6 / h)), int(round(1.2 / h)); nx = ho + wl; K = np.zeros((nx, ny)); K[:, 0] = -1; K[:, -1] = -2; y0 = 1
    K[ho:, y0:y0 + ns] = p.ks; K[ho:, y0 + ns:y0 + ns + ni] = p.kc; K[ho:, y0 + ns + ni:y0 + ns + ni + ng] = -3; K[ho:, y0 + ns + ni + ng:y0 + depth] = p.kg
    K[:ho, 1:-1] = -2; kw = w["depth_m"] / (1 / w["U"] - p.c["Rsi"] - p.c["Rse"]); wy = y0 + ns + (ni - nw) // 2; K[:ho, wy:wy + nw] = kw; K[:ho, 1:wy] = -1
    T, q = fv2d(K, {-1: (p.c["Rsi"], p.ti), -2: (p.c["Rse"], p.to), -3: (p.c["R_vent"], p.to)}, h, p.ti)
    U = wall_U(p)[1]; psi = q / p.dT - U * wl * h - w["U"] * ho * h
    return dict(psi=psi, t_jamb=float(np.nanmin(T[ho, y0:y0 + ns])), t_face=float(np.nanmin(T[ho:, y0])))


def pier(p, depth, w, h=.01):
    """Plan section through a granite pier w wide projecting `depth` beyond the skin face, the cellular glass running on behind it (p.pb thick).
    Returns psi (W/mK) and the coldest room face; the struts are point bridges on top of this (strut_chi)."""
    ns, ni, ng, ngr, npb = (int(round(x / h)) for x in (p.ts, p.cg, p.gap, p.tg, p.pb)); nd = int(round(depth / h)); nw = int(round(w / 2 / h)); nx = int(round(2.0 / h)); ny = ns + ni + ng + nd + 2
    K = np.full((nx, ny), -2.0); K[:, 0] = -1; K[:, 1:1 + ns] = p.ks; K[:, 1 + ns:1 + ns + ni] = p.kc; K[:, 1 + ns + ni:1 + ns + ni + ng] = -3; K[:, 1 + ns + ni + ng:1 + ns + ni + ng + ngr] = p.kg
    K[:nw, 1 + ns + npb:1 + ns + ni + ng + ngr + nd] = p.kg; K[:nw, 1 + ns:1 + ns + npb] = p.kc                 # the pier from its back, glass behind it
    T, q = fv2d(K, {-1: (p.c["Rsi"], p.ti), -2: (p.c["Rse"], p.to), -3: (p.c["R_vent"], p.to)}, h, p.ti)
    return dict(psi=2 * (q / p.dT - wall_U(p)[1] * nx * h), t_min=float(np.nanmin(T[:, 1])))


def corner(p, h=.01):
    """Plan section at an outside corner of the house (two outer walls, the glass wrapping it). Returns psi (W/mK, against the inner lengths) and the
    coldest room face (the inside corner)."""
    ns, ni, ng, ngr = (int(round(x / h)) for x in (p.ts, p.cg, p.gap, p.tg)); L = int(round(1.5 / h)); t = ns + ni + ng + ngr; n = L + t + 1
    K = np.full((n, n), -1.0); X, Y = np.meshgrid(np.arange(n), np.arange(n), indexing="ij"); d = np.minimum(X, Y)            # corner at (0, 0): outdoors x, y < 0
    for lo, hi, k in ((t - ns, t, p.ks), (t - ns - ni, t - ns, p.kc), (t - ns - ni - ng, t - ns - ni, -3), (1, t - ns - ni - ng, p.kg)): K[(d >= lo) & (d < hi)] = k
    K[d == 0] = -2
    T, q = fv2d(K, {-1: (p.c["Rsi"], p.ti), -2: (p.c["Rse"], p.to), -3: (p.c["R_vent"], p.to)}, h, p.ti)
    psi = q / p.dT - wall_U(p)[1] * 2 * (n - t) * h; return dict(psi=psi, t_min=float(np.nanmin(np.r_[T[t - 1:, t - 1], T[t - 1, t - 1:]])))


def grade(p, h=.02, stop=False):
    """Vertical section at the grade line: room air on the sandstone's inner face (basement below the main floor), the cellular glass on
    down to the footing (stop: it stops at grade, for comparison), the skin on its plinth on the rock above grade; ground (k_ground) outside
    below grade, 3 m out, to a deep boundary at t_deep. Returns psi (W/mK) against the wall above grade (U x height) plus the same section cut
    adiabatic at grade through the stone and glass only (the ground keeps its own surface), and the coldest room face within 1 m of grade."""
    H = p.h; zg = H.lv["grade"] * FT; z0 = H.lv["basement"] * FT - .5; z1 = zg + 2.5; ns, ni, ng, ngr = (int(round(x / h)) for x in (p.ts, p.cg, p.gap, p.tg)); out = int(round(3.0 / h))
    nz = int(round((z1 - z0) / h)); ny = 1 + ns + ni + ng + ngr + out; jg = int(round((zg - z0) / h)); kd = -4
    def run(cut):
        K = np.zeros((ny, nz)); K[0, :] = -1; c = 1
        K[c:c + ns, :] = p.ks; c += ns
        K[c:c + ni, :] = p.kc if not stop else 0; K[c:c + ni, jg:] = p.kc; c += ni
        K[c:c + ng + ngr + out, :jg] = p.c["k_ground"]; K[c:c + ng, jg:] = -3; K[c + ng:c + ng + ngr, jg:] = p.kg; K[c + ng + ngr:, jg:] = -2
        if stop: K[1 + ns:1 + ns + ni, :jg] = p.c["k_ground"]
        else: K[c:c + int(round((p.cg_bg - p.cg) / h)), :max(0, int(round((p.z_thick - z0) / h)))] = p.kc      # the glass thickened below the rock bench (2026-12-19)
        K[1 + ns:, 0] = kd
        if cut: K[1:1 + ns + ni, jg] = 0                                                  # stone and glass cut apart at grade; the ground keeps its surface
        return fv2d(K, {-1: (p.c["Rsi"], p.ti), -2: (p.c["Rse"], p.to), -3: (p.c["R_vent"], p.to), kd: (0.0, p.c["t_deep"])}, h, p.ti)
    T, q = run(False); Tc, qc = run(True)
    lo = max(0, jg - int(1 / h)); hi = min(nz, jg + int(1 / h)); return dict(psi=(q - qc) / p.dT, t_min=float(np.nanmin(T[1, lo:hi])))


def base(p, cross=False, cont=False, h=.025):
    """Vertical section through the basement floor at a footing (2026-12-19): room air over the floor; the floor's stone bedding, the slab's
    cellular glass (slab_cg) and drained gravel on the rock; the sandstone wall standing on its granite footing, which bears on the rock (stone on
    rock: no load on the glass). Outer wall (cross False): from the middle of the house (adiabatic) out 4 m past the skin, the wall's glass down to
    the footing, thickened below z_thick, wrapped over the footing's outer toe and down its outer face (wrap); ground outside, cut at grade (the
    grade line is its own section). Cross wall: a 2 ft sandstone wall on its 8 ft footing, room on both sides, half modelled (symmetry); the slab
    glass runs to its faces. cont: the reference, with the glass carried on under the footing as well. Deep boundary at t_deep 6 m below the
    footings. Returns q (W per metre of wall, from the room) and the coldest floor-edge face."""
    H = p.h; f = lambda ft: ft * FT; zB = f(H.lv["basement"]); zg = f(H.lv["grade"]); ft_top, ft_bot = f(-15.75), f(-18.0); z0 = ft_bot - 6.0
    z_cg1 = zB - f(2.0) + p.gravel + p.slab_cg; z_cg0 = z_cg1 - p.slab_cg; z_rock = zB - f(2.0)
    if cross: y0, y1, z1, wy0, wy1, fy0, fy1 = 0.0, 6.0, zB + 1.5, 0.0, f(1.0), 0.0, f(p.h.p["footing"]["cross_width"] / 2)
    else: y0, y1, z1, wy0, wy1, fy0, fy1 = -f(H.D / 2), H.tw * FT + 4.0, zg, 0.0, p.ts, -f(1.0), f(4.0)
    ny, nz = int(round((y1 - y0) / h)), int(round((z1 - z0) / h)); Y = y0 + (np.arange(ny) + .5) * h; Z = z0 + (np.arange(nz) + .5) * h; yy, zz = np.meshgrid(Y, Z, indexing="ij")
    box = lambda a, b, c, d: (yy >= a) & (yy < b) & (zz >= c) & (zz < d); kd = -4
    room = (yy < wy0) if not cross else (yy >= wy1)
    K = np.full((ny, nz), p.c["k_ground"]); K[room & (zz >= zB)] = -1; K[room & (zz >= z_cg1) & (zz < zB)] = p.ks; K[room & (zz >= z_cg0) & (zz < z_cg1)] = p.kc
    K[box(wy0, wy1, ft_top, z1)] = p.ks; K[box(fy0, fy1, ft_bot, ft_top)] = p.kg
    if not cross:
        g0 = p.ts; K[box(g0, g0 + p.cg, ft_top, zg)] = p.kc; K[box(g0, g0 + p.cg_bg, ft_top, p.z_thick)] = p.kc
        K[box(g0 + p.cg, H.tw * FT, f(H.lv["rock"]), zg)] = p.kg                                          # the skin's plinth on the rock bench
        K[box(H.tw * FT, y1, zg, z1 + 1)] = -2
        if p.wrap: K[box(g0 + p.cg_bg, fy1 + p.cg_bg, ft_top, ft_top + p.cg_bg)] = p.kc; K[box(fy1, fy1 + p.cg_bg, ft_bot, ft_top)] = p.kc
        if cont: K[box(fy0 - p.slab_cg, fy1 + p.cg_bg, ft_bot - p.slab_cg, ft_bot)] = p.kc; K[box(fy0 - p.slab_cg, fy0, ft_bot - p.slab_cg, z_cg0)] = p.kc
    elif cont: K[box(0, fy1 + p.slab_cg, ft_bot - p.slab_cg, ft_bot)] = p.kc; K[box(fy1, fy1 + p.slab_cg, ft_bot - p.slab_cg, z_cg0)] = p.kc
    K[:, 0] = kd
    if not cross: K[(yy >= H.tw * FT) & (np.abs(zz - (zg + h / 2)) < h / 2)] = -2
    T, q = fv2d(K, {-1: (p.c["Rsi"] if not cross else p.c["Rsi"], p.ti), -2: (p.c["Rse"], p.to), kd: (0.0, p.c["t_deep"])}, h, p.ti)
    edge = room & (zz >= zB - h) & (zz < zB) & (np.abs(yy - (wy0 if not cross else wy1)) < .5)
    return q, float(np.nanmin(np.where(edge, T, np.nan)))


def eave(p, h=.01, collar=False, brk=None):
    """Section (square to the slope is not modelled: the junction is drawn as a right angle) where the roof planks run out over the wall head to
    the eave: the plank (bare below, to the room) passes between the wall's cellular glass, which stops under it, and the roof's, which lies on it;
    outside the wall line its soffit is out of doors. collar: the same with the insulation made continuous round the plank (the reference).
    brk (m, default params roof eave_break_in): the break (2026-12-19). The warm plank row over the wall is cut back at its outer bed and the joint,
    with the plumb joint gap, is filled with glass from the wall's glass up to the roof's: the warm row bears on the sandstone and the ribs, the
    cold row outside it on the skin and the piers; no stone crosses. 0: the plank runs on (the v2 rev C detail).
    Returns psi (W/mK) = extra heat over the reference, and the coldest room face (the plank soffit at the wall)."""
    ns, ni, ng, ngr, npl, nr = (int(round(x / h)) for x in (p.ts, p.cg, p.gap, p.tg, p.plank, p.cg_r)); L_in, L_out, Hw = int(round(2.0 / h)), int(round(.9 / h)), int(round(2.0 / h))
    nx = L_in + ns + ni + ng + ngr + L_out; ny = Hw + npl + nr + 2; K = np.full((nx, ny), -2.0); a = L_in; b = a + ns; c = b + ni
    K[:, Hw + npl:Hw + npl + nr] = p.kc; K[:, Hw + npl + nr:] = -3                                                    # roof glass, then the cavity
    K[:, Hw:Hw + npl] = p.ks; K[:a, :Hw] = -1; K[a:b, :Hw] = p.ks; K[b:c, :Hw] = p.kc; K[c:c + ng, :Hw] = -3; K[c + ng:c + ng + ngr, :Hw] = p.kg   # plank; room; wall
    K[:a, Hw + npl:] = np.where(K[:a, Hw + npl:] == -3, -3, K[:a, Hw + npl:]); K[0, :] = 0
    if collar: K[c:, Hw:Hw + npl] = p.kc; K[b:c, Hw:Hw + npl] = p.kc
    elif (p.brk if brk is None else brk) > 0: nb = max(1, int(round(((p.brk if brk is None else brk) + p.rgap) / h))); K[c - nb:c, Hw:Hw + npl] = p.kc
    T, q = fv2d(K, {-1: (p.c["Rsi_up"], p.ti), -2: (p.c["Rse"], p.to), -3: (p.c["R_vent"], p.to)}, h, p.ti)
    return q / p.dT, float(np.nanmin(T[:a, Hw]))


# ---------------------------------------------------------------------------------------------------------------- results
@lru_cache(maxsize=4)
def _run(key):
    h = House() if key is None else key[0]; return compute(h)


def compute(h):
    p = P(h); c = p.c; out = dict(t_out=p.to, t_in=p.ti, rh_in=c["rh_winter"], Rsi=c["Rsi"], Rsi_still=c["Rsi_still"], Rsi_up=c["Rsi_up"])
    # ---- wall
    RT, U0, dUg = wall_U(p); a_t = p.tie / math.sqrt(math.pi); A_t = p.bar / 2
    chi_t, U_clear, _ = point_chi(p, a_t, p.kg, p.cg, p.gap, p.tg, p.kg, A_t); n_t = 2 / p.bar; dUt = n_t * chi_t
    chi_cf = 1 / ((p.cg + p.gap) / (p.kg * p.tie ** 2) + 1 / (4 * p.ks * a_t) + 1 / (4 * p.kg * a_t))
    U = U0 + dUg + dUt; ts_, tss = tsi(p, U, c["Rsi"]), tsi(p, U, c["Rsi_still"]); gl, rh_g = glaser(p, c["rh_winter"])
    out["wall"] = dict(R_T=RT, U0=U0, dU_gaps=dUg, chi_tie=chi_t, chi_tie_closed=chi_cf, ties_m2=n_t, dU_ties=dUt, U=U, t_si=ts_, t_si_still=tss, rh_max=rh(p, ts_), rh_max_still=rh(p, tss),
                       t_sand_out=p.ti - p.dT * (c["Rsi"] + p.ts / p.ks) / RT, glaser=gl, rh_glaser=rh_g, U_nbc=1 / 3.08, cg_in=p.cg / IN, layers=[("sandstone", p.ts, p.ks), ("cellular glass", p.cg, p.kc), ("drained gap", p.gap, None), ("granite skin", p.tg, p.kg)])
    # ---- roof
    bay = roof_bars(h) == "bay"; strut_w = h.p["roof"]["bay"]["strut_w"] if bay else h.p["roof"]["strut_w"]
    if bay: from . import bayroof; F_ = bayroof.facts(h); n_bay = len(F_["plates"]) / F_["area"]
    for nm, hall in (("roof", False), ("roof_hall", True)):
        RTr, U0r, dUgr = roof_U(p, hall, h.p["roof"]["bay"]["dU_gaps"] if bay else None); a_s = math.sqrt(p.strut_A / math.pi); chi_s, _, _ = point_chi(p, a_s, p.kg, p.cg_r, h.p["roof"]["cavity_in"] * IN, h.p["roof"]["granite_in"] * IN, p.kg, 1 / n_bay if bay else p.rbar / 2) if not hall else (out["roof"]["chi_strut"], 0, 0)
        n_s = n_bay if bay else 2 / p.rbar; b_ = h.p["roof"]["boards"]; dUc = n_s * channel_psi(b_["chan"], b_["chan_d"], p.cg_r / IN) * p.kc * 2 * 2 ** .5 * (strut_w / 2 + 3.25) * IN; Ur = U0r + dUgr + n_s * chi_s + dUc; tr, trs = tsi(p, Ur, c["Rsi_up"], c["Rsi_up"]), tsi(p, Ur, c["Rsi_still"], c["Rsi_up"])
        out[nm] = dict(R_T=RTr, U0=U0r, dU_gaps=dUgr, chi_strut=chi_s, struts_m2=n_s, dU_struts=n_s * chi_s, dU_channels=dUc, U=Ur, t_si=tr, t_si_still=trs, rh_max=rh(p, tr), rh_max_still=rh(p, trs), U_before=None, U_nbc=1 / 5.02, U_level2=Ur - dUgr + roof_U(p, hall)[2])
    Rr0 = p.c["Rsi_up"] + p.plank / p.ks + c["R_cavity"] + h.p["roof"]["granite_in"] * IN / p.kg + c["Rse"]; out["roof"]["U_before"] = 1 / Rr0
    # ---- linear bridges
    rv = reveal(p); pr = pier(p, h.p["pier"]["depth"] * FT + p.tg + p.gap + p.cg - p.pb, h.p["pier"]["width"] * FT); co = corner(p); gr = grade(p); gs = grade(p, stop=True)
    qe, te = eave(p); qe0, _ = eave(p, collar=True); qr, tr_ = eave(p, brk=0.0); qh, th_ = eave(p, brk=p.brk_h)
    out["window"] = dict(rv, U=c["window"]["U"], t_glass=tsi(p, c["window"]["U"], c["Rsi"]), rh_max=rh(p, rv["t_jamb"]), rh_glass=rh(p, tsi(p, c["window"]["U"], c["Rsi"])), rh_glass_still=rh(p, tsi(p, c["window"]["U"], c["Rsi_still"])))
    out["pier"] = dict(pr, rh_max=rh(p, pr["t_min"])); out["corner"] = dict(co, rh_max=rh(p, co["t_min"])); out["grade"] = dict(gr, rh_max=rh(p, gr["t_min"]), psi_stopped=gs["psi"], t_min_stopped=gs["t_min"])
    out["eave"] = dict(psi=qe - qe0, t_min=te, rh_max=rh(p, te), psi_run_on=qr - qe0, t_min_run_on=tr_, break_in=p.brk / IN, psi_hall=qh - qe0, t_min_hall=th_, break_hall_in=p.brk_h / IN)
    # ---- basement (2026-12-19): glass under the floor, the wall's glass thickened below the rock bench and wrapped on the footing; footings stay stone on rock
    pad = lambda A, k: 1 / (p.slab_cg / (k * A) + 1 / (4 * k * math.sqrt(A / math.pi)) + 1 / (4 * c["k_ground"] * math.sqrt(A / math.pi)))   # a pier through the floor's glass to the rock, spreading both ends
    bo, to_o = base(p); bo0, _ = base(p, cont=True); bc_, to_c = base(p, cross=True); bc0, _ = base(p, cross=True, cont=True)
    Rf = p.slab_cg / p.kc + (2.0 * FT - p.gravel - p.slab_cg) / p.ks; R_thin = c["Rsi"] + p.ts / p.ks + p.cg / p.kc + c["Rse"]; R_thick = c["Rsi"] + p.ts / p.ks + p.cg_bg / p.kc + c["Rse"]
    gaps = lambda Ri, RT: c["cg"]["dU_gaps"] * (Ri / RT) ** 2
    out["base"] = dict(psi_outer=(bo - bo0) / p.dT, psi_cross=2 * (bc_ - bc0) / p.dT, t_floor_edge=to_o, t_floor_cross=to_c, R_floor=Rf, slab_cg_in=p.slab_cg / IN, wall_cg_in=p.cg_bg / IN,
                       U_bg_thin=1 / R_thin + gaps(p.cg / p.kc, R_thin), U_bg_thick=1 / R_thick + gaps(p.cg_bg / p.kc, R_thick), z_thick=p.z_thick / FT,
                       chi_post=pad(.457 ** 2, p.kg))
    from .. import heater as HT                                                      # the heater's round wall and hearth pier stand on the rock through the floor's glass
    R_ = HT.ROUND; n_ = round(2 * math.pi * HT.rm() / (R_["r1"] - R_["r0"])); A_ = math.pi * (R_["r1"] ** 2 - R_["r0"] ** 2) / n_ * FT * FT      # the wall as square pads its thickness long (conservative: no spreading along it)
    hq = HT.HEARTH_PIER; out["base"]["chi_heater"] = n_ * pad(A_, p.ks) + pad((hq[2] - hq[0]) * (hq[3] - hq[1]) * FT * FT, p.ks); out["base"]["n_heater"] = n_ + 1
    S = HT.STACK; A = ((S["x"][1] - S["x"][0]) * (S["y"][1] - S["y"][0]) * FT * FT - S["flue"][0] * S["flue"][1] * IN * IN); R_ = h.p["roof"]
    Ls = (R_["plank_in"] + R_["cavity_in"] + R_["cg_in"] + R_["granite_in"]) * IN / math.cos(h.pitch)                       # the stack's granite through the roof, plank soffit to the bars' top
    out["stack"] = dict(chi=1 / (c["Rsi"] / A + Ls / (p.kg * A) + c["Rse"] / A) - A / (c["Rsi"] + Ls / p.kc + c["Rse"]), A=A, L=Ls)   # less the roof it replaces
    # ---- pier struts (point bridges): closed form, conservative (no spreading in the leaves beyond the contact)
    W = h.p["stone_unit"]["wall"]; S = h.p["pier"]["struts"]; Ls = p.pb
    def chi_bar(A, L, b): return 1 / (L / (p.kg * A) + 1 / (4 * p.ks * b) + 1 / (4 * p.kg * b))
    Aps = W["strut_w"] * W["tie"] * IN * IN; Apz = W["zstrut_w"] * W["web"] * IN * IN * .98; th = math.atan2(21 * W["rise"] + W["tie"], 9.69)
    chi_ps = chi_bar(Aps, Ls, math.sqrt(Aps / math.pi)); chi_pz = chi_bar(Apz, Ls / math.cos(th), math.sqrt(Apz / math.pi)); per = 2 * len(S["PS"]) * chi_ps + 2 * len(S["PZ"]) * chi_pz
    out["struts"] = dict(chi_PS=chi_ps, chi_PZ=chi_pz, per_pier=per, n_piers=2 * len(h.frames), total=per * 2 * len(h.frames), deg_PZ=math.degrees(th))
    # ---- RH limits: the lowest of every face at the design low, against the set point
    lim = {"wall field, still air": out["wall"]["rh_max_still"], "window jamb (reveal)": out["window"]["rh_max"], "window glass, still air (U %.1f)" % c["window"]["U"]: out["window"]["rh_glass_still"],
           "outside corner": out["corner"]["rh_max"], "pier": out["pier"]["rh_max"], "grade line": out["grade"]["rh_max"], "eave (plank soffit at the wall)": out["eave"]["rh_max"],
           "roof planks, still air": out["roof"]["rh_max_still"], "interstitial (Glaser)": out["wall"]["rh_glaser"]}
    out["rh_limits"] = lim; k = min(lim, key=lim.get); out["rh_governs"] = (k, lim[k])
    # ---- ties and the skin
    ss = h.p["materials"]; ltr = ss["long_term_stress_ratio"]; gam = ss["granite"]["gamma"]; Sa = h.p["climate"]["Sa02"]; w_skin = p.tg * gam
    p_eq = .3 * Sa * 1.0 * 4.0 * w_skin; p_wind = 1.4 * h.p["climate"]["q50"] * 2.0 * 1.5
    pl = max(c["p_lat_kpa"], p_eq, p_wind); F = pl * p.bar / 2; A = p.tie ** 2; lug = W["lug"] * IN * p.tie; fl = .5 * (W["kerf_d"] - W["play"]) / W["kerf_d"] * W["kerf_d"] * IN * p.tie
    out["ties"] = dict(p_design=pl, p_seismic=p_eq, p_wind=p_wind, F=F, sigma_t=F / A / 1000, sigma_t_one=2 * F / A / 1000, limit_t=ltr * ss["granite"]["mor"], lug_bearing=F / lug / 1000,
                       lug_bearing_one=2 * F / lug / 1000, limit_lug=ltr * ss["sandstone"]["fc"], nose_bearing=F / fl / 1000, limit_nose=ltr * ss["granite"]["fc"], lug_shear=F / (W["lug"] * IN * p.tie) / 1000)
    from ..stone import verify, Joint
    v = verify(h, "wall"); J = Joint(h, "wall"); m_ = v["cg_n_in"] - J.land; hz = W["course"] / 2
    out["skin"] = dict(cg_n_in=v["cg_n_in"], land_in=J.land, lip_in=J.lip, margin_in=m_, a_alone_g=m_ / hz, travel_in=v["pullout_travel_in"], lean_kN=v["weight_lb"] * 4.448e-3 * max(0.0, v["pullout_travel_in"] * hz / W["course"] - m_) / W["course"],
                       weight_kN=v["weight_lb"] * 4.448e-3)
    # ---- roof struts
    rb = verify(h, "roof"); Wb = rb["weight_lb"] * 4.448e-3; snow = (0.8 * h.p["climate"]["Ss"] + h.p["climate"]["Sr"]) * p.rbar * math.cos(h.pitch); N = (Wb + snow) / 2
    out["roof_struts"] = dict(bar_kN=Wb, snow_kN=snow, per_strut_kN=N, sigma=N / p.strut_A / 1000, limit=ltr * ss["sandstone"]["fc"], downslope_kN=Wb * math.sin(h.pitch), friction_kN=.6 * Wb * math.cos(h.pitch))
    if bay:                                                             # the most loaded plate of any bar, and the longest and most leaning plate
        P_ = [q for q in F_["plates"]]; Sn = (0.8 * h.p["climate"]["Ss"] + h.p["climate"]["Sr"]); Ns = bayroof.loads(h, Sn); i = max(range(len(P_)), key=Ns.__getitem__); q = F_["bars"][P_[i]["bar"]]
        out["roof_struts"] = dict(bar_kN=q["weight"], snow_kN=Sn * q["plan"], per_strut_kN=Ns[i], sigma=Ns[i] / p.strut_A / 1000, limit=ltr * ss["sandstone"]["fc"], code=q["code"], length_m=max(v["length"] for v in P_) * IN,
                                  lean=max(v["lean"] for v in P_), plates=len(P_), plates_m2=n_bay)
    # ---- construction moisture: vapour-only receding front to the room (an upper bound: liquid flow in the stone is faster)
    w = c["moisture_build"] * c["rho_sandstone"]; dp = es(18.0) - c["rh_winter"] * es(p.ti); t_y = c["mu_sandstone"] * w * p.ts ** 2 / (2 * 2e-10 * dp) / 3.156e7
    out["drying"] = dict(kg_m2=w * p.ts, w=w, dp=dp, years_vapour=t_y, first_year_kg_m2=w * math.sqrt(2 * 2e-10 * dp * 3.156e7 / (c["mu_sandstone"] * w)))
    out["tradeoff"] = tradeoff(h, out)
    return out


def slab_U(h, Rf=0.0):
    """ISO 13370 basement floor (heated basement, floor z below grade), with a floor build-up of thermal resistance Rf."""
    c = h.p["thermal"]; A = h.L * h.D * FT * FT; B = A / (.5 * 2 * (h.L + h.D) * FT); z = (h.lv["grade"] - h.lv["basement"]) * FT; dt = .3 + c["k_ground"] * (c["Rsi"] + Rf + c["Rse"])
    return 2 * c["k_ground"] / (math.pi * B + dt + .5 * z) * math.log(math.pi * B / (dt + .5 * z) + 1)


def leakage(h, ach50, to, ti=None, wind=None):
    """Air leakage at an outdoor temperature `to` from the blower-door figure (review 2026-12-22: ACH50 / 20 is a yearly average for a low house, not a
    -30 C value for one 20 m tall). Leaks spread evenly over the envelope above grade (walls, gables, roof), flow C dP^n; the stack pressure
    g (rho_o - rho_i)(z - z_n) with the neutral plane z_n where the mass in equals the mass out; no floor resists it (the open hall and the
    spiral wells join every storey). Wind joins in quadrature (LBL three-storey coefficient). Params thermal.air. Returns the outdoor air taken in
    (kg/s, and L/s at 1.2 kg/m3), the parts, the neutral plane (ft) and the suction at the basement floor (Pa)."""
    a = h.p["thermal"]["air"]; ti = h.p["thermal"]["t_in"] if ti is None else ti; wind = a["wind_ms"] if wind is None else wind; n = a["n_exp"]
    L, D, g, ze = h.L, h.D, h.lv["grade"], h.z_plank(0); zr = ze + D / 2 * h.tan; V = (L * D * (ze - h.lv["basement"]) + L * D * (D / 2 * h.tan) / 2) * FT ** 3
    z = np.linspace(g, zr, 401); z = (z[:-1] + z[1:]) / 2; dz = (zr - g) / 400; w = np.where(z < ze, 2 * (L + D), 2 * L / math.sin(h.pitch) + 2 * D * (zr - z) / (zr - ze)) * dz     # ft2 of envelope in each height step
    w = w / w.sum(); C = ach50 * V / 3600 / 50 ** n; r = lambda t: 98000 / (287.05 * (t + 273.15)); ro, ri = r(to), r(ti)
    def flows(zn): dp = 9.81 * (ro - ri) * (z - zn) * FT; q = C * w * np.abs(dp) ** n; return ro * q[dp < 0].sum(), ri * q[dp > 0].sum()
    lo, hi = g, zr
    for _ in range(50):
        zn = (lo + hi) / 2; i, o = flows(zn); lo, hi = (lo, zn) if (i > o) == (ro > ri) else (zn, hi)      # in summer the cool air sinks: in high, out low
    m_s = flows(zn)[0]; ela = C * 4 ** n / math.sqrt(2 * 4 / 1.2) * 1e4; m_w = ro * ela * math.sqrt(a["c_wind"]) * wind / 1000; m = math.hypot(m_s, m_w)
    return dict(kg_s=m, ls=m / 1.2 * 1000, stack=m_s, wind=m_w, z_n=zn, suction=9.81 * (ro - ri) * (zn - h.lv["basement"]) * FT, C=C, ela_cm2=ela, volume_m3=V, q50_m3h_m2=ach50 * V / (((2 * (L + D) * (ze - g) + 2 * L * (zr - ze) / math.sin(h.pitch) + D * (zr - ze)) * FT * FT)))


def tradeoff(h, E):
    """Whole-house heat loss, proposed against a reference house (NBC 9.36.5 / SB-12 performance path in outline): the same areas, inner faces,
    with the prescriptive effective values (params thermal.ref) and no thermal bridges, against the proposed U-values plus every bridge the calcs
    found (window reveals, corners, piers, grade line, eave, verges, the pier struts and their bond, the footings through the floor's glass). Glazing above
    the FDWR cap goes to wall in the reference. The basement floor is in both (ISO 13370): the reference's is bare, as NBC allows below the frost
    line; the proposed has its glass. A DESIGN-STAGE ESTIMATE, not an energy model: no solar or internal gains, steady state. Also the design heat
    load at t_heat (above-grade parts and the basement walls at the air temperature, no soil credit; the floor and the footings at t_deep) with
    ventilation through the HRV and the air leakage at that temperature (leakage(), params thermal.air, ASSUMED). Returns areas (m2), UA (W/K), annual heating (kWh, UA x HDD x 24)."""
    c = h.p["thermal"]; R = c["ref"]; A2 = FT * FT; L, D = h.L, h.D; g = h.lv["grade"]; ze = h.z_plank(0); hw = ze - g; hg = D / 2 * h.tan; b_ = E["base"]
    O = [o for o in h.openings if o.wall in "SNWE" and o.kind in ("window", "bigwindow", "door")]
    win = sum(o.w * o.h for o in O if o.kind != "door") * A2; door = sum(o.w * o.h for o in O if o.kind == "door") * A2; per = sum(2 * (o.w + o.h) for o in O) * FT
    gross = (2 * L * hw + 2 * (D * hw + D * hg / 2)) * A2; wall = gross - win - door
    rz = h.roof_zones; hz = rz[1][:2]; xr = (max(0, hz[0]), min(L, hz[1])); roof_hall = (xr[1] - xr[0]) * D / math.cos(h.pitch) * A2; roof = L * D / math.cos(h.pitch) * A2 - roof_hall
    P_ = 2 * (L + D); zt = min(g, b_["z_thick"]); thin = P_ * (g - zt) * A2; thick = P_ * (zt - h.lv["basement"]) * A2; below = thin + thick; slab = L * D * A2
    U0s = slab_U(h); Us = slab_U(h, b_["R_floor"]); w, r, rh = E["wall"]["U"], E["roof"]["U"], E["roof_hall"]["U"]; n_p = len(h.piers); n_post = len(h.frames) + 2
    br = {"window and door reveals": E["window"]["psi"] * per, "outside corners": E["corner"]["psi"] * 4 * hw * FT, "piers": E["pier"]["psi"] * n_p * hw * FT,
          "grade line": E["grade"]["psi"] * P_ * FT, "eave (planks over the wall head)": (E["eave"]["psi"] * (L - (xr[1] - xr[0])) + E["eave"]["psi_hall"] * (xr[1] - xr[0])) * 2 * FT, "pier struts and bond (PS, PZ)": E["struts"]["total"],
          "outer wall footings, stone on rock": b_["psi_outer"] * P_ * FT, "cross-wall footings": b_["psi_cross"] * 2 * D * FT, "post pads and stair newels": b_["chi_post"] * n_post,
          "heater round wall and pier through the floor's glass": b_["chi_heater"], "heater stack through the roof": E["stack"]["chi"],
          "verges (planks run out through the gable walls' glass)": E["eave"]["psi_run_on"] * 4 * (D / 2) / math.cos(h.pitch) * FT}
    prop = {"walls above grade": w * wall, "roof, wings": r * roof, "roof, hall": rh * roof_hall, "windows": c["window"]["U"] * win, "doors": c["door_U"] * door,
            "basement walls": b_["U_bg_thin"] * thin + b_["U_bg_thick"] * thick, "basement floor": Us * slab}
    fen = win + door; cap = R["fdwr_max"] * gross; sc = min(1.0, cap / fen); rw, rd = win * sc, door * sc
    ref = {"walls above grade": (wall + fen - rw - rd) / R["wall_rsi"], "roof, wings": roof / R["roof_rsi"], "roof, hall": roof_hall / R["roof_rsi"], "windows": R["fen_U"] * rw, "doors": R["door_U"] * rd,
           "basement walls": below / R["below_rsi"], "basement floor": U0s * slab}
    UAp = sum(prop.values()) + sum(br.values()); UAr = sum(ref.values()); kwh = lambda ua: ua * c["hdd"] * 24 / 1000
    roof_ref = roof / R["roof_rsi"] + roof_hall / R["roof_rsi"]; roof_p = r * roof + rh * roof_hall; Uw_be = c["window"]["U"] - (UAp - UAr) / win if win else None
    # design heat load
    a = c["air"]; td = h.p["climate"]["t_heat"]; dTa = c["t_in"] - td; dTg = c["t_in"] - c["t_deep"]
    ground = prop["basement floor"] + br["outer wall footings, stone on rock"] + br["cross-wall footings"] + br["post pads and stair newels"] + br["heater round wall and pier through the floor's glass"]
    V = (L * D * (ze - h.lv["basement"]) + L * D * hg / 2) * FT ** 3; UA_vent = 1.2 * a["vent_ls"] * (1 - a["hrv_eff"]); LK = leakage(h, a["ach50"], td); UA_inf = LK["kg_s"] * 1006; UA_inf_s = leakage(h, a["ach50"], a["t_season"])["kg_s"] * 1006
    load = dict(t_heat=td, dT_air=dTa, dT_ground=dTg, transmission_air=(UAp - ground) * dTa, transmission_ground=ground * dTg, ventilation=UA_vent * dTa, infiltration=UA_inf * dTa, volume_m3=V,
                UA_vent=UA_vent, UA_inf=UA_inf, UA_inf_season=UA_inf_s, leak=LK)
    load["total"] = load["transmission_air"] + load["transmission_ground"] + load["ventilation"] + load["infiltration"]
    return dict(areas=dict(walls=wall, gross_wall=gross, windows=win, doors=door, roof=roof, roof_hall=roof_hall, basement_walls=below, basement_walls_thick=thick, slab=slab), fdwr=fen / gross, ref_fen_scale=sc,
                proposed=prop, bridges=br, reference=ref, UA_prop=UAp, UA_ref=UAr, UA_bridges=sum(br.values()), U_slab=Us, U_slab_bare=U0s, hdd=c["hdd"],
                kWh_prop=kwh(UAp), kWh_ref=kwh(UAr), kWh_air=kwh(UA_vent + UA_inf_s), margin=UAr - UAp, roof_excess=roof_p - roof_ref, window_credit=R["fen_U"] * rw - c["window"]["U"] * win,
                U_window_break_even=Uw_be, roof_U_to_close=(roof_p - (UAp - UAr)) / (roof + roof_hall) if UAp > UAr else None, load=load)


def envelope(h=None): return compute(h or House())


if __name__ == "__main__":
    import pprint; pprint.pprint({k: v for k, v in envelope().items() if k != "wall"}, width=160); pprint.pprint({k: v for k, v in envelope()["wall"].items() if k not in ("glaser",)}, width=160)
