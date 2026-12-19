"""Round 5 forms in pure numpy: one material (oiled soapstone) in coursed blocks, three surface textures. Feet; x east, y north, z up.

Round 3's loft stays (a 5.0 x 3.4 ft soft rectangle round the firebox, a flare into a 3.0 ft rounded square), but the column does not taper, so
every shaft course is the same block, and it ends at z 22.25 in a soapstone collar: a trumpet cove that rounds the square into a circle,
a flat soffit out to r 2.65 ft and a small nose up to the 24 ft ceiling. Courses are 1 ft (joints at FL + k), four blocks a course; the head joints
alternate between the faces and the corners course by course (s = k/4, then 1/8 + k/4, where s is the fraction of the way round the
section from its local +x axis), so no joint runs through two courses. The collar is eight segments (joints at s = k/8).

  S1 twisting flutes: 24 shallow flutes (0.6 in, a circular segment with crisp arrises), one profile; the whole section twists 7 degrees a foot from the flare up (about 110 degrees in all), so the column
     reads as a gently twisted trunk, and every shaft block is the same twisted block. The flutes stop round below 4.25 ft and open out
     across the cove.
  S2 root relief: roots 1.3 in proud with rounded flanks (no undercuts). The shaft is three block patterns on two block outlines (six
     shapes), placed upright or inverted. Eight roots cross every bed joint at the same eight points (s = 1/16 + k/8) with vertical
     tangents, so any pattern joins any other. Below the shaft the roots keep their points: the four on the end faces run down the flare
     to the pit floor and flare there, the four beside the doors taper out above the hand zone. At the top each root climbs the cove and
     forks across the collar. The field is oiled, the roots honed, so they read paler.
  S3 tooled field: each block has a 1 in smooth drafted margin and a claw-tooled, shallow-dished field; polished smooth bands at hand
     height (the pit to 4.25 ft), at the landing (13.25 to 17.25 ft) and on the whole collar.
"""
import math
import numpy as np

try:
    from concepts.heater3 import form as FM
    from concepts.heater4.forms import Skin, polar, sstep, TAU, FL, C0, FB
except ImportError:                                                         # inside Blender (heater3, heater4 on sys.path)
    import form as FM
    from forms import Skin, polar, sstep, TAU, FL, C0, FB

FORM = dict(FM.variant(1)); FORM.update(at=FORM["ac"], nt=FORM["nc"], top=22.25, cap=None)
COURSE = 1.0; ZT = 22.25; JOINTS = FL + COURSE * np.arange(1, int(round((ZT - FL) / COURSE)) + 1)   # -0.75 .. 22.25
COLLAR = dict(rise=1.2, out=.75, R=2.65, nose=.15); Z_SOF = ZT + COLLAR["rise"]                      # a trumpet cove, a soffit at 23.85, a small nose to 24.0
Z_SHAFT = 10.25                                                             # first course above the flare (zc 10)
RHO_SOAP, RHO_SAND = 2950.0, 2350.0; FT3 = .0283168
VARIANTS = {
    "S1": dict(name="S1_twisting_flutes", twist=7.0, seed=1, title="Soapstone, twisting flutes",
               note="24 flutes 0.6 in deep, one profile, on a column that twists 7 degrees a foot; one twisted block shape (two with the joint stagger) for the whole shaft"),
    "S2": dict(name="S2_root_relief", twist=0.0, seed=4, title="Soapstone, repeating root relief",
               note="three 3-axis root patterns on two block outlines, joined at eight fixed points on every bed joint; four roots run to the floor on the end faces, forks on the collar; field oiled, roots honed"),
    "S3": dict(name="S3_tooled_field", twist=0.0, seed=9, title="Soapstone, tooled field and polished bands",
               note="claw-tooled, drafted-margin blocks; polished bands at hand height, at the landing and on the collar"),
}


def variant(vid): v = dict(VARIANTS[vid]); v["id"] = vid; return v


def twist(v, z):
    """Section rotation (deg): none below the flare, easing in over it, then a steady rate."""
    r = v["twist"]; z0, L = FORM["zr"], FORM["zc"] - FORM["zr"]; x = np.clip((np.asarray(z, float) - z0) / L, 0, 1)
    return r * np.where(x < 1, L * (x ** 3 - x ** 4 / 2), L / 2 + (np.asarray(z, float) - FORM["zc"]))


def area_se(a, b, n): return 4 * a * b * math.gamma(1 + 1 / n) ** 2 / math.gamma(1 + 2 / n)


# ---------------------------------------------------------------- the skin
def rows(v):
    """(z, rho(theta), kind) rows: kind 1 the column, 2 the cove, 3 the soffit, 4 the bullnose. Also each row's (a, b, n, phi) and joint flag."""
    zs = np.arange(FL + .004, ZT - .01, .03); zs = zs[np.min(np.abs(zs[:, None] - JOINTS[None, :]), 1) > .02]
    zs = np.sort(np.concatenate([zs, JOINTS[:-1] - .008, JOINTS[:-1], JOINTS[:-1] + .008, [ZT - .008, ZT]]))
    out, meta = [], []
    for z in zs:
        a, b, n, _ = FM.section(FORM, float(z)); ph = math.radians(float(twist(v, z)))
        out.append((float(z), (lambda th, a=a, b=b, n=n, ph=ph: polar(a, b, n, th, ph)), 1)); meta.append((a, b, n, ph, bool(np.isclose(JOINTS, z).any())))
    c = COLLAR; ac, nc = FORM["ac"], FORM["nc"]; ph = math.radians(float(twist(v, ZT)))
    for t in np.linspace(0, 1, 56)[1:]:
        nt = nc + (2.0 - nc) * sstep(t); ra = c["out"] * (1 - math.cos(math.pi * t / 2)); z = ZT + c["rise"] * math.sin(math.pi * t / 2)
        out.append((z, (lambda th, nt=nt, ra=ra: polar(ac, ac, nt, th, ph) + ra), 2)); meta.append((ac, ac, nt, ph, False))
    r0 = ac + c["out"]
    for q in np.linspace(0, 1, 30)[1:]: out.append((Z_SOF, (lambda th, q=q: np.full_like(th, r0 + (c["R"] - r0) * q)), 3)); meta.append((0, 0, 2, ph, False))
    for t in np.linspace(0, 1, 16)[1:]:
        out.append((Z_SOF + c["nose"] * (1 - math.cos(math.pi * t / 2)), (lambda th, t=t: np.full_like(th, c["R"] + c["nose"] * math.sin(math.pi * t / 2))), 4)); meta.append((0, 0, 2, ph, False))
    return out, meta


def arc_frac(sk, meta):
    """S[i, j]: the fraction of the way round row i at column j, from the section's own +x axis (so it twists with the section); P[i] the perimeter."""
    rho = sk.rho; d = np.hypot(rho * sk.dth, np.roll(rho, -1, 1) - rho); S = np.concatenate([np.zeros((len(rho), 1)), np.cumsum(d, 1)[:, :-1]], 1); P = d.sum(1)
    ph = np.array([m[3] for m in meta]) % TAU; s0 = np.array([np.interp(p, sk.th, S[i]) for i, p in enumerate(ph)])
    return ((S - s0[:, None]) / P[:, None]) % 1.0, P


def fd(x): return (np.asarray(x) + .5) % 1.0 - .5                          # signed fraction difference


class Hearth:
    def __init__(s, vid, nth=1152):
        s.v = variant(vid); s.rng = np.random.default_rng(s.v["seed"]); R, s.meta = rows(s.v); s.sk = Skin(R, nth); sk = s.sk
        s.S, s.P = arc_frac(sk, s.meta); s.kind = sk.kind; s.Z = sk.z; s.col = s.kind == 1
        s.jt = np.zeros_like(sk.rho); s.cav = np.zeros_like(sk.rho); s.pol = np.zeros_like(sk.rho); s.cut = np.zeros(sk.rho.shape, bool)
        s.m_of_z = lambda z: np.interp(z, sk.z[s.col], sk.m[s.col])

    # joints: the bed joints are rows of their own (a fine V), the head joints the nearest column to each split
    def splits(s, i):
        z = s.Z[i]
        if s.kind[i] >= 2: return np.arange(8) / 8
        k = int(np.searchsorted(JOINTS, z + 1e-6)); face = (k % 2 == 0) and z > 2.25
        return np.arange(4) / 4 + (0.0 if face else .125)

    def joints(s):
        sk = s.sk; dep = .012
        for i in range(len(sk.z)):
            if s.meta[i][4] or (s.kind[i] == 1 and abs(s.Z[i] - ZT) < 1e-6): sk.extra[i] -= dep; s.jt[i] = 1
            for sp in s.splits(i):
                j = int(np.argmin(np.abs(fd(s.S[i] - sp)))); sk.extra[i, j] -= dep; s.jt[i, j] = 1

    # the fire doors: an opening, and a soft raised frame round it (all three)
    def doors(s):
        sk = s.sk; P = sk.P(); X, Y, Z = P[..., 0] - C0[0], P[..., 1] - C0[1], P[..., 2]; zb, zt = FB["zf"] + FB["dz"], FB["zf"] + FB["dz"] + FB["door"][1]; hw = FB["door"][0] / 2
        face = (np.abs(Y) > FORM["b0"] - .3) & s.col[:, None]
        s.cut = face & (np.abs(X) < hw) & (Z > zb) & (Z < zt)
        e = np.maximum(np.abs(X) - hw, np.maximum(zb - Z, Z - zt)); fr = np.where(face & (e >= 0) & (e < .22), np.cos(np.pi / 2 * np.clip(np.abs(e - .11) / .11, 0, 1)) ** 1.5, 0)
        sk.extra += .035 * fr

    # ------------------------------------------------ S1
    def flutes(s, N=24, D=.05):
        sk = s.sk; u = fd(s.S * N - .5) / N                                  # fraction offset from the nearest flute centre
        ds = np.abs(u) * s.P[:, None]; w = .78 * s.P[:, None] / N / 2
        z0 = 4.25 + .3; dz = np.maximum(0, z0 - s.Z)[:, None]; d = np.hypot(ds, dz)          # stopped flutes: a rounded end at the bottom
        mc = sk.m[s.kind == 2]; fade = np.where(s.kind == 1, 1.0, np.where(s.kind == 2, 1 - sstep((sk.m - mc[0]) / (mc[-1] - mc[0]) * 1.25), 0.0))
        Rc = (w * w + D * D) / (2 * D); x = np.minimum(d, w)                  # a classical flute: a circular segment, meeting the fillet at a crisp arris
        h = -(np.sqrt(Rc * Rc - x * x) - (Rc - D)) * fade[:, None] * (s.Z >= 4.25)[:, None]
        sk.h += h; s.cav = np.clip(-h / D, 0, 1) ** 2                         # oil and dust settle in the flute bottoms and darken them a little

    # ------------------------------------------------ S2
    def ridge(s, sc, mc, w, H, p=1.15):
        """A root along a polyline in (s fraction, m), metric widths: a rounded cord H cos(pi d / 2w)^p, merged by max."""
        sk = s.sk
        for k in range(len(sc) - 1):
            s0, m0, s1, m1 = sc[k], mc[k], sc[k + 1], mc[k + 1]; wm = max(w[k], w[k + 1]); i0, i1 = np.searchsorted(sk.m, min(m0, m1) - wm), np.searchsorted(sk.m, max(m0, m1) + wm, "right")
            if i1 <= i0: continue
            Pr = s.P[i0:i1, None]; ax = fd(s.S[i0:i1] - s0) * Pr; ay = sk.m[i0:i1, None] - m0; bx = float(fd(s1 - s0)) * Pr; by = m1 - m0
            t = np.clip((ax * bx + ay * by) / (bx * bx + by * by + 1e-12), 0, 1); d = np.hypot(ax - t * bx, ay - t * by); ww = w[k] + (w[k + 1] - w[k]) * t
            val = (H[k] + (H[k + 1] - H[k]) * t) * np.cos(np.pi / 2 * np.clip(d / ww, 0, 1)) ** p; sk.h[i0:i1] = np.maximum(sk.h[i0:i1], val)

    W0, H0 = .17, .11

    def pattern(s, kind, s_a, z0, inv, n=33):
        """One shaft block: span starting at s_a (a quarter round), course from z0. Roots enter and leave at u = 1/4, 3/4 with vertical tangents."""
        v = np.linspace(0, 1, n); vv = 1 - v if inv else v; b = np.sin(np.pi * v) ** 2; sw = 1 + .14 * np.sin(np.pi * v)
        if kind == 0: U = [.25 - .085 * b * (1 - .5 * vv), .75 - .085 * b * (1 - .5 * vv)]
        elif kind == 1: U = [.25 + .5 * sstep(v), .75 - .5 * sstep(v)]
        else: U = [.25 + .19 * b, .75 - .19 * b]
        z = z0 + v * COURSE; m = s.m_of_z(z)
        for u in U: s.ridge(s_a + u * .25, m, s.W0 * sw, s.H0 * (1 + .1 * np.sin(np.pi * v)))
        if kind != 1:                                                         # a rootlet off one root, dying out inside the block (P0 to the left, P2 to the right)
            t = np.linspace(0, 1, 18); v0, v1 = (.3, .78) if not inv else (.7, .22); r, ue = (0, .07) if kind == 0 else (1, .93); ua = U[r][int(v0 * (n - 1))]
            uu = ua + (ue - ua) * np.sin(np.pi / 2 * t); zz = z0 + (v0 + (v1 - v0) * t) * COURSE
            s.ridge(s_a + uu * .25, s.m_of_z(zz), .11 * (1 - .75 * t) + .012, .075 * (1 - t) + .002)
        return kind

    def s_corner(s, z, c):
        a, b, n, _ = FM.section(FORM, float(z)); th = math.atan2(b, a); th = [th, math.pi - th, math.pi + th, TAU - th][c]
        th_g = np.linspace(0, TAU, 2049); r = polar(a, b, n, th_g); d = np.hypot(r[:-1] * (th_g[1] - th_g[0]), np.diff(r)); S = np.concatenate([[0], np.cumsum(d)])
        return float(np.interp(th, th_g, S) / S[-1])

    def roots(s):
        s.layout = []
        for k in range(int(round((ZT - Z_SHAFT) / COURSE))):                  # the shaft: four blocks a course, head joints alternating
            z0 = Z_SHAFT + k * COURSE; face = int(np.searchsorted(JOINTS, z0 + .5)) % 2 == 0; row = []
            for j in range(4):
                kind = int(s.rng.integers(3)); inv = bool(s.rng.random() < .5); s.pattern(kind, (j / 4 + (0 if face else .125)) % 1, z0, inv); row.append(f"P{kind}{'i' if inv else ''}")
            s.layout.append(row)
        for p in range(8):                                                   # below the shaft each root keeps its port: the four on the end faces (E, W)
            sp = 1 / 16 + p / 8; ends = p in (0, 3, 4, 7)                    # run down to the pit floor and flare there; the four by the doors taper out
            z_end = FL - .05 if ends else 4.6 + .5 * s.rng.random(); zz = np.linspace(Z_SHAFT, z_end, 140); mm = s.m_of_z(np.maximum(zz, FL + .004))
            su = sp + .012 * np.sin(np.pi * (Z_SHAFT - zz) / (Z_SHAFT - z_end)) * (1 if p % 2 else -1)
            if ends: w = s.W0 + .04 * sstep((Z_SHAFT - zz) / 6) + .13 * sstep((FL + 1.4 - zz) / 1.4); H = s.H0 + .02 * sstep((Z_SHAFT - zz) / 6)
            else: f = sstep((zz - z_end) / 2.2); w = s.W0 * (.35 + .65 * f); H = s.H0 * f + .002
            s.ridge(su, mm, w, H)
        sk = s.sk; mc = sk.m[s.kind == 2]; ms = sk.m[s.kind == 3]; m_end = ms[0] + .62 * (ms[-1] - ms[0])   # the collar: up the cove, forking across the soffit
        for p in range(8):
            sp = 1 / 16 + p / 8; m1 = np.linspace(sk.m[s.col][-1] - .05, mc[-1], 30); s.ridge(np.full(30, sp), m1, np.full(30, s.W0), np.full(30, s.H0))
            for sg in (-1, 1):
                t = np.linspace(0, 1, 30); m2 = mc[-1] + (m_end - mc[-1]) * t; s.ridge(sp + sg * .022 * sstep(t * 1.4), m2, s.W0 * (1 - .7 * t) + .02, s.H0 * (1 - t) + .002)

    # ------------------------------------------------ S3
    def tooled(s):
        sk = s.sk; Z = s.Z[:, None]; band = (Z < 4.25) | ((Z >= 13.25) & (Z < 17.25)) | (s.kind >= 2)[:, None]
        jb = np.min(np.abs(s.Z[:, None] - np.concatenate([JOINTS, [FL]])[None, :]), 1)[:, None]
        jh = np.stack([np.abs(fd(s.S[i][None, :] - s.splits(i)[:, None])).min(0) * s.P[i] for i in range(len(s.Z))])
        margin = np.minimum(np.broadcast_to(jb, jh.shape), jh); fm = sstep((margin - .085) / .018) * (~band)
        Nc, ch = 80, .16; u = s.S * Nc; vv = sk.m[:, None] / ch + 0 * u; iu, iv = np.floor(u), np.floor(vv); d1 = np.full(u.shape, 9.0)   # Worley cells: one dish per cell
        hsh = lambda a, b, k: (np.sin(a * 127.1 + b * 311.7 + k * 74.7 + s.v["seed"]) * 43758.5453) % 1.0
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                cu, cv = (iu + di) % Nc, iv + dj; px, py = cu + .15 + .7 * hsh(cu, cv, 1), cv + .15 + .7 * hsh(cu, cv, 2)
                d1 = np.minimum(d1, np.hypot(fd((u - px) / Nc) * s.P[:, None], (vv - py) * ch))
        dish = .016 * np.clip(1 - (d1 / .13) ** 2, 0, 1); sk.h += -fm * (.008 + dish)
        s.pol = np.where(band, 1.0, (1 - fm) * .55)

    # ------------------------------------------------ checks and quantities
    def tool_angle(s):
        """The largest angle between the finished surface's normal and its block's machining axis (horizontal, through the block's centre;
        for the collar, 45 degrees down and out): under 90 means a 3-axis ball-nose cut from one side, no undercut."""
        sk = s.sk; P, n0 = sk.normals(); Vd = P + n0 * (sk.h + sk.extra)[..., None]
        dt = np.roll(Vd, -1, 1) - np.roll(Vd, 1, 1); dm = np.empty_like(Vd); dm[1:-1] = Vd[2:] - Vd[:-2]; dm[0] = Vd[1] - Vd[0]; dm[-1] = Vd[-1] - Vd[-2]
        n = np.cross(dt, dm); n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-12; out = {}
        ok = (s.jt == 0) & (np.roll(s.jt, 1, 1) == 0) & (np.roll(s.jt, -1, 1) == 0) & ~s.cut
        ok[1:] &= s.jt[:-1] == 0; ok[:-1] &= s.jt[1:] == 0
        for zone, sel in (("base_flare", s.col & (s.Z < Z_SHAFT)), ("shaft", s.col & (s.Z >= Z_SHAFT)), ("collar", s.kind >= 2)):
            worst = 0.0
            for i in np.flatnonzero(sel):
                sp = s.splits(i); c = (sp + (sp[1] - sp[0]) / 2) % 1; jc = np.argmin(np.abs(fd(s.S[i][None, :] - c[:, None])), 1)
                blk = np.argmin(np.abs(fd(s.S[i][:, None] - c[None, :])), 1); th = sk.th[jc][blk]
                ax = np.stack([np.cos(th), np.sin(th), np.zeros_like(th)], -1)
                if s.kind[i] >= 2: ax = (ax - np.array([0, 0, 1.0])) / math.sqrt(2)
                ang = np.degrees(np.arccos(np.clip((n[i] * ax).sum(-1), -1, 1)))[ok[i]]
                worst = max(worst, float(ang.max()) if len(ang) else 0.0)
            out[zone] = round(worst, 1)
        return out

    def quantities(s):
        sk = s.sk; rel = sk.relief_ft3(); col = s.col
        z5 = sk.z[col]; A5 = np.array([area_se(m[0], m[1], m[2]) for m, c in zip(s.meta, col) if c]); V5_col = float(np.trapezoid(A5, z5))
        r3 = FM.variant(1); z3 = np.linspace(FL, 24.0, 600); V3_col = float(np.trapezoid([area_se(*FM.section(r3, float(z))[:3]) for z in z3], z3))
        prof = [(sk.R[i], sk.z[i]) for i in range(len(sk.z)) if s.kind[i] >= 2]; r = np.array([p[0] for p in prof]); zc = np.array([p[1] for p in prof])
        r_col = math.sqrt(A5[-1] / math.pi); r = np.concatenate([[r_col], r]); zc = np.concatenate([[ZT], zc])
        V_collar = float(np.trapezoid(2 * np.pi * r * (24.0 - zc), r))
        dV = (V5_col - V3_col) + V_collar + rel; base_t = 11.8; V3 = base_t * 1000 / RHO_SAND / FT3
        mass_t = (V3 + dV) * FT3 * RHO_SOAP / 1000
        return dict(column_ft3_r5=round(V5_col, 1), column_ft3_r3=round(V3_col, 1), collar_ft3=round(V_collar, 1), collar_segment_kg=round(V_collar / 8 * FT3 * RHO_SOAP),
                    relief_ft3=round(rel, 2), hearth_and_column_t=round(mass_t, 1), change_vs_r3_t=round(mass_t - base_t, 1))

    def build(s):
        s.joints(); s.doors(); vid = s.v["id"]
        if vid == "S1": s.flutes()
        elif vid == "S2": s.roots(); s.cav = 1 - sstep(s.sk.h / .045)          # the field oiled dark, the roots left honed (paler): two-tone by finish alone
        else: s.tooled()
        return s


def build(vid): return Hearth(vid).build()


if __name__ == "__main__":
    import sys, json, time
    for vid in sys.argv[1:] or list(VARIANTS):
        t0 = time.time(); h = build(vid); q = h.quantities(); q["tool_angle_deg"] = h.tool_angle(); q["verts"] = int(h.sk.rho.size)
        if vid == "S2": q["layout"] = [" ".join(r) for r in h.layout]
        print(vid, round(time.time() - t0, 1), "s", json.dumps(q))
