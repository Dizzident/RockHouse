"""blender -b -P cards.py -- [atlas ...]   Model real twigs (scanned leaves, modelled needles and fronds) and render each to a card atlas.
Each atlas is 2 x 2 cells. A card's attachment point is the bottom centre of its cell. Passes: colour * soft AO with alpha, and tangent-space normals (OpenGL)."""
import bpy, json, math, sys
import numpy as np
from pathlib import Path

B = Path(__file__).resolve().parent.parent / "out/landscape/_build"; INFO = json.load(open(B / "leaves.json")); rng = np.random.default_rng(7)
lin = lambda c: np.where(np.asarray(c) <= .04045, np.asarray(c) / 12.92, ((np.asarray(c) + .055) / 1.055) ** 2.4); rgb = lambda *c: lin(np.array(c) / 255.)
nrm = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9); R = lambda a, b: rng.uniform(a, b)


class Geo:
    def __init__(s): s.v, s.f, s.uv, s.c, s.m, s.n = [], [], [], [], [], 0
    def add(s, v, f, c, uv=None, m=0): v = np.asarray(v, float).reshape(-1, 3); f = np.asarray(f).reshape(-1, 4); s.v.append(v); s.f.append(f + s.n); s.c.append(np.broadcast_to(c, (len(v), 3))); s.uv.append(np.zeros((len(v), 2)) if uv is None else np.asarray(uv).reshape(-1, 2)); s.m.append(np.full(len(f), m)); s.n += len(v)


def curve(p, d, L, up=0., side=0., n=8, wob=.05):
    """Polyline from p along d, bending toward +y (up) and sideways."""
    d = nrm(np.asarray(d, float)); P = [np.asarray(p, float)]; w = rng.normal(0, wob, 3)
    for k in range(n): P.append(P[-1] + d * L / n); d = nrm(d + np.array([side, up, 0]) / n + w / n + rng.normal(0, wob * .35, 3) * (1, 1, .6))
    return np.array(P)


def tube(g, P, r0, r1, col, k=5):
    P = np.asarray(P); n = len(P); T = nrm(np.gradient(P, axis=0)); A = nrm(np.cross(T, [.13, .07, 1.])); Bn = np.cross(T, A); a = np.linspace(0, 2 * np.pi, k, endpoint=False); r = np.linspace(r0, r1, n)[:, None, None]; V = P[:, None] + r * (A[:, None] * np.cos(a)[None, :, None] + Bn[:, None] * np.sin(a)[None, :, None])
    i = (np.arange(n - 1)[:, None] * k + np.arange(k)).ravel(); j = (np.arange(n - 1)[:, None] * k + (np.arange(k) + 1) % k).ravel(); g.add(V, np.c_[i, j, j + k, i + k], np.asarray(col) * R(.85, 1.15))


def leaf(g, sheet, p, d, L, roll=0., bend=.5, fold=.25, shade=1., idx=None, m=1, width=1., stiff=False):
    """One scanned leaf as a curved 5 x 7 grid with its stalk end at p, pointing along d, roughly facing the camera."""
    ce = INFO[sheet]; i = rng.integers(len(ce)) if idx is None else idx; q = ce[i]; d = nrm(np.asarray(d, float)); s = nrm(np.cross(d, [0, 0, 1.])); nz = np.cross(s, d); s, nz = s * math.cos(roll) + nz * math.sin(roll), nz * math.cos(roll) - s * math.sin(roll); u, v = np.meshgrid(np.linspace(0, 1, 5), np.linspace(0, 1, 9 if stiff else 7)); b = q["base"] if not stiff else .5
    x = (u - b) * q["aspect"] * L * width; th = bend * v; y = L * (np.sin(th) / bend if abs(bend) > 1e-3 else v); z = -L * (1 - np.cos(th)) / (bend if abs(bend) > 1e-3 else 1) + fold * np.abs(x) + L * .02 * np.sin(v * 7 + R(0, 6)) * (u - .5); V = np.asarray(p) + x[..., None] * s + y[..., None] * d + z[..., None] * nz
    n = u.shape[1]; a = (np.arange(u.shape[0] - 1)[:, None] * n + np.arange(n - 1)).ravel(); flip = rng.random() < .5; uu = 1 - u if flip and not stiff and abs(b - .5) < .04 else u; g.add(V, np.c_[a, a + 1, a + n + 1, a + n], np.full(3, shade), np.dstack([q["u0"] + (q["u1"] - q["u0"]) * uu, q["v0"] + (q["v1"] - q["v0"]) * v]), m)


def needles(g, P, per_m, L, ang, w, cols, flat=0., start=0., bunch=1, spread=.12, brown=.02, sweep=0.):
    """Needles along polyline P. flat 0: all round the shoot, 1: two ranks in the card plane."""
    P = np.asarray(P); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; N = int(per_m * s[-1] * (1 - start)) // bunch
    if N < 1: return
    t = np.sort(rng.uniform(start, 1, N)) * s[-1]; p = np.stack([np.interp(t, s, P[:, k]) for k in range(3)], 1); T = nrm(np.stack([np.interp(t, s, np.gradient(P[:, k], s)) for k in range(3)], 1)); X = nrm(np.cross(T, [0, 0, 1.])); Y = np.cross(X, T); az = np.where(rng.random(N) < .5, 0, np.pi) + rng.normal(0, .35, N) if flat > .5 else rng.uniform(0, 2 * np.pi, N)
    p, T, X, Y, az, t = (np.repeat(a, bunch, 0) for a in (p, T, X, Y, az, t)); n = len(p); az = az + rng.normal(0, spread * 2, n); an = np.radians(rng.normal(ang, 9, n)); an = an * (1 - .55 * np.clip((t / s[-1] - .82) / .18, 0, 1)); d = nrm(T * np.cos(an)[:, None] + (X * np.cos(az)[:, None] + Y * np.sin(az)[:, None]) * np.sin(an)[:, None] + rng.normal(0, spread * .5, (n, 3)) + [0, 0, sweep]); l = L * rng.uniform(.72, 1.1, n)[:, None]
    sd = nrm(np.cross(d, [0, 0, 1.]) + rng.normal(0, .15, (n, 3))); mid = p + d * l * .55 + rng.normal(0, .035, (n, 3)) * l; tip = p + d * l + rng.normal(0, .05, (n, 3)) * l; V = np.stack([p - sd * w * .4, p + sd * w * .4, mid - sd * w / 2, mid + sd * w / 2, tip - sd * w * .12, tip + sd * w * .12], 1); c0, c1 = np.asarray(cols[0]), np.asarray(cols[1]); m = rng.random(n)[:, None]; c = (c0 * (1 - m) + c1 * m) * rng.uniform(.7, 1.25, n)[:, None]; c = np.where(rng.random(n)[:, None] < brown, rgb(120, 84, 48), c); C = np.repeat(c[:, None], 6, 1) * np.array([.8, .8, 1, 1, 1.15, 1.15])[None, :, None]
    a = np.arange(n) * 6; g.add(V, np.concatenate([np.c_[a, a + 1, a + 3, a + 2], np.c_[a + 2, a + 3, a + 5, a + 4]]), C.reshape(-1, 3))


# ---- one function per plant; everything in units of the card size S (cell = 1 x 1, attachment at 0, 0)
def broad(g, sheet, S, L, twig, opp=False, n=(5, 3), ang=50, droop=.6, k=0, shoots=3, dens=1.):
    """Leafy shoot: main axis, side shoots, a leaf (or pair) at each node."""
    L = L / S; col = rgb(*twig); ax = [(curve((0, 0, 0), (R(-.12, .12), 1, 0), R(.62, .72), 0, R(-.3, .3), 10), 1.)]
    for j in range(shoots): t = .16 + .5 * j / max(shoots - 1, 1) + R(-.04, .04); p = ax[0][0][int(t * 10)]; sd = (-1) ** (j + k); ax.append((curve(p, (sd * math.sin(math.radians(R(38, 58))), math.cos(math.radians(48)), R(-.15, .25)), R(.34, .5) * (1 - .35 * t), .25, 0, 7), .6))
    todo = []
    for P, w in ax:
        tube(g, P, .0042 * w + .0015, .0012, col); m = max(2, int(round((n[0] if w == 1 else n[1]) * dens)))
        for i in range(m + 1):
            t = (.34 if w == 1 else .16) + (1 - (.34 if w == 1 else .16)) * i / m; q = P[min(int(t * (len(P) - 1)), len(P) - 1)]; T = nrm(P[min(int(t * (len(P) - 1)) + 1, len(P) - 1)] - P[max(int(t * (len(P) - 1)) - 1, 0)]); X = nrm(np.cross(T, [0, 0, 1.])); last = i == m
            for sd in ((-1, 1) if opp else ((-1) ** i,)) if not last else (0, -.55, .55): a = math.radians(R(ang - 15, ang + 18)) * sd; d = T * math.cos(a) + X * math.sin(a) + [0, 0, R(-.5, .45)]; todo.append((q[2] + R(-.1, .1), q, d, L * R(.74, 1.12) * (.85 if last and sd else 1)))
    for z, q, d, l in sorted(todo, key=lambda a: a[0]): leaf(g, sheet, q + [0, 0, z * .5], d, l, rng.normal(0, .5), R(.1, droop + .4), R(-.1, .35), R(.72, 1.18))


def conifer(g, S, kind, k):
    if kind == "whitepine":      # five-needle tufts at the ends of upswept shoots
        c = (rgb(72, 104, 76), rgb(96, 124, 92)); tw = rgb(112, 92, 70); A = [(curve((0, 0, 0), (R(-.1, .1), 1, .1), .80, 0, R(-.2, .2), 10, .04), .004)]; P = A[0][0]
        for j in range(7): t = .22 + .62 * j / 6; sd = (-1) ** (j + k); A.append((curve(P[int(t * 10)], (sd * .8, .85, R(0, .5)), R(.24, .40) * (1.15 - .55 * t), .45, 0, 7, .05), .0026))
        for q, _ in list(A[1:5]): A.append((curve(q[3], (np.sign(q[-1][0] - q[0][0]) * 1., .35, R(0, .4)), R(.12, .2), .5, 0, 6, .05), .002))
        for i, (q, r) in enumerate(A): tube(g, q, r, r * .55, tw); needles(g, q, 1500 if i else 1100, .105 / S, 38, .0018, c, 0, .45 if i == 0 else .38, 5, .13, .012, .05)
    elif kind == "whitespruce":  # stiff short needles all round, herringbone shoots
        c = (rgb(70, 98, 72), rgb(104, 128, 104)); tw = rgb(122, 92, 62); A = [(curve((0, 0, 0), (R(-.06, .06), 1, 0), .95, 0, R(-.15, .15), 12, .03), .0045)]; P = A[0][0]
        for j in range(19): t = .05 + .87 * j / 18; sd = (-1) ** (j + k); L = R(.32, .46) * (1 - t) ** .7 + .05; q = curve(P[min(int(t * 12), 11)], (sd * .86, .62, R(-.2, .25)), L, .25, 0, 7, .04); A.append((q, .0026)); [A.append((curve(q[i], (sd * .25, 1, R(-.2, .3)) if i % 2 else (sd * 1.1, .1, R(-.2, .3)), L * R(.3, .42), .1, 0, 5, .04), .0018)) for i in (2, 3, 4) if L > .16]
        for q, r in A: tube(g, q, r, r * .5, tw); needles(g, q, 2900 * S, .019 / S, 50, .0036, c, 0, 0, 1, .1, .008)
    elif kind == "hemlock":      # flat, lacy, two-ranked
        c = (rgb(54, 80, 42), rgb(86, 112, 60)); tw = rgb(116, 88, 62); A = [(curve((0, 0, 0), (R(-.08, .08), 1, 0), .95, 0, R(-.3, .3), 12, .05), .0038)]; P = A[0][0]
        for j in range(17):
            t = .05 + .87 * j / 16; sd = (-1) ** (j + k); L = R(.30, .46) * (1 - t) ** .6 + .05; q = curve(P[min(int(t * 12), 11)], (sd * .9, .55, R(-.2, .1)), L, .15, 0, 8, .06); A.append((q, .002))
            for i in range(1, 7):
                if L * (1 - i / 9) > .1: A.append((curve(q[i], (sd * (.2 if i % 2 else 1.1), 1. if i % 2 else -.02, R(-.15, .1)), L * (1 - i / 9) * R(.28, .45), .05, 0, 5, .06), .0014))
        for q, r in A: tube(g, q, r, r * .5, tw); needles(g, q, 900 * S, .0125 / S, 62, .0034, c, 1, 0, 1, .12, .006)
    elif kind == "juniper":
        c = (rgb(84, 108, 88), rgb(122, 142, 116)); tw = rgb(120, 84, 56); A = [(curve((0, 0, 0), (R(-.1, .1), 1, .05), .9, 0, R(-.3, .3), 10, .05), .009)]; P = A[0][0]
        for j in range(12): t = .08 + .8 * j / 11; sd = (-1) ** (j + k); L = R(.28, .44) * (1 - .6 * t); q = curve(P[int(t * 10)], (sd * .75, .9, R(-.2, .4)), L, .4, 0, 6, .06); A.append((q, .005)); A.append((curve(q[2], (sd * .9, .5, R(0, .4)), L * .5, .4, 0, 5, .06), .004)); A.append((curve(q[3], (-sd * .1, 1, R(0, .4)), L * .45, .1, 0, 5, .06), .004))
        for q, r in A: tube(g, q, r, r * .5, tw); needles(g, q, 1500 * S, .013 / S, 48, .006, c, 0, 0, 1, .12, .02)


def lobe(g, p, d, L, w, c, n=6, bend=.2):
    """Small fern pinnule: pointed oval with a toothed outline."""
    d = nrm(np.asarray(d, float)); s = nrm(np.cross(d, [0, 0, 1.])); t = np.linspace(0, 1, n + 1); h = w * np.sin(np.pi * np.clip(t * .93 + .07, 0, 1)) ** .7 * (1 - .25 * (np.arange(n + 1) % 2)); z = -bend * L * t ** 2; Q = p + d * (L * t)[:, None] + np.array([0, 0, 1.]) * z[:, None]; V = np.stack([Q - s * h[:, None], Q + s * h[:, None]], 1); a = np.arange(n) * 2; g.add(V, np.c_[a, a + 1, a + 3, a + 2], np.asarray(c) * R(.8, 1.2))


def fern(g, kind, k):
    c0 = rgb(92, 122, 52) if kind == "bracken" else rgb(70, 108, 48); st = rgb(128, 118, 60) if kind == "bracken" else rgb(96, 92, 48); P = curve((0, 0, 0), (R(-.05, .05), 1, 0), .97, 0, R(-.25, .25), 30, .02); tube(g, P, .006, .0015, st); N = 8 if kind == "bracken" else 17; first = .34 if kind == "bracken" else .2
    for j in range(N):
        t = first + (1 - first) * (j / N) ** .92; p = P[min(int(t * 30), 29)]; u = (t - first) / (1 - first); L = (.47 * (1 - u) ** 1.15 + .02) if kind == "bracken" else .235 * (math.sin(math.pi * (.30 + .70 * u)) ** .8 + .02); a = math.radians(R(60, 72) if kind == "bracken" else R(66, 76))
        for sd in (-1, 1):
            q = curve(p, (sd * math.sin(a), math.cos(a), R(-.15, .1)), L, .25, 0, 12, .03); tube(g, q, .0022, .0007, st); m = max(3, int(L / (.036 if kind == "bracken" else .0165)))
            for i in range(m):
                w = .04 + .95 * i / m; b = q[min(int(w * 12), 11)] + (q[min(int(w * 12) + 1, 12)] - q[min(int(w * 12), 11)]) * (w * 12 % 1); T = nrm(q[-1] - q[0]); X = np.array([-T[1], T[0], 0]); l = (.092 * (L / .47) ** .7 if kind == "bracken" else .038 * (L / .235) ** .6) * (1 - w) ** .55 + .006
                for e in (-1, 1):
                    dd = T * .55 + X * e * .85 + [0, 0, R(-.15, .15)]
                    if kind == "bracken" and l > .03:
                        lobe(g, b, dd, l, l * .13, c0); T2 = nrm(dd); X2 = np.array([-T2[1], T2[0], 0]); nn = max(3, int(l / .0105)); [lobe(g, b + T2 * l * (h + .3) / nn, T2 * .6 + X2 * f, (.0155 * (1 - h / nn) + .004) * (l / .09) ** .5, .0052, c0, 3) for h in range(nn) for f in (-1, 1)]
                    else: lobe(g, b, dd, l, l * (.2 if kind == "bracken" else .2), c0)


def grass(g, k):
    """k: 0 tall tuft, 1 short tuft, 2 tuft with seed heads, 3 fine mixed tuft with dry blades."""
    n, h = ((58, .95), (80, .55), (40, .70), (95, .72))[k]
    for i in range(n): x = rng.normal(0, .075); a = rng.normal(0, .20) + x * 1.6; leaf(g, "grass", (x, -.01, R(-.12, .12)), (math.sin(a), math.cos(a), R(-.1, .1)), h * R(.55, 1.04), R(-.9, .9), R(.2, 1.3), 0, R(.6, 1.2) * (1 if rng.random() > (.06 if k != 3 else .3) else 1.4), None, 1 if rng.random() > (.07 if k != 3 else .22) else 2, R(.7, 1.2) if k != 3 else .6, True)
    if k in (2, 3):
        for i in range(9 if k == 2 else 4): x = rng.normal(0, .07); a = rng.normal(0, .16) + x; leaf(g, "seed", (x, 0, R(-.1, .15)), (math.sin(a), math.cos(a), 0), R(.78, .98), R(-.3, .3), R(0, .3), 0, R(.8, 1.1), None, 3, 1., True)


def flower(g, k):
    """k: 0 New England aster, 1 goldenrod, 2 oxeye daisy, 3 black-eyed Susan."""
    st = rgb(92, 104, 58); lf = rgb(84, 108, 54); yl = (rgb(226, 178, 34), rgb(238, 200, 70)); n = (9, 8, 9, 8)[k]
    for i in range(n):
        x = rng.normal(0, .06); a = rng.normal(0, .17) + x; H = R(.62, .92); P = curve((x, 0, R(-.1, .1)), (math.sin(a), math.cos(a), 0), H, .15, R(-.2, .2), 14, .06); tube(g, P, .0034, .0018, st)
        for j in range(22 if k < 2 else 6): t = R(.08, .88 if k < 2 else .5); p = P[int(t * 14)]; b = R(0, 6.28); lobe(g, p, (math.cos(b), .55, math.sin(b) * .8), R(.06, .11) * (1.15 - t * .6), .0085 if k < 2 else .011, lf, 6, R(.1, .9))
        if k == 1:
            for j in range(15):      # arching plumes of tiny yellow heads
                t = .60 + .40 * j / 14; p = P[min(int(t * 14), 14)]; b = R(0, 6.28); q = curve(p, (math.cos(b), .55, math.sin(b)), .17 * (1 - t) ** .6 + .035, -.5, 0, 6, .08); tube(g, q, .001, .0006, st)
                for e in range(34): m = R(.1, 1); h = q[min(int(m * 6), 6)] + rng.normal(0, .006, 3); lobe(g, h + [0, .003, .004], rng.normal(0, 1, 3) + [0, .8, 0], R(.009, .016), .0046, yl[rng.integers(2)], 3)
        else:
            for j in range(7 if k == 0 else 1):
                t = R(.72, 1.) if j else 1.; p = P[min(int(t * 14), 14)]; b = R(0, 6.28); q = curve(p, (math.cos(b) * .9, 1, math.sin(b) * .9), R(.04, .13) if k == 0 else .01, .2, 0, 4); tube(g, q, .0016, .001, st); L = R(.062, .082) if k == 0 else R(.085, .11); d = nrm(np.array([R(-.6, .6), 1, R(-1., .2)])); s = nrm(np.cross(d, [0, 0, 1.])); leaf(g, ("aster", 0, "daisy", "susan")[k], q[-1] - d * L * .5 + [0, 0, .05], d, L, R(-.5, .5), R(-.2, .5), 0, R(.85, 1.1), None, 5, 1, True)


def blue(g, S, k): broad(g, "blueberry", S, .034, (116, 96, 60), False, (9, 6), 48, .4, k, 6)


ATLAS = dict(     # name: (resolution, card size m, builder, leaf sheets by material index)
    sugarmaple=(2048, .60, lambda g, k: broad(g, "sugarmaple", .60, .175, (112, 96, 80), True, (3, 2), 55, .7, k, 4), ["sugarmaple"]), redmaple=(2048, .55, lambda g, k: broad(g, "redmaple", .55, .145, (126, 84, 72), True, (3, 2), 55, .7, k, 5), ["redmaple"]),
    paperbirch=(2048, .50, lambda g, k: broad(g, "paperbirch", .50, .090, (96, 70, 54), False, (7, 5), 48, .6, k, 6), ["paperbirch"]), redoak=(2048, .60, lambda g, k: broad(g, "redoak", .60, .20, (108, 92, 78), False, (6, 5), 50, .5, k, 4), ["redoak"]),
    whitepine=(2048, .62, lambda g, k: conifer(g, .62, "whitepine", k), []), whitespruce=(2048, .70, lambda g, k: conifer(g, .70, "whitespruce", k), []), hemlock=(2048, .62, lambda g, k: conifer(g, .62, "hemlock", k), []), juniper=(1024, .28, lambda g, k: conifer(g, .28, "juniper", k), []),
    serviceberry=(1024, .34, lambda g, k: broad(g, "serviceberry", .34, .068, (112, 94, 84), False, (6, 4), 48, .5, k, 5), ["serviceberry"]), dogwood=(1024, .36, lambda g, k: broad(g, "dogwood", .36, .095, (150, 46, 40), True, (4, 2), 50, .6, k, 4), ["dogwood"]), blueberry=(1024, .20, lambda g, k: blue(g, .20, k), ["blueberry"]),
    sweetfern=(1024, .30, lambda g, k: broad(g, "sweetfern", .30, .105, (110, 84, 60), False, (9, 6), 42, .4, k, 5), ["sweetfern"]), woodfern=(2048, .75, lambda g, k: fern(g, "woodfern", k), []), bracken=(2048, .95, lambda g, k: fern(g, "bracken", k), []),
    grass=(2048, .60, grass, ["grass", "grass:dry", "seed"]), wildflowers=(2048, .80, lambda g, k: flower(g, k), ["grass", "grass", "seed", "@"]))


def material(name, sheet, normal):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); N = t.nodes.new; K = t.links.new; out = N("ShaderNodeOutputMaterial"); em = N("ShaderNodeEmission"); at = N("ShaderNodeAttribute"); at.attribute_name = "Col"; tx = None
    if sheet:
        sh, _, dry = sheet.partition(":"); tx = N("ShaderNodeTexImage"); tx.image = bpy.data.images.load(str(B / f"leaves_{sh}.png"), check_existing=True); tx.interpolation = "Cubic"
    if normal:
        ge = N("ShaderNodeNewGeometry"); src = ge.outputs["Normal"]
        if tx: bw = N("ShaderNodeRGBToBW"); K(tx.outputs[0], bw.inputs[0]); bu = N("ShaderNodeBump"); bu.inputs["Strength"].default_value = .35; bu.inputs["Distance"].default_value = .004; K(bw.outputs[0], bu.inputs["Height"]); src = bu.outputs[0]
        sp = N("ShaderNodeSeparateXYZ"); K(src, sp.inputs[0]); sg = N("ShaderNodeMath"); sg.operation = "SIGN"; K(sp.outputs[2], sg.inputs[0]); sc = N("ShaderNodeVectorMath"); sc.operation = "SCALE"; K(src, sc.inputs[0]); K(sg.outputs[0], sc.inputs["Scale"]); ma = N("ShaderNodeVectorMath"); ma.operation = "MULTIPLY_ADD"; ma.inputs[1].default_value = (.5,) * 3; ma.inputs[2].default_value = (.5,) * 3; K(sc.outputs[0], ma.inputs[0]); K(ma.outputs[0], em.inputs[0])
    else:
        mx = N("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1; K(at.outputs[0], mx.inputs[6]); K(tx.outputs[0], mx.inputs[7]) if tx else mx.inputs[7].__setattr__("default_value", (1, 1, 1, 1)); c = mx.outputs[2]
        if sheet and sheet.endswith(":dry"): d = N("ShaderNodeMix"); d.data_type = "RGBA"; d.blend_type = "MULTIPLY"; d.inputs[0].default_value = 1; K(c, d.inputs[6]); d.inputs[7].default_value = (2.6, 1.25, 1.5, 1); c = d.outputs[2]
        ao = N("ShaderNodeAmbientOcclusion"); ao.inputs["Distance"].default_value = .12; ao.samples = 4; mp = N("ShaderNodeMapRange"); mp.inputs[3].default_value = .45; K(ao.outputs["AO"], mp.inputs[0]); a = N("ShaderNodeMix"); a.data_type = "RGBA"; a.blend_type = "MULTIPLY"; a.inputs[0].default_value = 1; K(c, a.inputs[6]); K(mp.outputs[0], a.inputs[7]); K(a.outputs[2], em.inputs[0])
    if tx: tr = N("ShaderNodeBsdfTransparent"); mi = N("ShaderNodeMixShader"); th = N("ShaderNodeMath"); th.operation = "GREATER_THAN"; th.inputs[1].default_value = .5; K(tx.outputs[1], th.inputs[0]); K(th.outputs[0], mi.inputs[0]); K(tr.outputs[0], mi.inputs[1]); K(em.outputs[0], mi.inputs[2]); K(mi.outputs[0], out.inputs[0])
    else: K(em.outputs[0], out.inputs[0])
    return m


def bake(name):
    res, S, fn, sheets = ATLAS[name]; bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; objs = []; size = []; mats = []; global rng; rng = np.random.default_rng(sum(map(ord, name)))
    for k in range(4):
        g = Geo(); fn(g, k); V = np.concatenate(g.v); x0, y0 = k % 2 + .5, 1 - k // 2; fit = min(.487 / np.abs(V[:, 0]).max(), .975 / V[:, 1].max()); V = V * fit + (0, .008, 0); V[:, 1] = np.maximum(V[:, 1], .002); size.append(round(S / fit, 4)); V = V + (x0, y0, 0); me = bpy.data.meshes.new(f"{name}{k}"); F = np.concatenate(g.f); me.from_pydata(V.tolist(), [], F.tolist()); mats.append(np.concatenate(g.m)); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); ca = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT"); C = np.concatenate(g.c); ca.data.foreach_set("color", np.c_[C, np.ones(len(C))].ravel()); uv = me.uv_layers.new(name="UVMap"); U = np.concatenate(g.uv); uv.data.foreach_set("uv", U[F.ravel()].ravel()); o = bpy.data.objects.new(me.name, me); sc.collection.objects.link(o); objs.append(o); print(name, k, "faces", len(F), "extent", V.min(0).round(2) - (x0, y0, 0), V.max(0).round(2) - (x0, y0, 0))
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); cam.data.type = "ORTHO"; cam.data.ortho_scale = 2; cam.location = (1, 1, 5); sc.collection.objects.link(cam); sc.camera = cam; sc.render.engine = "CYCLES"; p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "OPTIX"; p.get_devices(); [setattr(d, "use", d.type == "OPTIX") for d in p.devices]; sc.cycles.device = "GPU"
    sc.cycles.samples = 64; sc.cycles.use_denoising = False; sc.cycles.use_adaptive_sampling = False; sc.cycles.pixel_filter_type = "BOX"; sc.cycles.filter_width = 1.0; sc.cycles.transparent_max_bounces = 64; sc.render.film_transparent = True; sc.render.resolution_x = sc.render.resolution_y = res; sc.view_settings.view_transform = "Raw"; s = sc.render.image_settings; s.file_format = "OPEN_EXR"; s.color_mode = "RGBA"; s.color_depth = "16"
    json.dump(size, open(B / f"card_{name}.json", "w"))
    for ps in ("color", "normal"):
        ms = [material("plain" + ps, None, ps == "normal")] + [material(x + ps, x, ps == "normal") for x in [sheets_ for sheets_ in sheets if sheets_ != "@"]]
        for k, o in enumerate(objs):
            o.data.materials.clear(); [o.data.materials.append(m) for m in ms]
            if "@" in sheets: o.data.materials.append(material("fl" + ps, ("aster", "aster", "daisy", "susan")[k], ps == "normal")); o.data.materials.append(o.data.materials[-1])
            o.data.polygons.foreach_set("material_index", np.minimum(mats[k], len(o.data.materials) - 1)); o.data.update()
        sc.render.filepath = str(B / f"card_{name}_{ps}.exr"); bpy.ops.render.render(write_still=True); im = bpy.data.images.load(sc.render.filepath); a = np.empty(res * res * 4, "f4"); im.pixels.foreach_get(a); np.save(B / f"card_{name}_{ps}.npy", a.reshape(res, res, 4)[::-1].astype("f2")); bpy.data.images.remove(im); Path(sc.render.filepath).unlink()


a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
for n in a or ATLAS: bake(n)
