"""python trees.py [species ...]   Tree skeletons, then LOD0-2 GLBs (slots bark + leaf/needle). Metres, z up here, origin at trunk base.
Broadleaves: recursive limbs reaching for a lumpy crown envelope, one modelled twig per leaf card. Conifers: whorls with species habit."""
import json, sys, zlib
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from scipy.ndimage import gaussian_filter, map_coordinates
from world import OUT
from glb import Mesh, write

CARDS = json.load(open(OUT / "_build/cards.json")); nrm = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
BARK_V = dict(sugarmaple=1.0, redmaple=.9, paperbirch=1.0, redoak=1.0, whitepine=1.1, hemlock=.9, whitespruce=.8); TWIG_R = dict(paperbirch=.02)


class Tree:
    def __init__(s, sp, H, seed): s.sp, s.H, s.rng = sp, H, np.random.default_rng(seed); s.br = []; s.cp, s.cd, s.cn, s.cs, s.tw = [], [], [], [], []
    def branch(s, P, r, lv=1): s.br.append((np.asarray(P, float), np.asarray(r, float), lv))
    def card(s, p, d, n, size=1., twig=None): s.cp.append(p); s.cd.append(d); s.cn.append(n); s.cs.append(size); s.tw.append(twig)


def bend(p, d, L, n, rng, up=0., wob=.06, att=None):
    """Branch polyline whose direction drifts by `up` (total) toward vertical."""
    P = [np.asarray(p, float)]; d = nrm(np.asarray(d, float)); w = rng.normal(0, wob, 3)
    for k in range(n): P.append(P[-1] + d * L / n); u = up(k / n) if callable(up) else up; d = nrm(d + np.array([0, 0, u / n]) + w / n + rng.normal(0, wob, 3) / n ** .5 * .8)
    return np.array(P)


# ------------------------------------------------------------ broadleaves
class Crown:
    """Lumpy envelope of revolution round a leaning axis. reach(p, d): distance from p along d to the edge."""
    def __init__(s, rng, zb, H, R, prof, axis=((0, 0), (0, 0)), lump=.2): s.zb, s.H, s.R, s.prof, s.ax, s.k = zb, H, R, prof, np.array(axis, float), lump; s.ph = rng.uniform(0, 6.28, (7, 2)); s.am = rng.uniform(.5, 1., 7) / 3.2
    def c(s, z): h = np.clip(np.asarray(z) / s.H, 0, 1)[..., None]; return s.ax[0] * (1 - h) + s.ax[1] * h
    def rad(s, z, az): h = (z - s.zb) / (s.H - s.zb); l = sum(m * np.sin((1 + i % 4) * az + p + (2 + 1.7 * i) * h * 3 + q) for i, (m, (p, q)) in enumerate(zip(s.am, s.ph))); return np.where((h > -.12) & (h < 1), s.R * s.prof(np.clip(h, .02, 1)) * (1 + s.k * l), 0)
    def reach(s, p, d, mx=12.): t = np.arange(.1, mx, .1); q = p + d * t[:, None]; o = q[:, :2] - s.c(q[:, 2]); bad = np.hypot(*o.T) > s.rad(q[:, 2], np.arctan2(o[:, 1], o[:, 0])); return t[np.argmax(bad)] if bad.any() else mx


def limbs(t, C, P, r, cr, lv, a0, gap, ang, up, ratio, wob, opp, deep=2, cap=99.):
    """Side limbs along parent P (radii r), each reaching for the crown edge, then the same again one level down."""
    rng = t.rng; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; tot = L[-1]; T = nrm(np.gradient(P, axis=0)); s = a0; az = rng.uniform(0, 6.28); at = lambda q, A: np.array([np.interp(q, L, A[:, k]) for k in range(3)])
    while s < tot - .25:
        f = s / tot; p, d = at(s, P), nrm(at(s, T)); X = nrm(np.cross(d, [.12, .3, 1.] if abs(d[2]) < .95 else [1., .2, 0])); Y = np.cross(d, X); rp = np.interp(s, L, r)
        for o in ((0, np.pi) if opp and lv > 1 else (0,)):
            an = np.radians(rng.normal(ang[0] + (ang[1] - ang[0]) * f, 8)); ph = az + o + rng.normal(0, .25) if lv == 1 else (0 if (o or rng.random() < .5) else np.pi) + o + rng.normal(0, .65); e = nrm(d * np.cos(an) + (X * np.cos(ph) + Y * np.sin(ph)) * np.sin(an)); R = cr.reach(p, nrm(e + [0, 0, up * .35])); l = min(R * rng.uniform(.82, 1.08), ((tot - s) * ratio + .45) * rng.uniform(.75, 1.2) if lv > 1 else (cap * (tot - s) + .7) * rng.uniform(.75, 1.2))
            if l < .35: continue
            Q = bend(p, e, l, max(3, int(l / (.42 if lv == 1 else .5))), rng, lambda q: up * (.4 + 1.2 * q), wob); r0 = min(rp * .72, (.0125 if lv == 1 else .0095) * l ** 1.12 + .005); rr = r0 * (1 - .82 * np.linspace(0, 1, len(Q)) ** .9) + .001; C.append((Q, rr, r0)); t.branch(Q, rr, lv)
            if lv < deep: limbs(t, C, Q, rr, cr, lv + 1, l * .16 + .1, gap[1:] or gap, (54, 40), up * .55, .62, wob * 1.15, opp, deep)
        az += 2.4 + rng.normal(0, .3); s += gap[0] * rng.uniform(.65, 1.35) * (1 - .35 * f)


def broad(t, stems, n_cards, opp=False, twig=(.30, .55), ang=48, droop=0., flat=.55, size=1.2):
    """stems: dicts(T trunk polyline, rb, cr Crown, gap, la limb angles, up, wob, lead, deep). Wood first, then one twig and one leaf card per site."""
    rng = t.rng; g = 1.
    while True:                                                           # open the branch spacing until all wood fits the LOD0 budget
        C = []; t.br = []
        for j, s in enumerate(stems):
            P = s["T"] if not s.get("lead") else np.concatenate([s["T"], s["T"][-1:] + [0, 0, .3]]); h = np.linspace(0, 1, len(P)); r = s["rb"] * ((1 - .9 * h ** 1.1) if not s.get("lead") else (1 - .14 * h)); t.branch(P, r, 0 if j == 0 else .5); cc = [(P, r, r[0])]; kw = dict(gap=tuple(g * q for q in s.get("gap", (.62, .42))), ang=s.get("la", (66, 34)), up=s.get("up", .5), ratio=.6, wob=s.get("wob", .2), opp=opp, deep=s.get("deep", 2)); L = np.linalg.norm(np.diff(P, axis=0), axis=1).sum()
            if s.get("lead"):                                                # trunk divides into spreading leaders
                n = s["lead"]; a = rng.uniform(0, 6.28)
                for k in range(n): an = np.radians(rng.uniform(20, 46) if k else 8); e = np.array([np.cos(a + k * 6.283 / n) * np.sin(an), np.sin(a + k * 6.283 / n) * np.sin(an), np.cos(an)]); p = P[-2 - (k % 2)] if k else P[-2]; l = s["cr"].reach(p, e) * rng.uniform(.9, 1.); Q = bend(p, e, l, int(l / .4), rng, s.get("lup", .15), kw["wob"] * .8); rr = r[-1] * (.74 if k == 0 else rng.uniform(.46, .62)) * (1 - .9 * np.linspace(0, 1, len(Q)) ** 1.1) + .002; t.branch(Q, rr, .5); cc.append((Q, rr, rr[0])); limbs(t, cc, Q, rr, s["cr"], 1, l * .14, cap=.5, **kw)
                limbs(t, cc, P, r, s["cr"], 1, max(L * .72, s["cr"].zb), **kw)
            else: limbs(t, cc, P, r, s["cr"], 1, max(s["cr"].zb, .3), **kw)
            C.append(cc)
        cost = sum(2 * k * (len(i) - 2) + k for P, r, _ in t.br for k, i in [(12 if r[0] > .09 else 5 if r[0] > .055 else 4 if r[0] > .03 else 3, rdp(P, np.maximum(r * .5, .028)))])
        if cost < 12000 - 5 * n_cards - 250: break
        g *= 1.09
    step = 1.
    while True:
        cand = twigs(t, C, step, opp, ang)
        if len(cand) >= n_cards * 1.05 or step < .3: break
        step *= max(.6, min(.9, len(cand) / n_cards))
    tip = [c for c in cand if c[2] == 0]; rest = [c for c in cand if c[2] > 0]; rng.shuffle(tip); rng.shuffle(rest); sel = (tip + rest)[:n_cards]; ax = np.array([0, 0, t.H * .45])
    for p, d, r in sel:
        d = nrm(d + [0, 0, .28 - droop] + rng.normal(0, .12, 3)); L = rng.uniform(*twig); tw = bend(p, d, L, 2, rng, -droop, .12); o = nrm(nrm((p - ax) * [1, 1, .7]) * .5 + [0, 0, flat] + rng.normal(0, .42, 3)); t.card(p + d * L * .05, nrm(tw[-1] - p), o, rng.uniform(.86, 1.16) * size, tw)


def twigs(t, C, step, opp, ang):
    """Candidate twig positions (point, direction, parent radius) along all thin wood."""
    rng = t.rng; cand = []
    for c in C:
        for P, r, r0 in c:
            L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; T = nrm(np.gradient(P, axis=0)); az = rng.uniform(0, 6.28); a = rng.uniform(.05, .2)
            while a < L[-1]:
                i = min(np.searchsorted(L, a), len(P) - 1)
                if r[i] < .03 and a > L[-1] * .12:
                    X1 = nrm(np.cross(T[i], [.1, .2, 1.])); X2 = np.cross(T[i], X1); p = np.array([np.interp(a, L, P[:, k]) for k in range(3)]); az += 1.57 if opp else 2.4
                    for q in ((0, np.pi) if opp else (0,)): an = np.radians(rng.normal(ang, 9)); d = T[i] * np.cos(an) + (X1 * np.cos(az + q) + X2 * np.sin(az + q)) * np.sin(an); cand.append((p, d, r[i]))
                a += rng.uniform(.16, .30) * (1.6 if opp else 1.) * step
            cand.append((P[-1], T[-1], 0.)); cand.append((P[-2], nrm(T[-1] + rng.normal(0, .5, 3)), 0.))
    return cand


# ------------------------------------------------------------ conifers
def trunk_line(t, n=26, wob=.012, lean=(0, 0), top_bend=0.):
    z = np.linspace(0, t.H, n); w = np.cumsum(t.rng.normal(0, wob, (n, 2)), 0) * t.H / 18; w -= w[0]; h = z / t.H; x = w[:, 0] + lean[0] * h ** 1.6 * t.H; y = w[:, 1] + lean[1] * h ** 1.6 * t.H; k = np.clip((h - .93) / .07, 0, 1) ** 2 * top_bend; return np.c_[x + k, y + .3 * k, z - .35 * k]


def on(P, z): return np.array([np.interp(z, P[:, 2], P[:, 0]), np.interp(z, P[:, 2], P[:, 1]), z])


def pine(t, zb, R, rb, prof, gap=.72, per=(3, 6), skew=0., asc=(.75, .05), dead=10, dens=1.15, lean=(0, 0), bare=.22, size=1.22):
    rng = t.rng; P = trunk_line(t, 30, .014, lean); h = P[:, 2] / t.H; t.branch(P, rb * (1 - h) ** .82 + .012, 0); z = zb
    while z < t.H - .25:
        u = (z - zb) / (t.H - zb); n = rng.integers(*per); a0 = rng.uniform(0, 6.28); amp = rng.uniform(.72, 1.15)
        for k in range(n):
            az = a0 + k * 6.283 / n + rng.normal(0, .22); L = R * prof(u) * min(1, (1 - u) / .16 + .18) * amp * rng.choice([1.15, 1., .85, .6], p=[.2, .4, .25, .15]) * (1 + skew * np.cos(az)) + .25
            if L < .3: continue
            up = asc[0] * u ** 1.3 + asc[1] * (1 - u) + rng.normal(0, .07); p = on(P, z + rng.normal(0, .05)); Q = bend(p, (np.cos(az), np.sin(az), up), L, max(4, int(L / .45)), rng, lambda s: .55 * s ** 1.5, .10); rr = min(.011 * L ** 1.15 + .008, .5 * rb); t.branch(Q, np.linspace(rr, .006, len(Q)), 1); s = L * bare + .1; sd = rng.choice((-1, 1))
            def plume(p, d, sz): o = nrm(np.array([0, 0, 1.]) + rng.normal(0, .30, 3)); e = nrm(d + [0, 0, .22] + rng.normal(0, .14, 3)); t.card(p, e, o, sz * size * rng.uniform(.85, 1.12)); t.card(p, nrm(e + rng.normal(0, .18, 3)), nrm(np.cross(e, o) * rng.choice((-1, 1)) + .55 * o), sz * size * rng.uniform(.75, 1.)) if rng.random() < .75 else None
            at = lambda q: np.array([np.interp(q / L * (len(Q) - 1), np.arange(len(Q)), Q[:, j]) for j in range(3)])
            while s < L:
                d = nrm(at(min(s + .1, L)) - at(max(s - .1, 0))); sd = -sd; l = min((L - s) * .55 + .22, 1.7) * rng.uniform(.65, 1.1); X = nrm(np.cross(d, [0, 0, 1.])); e = nrm(d * .68 + X * sd * .8 + [0, 0, .12 + rng.normal(0, .12)]); q = at(s)
                if l > .55:
                    S = bend(q, e, l, 3, rng, .35, .1); t.branch(S, np.linspace(max(.006, rr * .4 * (1 - s / L)), .004, 4), 2)
                    for m in np.arange(.4, 1.01, .30 / max(l, .6) / max(dens, .6)): c = S[0] + (S[-1] - S[0]) * min(m, 1); plume(c - e * .12, nrm(e + X * rng.normal(0, .5)), 1.)
                else: plume(q, e, .95)
                s += rng.uniform(.26, .40) / dens
            plume(Q[-1] - nrm(Q[-1] - Q[-2]) * .25, nrm(Q[-1] - Q[-2]), 1.05)
        z += gap * rng.uniform(.7, 1.35) * (1 - .45 * u)
    for k in range(4): t.card(P[-1] - [0, 0, .25], nrm([rng.normal(0, .35), rng.normal(0, .35), 1]), nrm(np.array([np.cos(k * 1.6), np.sin(k * 1.6), .2])), .9)
    for _ in range(dead): z = rng.uniform(zb * .3, zb); az = rng.uniform(0, 6.28); L = rng.uniform(.3, 1.6); Q = bend(on(P, z), (np.cos(az), np.sin(az), rng.normal(0, .15)), L, 3, rng, -.15, .12); t.branch(Q, np.linspace(.016, .005, 4), 2)


def spire(t, zb, R, rb, p=.85, gap=.36, per=(4, 7), lo=-.32, hi=.75, tipup=.55, sag=.5, dens=1., irr=.12, flat=.24, dead=8, top_bend=0., roll=.38, size=1.):
    """Spruce and hemlock: dense branches down to zb, sagging low and ascending at the top."""
    rng = t.rng; P = trunk_line(t, 26, .006, top_bend=top_bend); h = np.clip(P[:, 2] / t.H, 0, 1); t.branch(P, rb * (1 - h) ** .9 + .008, 0); z = zb; SZ = np.mean(CARDS[t.sp]["size_m"])
    while z < t.H - .22:
        u = (z - zb) / (t.H - zb); n = rng.integers(*per); a0 = rng.uniform(0, 6.28)
        for k in range(n):
            az = a0 + k * 6.283 / n + rng.normal(0, .3); L = R * ((1 - u) ** p * min(1, .62 + 2.2 * u)) * rng.normal(1, irr) + .16; up = lo + (hi - lo) * u ** 1.25 + rng.normal(0, .07); p0 = on(P, min(z + rng.normal(0, gap * .3), t.H - .1)); ns = max(2, int(L / .5)); Q = bend(p0, (np.cos(az), np.sin(az), up), L, ns, rng, lambda s: (-sag if s < .5 else tipup) * (1 - .6 * u), .07); t.branch(Q, np.linspace(.006 * L + .006, .004, len(Q)), 1); at = lambda q: np.array([np.interp(q / L * ns, np.arange(ns + 1), Q[:, j]) for j in range(3)]); s = L * .10 if L > 1 else .05; sd = 1
            while s < L - .12:
                d = nrm(at(min(s + .1, L)) - at(max(s - .1, 0))); X = nrm(np.cross(d, [0, 0, 1.])); sd = -sd; f = min(1., (L - s) / SZ * .75 + .45); e = nrm(d * .72 + X * sd * rng.uniform(.55, .95) + [0, 0, rng.normal(-.10, .10)]); o = nrm(np.array([0, 0, 1.]) + X * sd * flat + rng.normal(0, roll, 3)); t.card(at(s), e, o, size * f * rng.uniform(.8, 1.08)); s += SZ * rng.uniform(.20, .31) / dens
            d = nrm(Q[-1] - Q[-2]); t.card(Q[-1] - d * SZ * min(.55, L * .5), d, nrm(np.array([0, 0, 1.]) + rng.normal(0, .25, 3)), min(1., .5 + L * .4))
        z += gap * rng.uniform(.75, 1.25) * (1 - .35 * u)
    for k in range(5): t.card(P[-1] - [0, 0, SZ * .55], nrm(P[-1] - P[-2] + rng.normal(0, .12, 3)), nrm(np.array([np.cos(k * 1.26), np.sin(k * 1.26), .1])), .72)
    for _ in range(dead): z = rng.uniform(zb * .25, max(zb, .5)); az = rng.uniform(0, 6.28); Q = bend(on(P, z), (np.cos(az), np.sin(az), -.1), rng.uniform(.3, 1.3), 3, rng, -.2, .1); t.branch(Q, np.linspace(.012, .004, 4), 2)


# ------------------------------------------------------------ species habits
oval = lambda h: np.sin(np.pi * np.clip(h, 0, 1) ** .72) ** .62; dome = lambda h: np.clip(1 - np.clip(h, 0, 1) ** 2.6, 0, 1) ** .5 * np.clip(.55 + 3 * h, 0, 1); vase = lambda h: np.sin(np.pi * (.12 + .85 * np.clip(h, 0, 1) ** 1.25)) ** .55


def line(p0, p1, n, rng, w=.04): q = np.linspace(0, 1, n)[:, None]; P = np.asarray(p0, float) * (1 - q) + np.asarray(p1, float) * q; b = gaussian_filter(np.cumsum(rng.normal(0, w * 1.5, (n, 3)) * [1, 1, 0], 0), (max(1.5, n / 14), 0), mode='nearest'); b = b - b[0]; return P + (b - b[-1] * q * .6) * np.clip(q * 4, 0, 1)


def forest(t, zb, R, rb, cards, prof=oval, st={}, **k): g = t.rng.normal(0, .035 * t.H, 2); T = line((0, 0, 0), (*g, t.H * .97), int(t.H / .45), t.rng, .035); broad(t, [dict(dict(T=T, rb=rb, cr=Crown(t.rng, zb, t.H, R, prof, ((0, 0), g))), **st)], cards, **k)


def open_(t, zb, R, rb, cards, fork=.26, st={}, **k): T = line((0, 0, 0), (t.rng.normal(0, .15), t.rng.normal(0, .15), t.H * fork), max(5, int(t.H * fork / .4)), t.rng, .02); broad(t, [dict(dict(T=T, rb=rb, cr=Crown(t.rng, zb, t.H, R, dome, lump=.26), lead=5, gap=(.80, .5), la=(58, 36), up=.35), **st)], cards, **k)


def clump(t, stems, cards, st={}, **k): broad(t, [dict(dict(T=np.concatenate([line((bx, by, 0), (bx + lx * .22, by + ly * .22, H * .25), 8, t.rng, .01), line((bx + lx * .22, by + ly * .22, H * .25), (bx + lx, by + ly, H * .97), int(H / .5), t.rng, .03)[1:]]), rb=rb, cr=Crown(t.rng, zb, H, R, oval, ((bx, by), (bx + lx, by + ly)))), **st) for bx, by, lx, ly, H, rb, R, zb in stems], cards, **k)


MP = dict(opp=True, ang=46, flat=.6); BI = dict(opp=False, ang=50, droop=.42, twig=(.34, .62), flat=.35, size=1.3); OK = dict(opp=False, ang=55, flat=.55, twig=(.24, .44), size=1.15)
FM = dict(st=dict(la=(62, 30), up=.55, gap=(.60, .42), wob=.22)); FB = dict(st=dict(la=(58, 30), up=.22, gap=(.42, .36), wob=.2)); FO = dict(st=dict(la=(72, 40), up=.4, gap=(.70, .42), wob=.42))
SPEC = {
    "whitepine_A": ("whitepine", 26., lambda t: pine(t, 11.5, 4.0, .34, lambda u: (1 - u) ** .45 * (.55 + .5 * np.sin(np.pi * np.clip(u * 1.5 + .2, 0, 1)) ** .7) + .06, .95, (3, 6), dead=14)), "whitepine_B": ("whitepine", 22., lambda t: pine(t, 4.2, 5.4, .36, lambda u: (1 - u) ** .62 * (.68 + .5 * np.sin(u * 19) ** 2), 1.05, (3, 6), .15, (.7, .0), 8)),
    "whitepine_C": ("whitepine", 16.5, lambda t: pine(t, 3.6, 4.4, .30, lambda u: (1 - u * .9) ** .55 * (.62 + .55 * np.sin(u * 15 + 1) ** 2), .95, (3, 6), .62, (.55, -.02), 7, 1.05, (.09, .015))), "whitepine_D": ("whitepine", 9., lambda t: pine(t, .9, 2.4, .11, lambda u: (1 - u) ** .8, .55, (4, 6), 0, (.95, .25), 0, 1.15, bare=.12)),
    "hemlock_A": ("hemlock", 21., lambda t: spire(t, 4.2, 3.6, .29, .62, .36, (4, 7), -.22, .5, -.45, .5, 1.1, .2, .4, 12, .7, .42, 1.3)), "hemlock_B": ("hemlock", 15., lambda t: spire(t, 1.4, 3.4, .20, .7, .31, (4, 7), -.2, .5, -.45, .45, 1.1, .2, .4, 4, .6, .42, 1.25)), "hemlock_C": ("hemlock", 7.5, lambda t: spire(t, .35, 2.1, .085, .8, .24, (4, 6), -.08, .5, -.45, .4, 1.15, .18, .4, 0, .4, .4, 1.1)),
    "whitespruce_A": ("whitespruce", 20., lambda t: spire(t, 2.2, 2.9, .23, .82, .33, (5, 8), dens=1.05, dead=10, size=1.12)), "whitespruce_B": ("whitespruce", 13.5, lambda t: spire(t, .7, 2.5, .16, .85, .29, (5, 8), dens=1.05, size=1.1)), "whitespruce_C": ("whitespruce", 6., lambda t: spire(t, .2, 1.55, .07, .9, .22, (4, 7), -.1, .8, .5, .3, 1.2, dead=0, size=.95)),
    "sugarmaple_A": ("sugarmaple", 21., lambda t: forest(t, 8.5, 3.5, .24, 1700, **FM, **MP)), "sugarmaple_B": ("sugarmaple", 17., lambda t: forest(t, 6., 3.2, .18, 1600, vase, **FM, **MP)), "sugarmaple_C": ("sugarmaple", 15., lambda t: open_(t, 2.4, 5.6, .29, 1750, **MP)),
    "redmaple_A": ("redmaple", 17.5, lambda t: forest(t, 6.5, 2.9, .17, 1600, vase, **FM, **MP)), "redmaple_B": ("redmaple", 12.5, lambda t: clump(t, [(-.15, 0, -1.5, .3, 12.5, .12, 2.3, 3.6), (.15, .1, 1.6, .6, 11.5, .11, 2.2, 3.4), (0, -.2, .2, -1.7, 10.2, .10, 2.1, 3.2)], 1700, st=dict(gap=(.75, .5)), **MP)), "redmaple_C": ("redmaple", 10., lambda t: open_(t, 1.7, 3.5, .15, 1600, st=dict(gap=(.7, .45), lead=4), **MP)),
    "paperbirch_A": ("paperbirch", 15., lambda t: clump(t, [(-.18, 0, -1.8, .4, 15., .13, 2.0, 4.6), (.16, .12, 1.7, .9, 13.8, .12, 1.9, 4.2), (.05, -.2, .5, -2.0, 12.2, .10, 1.8, 3.8)], 1750, st=dict(la=(56, 32), up=.2, gap=(.62, .45)), **BI)), "paperbirch_B": ("paperbirch", 16.5, lambda t: forest(t, 6., 2.4, .14, 1500, **FB, **BI)), "paperbirch_C": ("paperbirch", 12.5, lambda t: clump(t, [(-.12, 0, -1.2, -.3, 12.5, .11, 1.9, 3.6), (.14, .05, 1.4, .4, 11.3, .10, 1.8, 3.4)], 1600, st=dict(la=(56, 32), up=.2, gap=(.5, .4)), **BI)),
    "redoak_A": ("redoak", 19.5, lambda t: forest(t, 7., 3.8, .25, 1650, vase, **FO, **OK)), "redoak_B": ("redoak", 14.5, lambda t: open_(t, 2.6, 5.8, .31, 1750, st=dict(wob=.42, la=(66, 44), up=.25), **OK)), "redoak_C": ("redoak", 11., lambda t: forest(t, 2.8, 2.6, .12, 1350, st=dict(la=(70, 40), up=.4, gap=(.55, .4), wob=.4), **OK)),
    "sapling_maple": ("redmaple", 3.6, lambda t: forest(t, .8, 1.0, .022, 150, st=dict(gap=(.28, .3), deep=1), **MP)), "sapling_birch": ("paperbirch", 4.2, lambda t: forest(t, .9, .95, .026, 160, st=dict(gap=(.26, .3), deep=1), **BI)), "sapling_hemlock": ("hemlock", 2.6, lambda t: spire(t, .12, 1.0, .022, .8, .2, (4, 7), 0, .5, -.4, .2, 1.7, .18, .35, 0, .2, .4, .9)), "sapling_pine": ("whitepine", 3., lambda t: pine(t, .3, .9, .028, lambda u: (1 - u) ** .8, .42, (4, 6), 0, (1., .45), 0, .9, bare=.12, size=.85)),
}
SEED = {}                                    # overrides when a default shape is poor


# ------------------------------------------------------------ meshing
def rdp(P, tol):
    if len(P) < 3: return np.arange(len(P))
    keep = np.zeros(len(P), bool); keep[[0, -1]] = True; st = [(0, len(P) - 1)]
    while st:
        a, b = st.pop()
        if b - a < 2: continue
        d = P[b] - P[a]; q = P[a + 1:b] - P[a]; tt = np.clip((q @ d) / max(d @ d, 1e-12), 0, 1); e = np.linalg.norm(q - tt[:, None] * d, axis=1); i = int(e.argmax())
        if e[i] > (tol[a + 1 + i] if np.ndim(tol) else tol): keep[a + 1 + i] = True; st += [(a, a + 1 + i), (a + 1 + i, b)]
    return np.flatnonzero(keep)


def tube(P, r, k, V, rng, flare=None, twig_r=.013, uoff=None):
    """Tapered tube ending in a point. Bark UV: u mirrors inside 0..0.75 (trunk bark) or 0.78..1 (twig bark); v tiles along the length."""
    n = len(P); T = nrm(np.gradient(P, axis=0)) if n > 2 else np.tile(nrm(P[1] - P[0]), (2, 1)); N = nrm(np.cross(T[0], [.31, .95, .05] if abs(T[0, 2]) > .9 else [0, 0, 1.])); F = [N]
    for i in range(1, n): N = nrm(N - T[i] * (N @ T[i])); F.append(N)
    F = np.array(F); G = np.cross(T, F); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; a = np.arange(k + 1) / k * 2 * np.pi; rr = r[:, None] * np.ones(k + 1)
    if flare is not None: rr = rr * (1 + flare[0] * np.exp(-np.maximum(P[:, 2:3] + .02, 0) / flare[1]) * (.75 + .45 * np.cos(flare[2] * a + flare[3]) + .2 * np.cos(2 * a + 1)))
    D = F[:, None] * np.cos(a)[None, :, None] + G[:, None] * np.sin(a)[None, :, None]; X = P[:, None] + D * rr[..., None]; c = 2 * np.pi * r; v = np.broadcast_to((L / V + rng.random())[:, None], (n, k + 1)); s = np.arange(k + 1) / k
    if r[0] < twig_r: u = np.broadcast_to(.79 + .2 * np.abs(2 * s - 1), (n, k + 1))
    else: m = 2 * max(1, int(round(c[0] / (1.5 * V)))); m = m if k % m == 0 else 2; amp = np.minimum(c / (m * V), .75)[:, None]; tri = np.abs(((s * m) + 1) % 2 - 1); u = (.75 - amp) * (rng.random() if uoff is None else uoff) + amp * tri
    i = np.arange(n - 2)[:, None] * (k + 1) + np.arange(k); i = i.ravel(); f = np.concatenate([np.c_[i, i + 1, i + k + 2], np.c_[i, i + k + 2, i + k + 1]]) if n > 2 else np.zeros((0, 3), int); j = (n - 2) * (k + 1) + np.arange(k); f = np.concatenate([f, np.c_[j, j + 1, j + k + 1]]); X[-1] = P[-1]; m_ = (n - 1) * (k + 1) + k + 1
    return X.reshape(-1, 3)[:m_], D.reshape(-1, 3)[:m_], np.dstack([u, v]).reshape(-1, 2)[:m_], f


class Shade:
    """Sky visibility inside the crown (optical depth through a voxel grid of foliage)."""
    def __init__(s, p, area, H, strength):
        s.c = .45; s.lo = p.min(0) - 1.5; n = np.ceil((p.max(0) + 1.5 - s.lo) / s.c).astype(int) + 1; g = np.zeros(n); np.add.at(g, tuple(((p - s.lo) / s.c).astype(int).T), area / s.c ** 2 * strength); s.g = gaussian_filter(g, .7)
    def __call__(s, p):
        o = 0.; W = 0.
        for d in [(0, 0, 1)] + [(np.cos(a) * np.cos(e), np.sin(a) * np.cos(e), np.sin(e)) for e, k in ((.95, 6), (.35, 8), (-.2, 5)) for a in np.arange(k) * 6.283 / k]:
            q = np.zeros(len(p)); w = .25 + .75 * max(d[2], 0) if d[2] > -.1 else .12
            for m in range(1, 13): q += map_coordinates(s.g, ((p + np.array(d) * s.c * m - s.lo) / s.c - .5).T, order=1, mode="constant")
            o = o + w * np.exp(-q); W += w
        return np.clip(o / W, 0, 1)


def build(key):
    sp, H, fn = SPEC[key]; t = Tree(sp, H, SEED.get(key, zlib.crc32(key.encode()) % 9973)); fn(t); V = BARK_V[sp]; ev = sp in ("whitepine", "hemlock", "whitespruce"); slot = "needle" if ev else "leaf"; SZ = np.array(CARDS[sp]["size_m"]); rng = np.random.default_rng(5)
    cp, cd, cn, cs = np.array(t.cp), np.array(t.cd), nrm(np.array(t.cn)), np.array(t.cs); N = len(cp); X = nrm(np.cross(cd, cn)); cn = np.cross(X, cd); perm = rng.permutation(N); cell = rng.integers(0, 4, N); rnd = rng.random(N); flipu = rng.random(N) < .5
    ctr = cp + cd * SZ.mean() * .45 * cs[:, None]; Rm = np.hypot(ctr[:, 0], ctr[:, 1]).max(); zc = ctr[:, 2].min(); Hm = ctr[:, 2].max() + .3; cov = np.array(CARDS[sp]["coverage"])[cell]; sh = Shade(ctr, (cs * SZ[cell]) ** 2 * cov, H, .30 if not ev else .26); tr = t.br[0][0]
    sway = lambda p: np.clip(np.clip(p[:, 2] / H, 0, 1) ** 1.5 * .55 + .45 * np.clip(np.hypot(p[:, 0] - np.interp(p[:, 2], tr[:, 2], tr[:, 0]), p[:, 1] - np.interp(p[:, 2], tr[:, 2], tr[:, 1])) / max(Rm, .5), 0, 1), 0, 1) * np.clip(p[:, 2] / .8, 0, 1)
    small = key.startswith("sapling"); B = [(12000, 4000, 1200), (1500, 700, 260)][small]; skip = [0, 0, 0]; stat = {}
    for lod in range(3):
        nc = min(N, int({0: (.30 if not ev else .37) * B[0], 1: (.25 if not ev else .34) * B[1], 2: .38 * B[2]}[lod])); idx = perm[:nc]; k = (cs[idx] * np.minimum((N / nc) ** .5, (1.25, 2.0, 3.0)[lod]) * (1., .95, .92)[lod])[:, None]; S = SZ[cell[idx]][:, None] * k; p, d, x, n = cp[idx], cd[idx], X[idx], cn[idx]; b = p - d * S * (.0 if lod == 0 else .18); M = Mesh()
        qu = np.stack([b - x * S * .5, b + x * S * .5, b + x * S * .5 + d * S, b - x * S * .5 + d * S], 1); droop = np.zeros_like(qu); droop[:, 2:, 2] = -.05 * S; qu = qu + droop; ax = np.c_[np.interp(qu[..., 2].ravel(), tr[:, 2], tr[:, 0]), np.interp(qu[..., 2].ravel(), tr[:, 2], tr[:, 1])].reshape(nc, 4, 2); rel = np.dstack([qu[..., :2] - ax * (1 if ev else 0), qu[..., 2:] - (zc + (Hm - zc) * .38 if not ev else qu[..., 2:] - Rm * .28)]); sp_n = nrm(rel * ([1, 1, 1.1] if not ev else [1, 1, 1.]))
        cnn = n[:, None] * np.sign((n[:, None] * sp_n).sum(-1, keepdims=True) + 1e-6); nn = nrm(sp_n * .72 + cnn * .38); u0, v0 = (cell[idx] % 2) * .5, (cell[idx] // 2) * .5; e = .002; uu = np.stack([u0 + e, u0 + .5 - e, u0 + .5 - e, u0 + e], 1); uu[flipu[idx]] = uu[flipu[idx]][:, [1, 0, 3, 2]]; vv = np.stack([v0 + .5 - e, v0 + .5 - e, v0 + e, v0 + e], 1); ao = np.clip(sh(qu.reshape(-1, 3)), .0, 1) ** .8
        col = np.c_[np.repeat(rnd[idx], 4), sway(qu.reshape(-1, 3)), .12 + .88 * ao, np.ones(nc * 4)]; a = np.arange(nc) * 4; M.add(slot, qu, nn, np.dstack([uu, vv]), col, np.concatenate([np.c_[a, a + 1, a + 2], np.c_[a, a + 2, a + 3]]))
        bud = B[lod] - 2 * nc; ntw = 0 if ev else {0: nc, 1: int(nc * .12), 2: 0}[lod]; bud -= ntw * 3; used = 0; tr_r = TWIG_R.get(sp, .013)
        def put(P, r, kk, fl=None): v, n_, uv, f = tube(P, r, kk, V, rng, fl, tr_r); M.add("bark", v, n_, uv, np.c_[np.zeros(len(v)), sway(v), .25 + .75 * np.clip(sh(v), 0, 1) ** .6 * np.where(v[:, 2] < .25, .6 + 1.6 * np.clip(v[:, 2], 0, .25), 1), np.ones(len(v))], f); return len(f)
        for j, (P, r, lv) in enumerate(sorted(t.br, key=lambda q: (q[2] > 0, q[2] > .5, -q[1][0] * (1 + .12 * len(q[0]))))):
            trunk = lv == 0 or (lv == .5 and P[0, 2] < .1); r0 = r[0]; kk = ((12, 8, 6)[lod] if r0 > .09 else (8, 6, 5)[lod]) if trunk else (5, 4, 3)[lod] if r0 > .055 else (4, 3, 3)[lod] if r0 > .03 else 3; ii = rdp(P, np.maximum(r * (.5, 1., 1.6)[lod], (.028, .055, .1)[lod])); ii = np.unique(np.r_[ii, len(P) - 2]) if trunk else ii; Q, q = P[ii], r[ii]
            if trunk:
                zz = np.array([-.5, .0, .12, .3, .65][:(5, 4, 3)[lod]]); up = Q[:, 2] > .9; Q = np.concatenate([[[*P[0, :2], z] for z in zz], Q[up]]); q = np.r_[np.full(len(zz), r0), q[up]]
            c = 2 * kk * (len(Q) - 2) + kk
            if not trunk and used + c > bud: skip[lod] += 1; continue
            used += put(Q, q, kk, (.42, .22, rng.integers(4, 7), rng.uniform(0, 6)) if trunk else None)
        for q in [t.tw[i] for i in perm[:ntw]]: l = np.linalg.norm(q[-1] - q[0]); put(np.array([q[0], q[-1]]) , np.array([.0075 * (1, 1.6)[lod > 0], .0]), 3)
        path = OUT / f"{key}_LOD{lod}.glb"; stat[lod] = write(path, {key: M}, 1.); stat[f"bark{lod}"] = used + ntw * 3
    allp = np.concatenate([b[0] for b in t.br] + [cp + cd * .4]); return key, dict(species=sp, height_m=H, radius_m=round(float(np.hypot(allp[:, 0], allp[:, 1]).max()), 2), trunk_radius_m=round(float(t.br[0][1][0]), 3), cards_total=N, tris=[stat[0], stat[1], stat[2]], skipped=skip, branches=len(t.br), bark_tris=[stat["bark0"], stat["bark1"], stat["bark2"]])


if __name__ == "__main__":
    keys = [k for k in SPEC if not sys.argv[1:] or any(k.startswith(a) for a in sys.argv[1:])]; J = OUT / "_build/trees.json"; info = json.loads(J.read_text()) if J.exists() else {}
    with ProcessPoolExecutor(8) as ex:
        for k, d in ex.map(build, keys): info[k] = d; print(k, d)
    json.dump({k: info[k] for k in SPEC if k in info}, open(J, "w"), indent=1)
