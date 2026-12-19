"""Numbers behind docs/research/insulated_interlock.md: how to keep the granite skin keyed to the sandstone wall, stone on stone, and still
insulate the wall. Self-contained: the thermal values are copied from the `thermal:` block of params.yaml on branch v2 (rev C) and the wall
bar profile from rockhouse/kitlab/profiles.py (v2). Nothing in the model, scene or calcs is changed.

    uv run python docs/research/insulated_interlock_calc.py            # prints every number, writes insulated_interlock_calc.json

Units: SI (m, W, K, Pa) unless a name ends in _in or _ft. Everything is steady state unless the section says transient.
"""
import json, math
from pathlib import Path
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as sl

IN, FT = 0.0254, 0.3048
# ---- from params.yaml (v2) thermal: and the kit wall bar (profiles.py WALL, params stone_unit.wall)
K_G, K_S = 2.8, 2.3                  # W/mK granite, sandstone (ASSUMED handbook values in the repo)
RSI, RSI_STILL, RSI_UP, RSE = 0.13, 0.25, 0.10, 0.04
TI, TO, RH_IN, RH_SNAP, T_SNAP = 21.0, -35.0, 0.35, 0.25, -28.0
TS, TG = 24 * IN, 11.5 * IN          # sandstone wythe, granite bar body (kit)
COURSE, BAR = 21 * IN, 36 * IN       # wall course and bar length
TAIL_T, TAIL_IN_SAND = 4.0 * IN, 6.0 * IN     # continuous granite tail: 4 in thick, crosses the 0.5 in cavity, 6 in into the sandstone bed
RHO_G, RHO_S = 26.5e3 / 9.81, 23.0e3 / 9.81   # kg/m3 from the repo unit weights
CP_STONE = 850.0                     # J/kgK, quartz sandstone / granite (handbook ~800-900)
MOR_G, FC_G, FC_S, LTR = 10.3e6, 131e6, 70e6, 0.20     # Pa; long-term stress ratio from params.yaml
R_VENT = 0.13                        # ISO 6946 6.9.4: behind a well-ventilated layer the outer layers are ignored and Rse = Rsi (0.13)
U_LINING, U_BARE = 0.277, 2.299      # repo exposed_stone(): the lined wall (anchors and angles counted) and the bare wall
HDD = 4800.0                         # K.day below 18 C: SB-1 Table 2 gives Gravenhurst 4760, Bracebridge 4800, Huntsville 4850
SIGMA = 5.670e-8
out = {}


def es(t):
    """Saturation vapour pressure (Pa), Magnus over water / ice (EN ISO 13788), as checks.es()."""
    return 611.2 * math.exp(17.62 * t / (243.12 + t)) if t >= 0 else 611.2 * math.exp(22.46 * t / (272.62 + t))


def tsi(U, rsi=RSI, to=TO):
    """Inner surface temperature of a wall whose U includes Rsi 0.13, with rsi in its place (as checks.exposed_stone)."""
    return TI - (TI - to) * rsi / (1 / U - RSI + rsi)


def bisect(f, lo, hi, n=60):
    for _ in range(n):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if f(m) else (lo, m)
    return lo


# =====================================================================================================================================
# A. What is "sufficient"
# =====================================================================================================================================
def targets():
    dew35 = bisect(lambda t: es(t) < RH_IN * es(TI), -20, 21)
    mould35 = bisect(lambda t: 0.8 * es(t) < RH_IN * es(TI), -20, 21)
    r = dict(dewpoint_35=dew35, mould_80_surface_35=mould35)
    # largest U (with Rsi 0.13) that meets each criterion at the design low
    r["U_comfort_17C"] = (TI - 17.0) / ((TI - TO) * RSI)                                  # tsi = TI - (TI-TO) U Rsi
    r["U_comfort_17C_still"] = next(U for U in np.arange(5, 0.01, -0.001) if tsi(U, RSI_STILL) >= 17.0)
    r["U_no_condensation_still"] = next(U for U in np.arange(5, 0.01, -0.001) if tsi(U, RSI_STILL) >= dew35)
    r["U_no_condensation"] = next(U for U in np.arange(5, 0.01, -0.001) if tsi(U, RSI) >= dew35)
    r["U_mould80_still"] = next(U for U in np.arange(5, 0.01, -0.001) if tsi(U, RSI_STILL) >= mould35)
    f = lambda U: (tsi(U, RSI_STILL) - TO) / (TI - TO)                                    # ISO 13788 temperature factor at Rsi 0.25
    r["U_fRsi_0.70"] = next(U for U in np.arange(5, 0.01, -0.001) if f(U) >= 0.70)
    r["U_fRsi_0.75"] = next(U for U in np.arange(5, 0.01, -0.001) if f(U) >= 0.75)
    # NBC 9.36.2.6 effective RSI, above-grade walls, zones 6 / 7A: 3.08 without HRV, 2.97 with (see memo footnote); roofs 5.02 / 4.67 cathedral
    for nm, rsi_ in (("U_NBC_wall_noHRV", 3.08), ("U_NBC_wall_HRV", 2.97), ("U_NBC_cathedral", 5.02), ("U_NBC_cathedral_HRV", 4.67)):
        r[nm] = 1 / rsi_
    r["kWh_per_m2a_per_U"] = HDD * 24 / 1000
    cases = {"bare": U_BARE, "lining": U_LINING, "0.55": 0.55, "0.40": 0.40, "NBC 0.325": 1 / 3.08, "0.20": 0.20, "0.15": 0.15}
    r["cases"] = {k: dict(U=U, tsi=tsi(U), tsi_still=tsi(U, RSI_STILL), rh_cond_still=es(tsi(U, RSI_STILL)) / es(TI),
                         rh_mould_still=0.8 * es(tsi(U, RSI_STILL)) / es(TI), kWh_m2a=U * HDD * 24 / 1000, W_m2_design=U * (TI - TO)) for k, U in cases.items()}
    return r


# =====================================================================================================================================
# B. The wall with insulation outboard of the sandstone: granite | drained gap | insulation | sandstone (bare inside)
# =====================================================================================================================================
def R_outboard(R_ins):
    """Wall with the insulation between granite and sandstone. Granite and the drained gap are counted as a well-ventilated
    layer (ignored, Rse = 0.13). Conservative: the repo counts the bare wall the same way but with Rse 0.04."""
    return RSI + TS / K_S + R_ins + R_VENT


def thickness_for(U_target, k, dU=0.0):
    """Insulation thickness (m) between the leaves for U_target with dU of bridging added."""
    need = 1 / (U_target - dU) - (RSI + TS / K_S + R_VENT)
    return need * k


def continuous_tail(d_ins):
    """The kit's continuous 4 in granite tail stretched across d_ins of insulation: parallel paths per 21 in course."""
    f = TAIL_T / COURSE
    R_t = RSI + TS / K_S + d_ins / K_G + R_VENT              # through the tail (a fin, so this flatters it a little)
    R_i = R_outboard(d_ins / 0.041)
    return dict(area_fraction=f, U=f / R_t + (1 - f) / R_i, U_clear=1 / R_i)


# =====================================================================================================================================
# C. Discrete stone ties: axisymmetric finite volumes, one tie at the centre of its tributary area
# =====================================================================================================================================
def tie_chi(a, k_tie, d_ins, k_ins=0.041, gap=0.75 * IN, b=None, A_trib=BAR * COURSE, h=0.0025):
    """Point thermal transmittance chi (W/K) of one round stone tie of radius a (m) and conductivity k_tie bridging d_ins of insulation
    and a ventilated gap between the sandstone (inside) and granite (outside). b: radius of the bearing boss through which the tie touches
    each leaf (default a: full face). The leaves see Rsi / Rse; the gap faces and the tie's flank in the gap see cavity air (outdoor, 0.13).
    Returns chi and dU = chi / A_trib."""
    b = a if b is None else b
    Rc = math.sqrt(A_trib / math.pi)
    nr = int(math.ceil(Rc / h)); r_f = np.linspace(0, Rc, nr + 1); rc = (r_f[:-1] + r_f[1:]) / 2
    layers = [("sand", TS, K_S), ("ins", d_ins, k_ins), ("gap", gap, 0.0), ("gran", TG, K_G)]
    zf = [0.0]
    for _, t, _ in layers: zf += list(np.linspace(zf[-1], zf[-1] + t, max(2, int(round(t / h))) + 1)[1:])
    zf = np.array(zf); zc = (zf[:-1] + zf[1:]) / 2; dz = np.diff(zf); dr = np.diff(r_f)
    edges = np.cumsum([0] + [t for _, t, _ in layers])

    def build(with_tie):
        K = np.zeros((nr, len(zc)))
        for (nm, t, k), z0, z1 in zip(layers, edges[:-1], edges[1:]):
            K[:, (zc > z0) & (zc < z1)] = k
        if with_tie:
            zt = (zc > edges[1]) & (zc < edges[3]); K[np.ix_(rc < a, zt)] = k_tie
            if b < a:                                         # a 1-cell air film between tie end and leaf except over the boss
                for zz in (edges[1], edges[3]):
                    j = int(np.argmin(abs(zc - zz - (h / 2 if zz == edges[1] else -h / 2))))
                    K[(rc < a) & (rc >= b), j] = 0.025 * 4      # thin air film, generous
        return K

    def solve(K):
        s = K > 0; n = s.sum(); idx = -np.ones(K.shape, int); idx[s] = np.arange(n)
        rows, cols, vals = [], [], []; dg = np.zeros(n); bb = np.zeros(n)
        def link(i1, j1, i2, j2, G):
            a1, a2 = idx[i1, j1], idx[i2, j2]; rows.extend([a1, a2]); cols.extend([a2, a1]); vals.extend([-G, -G]); np.add.at(dg, a1, G); np.add.at(dg, a2, G)
        I, J = np.meshgrid(np.arange(nr), np.arange(len(zc)), indexing="ij")
        # radial
        m = s[:-1, :] & s[1:, :]; i, j = I[:-1][m], J[:-1][m]
        G = 2 * np.pi * r_f[i + 1] * dz[j] / (dr[i] / 2 / K[i, j] + dr[i + 1] / 2 / K[i + 1, j]); link(i, j, i + 1, j, G)
        # axial
        m = s[:, :-1] & s[:, 1:]; i, j = I[:, :-1][m], J[:, :-1][m]; A = np.pi * (r_f[i + 1] ** 2 - r_f[i] ** 2)
        G = A / (dz[j] / 2 / K[i, j] + dz[j + 1] / 2 / K[i, j + 1]); link(i, j, i, j + 1, G)
        # boundaries: z = 0 room (Rsi), z = end outdoor (Rse); faces onto the gap (void) -> cavity air at TO through R_VENT
        def bc(i, j, A, dist, R, T):
            G = A / (dist / K[i, j] + R); a1 = idx[i, j]; np.add.at(dg, a1, G); np.add.at(bb, a1, G * T); return G
        Ar = np.pi * (r_f[1:] ** 2 - r_f[:-1] ** 2)
        q_in = 0.0
        i = np.arange(nr); G0 = bc(i, 0 * i, Ar, dz[0] / 2, RSI, TI)
        bc(i, 0 * i + len(zc) - 1, Ar, dz[-1] / 2, RSE, TO)
        for di in (-1, 1):                                        # axial neighbours that are void (gap)
            jj = J + di; ok = s & (jj >= 0) & (jj < len(zc))
            vo = np.zeros_like(s); vo[ok] = ~s[I[ok], jj[ok]]
            i, j = I[vo], J[vo]; bc(i, j, Ar[i], dz[j] / 2, R_VENT, TO)
        m = s[:-1, :] & ~s[1:, :]; i, j = I[:-1][m], J[:-1][m]      # radial: tie flank in the gap
        bc(i, j, 2 * np.pi * r_f[i + 1] * dz[j], dr[i] / 2, R_VENT, TO)
        Mx = sp.csr_matrix((np.concatenate([np.atleast_1d(v) for v in vals]), (np.concatenate([np.atleast_1d(v) for v in rows]), np.concatenate([np.atleast_1d(v) for v in cols]))), shape=(n, n)) + sp.diags(dg)
        T = sl.spsolve(Mx.tocsc(), bb); TT = np.full(K.shape, np.nan); TT[s] = T
        q = float(np.sum(G0 * (TI - TT[:, 0])))
        return q, TT
    q1, T1 = solve(build(True)); q0, _ = solve(build(False))
    chi = (q1 - q0) / (TI - TO)
    return dict(chi=chi, dU=chi / A_trib, U0=q0 / (TI - TO) / A_trib, U=q1 / (TI - TO) / A_trib, tsi_min=float(np.nanmin(T1[:, 0]) - 0), A_trib=A_trib)


def tie_closed_form(a, k_tie, L, b=None):
    """Series path: rod L/(k pi a^2) plus constriction into each leaf through a boss of radius b, 1/(4 k b) (half-space)."""
    b = a if b is None else b
    R = L / (k_tie * math.pi * a * a) + 1 / (4 * K_S * b) + 1 / (4 * K_G * b)
    return 1 / R


def tie_strength(s_mm, n_per_bar=1, p_lat=2.0e3):
    """Lateral demand on one tie (N) and stresses for a square tie of side s_mm. p_lat: ULS lateral on the skin (Pa), the larger of wind
    suction on a corner zone (~1.7 kPa) and the NBC 4.1.8.18 force on a non-ductile wall connection, 0.3 S(0.2) IE Sp Wp, Cp 2, Rp 1, Sp capped at 4 (~1.9 kPa)."""
    F = p_lat * BAR * COURSE / n_per_bar; A = (s_mm / 1000) ** 2
    return dict(F_kN=F / 1e3, tension_MPa=F / A / 1e6, limit_tension_MPa=LTR * MOR_G / 1e6, lug_bearing_MPa=F / (s_mm / 1000 * 0.015) / 1e6,
                limit_bearing_sand_MPa=LTR * FC_S / 1e6)


# =====================================================================================================================================
# D. Vacuum
# =====================================================================================================================================
def vacuum():
    P0 = 101325.0; r = dict(atm_Pa=P0, atm_t_per_m2=P0 / 9.81 / 1000)
    T = 263.0; hr0 = 4 * SIGMA * T ** 3
    r["h_rad_bare_stone"] = hr0 / (1 / 0.9 + 1 / 0.9 - 1)          # emissivity 0.9 both sides
    r["h_rad_lowe_0.05"] = hr0 / (1 / 0.05 + 1 / 0.05 - 1)
    r["h_rad_one_lowe_0.05"] = hr0 / (1 / 0.05 + 1 / 0.9 - 1)
    r["U_vac_gap_bare"] = 1 / (RSI + TS / K_S + 1 / r["h_rad_bare_stone"] + TG / K_G + RSE)
    # pillars: stone bosses that carry the atmosphere, sized at the long-term stress on sandstone (governs)
    sig = LTR * FC_S; rows = []
    for pitch in (0.05, 0.1, 0.2, 0.3, 0.5, 1.0):
        n = 1 / pitch ** 2; a = math.sqrt(P0 / n / sig / math.pi)
        C = 1 / (1 / (4 * K_S * a) + 1 / (4 * K_G * a))              # short pillar: two constrictions, rod length ~0
        # bending of the 11.5 in granite between pillars, plate on a square grid: M ~ 0.0581 q s^2 (Timoshenko, flat slab, interior panel, approx)
        sb = 6 * 0.0581 * P0 * pitch ** 2 / TG ** 2
        rows.append(dict(pitch_m=pitch, pillar_d_mm=2000 * a, C_W_K=C, dU_pillars=n * C, granite_bending_MPa=sb / 1e6))
    r["pillars"] = rows
    # gas: air conductivity in a gap d at pressure p (Knudsen), lambda_mfp ~ 6.8e-3 m.Pa / p, beta ~ 1.6 for air
    d = 0.01; k0 = 0.024
    r["k_gas_10mm"] = {p: k0 / (1 + 2 * 1.6 * (6.8e-3 / p) / d) for p in (1e5, 100, 10, 1, 0.1, 0.01)}
    # leak budget: pressure may rise 0.01 -> 0.1 Pa over 10,000 years in a 10 mm gap
    V = d * 1.0; t = 1e4 * 3.156e7
    r["allowed_gas_load_Pa_m3_s_per_m2"] = (0.1 - 0.01) * V / t
    # Darcy permeation of air through the granite leaf (compressible: q = k (p1^2 - p2^2) / (2 mu L p_ref)), k = 1e-19..1e-17 m2
    mu = 1.8e-5
    r["granite_permeation_Pa_m3_s_per_m2"] = {kk: kk * P0 ** 2 / (2 * mu * TG) for kk in (1e-20, 1e-19, 1e-18, 1e-17)}
    r["sandstone_permeation_Pa_m3_s_per_m2"] = {kk: kk * P0 ** 2 / (2 * mu * TS) for kk in (1e-16, 1e-14, 1e-13)}
    r["unbaked_steel_outgassing_Pa_m3_s_per_m2"] = 1e-7        # ~1e-10 mbar.L/s.cm2 after a day pumping (handbook order of magnitude)
    # VIP: aged design conductivity and edge loss; replacement count; failed core at 1 atm
    for nm, k, life in (("VIP_design", 0.007, 40), ("VIP_failed_fumed_silica", 0.020, None)):
        d_ = thickness_for(0.30, k); r[nm] = dict(k=k, d_mm=1000 * d_, life_y=life, replacements_10ky=(1e4 / life if life else None))
    r["VIP_25mm"] = dict(U_new=1 / R_outboard(0.025 / 0.0045), U_design=1 / R_outboard(0.025 / 0.007), U_failed=1 / R_outboard(0.025 / 0.020))
    return r


# =====================================================================================================================================
# E. Low-emissivity multi-cell air spaces (Wright 1996 / ISO 15099 vertical-cavity correlation)
# =====================================================================================================================================
def air_gap_R(d, dT, Tm, e1, e2, H=COURSE):
    k = 2.873e-3 + 7.76e-5 * Tm; nu = 1.42e-5 * (Tm / 283) ** 1.75
    alpha = nu / 0.71; Ra = 9.81 / Tm * abs(dT) * d ** 3 / (nu * alpha)
    Nu = (0.0673838 * Ra ** (1 / 3) if Ra > 5e4 else 0.028154 * Ra ** 0.4134 if Ra > 1e4 else 1 + 1.7596678e-10 * Ra ** 2.2984755)
    Nu = max(Nu, 0.242 * (Ra * d / H) ** 0.272, 1.0)
    hc = Nu * k / d; hr = 4 * SIGMA * Tm ** 3 / (1 / e1 + 1 / e2 - 1)
    return 1 / (hc + hr), Ra, hc, hr


def multicell(n, d, e_pair, sheet=(0.0005, 16.0), dT_total=40.0):
    """n air cells of width d between sheets; each cell has faces of emissivity e_pair. Mean temperature ~ -5 C at the design low."""
    R = 0.0; Tm = 268.0
    for _ in range(3):
        Rc = air_gap_R(d, dT_total / n * 1.0, Tm, *e_pair)[0]
        R = n * Rc + (n - 1) * sheet[0] / sheet[1]; dT_total = 56 * R / (R + 0.5)
    return R, air_gap_R(d, dT_total / n, Tm, *e_pair)


# =====================================================================================================================================
# F. Dynamic (contra-flux) insulation
# =====================================================================================================================================
def dynamic(R_layer, u):
    """Steady 1-D advection-diffusion: air enters the outer face at TO, moves inward at superficial velocity u (m/s) through a layer of
    resistance R_layer. Heat drawn from the room per m2 per K, the air arriving pre-warmed (Taylor & Imbabi): U_dyn = rho c u / (exp(rho c u R) - 1)."""
    rc = 1200.0 * u
    return rc / math.expm1(rc * R_layer) if u > 0 else 1 / R_layer


# =====================================================================================================================================
# G. Mass: 1-D transient, explicit-implicit FD over a synthetic Muskoka year
# =====================================================================================================================================
MONTHLY = [-10.9, -9.4, -3.6, 4.6, 11.3, 16.3, 18.9, 17.8, 13.2, 6.6, 0.2, -6.6]      # deg C, approx. 1981-2010 normals for the district
SOUTH_VERT = [2.6, 3.4, 3.6, 3.0, 2.6, 2.4, 2.5, 2.8, 3.2, 3.0, 2.0, 2.1]               # kWh/m2.day on a south wall, all-sky, approx.


def year_climate(dt=3600.0):
    t = np.arange(0, 365 * 86400, dt); doy = t / 86400.0
    mids = np.array([15.5, 45, 74.5, 105, 135.5, 166, 196.5, 227.5, 258, 288.5, 319, 349.5])
    Tm = np.interp(doy, np.r_[mids - 365, mids, mids + 365], np.r_[MONTHLY, MONTHLY, MONTHLY])
    Sv = np.interp(doy, np.r_[mids - 365, mids, mids + 365], np.r_[SOUTH_VERT, SOUTH_VERT, SOUTH_VERT])
    hr = (t / 3600.0) % 24
    T = Tm + 5.0 * np.cos(2 * np.pi * (hr - 15) / 24)                                     # +-5 K daily swing, warmest 3 pm
    sun = np.clip(np.cos(np.pi * (hr - 12) / 9), 0, None); sun = sun / (sun.reshape(-1, int(86400 / dt)).sum(1).repeat(int(86400 / dt)) * dt / 3600)
    I = Sv * 1000 * sun                                                                    # W/m2 on the south wall
    return t, T, I


def wall_layers(kind):
    """(thickness, k, rho c) room side out. 'bare': sandstone then (granite left out, Rse as the repo). 'out': sandstone, insulation, ventilated.
    'lin': the repo lining then sandstone. Masses per metre squared."""
    sc = RHO_S * CP_STONE
    if kind == "bare": return [(TS, K_S, sc)], RSE
    if kind == "out": return [(TS, K_S, sc), (0.14, 0.041, 120 * 840)], R_VENT
    if kind == "lin": return [(1.875 * IN, K_S, sc), (0.5 * IN, 0.8, 1600 * 840), (5.5 * IN, 0.041, 120 * 840), (0.5 * IN, 0.8, 1600 * 840), (TS, K_S, sc)], RSE


def transient(kind, T_out, I, dt, alpha_sol=0.0, rsi=RSI, ti=None, n_per=0.01):
    L, rse = wall_layers(kind); xs, ks, cs = [], [], []
    for d, k, c in L:
        n = max(2, int(round(d / n_per)))
        xs += [d / n] * n; ks += [k] * n; cs += [c] * n
    dx, k, c = np.array(xs), np.array(ks), np.array(cs); N = len(dx)
    G = 1 / (dx[:-1] / 2 / k[:-1] + dx[1:] / 2 / k[1:]); Gi = 1 / (rsi + dx[0] / 2 / k[0]); Go = 1 / (rse + dx[-1] / 2 / k[-1])
    Cv = c * dx
    A = sp.diags([np.r_[G, 0] + np.r_[0, G] + np.r_[Gi, np.zeros(N - 1)] + np.r_[np.zeros(N - 1), Go]], [0]) - sp.diags([G, G], [1, -1])
    M = (sp.diags(Cv / dt) + A).tocsc(); lu = sl.splu(M)
    ti = np.full(len(T_out), TI) if ti is None else ti
    b0 = np.zeros(N); b0[0] = Gi * ti[0]; b0[-1] = Go * (T_out[0] + alpha_sol * I[0] * rse)
    T = sl.spsolve(A.tocsc(), b0); q_in = np.zeros(len(T_out)); ts = np.zeros(len(T_out))      # start from the steady state
    for n in range(len(T_out)):
        sol = T_out[n] + alpha_sol * I[n] * rse                     # sol-air temperature (bare wall only; behind a vented gap the sun is lost)
        b = Cv / dt * T; b[0] += Gi * ti[n]; b[-1] += Go * sol
        T = lu.solve(b); q_in[n] = Gi * (ti[n] - T[0]); ts[n] = ti[n] - q_in[n] * rsi
    return q_in, ts


def mass_check():
    dt = 3600.0; t, To, I = year_climate(dt); r = {}
    for kind, alpha in (("bare", 0.55), ("out", 0.0), ("lin", 0.55)):
        L, rse = wall_layers(kind); U = 1 / (RSI + sum(d / k for d, k, _ in L) + rse)
        q, _ = transient(kind, np.r_[To, To], np.r_[I, I], dt, alpha); q = q[len(To):]      # two years, the first discarded as spin-up
        sol = To + alpha * I * rse
        steady = U * (TI - sol)
        heat = lambda x: float(np.sum(np.clip(x, 0, None)) * dt / 3.6e6)              # kWh/m2 over hours that need heat
        r[kind] = dict(U=U, transient_kWh=heat(q), steady_kWh=heat(steady), net_transient_kWh=float(np.sum(q) * dt / 3.6e6), net_steady_kWh=float(np.sum(steady) * dt / 3.6e6),
                       kWh_HDD=U * HDD * 24 / 1000)
    # cold snap: 10 days at the January normal, then 5 days with nights at -35 and days at -25, steady before
    hrs = np.arange(0, 20 * 24); Tsn = np.full(len(hrs), -11.0)
    snap = (hrs >= 240) & (hrs < 360); Tsn[snap] = -30 - 5 * np.cos(2 * np.pi * ((hrs[snap] % 24) - 15) / 24)
    for kind in ("bare", "lin", "out"):
        q, ts = transient(kind, Tsn.astype(float), np.zeros(len(hrs)), 3600.0, 0.0, rsi=RSI_STILL)
        L, rse = wall_layers(kind); U = 1 / (RSI + sum(d / k for d, k, _ in L) + rse)
        r["snap_" + kind] = dict(tsi_min_still=float(ts.min()), tsi_steady_at_minus35_still=tsi(U, RSI_STILL), rh_cond=es(float(ts.min())) / es(TI),
                                 rh_cond_steady=es(tsi(U, RSI_STILL)) / es(TI))
    # internal areal heat capacity, ISO 13786, 24 h, room side
    r["kappa1_kJ_m2K"] = {kind: iso13786(kind)[0] / 1e3 for kind in ("bare", "out", "lin")}
    r["Y11_W_m2K"] = {kind: iso13786(kind)[1] for kind in ("bare", "out", "lin")}
    r["kappa1_7day_kJ_m2K"] = {kind: iso13786(kind, 7 * 86400.0)[0] / 1e3 for kind in ("bare", "out", "lin")}
    # ISO 13790 gain utilisation: eta = (1 - g^a) / (1 - g^(a+1)), a = 1 + tau / 15 h
    eta = lambda g, tau: (1 - g ** (1 + tau / 15)) / (1 - g ** (2 + tau / 15)) if abs(g - 1) > 1e-9 else (1 + tau / 15) / (2 + tau / 15)
    r["utilisation"] = {tau: {g: eta(g, tau) for g in (0.5, 1.0, 1.5)} for tau in (50, 150, 400)}
    return r


def iso13786(kind, P=86400.0):
    L, rse = wall_layers(kind)
    def Zl(d, k, rc):
        dl = math.sqrt(k * P / (math.pi * rc)); x = d / dl; z = (1 + 1j) * x
        return np.array([[np.cosh(z), -dl / (k * (1 + 1j)) * np.sinh(z)], [-k * (1 + 1j) / dl * np.sinh(z), np.cosh(z)]])
    Zs = lambda R: np.array([[1, -R], [0, 1]], complex)
    Z = Zs(RSI)                                                          # side 1 = room
    for d, k, rc in L: Z = Zl(d, k, rc) @ Z
    Z = Zs(rse) @ Z
    # ISO 13786: kappa1 = T/(2 pi) |(Z11 - 1)/Z12| with Z built from the room side; Y11 = -Z11/Z12
    Z11, Z12 = Z[0, 0], Z[0, 1]
    return P / (2 * math.pi) * abs((Z11 - 1) / Z12), abs(-Z11 / Z12)


# =====================================================================================================================================
# H. Generic 2-D finite volumes (plan or section), used for hollow-cored stone and the window reveal
# =====================================================================================================================================
def fv2d(K, bcs, h):
    """K: (nx, ny) conductivity, 0 = air. bcs: dict code -> (R, T) for air codes; air cells are coded by a parallel int array via K<0:
    pass K with negative integers for air regions (-1 room, -2 outdoor, -3 ventilated cavity...). Returns T (solid cells) and heat from the room."""
    s = K > 0; n = int(s.sum()); idx = -np.ones(K.shape, int); idx[s] = np.arange(n)
    R_, C_, V_ = [], [], []; dg = np.zeros(n); b = np.zeros(n); q_room = []
    for di, dj in ((1, 0), (0, 1)):
        I, J = np.nonzero(s[:K.shape[0] - di, :K.shape[1] - dj] & s[di:, dj:])
        g = 1 / (0.5 / K[I, J] + 0.5 / K[I + di, J + dj]); a, e = idx[I, J], idx[I + di, J + dj]
        R_ += [a, e]; C_ += [e, a]; V_ += [-g, -g]; np.add.at(dg, a, g); np.add.at(dg, e, g)
    for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        I, J = np.nonzero(s); II, JJ = I + di, J + dj; ok = (II >= 0) & (II < K.shape[0]) & (JJ >= 0) & (JJ < K.shape[1])
        I, J, II, JJ = I[ok], J[ok], II[ok], JJ[ok]; air = K[II, JJ] < 0
        for code, (R, T) in bcs.items():
            m = air & (K[II, JJ] == code)
            g = 1 / (0.5 * h / K[I[m], J[m]] + R) * h      # per metre depth
            a = idx[I[m], J[m]]; np.add.at(dg, a, g); np.add.at(b, a, g * T)
            if code == -1: q_room.append((a, g))
    # interior conductances are per metre depth too (h/h)
    M = sp.csr_matrix((np.concatenate(V_), (np.concatenate(R_), np.concatenate(C_))), shape=(n, n)) + sp.diags(dg)
    T = sl.spsolve(M.tocsc(), b); TT = np.full(K.shape, np.nan); TT[s] = T
    q = sum(float(np.sum(g * (TI - T[a]))) for a, g in q_room)
    return TT, q


def hollow_core(web=1.5 * IN, cell=(5.0 * IN, 3.0 * IN), rows=4, k_fill=0.045, h=0.004):
    """Plan section of a hollow-cored sandstone wall bar: `rows` staggered rows of cells (each cell[0] along the wall, cell[1] deep),
    webs `web` thick, perlite in the cells. Returns the equivalent conductivity through the bar's depth, by finite volumes over one
    period along the wall (periodic edges approximated by symmetry: adiabatic)."""
    px = cell[0] + web; depth = rows * cell[1] + (rows + 1) * web
    nx = int(round(2 * px / h)); ny = int(round(depth / h)); K = np.full((nx, ny + 2), K_S); K[:, 0] = -1; K[:, -1] = -2
    xc = (np.arange(nx) + 0.5) * h; yc = (np.arange(ny) + 0.5) * h
    for r_ in range(rows):
        y0 = web + r_ * (cell[1] + web); off = 0 if r_ % 2 == 0 else px / 2
        for c0 in np.arange(-px, 3 * px, px) + off + web / 2:
            m = ((xc[:, None] >= c0) & (xc[:, None] < c0 + cell[0]) & (yc[None, :] >= y0) & (yc[None, :] < y0 + cell[1]))
            K[:, 1:-1][m] = k_fill
    T, q = fv2d(K, {-1: (RSI, TI), -2: (RSE, TO)}, h)
    U = q / (nx * h) / (TI - TO); keq = depth / (1 / U - RSI - RSE)
    return dict(depth_in=depth / IN, U=U, k_eq=keq, fill_fraction=float(np.mean(K[:, 1:-1] < 1)))


def reveal(case, ins=0.14, h=0.005):
    """Plan section at a window jamb in a wall with the insulation outboard (granite | gap | ins | sandstone). The window (U 0.8 as a solid
    of equivalent conductivity, 70 mm) sits at the inner sandstone face ('inner'), at the insulation plane ('outer'), or at the inner face
    with the reveal lined by 50 mm cellular glass and a 40 mm granite slip ('lined'). Returns psi (W/mK) against the 1-D wall and glass."""
    g = int(round(0.75 * IN / h)); ni = int(round(ins / h)); ns = int(round(TS / h)); ngr = int(round(TG / h)); nw = int(round(0.07 / h))
    depth = ns + ni + g + ngr; ny = depth + 2; half_open = int(round(0.6 / h)); wall_len = int(round(1.2 / h)); nx = half_open + wall_len
    K = np.full((nx, ny), 0.0); y0 = 1                                     # y: 0 room air row, then sandstone ... granite, last outdoor row
    K[:, 0] = -1; K[:, -1] = -2
    xs = slice(half_open, nx)
    K[xs, y0:y0 + ns] = K_S; K[xs, y0 + ns:y0 + ns + ni] = 0.041; K[xs, y0 + ns + ni:y0 + ns + ni + g] = -3; K[xs, y0 + ns + ni + g:y0 + depth] = K_G
    K[:half_open, 1:-1] = -2                                                # the opening: outdoor air
    kw = 0.07 / (1 / 0.8 - RSI - RSE)                                       # window as a slab with U 0.8 including surface resistances
    wy = y0 if case in ("inner", "lined") else y0 + ns
    K[:half_open, wy:wy + nw] = kw; K[:half_open, 1:wy] = -1               # room air inside the window
    if case == "outer": K[half_open:half_open, :] = 0
    if case == "lined":
        nl, nsl = int(round(0.05 / h)), int(round(0.04 / h))
        K[half_open - nl - nsl:half_open - nsl, wy + nw:y0 + depth] = 0.041; K[half_open - nsl:half_open, wy + nw:y0 + depth] = K_G
        K[half_open - nl - nsl:half_open, wy:wy + nw] = kw
    T, q = fv2d(K, {-1: (RSI, TI), -2: (RSE, TO), -3: (R_VENT, TO)}, h)
    U_wall = 1 / R_outboard(ins / 0.041); L_open = half_open * h
    if case == "lined": L_open = (half_open - int(round(0.09 / h))) * h
    psi = q / (TI - TO) - U_wall * (wall_len * h) - 0.8 * L_open
    tmin = float(np.nanmin(T[half_open:, y0]))
    return dict(psi=psi, tsi_min_jamb=tmin)


def tail_fv(d_ins, k_ins=0.041, gap=0.75 * IN, h=0.002):
    """Section through one 21 in course: the kit's continuous 4 in granite tail stretched across d_ins of insulation and the gap, 6 in
    into the sandstone bed. Top and bottom of the strip are symmetry lines (adiabatic). Returns U with and without the tail."""
    ns, ni, ng, ngr = (int(round(x / h)) for x in (TS, d_ins, gap, TG)); nz = int(round(COURSE / h)); nt = int(round(TAIL_T / h)); ne = int(round(TAIL_IN_SAND / h))
    def run(tail):
        K = np.zeros((nz, ns + ni + ng + ngr + 2)); K[:, 0] = -1; K[:, -1] = -2
        K[:, 1:1 + ns] = K_S; K[:, 1 + ns:1 + ns + ni] = k_ins; K[:, 1 + ns + ni:1 + ns + ni + ng] = -3; K[:, 1 + ns + ni + ng:-1] = K_G
        if tail: K[nz // 2 - nt // 2:nz // 2 + nt // 2, 1 + ns - ne:1 + ns + ni + ng] = K_G
        T, q = fv2d(K, {-1: (RSI, TI), -2: (RSE, TO), -3: (R_VENT, TO)}, h); return q / (nz * h) / (TI - TO)
    return dict(U_tail=run(True), U_clear=run(False))


def glaser_B(t_out=TO, rh_out=0.9, rh_in=RH_IN):
    """Steady Glaser check of concept B, room side out: sandstone 24 in (mu 30), perlite 8 in (mu ~3), sandstone screen 1.5 in (mu 30),
    then the ventilated gap at outdoor conditions. Returns the condensate at the screen's inner face (g/m2 a month) and the interface states."""
    L = [("sandstone", TS, K_S, TS * 30), ("perlite", 8 * IN, 0.050, 8 * IN * 3), ("screen", 1.5 * IN, K_S, 1.5 * IN * 30)]
    Rt = RSI + sum(d / k for _, d, k, _ in L) + R_VENT; t = TI - (TI - t_out) * RSI / Rt; pts = [(0.0, t)]; sd = 0.0
    for _, d, k, mu in L: t -= (TI - t_out) * d / k / Rt; sd += mu; pts.append((sd, t))
    pi, po = rh_in * es(TI), rh_out * es(t_out); d0 = 2e-10
    # condensation plane at the perlite/screen interface (the coldest vapour-resisting face): flux in minus flux out
    s_c, t_c = pts[2]; pc = es(t_c)
    g = max(0.0, d0 * (pi - pc) / s_c - d0 * (pc - po) / (sd - s_c)) * 86400 * 30 * 1000
    return dict(interfaces=[dict(sd=a, t=b, psat=es(b)) for a, b in pts], pv_in=pi, condensate_g_m2_month=g)


def pier_psi(behind, w=3.0 * FT, depth=7.0 * FT, ins=7 * IN, h=0.01):
    """Plan section through a granite pier (w wide, projecting depth from the sandstone face) on a wall with the insulation outboard.
    behind=False: the pier passes through the insulation to the sandstone face (as the kit bonds it). behind=True: the insulation runs on
    behind the pier (thrust carried across by compression struts or load-bearing cellular glass, left out here). psi per metre height."""
    ns, ni, ng = (int(round(x / h)) for x in (TS, ins, 0.75 * IN)); ngr = int(round(TG / h)); nd = int(round(depth / h)); nw = int(round(w / h))
    half = int(round(2.0 / h)); nx = half; ny = ns + nd + 2
    K = np.full((nx, ny), -2.0); K[:, 0] = -1
    K[:, 1:1 + ns] = K_S; K[:, 1 + ns:1 + ns + ni] = 0.041; K[:, 1 + ns + ni:1 + ns + ni + ng] = -3; K[:, 1 + ns + ni + ng:1 + ns + ni + ng + ngr] = K_G
    p0 = 1 + ns + (ni if behind else 0); K[:nw // 2, p0:1 + ns + nd] = K_G          # half the pier (symmetry at x = 0)
    T, q = fv2d(K, {-1: (RSI, TI), -2: (RSE, TO), -3: (R_VENT, TO)}, h)
    U = 1 / R_outboard(ins / 0.041); return dict(psi=2 * (q / (TI - TO) - U * nx * h), tsi_min=float(np.nanmin(T[:, 1])))


# =====================================================================================================================================
def main():
    r = out
    r["targets"] = targets()
    r["continuous_tail_5.5in"] = continuous_tail(5.5 * IN); r["continuous_tail_fv_140mm"] = tail_fv(0.14)
    # the chosen concept: two 40 mm granite ties per bar with 16 mm bearing bosses, cellular glass, ISO 6946 Annex F air-gap allowance
    con = {}
    for d_in in (5.5, 6.0, 7.0, 8.0):
        c = tie_chi(0.04 / math.sqrt(math.pi), K_G, d_in * IN, b=0.008, A_trib=BAR * COURSE / 2)
        R1 = d_in * IN / 0.041; RT = R_outboard(R1); dUg = 0.04 * (R1 / RT) ** 2
        con[f"{d_in} in CG"] = dict(U_ties=c["U"], dU_airgaps_level2=dUg, U=c["U"] + dUg, tsi=tsi(c["U"] + dUg), tsi_still=tsi(c["U"] + dUg, RSI_STILL))
        c = tie_chi(0.04 / math.sqrt(math.pi), K_G, d_in * IN, k_ins=0.050, b=0.008, A_trib=BAR * COURSE / 2)
        con[f"{d_in} in perlite"] = dict(U=c["U"])
    r["concept"] = con
    r["pier"] = {"through": pier_psi(False), "insulation behind": pier_psi(True)}
    r["glaser_B"] = {f"{t:g} C": glaser_B(t) for t in (TO, -11.0)}
    # concept A: temperature of the sandstone's outer face (behind the cellular glass) at the design low
    RA = R_outboard(7 * IN / 0.041); r["A_interface_t"] = TI - (TI - TO) * (RSI + TS / K_S) / RA
    # ties
    rows = []
    for name, k in (("granite", K_G), ("basalt", 1.8), ("borosilicate/obsidian", 1.15)):
        for s_mm in (40, 50):
            for per in (1, 2):
                for boss in (None, 0.008):
                    a = s_mm / 1000 / math.sqrt(math.pi)
                    c = tie_chi(a, k, 0.14, b=boss, A_trib=BAR * COURSE / per)
                    rows.append(dict(tie=name, k=k, s_mm=s_mm, ties_per_bar=per, boss_d_mm=(None if boss is None else 2000 * boss), chi=c["chi"], dU=c["dU"], U0=c["U0"], U=c["U"],
                                     chi_closed=tie_closed_form(a, k, 0.14 + 0.75 * IN, boss)))
    r["ties_140mm_cg"] = rows
    r["tie_strength"] = {f"{s}mm_{n}perbar": tie_strength(s, n) for s in (40, 50) for n in (1, 2)}
    # insulation options with two granite 40 mm ties per bar (the redundant case), dU from the FV
    dU = next(x["dU"] for x in rows if x["tie"] == "granite" and x["s_mm"] == 40 and x["ties_per_bar"] == 2 and x["boss_d_mm"] is None)
    dUb = next(x["dU"] for x in rows if x["tie"] == "basalt" and x["s_mm"] == 40 and x["ties_per_bar"] == 2 and x["boss_d_mm"] is not None)
    mats = {"cellular glass board": 0.041, "hydrophobic expanded perlite (loose)": 0.050, "foamed-glass gravel (dry 0.08, design moist)": 0.11,
            "pumice gravel (loose, dry)": 0.13, "aerogel granules": 0.020, "VIP aged design": 0.007, "VIP failed (fumed silica, 1 atm)": 0.020}
    r["thickness_U0.30"] = {m: dict(k=k, d_in=thickness_for(0.30, k, dU) / IN, d_in_boss_basalt=thickness_for(0.30, k, dUb) / IN) for m, k in mats.items()}
    r["thickness_U0.20"] = {m: dict(k=k, d_in=thickness_for(0.20, k, dU) / IN) for m, k in mats.items()}
    r["tie_dU_used"] = dict(granite_2perbar=dU, basalt_boss_2perbar=dUb)
    r["vacuum"] = vacuum()
    # low-e cells
    lo = {}
    for lab, e in (("polished stainless 0.10", (0.10, 0.10)), ("hard-coat glass 0.17 / glass 0.84", (0.17, 0.84)), ("aged stainless 0.30", (0.30, 0.30)),
                   ("dusty / no low-e 0.9", (0.9, 0.9)), ("gold leaf 0.03", (0.03, 0.03))):
        for d in (0.010, 0.013, 0.020):
            R1, (Rc, Ra, hc, hr) = multicell(6, d, e)
            lo[f"{lab} | {1000*d:.0f} mm"] = dict(R_6cells=R1, R_per_cell=Rc, Ra=Ra, hc=hc, hr=hr, k_eff=d / Rc, U_6cells=1 / R_outboard(R1),
                                                   thickness_mm_6cells=6 * 1000 * d)
    r["lowe_cells"] = lo
    # dynamic insulation
    dyn = {}
    for lab, Q in (("masonry heater combustion air, ~10 L/s day average", 0.010), ("whole-house ventilation 60 L/s", 0.060), ("150 L/s", 0.150)):
        for A in (150.0, 400.0):
            u = Q / A
            for Rl, nm in ((TS / K_S + RSI + R_VENT, "bare R 0.53"), (R_outboard(0.14 / 0.041), "outboard 140 mm CG")):
                Ud = dynamic(Rl, u); Us = 1 / Rl
                # total load of wall + its air: dynamic = U_dyn + rho c u (the air reaches the room warm but its preheat came from the room);
                # static wall with the same air unrecovered = U + rho c u; with a 75% HRV = U + 0.25 rho c u
                dyn[f"{lab} | {A:.0f} m2 | {nm}"] = dict(u_mm_s=1000 * u, U_static=Us, U_dyn=Ud, vent_W_K_m2=1200 * u, total_dynamic=Ud + 1200 * u,
                                                           static_plus_vent=Us + 1200 * u, static_plus_HRV75=Us + 0.25 * 1200 * u,
                                                           recovery_effectiveness=(Us - Ud) / (1200 * u))
    r["dynamic"] = dyn
    r["mass"] = mass_check()
    r["hollow_core"] = {f"web {w} in": hollow_core(web=w * IN) for w in (1.0, 1.5, 2.0)}
    r["volcanic_leaf"] = {nm: dict(k=k, d_in_for_U030=thickness_for(0.30, k) / IN) for nm, k in (("tuff (light, 1300 kg/m3)", 0.45), ("pumice stone (700 kg/m3)", 0.18), ("scoria block", 0.35))}
    r["reveal"] = {c: reveal(c) for c in ("inner", "lined", "outer")}
    # roof: granite roof bar's down-slope weight that ties would carry (they cannot rely on friction at 49 deg)
    W = 18 * IN * 36 * IN * 27.66 * IN * 26.5e3; pit = math.radians(49.4)
    r["roof"] = dict(bar_weight_kN=W / 1e3, downslope_kN=W * math.sin(pit) / 1e3, friction_kN=0.6 * W * math.cos(pit) / 1e3,
                     strut_area_mm2_at_LTR_sand=W * math.sin(pit) / (LTR * FC_S) * 1e6,
                     cantilever_tie_bending_MPa_50mm=(W * math.sin(pit) * 0.08) / (0.05 ** 3 / 6) / 1e6, limit_tension_MPa=LTR * MOR_G / 1e6,
                     U_now=1.59, U_roof_with_140mm_CG=1 / (RSI_UP + 15 * IN / K_S + 0.14 / 0.041 + R_VENT))
    return r


if __name__ == "__main__":
    res = main()
    p = Path(__file__).with_suffix(".json")
    p.write_text(json.dumps(res, indent=1, default=lambda o: float(o) if isinstance(o, (np.floating,)) else str(o)))
    print(json.dumps(res, indent=1, default=lambda o: float(o) if isinstance(o, (np.floating,)) else str(o))[:20000])
