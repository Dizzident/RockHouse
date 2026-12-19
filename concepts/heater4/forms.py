"""Round 4 forms in pure numpy (Blender reads the arrays; the checks read the same numbers). Feet; x east, y north, z up; main floor z = 0.

Two concepts on round 3's layout (the sunken ring of four quadrant sofas, the hearth rising through the bridge's round landing):
  A  Shield pine: the firebox is a dark boulder of the accent stone; carved sandstone roots grip it and pour over it onto the hearth,
     twist together into the trunk, and spread at the ceiling into a pine canopy.
       A1 naturalistic (gnarled, bark-textured roots; soapstone boulder)
       A2 Art Nouveau (smooth whiplash roots polished like driftwood; Blue Pearl larvikite boulder, larvikite inlaid in the root grooves)
  B  Banyan lantern: slender stone roots braid round a slim accent-stone core, standing off it with open gaps; light between roots and
     core throws root shadows across the ceiling and walls.
       B1 naturalistic banyan (braided, irregular aerial roots; soapstone core)
       B2 Nordic interlace (woven ribbons in three tiers, bronze rings and beads; Blue Pearl core)

The A hearth is one continuous skin: a grid of (theta, m) where theta is the polar angle about the column and m runs along the meridian
from the edge of the hearth ring, in across the floor, up the boulder and trunk, out along the trumpet capital and across the ceiling.
Roots and branches are curves in (theta, m); each is splatted as a rounded ridge (a height field) and the skin is pushed out along its
normal, so roots, trunk and canopy are carved from one surface, with no tubes stuck on. B's roots stand free, so they are swept tubes.
"""
import math
import numpy as np

try: from concepts.heater3 import form as FM
except ImportError: import form as FM                                       # inside Blender (concepts/heater3 on sys.path)

TAU = 2 * math.pi; FL = FM.FL; CEIL = 23.996; C0 = (56.0, 20.0); FB = FM.FB
RAIL = dict(r=FM.WELL_R + .62 - .08, top=14.0 + 3.5)                       # the cap rail of the glass guard round the oculus: the near-touch roots reach for it
GAP_TOUCH = .06                                                             # a finger's width (3/4 in)
DOOR_TH = (math.radians(90), math.radians(-90)); DOOR_HALF = math.radians(40)

FORM_A = dict(c=C0, a0=2.5, b0=1.7, n0=6.5, zr=1.9, zc=9.0, ac=1.55, nc=2.6, at=1.45, nt=2.4, phi=0.0, h1=.45, h2=.55, top=24.0,
              cap=dict(z=16.0, a=4.0, n=2.2), seam=None)
FORM_B = dict(c=C0, a0=2.5, b0=1.7, n0=7.0, zr=3.0, zc=9.0, ac=1.15, nc=2.4, at=1.1, nt=2.2, phi=0.0, h1=.22, h2=.7, top=24.0, cap=None, seam=None)
VARIANTS = {
    "A1": dict(name="A1_shield_pine_natural", concept="A", style="natural", accent="soapstone", carve="carve_bark", seed=7,
               title="Shield pine, naturalistic", note="gnarled bark-carved sandstone roots grip an oiled soapstone boulder and twist into a white-pine trunk; the canopy spreads across a dusk-blue ceiling roundel"),
    "A2": dict(name="A2_shield_pine_nouveau", concept="A", style="nouveau", accent="larvikite", carve="carve_polish", vein="larvikite", seed=11,
               title="Shield pine, Art Nouveau", note="smooth whiplash roots polished like driftwood over a Blue Pearl larvikite boulder; larvikite inlaid in the root grooves runs up to the canopy"),
    "B1": dict(name="B1_banyan_natural", concept="B", style="natural", accent="soapstone", carve="carve_bark", seed=5,
               title="Banyan lantern, naturalistic", note="six braided cords of sandstone aerial roots stand off a soapstone core; light between them throws root shadows over the ceiling"),
    "B2": dict(name="B2_banyan_interlace", concept="B", style="interlace", accent="larvikite", carve="carve_polish", seed=3,
               title="Banyan lantern, Nordic interlace", note="woven sandstone ribbons in three tiers, bronze rings and beads, round a Blue Pearl larvikite core lit from within"),
}


def variant(vid):
    v = dict(VARIANTS[vid]); v["id"] = vid; v["form"] = dict(FORM_A if v["concept"] == "A" else FORM_B); return v


# ---------------------------------------------------------------- small helpers
def polar(a, b, n, th, phi=0.0):
    t = np.asarray(th) - phi; return (np.abs(np.cos(t) / a) ** n + np.abs(np.sin(t) / b) ** n) ** (-1.0 / n)


def sstep(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)


def wrap(a): return (np.asarray(a) + math.pi) % TAU - math.pi


class Noise:
    """Value noise (smooth, lattice hashed by a permutation table), 1 to 3 D, and its fractal sum."""
    def __init__(s, seed):
        r = np.random.default_rng(seed); s.p = np.concatenate([r.permutation(256)] * 2); s.v = r.uniform(-1, 1, 256)

    def __call__(s, x, y=0.0, z=0.0):
        x, y, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float), np.asarray(z, float))
        xi, yi, zi = (np.floor(q).astype(np.int64) for q in (x, y, z)); fx, fy, fz = x - xi, y - yi, z - zi
        u, v, w = (f * f * f * (f * (f * 6 - 15) + 10) for f in (fx, fy, fz)); p = s.p
        def val(i, j, k): return s.v[p[(p[(p[(xi + i) & 255] + yi + j) & 255] + zi + k) & 255]]
        x00 = val(0, 0, 0) + u * (val(1, 0, 0) - val(0, 0, 0)); x10 = val(0, 1, 0) + u * (val(1, 1, 0) - val(0, 1, 0))
        x01 = val(0, 0, 1) + u * (val(1, 0, 1) - val(0, 0, 1)); x11 = val(0, 1, 1) + u * (val(1, 1, 1) - val(0, 1, 1))
        return (x00 + v * (x10 - x00)) * (1 - w) + (x01 + v * (x11 - x01)) * w

    def fbm(s, x, y=0.0, z=0.0, oct=3, gain=.5):
        t, a, f = 0.0, 1.0, 1.0
        for _ in range(oct): t = t + a * s(np.asarray(x) * f + 17.3 * f, np.asarray(y) * f, np.asarray(z) * f); a *= gain; f *= 2.03
        return t


# ---------------------------------------------------------------- the skin: a (theta, m) grid with a height field on it
class Skin:
    """rows: [(z, rho(theta) function, kind)], kind 0 floor, 1 boulder and trunk, 2 capital, 3 ceiling. m starts at m0."""
    def __init__(s, rows, nth, c=C0, m0=0.0):
        s.nth = nth; s.dth = TAU / nth; s.th = np.arange(nth) * s.dth; s.c = c
        s.z = np.array([r[0] for r in rows]); s.kind = np.array([r[2] for r in rows]); s.rho = np.stack([r[1](s.th) for r in rows])
        s.R = s.rho.mean(1); s.m = m0 + np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(s.z), np.diff(s.R)))])
        s.h = np.zeros_like(s.rho); s.h2 = np.zeros_like(s.rho); s.vein = np.zeros(s.rho.shape, bool); s.extra = np.zeros_like(s.rho); s.add = np.zeros_like(s.rho); s.nseg = 0

    def P(s):
        return np.stack([s.c[0] + s.rho * np.cos(s.th), s.c[1] + s.rho * np.sin(s.th), np.broadcast_to(s.z[:, None], s.rho.shape)], -1)

    def seg(s, t0, m0, t1, m1, w0, w1, H0, H1, p=4.0, cut=1.6, mask=False, add=False):
        """One straight piece of a ridge from (t0, m0) to (t1, m1): half-width w, height H; profile exp(-ln2 (d/w)^p), or for p < 0 a round
        cord cos(pi d / 2w)^-p (w its half-width).
        Distances are metric: theta scaled by the row's mean radius. mask=True marks the inlay instead (d < w)."""
        wm = max(w0, w1) * (cut if not mask else 1.0); lo, hi = min(m0, m1) - wm, max(m0, m1) + wm
        if hi < s.m[0] or lo > s.m[-1]: return
        i0, i1 = np.searchsorted(s.m, lo), np.searchsorted(s.m, hi, "right")
        if i1 <= i0: return
        t1 = t0 + float(wrap(t1 - t0)); Rr = s.R[i0:i1]; span = wm / max(Rr.min(), .3)
        ja, jb = int(math.floor((min(t0, t1) - span) / s.dth)), int(math.ceil((max(t0, t1) + span) / s.dth)) + 1
        if jb - ja > s.nth: ja, jb = 0, s.nth
        J = np.arange(ja, jb); jj = J % s.nth; TH = J * s.dth; R = Rr[:, None]; M = s.m[i0:i1, None]
        abx, aby = (t1 - t0) * R, m1 - m0; apx, apy = (TH[None, :] - t0) * R, M - m0
        tp = np.clip((apx * abx + apy * aby) / (abx * abx + aby * aby + 1e-12), 0, 1); d = np.hypot(apx - tp * abx, apy - tp * aby)
        w = w0 + (w1 - w0) * tp; s.nseg += 1; ix = np.ix_(np.arange(i0, i1), jj)
        if mask: s.vein[ix] |= d < w; return
        H = H0 + (H1 - H0) * tp; x = d / w
        if p < 0: val = H * np.cos(np.pi / 2 * np.minimum(x, 1)) ** -p                                   # a rounded cord, easing into the stone at its edge
        else: val = H * np.exp(-.6931 * x ** p)
        h = s.h[ix]
        if add: s.add[ix] = np.maximum(s.add[ix], val); return
        s.h2[ix] = np.maximum(s.h2[ix], np.minimum(h, val)); s.h[ix] = np.maximum(h, val)

    def path(s, th, m, w, H, p=4.0, mask=False, add=False):
        for i in range(len(th) - 1): s.seg(th[i], m[i], th[i + 1], m[i + 1], w[i], w[i + 1], H[i], H[i + 1], p, mask=mask, add=add)

    def normals(s):
        P = s.P(); dt = np.roll(P, -1, 1) - np.roll(P, 1, 1); dm = np.empty_like(P); dm[1:-1] = P[2:] - P[:-2]; dm[0] = P[1] - P[0]; dm[-1] = P[-1] - P[-2]
        n = np.cross(dt, dm); return P, n / (np.linalg.norm(n, axis=-1, keepdims=True) + 1e-12)

    def mesh(s, keep=None):
        """Vertices (displaced) and quads; keep(face centres) -> bool mask of faces to keep."""
        P, n = s.normals(); V = (P + n * (s.h + s.add + s.extra)[..., None]).reshape(-1, 3); nr, nt = s.rho.shape
        i, j = np.meshgrid(np.arange(nr - 1), np.arange(nt), indexing="ij"); j2 = (j + 1) % nt
        F = np.stack([i * nt + j, i * nt + j2, (i + 1) * nt + j2, (i + 1) * nt + j], -1).reshape(-1, 4)
        return V, F

    def face_mean(s, a):
        a = a.astype(float); return ((a[:-1] + np.roll(a[:-1], -1, 1) + a[1:] + np.roll(a[1:], -1, 1)) / 4).reshape(-1)

    def relief_ft3(s, sel=None):
        """Volume of the relief: the height field times the cell areas."""
        dm = np.gradient(s.m); A = (s.R * s.dth)[:, None] * dm[:, None]; hv = s.h * A
        return float(hv.sum() if sel is None else hv[sel].sum())


def rows_A(f, R_f=4.0, R_c=8.6, dz=.035, dr=.015):
    """Main skin (floor, boulder, trunk, capital) and the ceiling skin, as row lists."""
    a0, b0, n0 = f["a0"], f["b0"], f["n0"]; foot = lambda th: polar(a0, b0, n0, th); z0 = FL + .004
    nf = int((R_f - 2.0) / .03); main = [(z0, (lambda th, q=q: R_f + (foot(th) - R_f) * q), 0) for q in np.linspace(0, 1, nf, endpoint=False)]
    zc = f["cap"]["z"]
    for z in np.concatenate([np.arange(z0, 6.5, .022), np.arange(6.5, zc, dz)]):
        a, b, n, ph = FM.section(f, z); main.append((z, (lambda th, a=a, b=b, n=n, ph=ph: polar(a, b, n, th, math.radians(ph))), 1))
    T = np.linspace(0, 1, 6001); C = np.array([FM.capital(f, t) for t in T]); L = np.concatenate([[0], np.cumsum(np.hypot(np.diff(C[:, 0]), np.diff(C[:, 1])))])
    for t in np.interp(np.arange(0, L[-1], dz)[1:].tolist() + [L[-1]], L, T):
        z, a, n = FM.capital(f, t); main.append((min(z, CEIL), (lambda th, a=a, n=n: polar(a, a, n, th)), 2))
    a, n = f["cap"]["a"], f["cap"]["n"]; lip = lambda th: polar(a, a, n, th)
    ceil = [(CEIL, (lambda th, q=q: lip(th) + (R_c - lip(th)) * q), 3) for q in np.linspace(0, 1, int((R_c - a) / dr))]
    return main, ceil, lip


def rows_core(f, dz=.05):
    """B's smooth core, the pit floor to the ceiling."""
    out = []
    for z in np.arange(FL + .004, 24.0 + dz, dz):
        a, b, n, ph = FM.section(f, min(z, 24.0)); out.append((min(z, 24.0), (lambda th, a=a, b=b, n=n: polar(a, b, n, th)), 1))
    return out


def core_rho(f, th, z):
    z = np.asarray(z, float)
    if z.ndim == 0: a, b, n, ph = FM.section(f, float(np.clip(z, FL, 24.0))); return polar(a, b, n, th)
    S = np.array([FM.section(f, float(q))[:3] for q in np.clip(z, FL, 24.0).ravel()]).reshape(z.shape + (3,))
    return polar(S[..., 0], S[..., 1], S[..., 2], th)


# ---------------------------------------------------------------- concept A: roots, trunk, canopy (height field) and the reaching roots
class A:
    def __init__(s, v, nth=1152, nth_c=2880):
        s.v = v; s.f = v["form"]; s.nat = v["style"] == "natural"; s.rng = np.random.default_rng(v["seed"]); s.nz = Noise(v["seed"]); s.q = -1.25 if s.nat else -1.45
        main, ceil, s.lip = rows_A(s.f); s.sk = Skin(main, nth); s.sc = Skin(ceil, nth_c, m0=s.sk.m[-1]); s.tubes = []
        s.R_c = 8.6; s.R_sky = 7.0; vert = s.sk.kind >= 1
        s.mz = (s.sk.m[vert], s.sk.z[vert]); s.m_lip = s.sk.m[-1]; s.m_foot = s.sk.m[np.argmax(s.sk.kind == 1)]
        s.R_lip = s.sk.R[-1]

    # coordinate helpers
    def m_of_z(s, z): return float(np.interp(z, s.mz[1], s.mz[0]))
    def z_of_m(s, m): return np.interp(m, s.sk.m, s.sk.z)
    def R_of_m(s, m): return np.interp(m, np.concatenate([s.sk.m, s.sc.m[1:]]), np.concatenate([s.sk.R, s.sc.R[1:]]))

    def m_floor(s, r, th):
        foot = polar(s.f["a0"], s.f["b0"], s.f["n0"], th); return (4.0 - r) / (4.0 - foot) * s.m_foot

    def m_ceil(s, r, th):
        lp = s.lip(th); return s.m_lip + np.clip((r - lp) / (s.R_c - lp), 0, 1) * (s.R_c - s.R_lip)

    def splat(s, th, m, w, H, p=4.0, mask=False, add=False):
        th, m, w, H = (np.asarray(q, float) for q in (th, m, w, H))
        if m.min() < s.m_lip + .5: s.sk.path(th, m, w, H, p, mask, add)
        if m.max() > s.m_lip - .5: s.sc.path(th, m, w, H, p, mask, add)

    # the strands of the trunk, with the limbs they split into on the capital
    def strands(s):
        N = 9; s.N = N; th0 = TAU * np.arange(N) / N + .1; m_lo = s.m_of_z(5.4); m_cap = s.m_of_z(s.f["cap"]["z"]); m_sp = s.m_of_z(19.5)
        M = np.arange(m_lo, s.m_lip + 1e-6, .05); s.M = M; s.m_lo = m_lo; Rm = s.R_of_m(M); s.strand_th, s.strand_w, s.limbs = [], [], []
        wk = 1 + (.14 * s.rng.standard_normal(N) if s.nat else np.zeros(N))
        for k in range(N):
            if s.nat: th = th0[k] + .05 * (M - m_lo) + .11 * s.nz.fbm(M * .28 + 9.1 * k, 2.0 * k, oct=2)
            else: th = th0[k] + .055 * (M - m_lo) + .21 * sstep((M - m_lo) / 2.5) * np.sin(TAU * (M - m_lo) / 6.2 + k * math.pi) * (1 - .6 * sstep((M - m_cap) / 3))
            w = (.9 if s.nat else .74) * math.pi * Rm / N * wk[k] * (1 if s.nat else 1 + .16 * np.sin(TAU * (M - m_lo) / 6.2 + k * math.pi + 1.2)); wc = np.interp(M, [m_cap, s.m_lip], [.5, .3]); w = np.where(M > m_cap, np.minimum(w, wc), w)
            H = w * ((.72 + .1 * s.nz.fbm(M * .35 + 3.3 * k, oct=2)) if s.nat else .6)
            s.strand_th.append(th); s.strand_w.append(w)
            sp = M >= m_sp; d = .115 * sstep((M - m_sp) / 2.6)
            s.splat(th[~sp | (d < .02)], M[~sp | (d < .02)], w[~sp | (d < .02)], H[~sp | (d < .02)], s.q)
            for sgn in (1, -1):                                          # the two limbs, diverging up the trumpet
                q = sp; f_ = np.interp(d[q], [0, .115], [1.0, .74]); ws = w[q] * f_; s.splat(th[q] + sgn * d[q], M[q], ws, H[q] * f_, s.q)
                s.limbs.append((float(th[-1] + sgn * d[-1]), float(ws[-1]), float(H[-1]), sgn, k))

    def veins(s):
        """A2: larvikite inlaid along the groove between each pair of strands, from the boulder to the lip."""
        for k in range(s.N):
            a, b = s.strand_th[k], s.strand_th[(k + 1) % s.N]; mid = a + wrap(b - a) / 2; q = s.M > s.m_of_z(5.9)
            s.splat(mid[q], s.M[q], np.full(q.sum(), .032), np.zeros(q.sum()), mask=True)

    def rootlets(s):
        """Intricacy that grows with height: fine roots laid over the strands, few at the boulder, many at the landing, wrapping the trunk
        (A1 wandering and knotted, A2 long whiplash curves)."""
        n = 26 if s.nat else 16
        for i in range(n):
            z0 = float(np.clip(6.5 + 15.5 * (1 - (1 - s.rng.random()) ** 1.8), 6.5, 21.5)); m0 = s.m_of_z(z0); L = (1.8 + 2.2 * s.rng.random()) if s.nat else (3.0 + 1.5 * s.rng.random())
            M = np.linspace(m0, min(m0 + L, s.m_lip - .3), 60); R = s.R_of_m(M); u = np.linspace(0, 1, 60); sgn = 1 if s.rng.random() < .5 else -1
            if s.nat: th = s.rng.random() * TAU + sgn * np.cumsum(np.full(60, (M[1] - M[0]) * .75) / R) + .08 * s.nz(u * 3 + i, 4.0 * i)
            else: th = s.rng.random() * TAU + sgn * np.cumsum((M[1] - M[0]) * (.9 * np.sin(math.pi * u * 1.3 + .4)) / R)
            w = (.05 + .035 * s.rng.random()) * np.sin(math.pi * np.clip(u * 1.15, 0, 1)) ** .5 + .004; H = w * .8
            s.splat(th, M, w, H, -1.3, add=True)

    # roots: from the foot of each strand, down over the boulder (parting round the fire doors) and out across the hearth
    def door_target(s, th):
        for c in DOOR_TH:
            dd = float(wrap(th - c))
            if abs(dd) < DOOR_HALF: return c + math.copysign(DOOR_HALF + math.radians(6), dd)
        return th

    def root(s, th_s, m_s, th_t, r_end, w_s, H_s, wfoot=.19, Hfoot=.13, seed=0, n=220):
        m_e = float(s.m_floor(r_end, th_t)); M = np.linspace(m_s, m_e, n); z = s.z_of_m(M); u = np.linspace(0, 1, n)
        ud = u[np.argmax(z <= 2.7)] if (z <= 2.7).any() else 1.0; uf = u[np.argmax(M <= s.m_foot)] if (M <= s.m_foot).any() else 1.0
        th = th_s + float(wrap(th_t - th_s)) * sstep(u / max(ud, .05))
        if s.nat: th = th + .06 * s.nz.fbm(u * 3.0 + seed, 5.0 + seed, oct=2) * np.sin(math.pi * u)
        z4 = u[np.argmax(z <= 4.6)] if (z <= 4.6).any() else .3
        w = np.interp(u, [0, z4, ud, uf, 1], [w_s, .29, .26, wfoot, .02]); H = w * (.78 if s.nat else .65)
        if s.nat: H = H * (1 + .18 * s.nz.fbm(u * 4 + seed, 1.0, oct=2)); w = w * (1 + .1 * s.nz.fbm(u * 4 + seed, 7.0, oct=2))
        s.splat(th, M, w, H, s.q); return th, M, u

    def roots(s):
        i_lo = 0
        for k in range(s.N):
            th_s = float(s.strand_th[k][i_lo]); w_s = float(s.strand_w[k][i_lo]); th_t = s.door_target(th_s + (.05 * s.rng.standard_normal() if s.nat else 0))
            th, M, u = s.root(th_s, s.m_lo, th_t, 3.85 if s.nat else 3.7, w_s, w_s * .6, seed=10 * k)
            if s.nat or k % 2 == 0:                                       # a smaller root forks off and finds its own way down
                i = int(len(u) * (.42 + .1 * s.rng.random())); off = math.radians(22 if k % 2 else -22); th_b = s.door_target(float(th[i]) + off)
                s.root(float(th[i]), float(M[i]), th_b, 3.35, .13, .09, wfoot=.11, Hfoot=.08, seed=10 * k + 5, n=160)

    # the canopy across the ceiling: limbs, branches, twigs and needle tufts (a turtle in the ceiling plane)
    def grow(s, p, psi, L, w0, H0, depth, seed):
        ds = .05; pts, ws, Hs = [], [], []; x, y = p; n = max(2, int(L / ds)); side = 1 if seed % 2 else -1; nxt = .45 + .2 * s.rng.random()
        kids = []
        for i in range(n + 1):
            f = i / n; r = math.hypot(x - C0[0], y - C0[1])
            if r > s.R_c - .2: break
            pts.append((x, y)); ws.append(w0 * (1 - .72 * f) if depth == 0 else w0 * (1 - .6 * f)); Hs.append(ws[-1] * (.7 if s.nat else .6))
            if s.nat: psi += ds * (.9 * float(s.nz(i * ds * .9 + seed * 3.1, seed)) + .22 * math.sin(float(wrap(-math.pi / 2 - psi))) * (depth == 0))
            else: psi += ds * (1.3 * math.cos(math.pi * f * 1.6 + seed) / max(L, .5)) * (2.2 if depth == 0 else 1.6)
            if depth < 2 and i * ds > nxt and f < .86:                     # a side branch, alternating sides
                side = -side; a = psi + side * (math.radians(52 if depth == 0 else 46) + (.15 * s.rng.standard_normal() if s.nat else 0))
                kids.append(((x, y), a, (L - i * ds) * (.42 if depth == 0 else .5) + .35, w0 * (.45 if depth == 0 else .55), H0 * .55, depth + 1, seed * 7 + i))
                nxt += (.5 + .3 * s.rng.random()) if s.nat else .62
            x += ds * math.cos(psi); y += ds * math.sin(psi)
        if len(pts) > 1:
            P = np.array(pts); th = np.arctan2(P[:, 1] - C0[1], P[:, 0] - C0[0]); r = np.hypot(P[:, 0] - C0[0], P[:, 1] - C0[1])
            s.splat(th, s.m_ceil(r, th), ws, Hs, s.q); s.tuft(pts[-1], psi, seed)
        for kd in kids: s.grow(*kd)

    def tuft(s, p, psi, seed):
        n = 15 if s.nat else 9; spread = 1.35 if s.nat else 1.1
        for i in range(n):
            a = psi + spread * (i / (n - 1) - .5) * 2 + (.09 * s.rng.standard_normal() if s.nat else 0); l = (.62 if s.nat else .7) * (1 - .35 * abs(i / (n - 1) - .5) * 2) * (1 + (.15 * s.rng.standard_normal() if s.nat else 0))
            k = np.linspace(0, 1, 6); bend = (0 if s.nat else .25 * (i / (n - 1) - .5))
            X = p[0] + np.cumsum(np.r_[.02, np.full(5, l / 5)] * np.cos(a + bend * k)); Y = p[1] + np.cumsum(np.r_[.02, np.full(5, l / 5)] * np.sin(a + bend * k))
            r = np.hypot(X - C0[0], Y - C0[1]); ok = r < s.R_c - .1
            if ok.sum() < 2: continue
            th = np.arctan2(Y - C0[1], X - C0[0]); s.splat(th[ok], s.m_ceil(r[ok], th[ok]), np.linspace(.026, .012, 6)[ok], np.linspace(.045, .02, 6)[ok], 2.6)

    def canopy(s):
        for (th, w, H, sgn, k) in s.limbs:
            r0 = float(s.lip(th)) + .02; p = (C0[0] + r0 * math.cos(th), C0[1] + r0 * math.sin(th)); south = max(0.0, -math.sin(th))
            L = (2.5 + 2.4 * south + (.5 * s.rng.standard_normal() if s.nat else .4 * math.cos(3 * th))) if s.nat else (2.6 + 2.0 * south + .3 * math.cos(3 * th))
            s.grow(p, th + sgn * .2, max(1.6, L), min(w, .3), H, 0, 100 + 10 * k + (sgn > 0))

    # the boulder: lumps, and a cave-like swell round each fire door; nothing carved within reach of the glass
    def boulder(s):
        P = s.sk.P(); X, Y, Z = P[..., 0] - C0[0], P[..., 1] - C0[1], P[..., 2]; zb, zt = FB["zf"] + FB["dz"], FB["zf"] + FB["dz"] + FB["door"][1]; dw = FB["door"][0] / 2
        dx = np.maximum(np.abs(X) - dw, 0); dzz = np.maximum(np.maximum(zb - Z, Z - zt), 0); dd = np.hypot(dx, dzz); face = np.abs(Y) > s.f["b0"] - .5
        s.door = np.where(face, sstep((dd - .12) / .55), 1.0); s.door_cut = face & (dd <= 0) & (s.sk.kind[:, None] == 1)
        up = 1 - sstep((Z - 3.6) / 2.2); fl = np.where(s.sk.kind[:, None] == 0, sstep((4.0 - np.hypot(X, Y)) / 1.2), 1.0)
        amp = .13 if s.nat else .09; lump = amp * s.nz.fbm(X * .55, Y * .55, Z * .55, oct=3 if s.nat else 2) + .05
        swell = np.where(face & (s.sk.kind[:, None] == 1), .3 * s.door * (1 - sstep((Z - 3.2) / 1.5)), 0.0)
        s.sk.extra = (lump * up * fl + swell) * np.where(face, s.door, 1.0)
        s.sk.h *= s.door; s.sk.h2 *= s.door
        s.top = 4.4 + .45 * s.nz(np.cos(s.sk.th) * 2, np.sin(s.sk.th) * 2, 3.0)            # where the accent boulder gives way to the sandstone trunk

    def bark(s):
        """A1: bark carved into the roots (furrows along the trunk), faded out low down where it would gather dust."""
        for sk in (s.sk, s.sc):
            P = sk.P(); X, Y, Z = P[..., 0], P[..., 1], P[..., 2]; on = sstep((sk.h - .03) / .07)
            fade = sstep((Z - 2.0) / 4.0) if sk is s.sk else 1.0
            r = 1 - np.abs(s.nz.fbm(X * 6.0, Y * 6.0, Z * 1.4, oct=3)); sk.extra = sk.extra + .02 * (r - .5) * on * fade

    # the near-touch: roots that leave the trunk and stop a finger's width short of the landing's stone collar
    def reach(s):
        """The near-touch: three roots leave the trunk above the landing, arc out and down, and stop a finger's width above the cap rail of
        the glass round the oculus (the bridge's ring). The gap is vertical, so the column's sway never closes it."""
        for i, th in enumerate(np.radians([-20.0, 100.0, 220.0])):
            z0 = 19.8; r0 = float(s.sk.rho[np.argmin(np.abs(s.sk.z - z0) + 9 * (s.sk.kind != 2))].mean()) - .18; tip = .022; zt = RAIL["top"] + GAP_TOUCH + tip; rt = RAIL["r"]
            t = np.linspace(0, 1, 120)[:, None]
            Pm = (1 - t) ** 3 * np.array([r0, z0]) + 3 * (1 - t) ** 2 * t * np.array([r0 + .9, z0 + .3]) + 3 * (1 - t) * t ** 2 * np.array([rt + .05, zt + .9]) + t ** 3 * np.array([rt, zt])
            th_p = th + np.linspace(0, math.radians(9 if i % 2 else -9), 120); r = Pm[:, 0]; P = np.stack([C0[0] + r * np.cos(th_p), C0[1] + r * np.sin(th_p), Pm[:, 1]], -1)
            rad = np.interp(t[:, 0], [0, .25, .7, 1], [.24, .12, .06, tip])
            if s.nat: P[:, :2] += .02 * np.c_[s.nz(t[:, 0] * 6, i + 40), s.nz(t[:, 0] * 6, i + 50)] * np.sin(math.pi * t)
            else: P, rad = curl(P, rad, .1)
            s.tubes.append(dict(P=P, rw=rad, rt=rad, mat="carve", nseg=16))

    def attrs(s):
        """Per-vertex weights the shaders mix by: acc (the accent stone shows) on the skin, rel (carved relief, not sky) on the canopy."""
        sk = s.sk; Z = np.broadcast_to(sk.z[:, None], sk.h.shape); low = 1 - sstep((sk.h - .015) / .05)
        acc = low * (1 - sstep((Z - s.top[None, :]) / .25)) * (sk.kind[:, None] <= 1)
        if not s.nat: acc = np.maximum(acc, low * sstep((Z - 2.8) / .5))      # A2: the larvikite core shows in the grooves all the way up
        s.acc = acc; s.rel = sstep((s.sc.h - .006) / .02)
        s.cav = (1 - sstep((sk.h + sk.add) / .12)) * sstep((Z - 4.0) / 1.5)                # the grooves between the strands, darkened

    def build(s):
        s.strands(); s.roots(); s.rootlets(); s.canopy(); s.boulder()
        if s.nat: s.bark()
        s.reach(); s.attrs(); return s


def curl(P, rad, R0, turns=1.15):
    """Finish a reaching root in a small spiral curl (Art Nouveau and Nordic tips): the curl's lowest point stays where the tip was."""
    d = P[-1] - P[-8]; d[2] = 0; d = d / (np.linalg.norm(d) + 1e-9); k = np.linspace(0, 1, 50)[1:]; a = TAU * turns * k; R = R0 * (1 - .82 * k)
    tip = P[-1]; c = tip + np.array([0, 0, R0])                              # the curl turns up and back over the tip
    Q = c[None, :] + d[None, :] * (R * np.sin(a))[:, None] + np.array([0, 0, -1.0])[None, :] * (R * np.cos(a))[:, None]
    return np.vstack([P, Q]), np.concatenate([rad, np.linspace(rad[-1], .006, len(Q))])


# ---------------------------------------------------------------- swept tubes (B's roots and ribbons, A's reaching roots)
def sweep(P, rw, rt, nseg=12, ex=2.0, ref=None, closed=False, axis=C0):
    """Tube along P (N, 3): a superellipse section (exponent ex) with half-width rw across and half-thickness rt along the reference
    normal (by default radial on the column, blending to vertical where the path lies flat). Returns vertices and quads."""
    P = np.asarray(P, float); N = len(P); rw = np.broadcast_to(np.asarray(rw, float), (N,)); rt = np.broadcast_to(np.asarray(rt, float), (N,))
    T = np.gradient(P, axis=0) if not closed else (np.roll(P, -1, 0) - np.roll(P, 1, 0)); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12
    if ref is None:
        rad = np.c_[P[:, 0] - axis[0], P[:, 1] - axis[1], np.zeros(N)]; rad /= np.linalg.norm(rad, axis=1, keepdims=True) + 1e-12; tz = np.abs(T[:, 2:3])
        ref = rad * tz + np.array([0, 0, 1.0]) * (1 - tz)
    ref = np.asarray(ref, float); Nn = ref - (ref * T).sum(1, keepdims=True) * T; Nn /= np.linalg.norm(Nn, axis=1, keepdims=True) + 1e-12; B = np.cross(T, Nn)
    ph = np.arange(nseg) * TAU / nseg; c, s_ = np.cos(ph), np.sin(ph); cs = np.sign(c) * np.abs(c) ** (2 / ex); sn = np.sign(s_) * np.abs(s_) ** (2 / ex)
    V = P[:, None, :] + B[:, None, :] * (rw[:, None] * cs)[..., None] + Nn[:, None, :] * (rt[:, None] * sn)[..., None]
    i, j = np.meshgrid(np.arange(N if closed else N - 1), np.arange(nseg), indexing="ij"); i2 = (i + 1) % N; j2 = (j + 1) % nseg
    F = np.stack([i * nseg + j, i * nseg + j2, i2 * nseg + j2, i2 * nseg + j], -1).reshape(-1, 4)
    return V.reshape(-1, 3), F


def tube_ft3(t):
    P = t["P"]; ds = np.linalg.norm(np.diff(P, axis=0), axis=1); a = np.pi * np.asarray(t["rw"]) * np.asarray(t["rt"]) * (.9 if t.get("ex", 2) > 2 else 1)
    a = np.broadcast_to(a, (len(P),)); return float(((a[1:] + a[:-1]) / 2 * ds).sum())


# ---------------------------------------------------------------- concept B: the core, the roots or ribbons, the lights between
class B:
    def __init__(s, v):
        s.v = v; s.f = v["form"]; s.nat = v["style"] == "natural"; s.rng = np.random.default_rng(v["seed"]); s.nz = Noise(v["seed"])
        s.core = Skin(rows_core(s.f), 384); s.tubes = []; s.lights = []; s.gap = .24

    def rho(s, th, z): return core_rho(s.f, th, z)

    def tube(s, P, rw, rt=None, mat="carve", nseg=12, ex=2.0, ref=None):
        s.tubes.append(dict(P=np.asarray(P), rw=np.asarray(rw), rt=np.asarray(rw if rt is None else rt), mat=mat, nseg=nseg, ex=ex, ref=ref))

    def ceiling_run(s, p, psi, L, r0, seed, depth=0):
        """A root laid along the ceiling, half sunk in it, wandering outward and forking once."""
        ds = .05; n = max(3, int(L / ds)); x, y = p; pts = []
        for i in range(n):
            pts.append((x, y)); psi += ds * .8 * float(s.nz(i * ds * .8 + seed, 2.0 + depth)); x += ds * math.cos(psi); y += ds * math.sin(psi)
            if math.hypot(x - C0[0], y - C0[1]) > 8.2: break
        P = np.array(pts); f = np.linspace(0, 1, len(P)); r = r0 * (1 - .85 * f) + .012
        if s.nat: r = r * (1 + .12 * s.nz(f * 6 + seed, 9.0))
        z = 24.0 - .45 * r; s.tube(np.c_[P, z], r * 1.25, r * .85)
        if depth == 0 and len(P) > 30:
            i = int(len(P) * (.35 + .2 * s.rng.random())); s.ceiling_run(tuple(P[i]), psi + (.6 if seed % 2 else -.6), L * .55, r[i] * .7, seed + 11, 1)
        return P

    def to_ceiling(s, th, rho0, z0, r, seed, L=3.5, spread=0.0):
        """From a root on the column at (th, rho0, z0), bend out on a quarter circle to the ceiling and run across it."""
        Rq = max(.6, 24.0 - .45 * r - z0); b = np.linspace(0, math.pi / 2, 40); rr = rho0 + Rq * (1 - np.cos(b)); zz = z0 + Rq * np.sin(b)
        tt = th + spread * np.sin(b); P = np.c_[C0[0] + rr * np.cos(tt), C0[1] + rr * np.sin(tt), zz]; s.tube(P, np.full(40, r))
        s.ceiling_run((P[-1, 0], P[-1, 1]), float(tt[-1]) + .15 * s.rng.standard_normal() * s.nat, L, r, seed)

    # ---- B1: braided cords of aerial roots
    def b1(s):
        base = np.radians([-40, 0, 40, 140, 180, 220]); upper = np.radians([-30, 30, 90, 150, 210, 270]); tw = math.radians(3.0)
        Z = np.arange(FL, 24.0, .04)
        def thm(g, z):
            return np.where(z < 3.0, base[g], np.where(z < 6.5, base[g] + (upper[g] - base[g]) * sstep((z - 3.0) / 3.5), upper[g] + tw * (z - 6.5))) + .05 * s.nz(z * .25 + 3 * g, g)
        def Rb(z): return np.interp(z, [FL, 3.5, 7.5, 8.7, 12.0, 13.2], [.10, .10, .10, .17, .17, .25])
        s.thm = thm
        for g in range(6):
            n_tie = 0
            for k in range(5):
                zs = [FL, FL, 7.4, 11.9, 11.9][k]; zt = 22.0 + .28 * k + .25 * s.rng.random(); phi0 = k * 2.39996 + g; pitch = 3.3 + .4 * s.rng.standard_normal()
                q = (Z >= zs) & (Z <= zt); z = Z[q]; em = sstep((z - zs) / 1.1) if k >= 2 else np.ones_like(z)
                r = (np.interp(z, [FL, 0, 3, 5, 8, 12, 18, 24], [.30, .22, .16, .14, .12, .095, .085, .08]) if k < 2 else np.interp(z, [8, 12, 18, 24], [.12, .095, .085, .08]) * (.85 if k >= 3 else 1)) * (.45 + .55 * em)
                r = r * (1 + .2 * s.nz(z * 1.6 + 5 * k, g + 30) + .1 * s.nz(z * 5.0 + 2 * k, g + 60))
                ph = phi0 + TAU * z / pitch; rb = Rb(z) * em; tc = thm(g, z); rc = s.rho(tc, z)
                rm = rc + s.gap + .6 * Rb(z) + r; rho = rm + .6 * rb * np.sin(ph); th = tc + rb * np.cos(ph) / rm
                if k < 2:                                                # the prop roots: below 3.8 ft they splay out to plant on the hearth
                    lo = z < 3.8; f = ((3.8 - z[lo]) / (3.8 - FL)) ** 1.6; foot = float(rc[lo][0] if lo.any() else rc[0]) + .55 + .45 * k
                    rho[lo] = rho[lo] + (foot - rho[lo]) * f; th[lo] = th[lo] + (k - .5) * .18 * f; r[lo] = r[lo] * (1 + .5 * f)
                P = np.c_[C0[0] + rho * np.cos(th), C0[1] + rho * np.sin(th), np.maximum(z, FL + r * .6)]
                if k < 2: Pf = P[0] + np.array([math.cos(th[0]), math.sin(th[0]), 0]) * np.linspace(.6, 0, 12)[:, None]; P = np.vstack([Pf[:-1], P]); r = np.r_[np.linspace(.05, r[0], 11), r]
                s.tube(P, r * (1.2 + .15 * s.nz(P[:, 2] * .9, g + 7 * k)), r * .88, nseg=14)
                s.to_ceiling(float(th[-1]), float(rho[-1]), float(z[-1]), float(r[-1]), 50 * g + k, L=2.8 + 2.4 * s.rng.random(), spread=(k - 2) * .12)
            for zt_ in (4.6, 7.6, 10.6, 13.6, 16.6, 19.6):                  # stone ties into the core
                tc = float(thm(g, zt_)); rc = float(s.rho(tc, zt_)); rm = rc + s.gap + .6 * float(Rb(zt_))
                P = np.c_[C0[0] + np.linspace(rc - .05, rm, 6) * math.cos(tc), C0[1] + np.linspace(rc - .05, rm, 6) * math.sin(tc), np.full(6, zt_)]; s.tube(P, np.full(6, .075), nseg=10)
            for zl in (5.5, 9.6, 13.4, 17.4, 21.0): tc = float(thm(g, zl)); s.lights.append((tc, float(s.rho(tc, zl)) + .1, zl))
        s.hanging()

    def hanging(s):
        """The near-touch: three aerial roots drop from the braid and stop a finger's width above the cap rail of the glass round the
        oculus (the bridge's ring), as a banyan's roots reach for the ground."""
        for i, th in enumerate(np.radians([-20.0, 100.0, 220.0])):
            z0 = 20.6 if s.nat else 19.4; r0 = float(s.rho(th, z0)) + s.gap + .12; rt = RAIL["r"]; tip = .02; zt = RAIL["top"] + GAP_TOUCH + tip
            t = np.linspace(0, 1, 140); tt = t[:, None]; drop = 1.7 if s.nat else 1.0
            Pm = (1 - tt) ** 3 * np.array([r0, z0]) + 3 * (1 - tt) ** 2 * tt * np.array([r0 + .75, z0 + .25]) + 3 * (1 - tt) * tt ** 2 * np.array([rt + .03, zt + drop]) + tt ** 3 * np.array([rt, zt])
            r, z = Pm[:, 0], Pm[:, 1]; thp = th + .03 * np.sin(TAU * t * 1.5) * s.nat
            P = np.c_[C0[0] + r * np.cos(thp), C0[1] + r * np.sin(thp), z]; rad = np.interp(t, [0, .2, .75, 1], [.12, .085, .05, tip])
            if s.nat: P[:, :2] += .015 * np.c_[s.nz(t * 8, i), s.nz(t * 8, i + 9)]
            else: P, rad = curl(P, rad, .12)
            s.tube(P, rad, nseg=12)

    # ---- B2: woven ribbons in tiers, bronze rings and beads
    def b2(s):
        A_w, rt = .07, .055; s.rings = []
        tiers = [(3.6, 8.25, 4, 36.0), (8.65, 12.35, 6, 40.0), (12.75, 21.3, 8, 43.0)]
        for ti, (z0, z1, N, al) in enumerate(tiers):
            crown = ti == 2; ta = math.tan(math.radians(al))
            Z = np.arange(z0, (22.3 if crown else z1) + 1e-6, .03); rb = np.array([float(np.mean(s.rho(np.linspace(0, TAU, 32, endpoint=False), z))) for z in Z]) + s.gap + rt + A_w
            T = np.concatenate([[0], np.cumsum(ta * np.diff(Z) / ((rb[1:] + rb[:-1]) / 2))]); path = [(Z, rb, T, None)]
            if crown:                                                    # over the top: a quarter circle out to the ceiling, then spirals across it
                Rq = 24.0 - rt - A_w - Z[-1]; b = np.linspace(0, math.pi / 2, 50)[1:]; rq = rb[-1] + Rq * (1 - np.cos(b)); zq = Z[-1] + Rq * np.sin(b)
                rc = np.arange(rq[-1] + .03, 6.9, .03); zc = np.full_like(rc, 24.0 - rt - A_w)
                rr = np.concatenate([rb, rq, rc]); zz = np.concatenate([Z, zq, zc]); seg = np.hypot(np.diff(rr), np.diff(zz))
                T = np.concatenate([[0], np.cumsum(ta * seg / ((rr[1:] + rr[:-1]) / 2))])
                beta = np.concatenate([np.zeros(len(Z)), b, np.full(len(rc), math.pi / 2)]); path = [(zz, rr, T, beta)]
            zz, rr, T, beta = path[0]
            for i in range(N):
                for fam in (1, -1):
                    th = TAU * i / N + (math.pi / N if ti % 2 else 0) + fam * T
                    rcore = np.array([float(s.rho(t_, z_)) for t_, z_ in zip(th[::10], zz[::10])]); rcore = np.interp(np.arange(len(th)), np.arange(len(th))[::10], rcore)
                    rho = rcore + s.gap + rt + A_w
                    if crown: k_ = sstep((zz - 21.3) / 1.0); rho = rho * (1 - k_) + rr * k_
                    wv = fam * A_w * np.cos(N * T)
                    if beta is None: nrm = np.c_[np.cos(th), np.sin(th), np.zeros_like(th)]
                    else: nrm = np.c_[np.cos(beta)[:, None] * np.c_[np.cos(th), np.sin(th)], -np.sin(beta)]
                    P = np.c_[C0[0] + rho * np.cos(th), C0[1] + rho * np.sin(th), zz] + nrm * wv[:, None]
                    sp = TAU * np.maximum(rho, 1.0) * math.cos(math.radians(al)) / N; W = np.minimum(.56 * sp, .36) / 2
                    if crown: W = np.where(rho > 3.0, W * (1 - .85 * sstep((rho - 4.6) / 2.2)), W)
                    end = sstep((zz - z0) / .12) * (sstep((z1 - zz) / .12) if not crown else 1.0); W = W * (.25 + .75 * end)
                    if crown: W = W * np.where(rho > 6.5, sstep((6.9 - rho) / .4), 1.0) + .004
                    s.tube(P, W, np.full(len(P), rt), nseg=16, ex=3.4, ref=nrm)
                    s.tube(P + nrm * (rt * .92), np.full(len(P), .02), nseg=8, mat="bronze", ref=nrm)        # the bronze bead down the middle
        for zr in (3.42, 8.45, 12.55):                                    # bronze rings that start and stop the tiers
            th = np.linspace(0, TAU, 241)[:-1]; rc = np.array([float(s.rho(t_, zr)) for t_ in th]) + s.gap + rt + A_w
            P = np.c_[C0[0] + rc * np.cos(th), C0[1] + rc * np.sin(th), np.full_like(th, zr)]
            s.tubes.append(dict(P=P, rw=np.full(len(P), .11), rt=np.full(len(P), .09), mat="bronze", nseg=12, ex=3.0, closed=True, ref=np.c_[np.cos(th), np.sin(th), np.zeros_like(th)]))
            for q in range(8):                                            # the ring's ties into the core
                t_ = TAU * q / 8 + .2; r0 = float(s.rho(t_, zr)) - .05; P = np.c_[C0[0] + np.linspace(r0, rc[0], 5) * math.cos(t_), C0[1] + np.linspace(r0, rc[0], 5) * math.sin(t_), np.full(5, zr)]
                s.tube(P, np.full(5, .06), mat="bronze", nseg=8)
        for zl in (5.9, 10.5, 14.6, 18.2, 21.4):
            for q in range(8): t_ = TAU * (q + .5) / 8 + .4 * zl; s.lights.append((t_, float(s.rho(t_, zl)) + .1, zl))
        s.hanging()

    def build(s):
        s.b1() if s.nat else s.b2(); return s


def build(vid):
    v = variant(vid); return (A(v) if v["concept"] == "A" else B(v)).build()
