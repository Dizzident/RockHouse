"""Bark textures: T_<species>_bark{,_normal,_rough}.png. u 0..0.75 = trunk bark (meshes mirror inside it, so it need not tile across), u 0.78..1 = smooth twig bark. v tiles."""
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as nd
from world import OUT
S, T = OUT / "_src", OUT / "textures"; N = 1024; lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4); srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.clip(c, 0, None) ** (1 / 2.4) - .055)


def load(a, k, n=N): p = next((S / a).glob(f"*_{k}.jpg")); return np.asarray(Image.open(p).convert("RGB").resize((n, n), Image.LANCZOS)) / 255.


def grade(c, mean, keep=.5, gam=1.):
    g = lin(c); l = g @ (.2126, .7152, .0722); t = lin(np.array(mean) / 255.); r = (l / l.mean())[..., None] ** gam; return np.clip(keep * g / g.mean((0, 1)) * t * r ** (1 - 1 / max(gam, 1e-3)) + (1 - keep) * t * r, 0, 1)


def tnoise(shape, f, seed): r = np.random.default_rng(seed).normal(size=shape); g = nd.gaussian_filter(r, f, mode="wrap"); return g / g.std()


def normal(h, k): gy, gx = np.gradient(np.pad(h, 2, mode="wrap")); n = np.dstack([-gx * k, gy * k, np.ones_like(gx)])[2:-2, 2:-2]; return n / np.linalg.norm(n, axis=2, keepdims=True)


def birch():
    """Paper birch: chalky white sheets, long thin lenticels, torn curls showing tan inner bark, black chevrons at old branch scars."""
    h, w = N, int(N * .75); rng = np.random.default_rng(4); yy, xx = np.mgrid[0:h, 0:w]; base = .90 + .028 * tnoise((h, w), (3, 46), 1) + .03 * tnoise((h, w), (60, 90), 2) + .012 * tnoise((h, w), (1, 9), 3); col = base[..., None] * np.array([.93, .905, .86]); hgt = .25 * tnoise((h, w), (4, 60), 5)
    warm = np.clip(tnoise((h, w), (22, 70), 6) - .9, 0, 1)[..., None]; col = col * (1 - warm * .55) + np.array([.80, .62, .47]) * warm * .55; dk = np.zeros((h, w))
    for _ in range(520):
        x, y, L, t = rng.uniform(0, w), rng.uniform(0, h), rng.gamma(2., 15) + 8, rng.uniform(1., 2.7); dy = np.abs((yy - y - 2.5 * np.sin(xx / 60 + x) + h / 2) % h - h / 2); dx = np.abs(xx - x); m = dy < 8; dk[m] = np.maximum(dk[m], (np.clip(1.3 - dy / t, 0, 1) * np.clip((L - dx) / 6, 0, 1))[m] * rng.uniform(.5, .95))
    for _ in range(9):                                                   # branch scars
        x, y, r = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(16, 40); dy = (yy - y + h / 2) % h - h / 2; dx = xx - x; e = np.hypot(dx / (r * .8), dy / (r * .55)); v = np.abs(dy + np.abs(dx) * -.42 + r * .3) / (r * .16) + np.abs(dx) / (r * 2.6) * 1.2; q = np.maximum(np.clip(1.5 - 1.5 * e, 0, 1), np.clip(1.6 - v - .25 * tnoise((h, w), 3, 70), 0, 1)); dk = np.maximum(dk, q * .97)
    pe = tnoise((h, w), (7, 80), 9); edge = np.clip((np.abs(pe - 1.15) < .07).astype(float), 0, 1); edge = nd.gaussian_filter(edge, .8); col = col * (1 - .5 * edge[..., None]) + np.array([.55, .38, .27]) * .5 * edge[..., None]; col = col * (1 - dk[..., None]) + np.array([.085, .07, .062]) * dk[..., None]; hgt = hgt + .7 * nd.gaussian_filter((pe > 1.15).astype(float), 1) - 1.1 * nd.gaussian_filter(dk, 1.2); return lin(np.clip(col, 0, 1)), normal(hgt, 1.1), np.clip(.62 + .25 * dk, 0, 1)


def twig(mean, seed):
    h, w = N, int(N * .25); l = 1 + .10 * tnoise((h, w), (26, 3), seed) + .06 * tnoise((h, w), 2, seed + 1); d = np.clip(tnoise((h, w), (1.2, 5), seed + 2) - 1.9, 0, 1); c = lin(np.array(mean) / 255.) * np.clip(l, .5, 1.6)[..., None]; return c * (1 + .9 * d[..., None]), normal(.3 * l + .25 * d, 1.2), np.full((h, w), .8)


#        source    mean sRGB        hue kept  contrast  twig sRGB
SP = dict(whitepine=("Bark001", (98, 90, 82), .35, 1.25, (108, 92, 72)), hemlock=("Bark014", (104, 82, 66), .6, 1.1, (104, 82, 62)), whitespruce=("Bark004", (124, 112, 102), .45, 1.1, (122, 98, 74)), sugarmaple=("Bark007", (126, 120, 110), .3, 1.15, (112, 96, 84)),
          redmaple=("Bark002", (132, 124, 116), .15, 1.3, (118, 88, 80)), redoak=("Bark012", (96, 90, 82), .22, 1.2, (104, 92, 82)), paperbirch=(None, None, None, None, (92, 66, 54)), shrub=("Bark002", (112, 98, 86), .3, 1., (118, 92, 78)))
for sp, (src, mean, keep, gam, tw) in SP.items():
    if sys.argv[1:] and sp not in sys.argv[1:]: continue
    if src: c = grade(load(src, "Color"), mean, keep, gam)[:, :int(N * .75)]; n = load(src, "NormalGL")[:, :int(N * .75)] * 2 - 1; r = load(src, "Roughness")[:, :int(N * .75), 0]
    else: c, n, r = birch()
    c2, n2, r2 = twig(tw, len(sp)); k = int(N * .015); c, n, r = (np.concatenate([a, b], 1) for a, b in ((c, c2), (n, n2), (r, r2))); n = n / np.linalg.norm(n, axis=2, keepdims=True)
    for a, s in ((srgb(np.clip(c, 0, 1)), ""), (n * .5 + .5, "_normal"), (r, "_rough")): Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype("u1")).save(T / f"T_{sp}_bark{s}.png")
    print(sp, "mean linear", c[:, :700].mean((0, 1)).round(3))
