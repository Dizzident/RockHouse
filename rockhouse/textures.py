"""Seamless textures for viewers that cannot run Blender's procedural materials: uv run python -m rockhouse.textures -> out/textures/*.jpg
Noise is filtered in the frequency domain, so every image tiles exactly."""
import numpy as np
from PIL import Image
from .model import ROOT

OUT = ROOT / "out" / "textures"; N = 1024
# material: tile size in metres (u, v), used by the exporter for UVs
TILE = {"soapstone": (2, 2), "granite": (1, 1), "sandstone": (2.2, 1.2), "ashlar": (1, 1), "oak_floor": (4.2, 1.44), "oak": (1.6, .8), "wood": (1.6, .8), "oak_door": (1.6, .8), "lumber": (1.6, .8), "flags": (1.82, 1.22), "counter": (.8, .8), "logs": (.6, .6), "embers": (.6, .6), "ground": (9, 9), "fabric": (.5, .5), "rug": (.8, .8)}


def noise(rng, sx, sy=None, p=1.0):
    """Periodic gaussian noise with correlation length sx, sy pixels, scaled to 0..1 by rank."""
    sy = sy or sx; f = np.fft.fft2(rng.standard_normal((N, N))); kx, ky = np.fft.fftfreq(N), np.fft.fftfreq(N)[:, None]
    z = np.fft.ifft2(f * np.exp(-2 * np.pi ** 2 * ((kx * sx) ** 2 + (ky * sy) ** 2) * p)).real; r = np.empty(N * N); r[np.argsort(z, axis=None)] = np.linspace(0, 1, N * N); return r.reshape(N, N)


def lerp(t, *stops):
    P = [s[0] for s in stops]; return np.stack([np.interp(t, P, [s[1][i] for s in stops]) for i in range(3)], -1)


def grid(nx, ny, w, half=True):
    """Running-bond cells: id map and joint mask. nx cells across, ny rows up, joint w pixels."""
    y, x = np.mgrid[0:N, 0:N]; row = (y * ny // N); xs = (x + (row % 2) * (N / nx / 2 if half else 0)) % N; c = (xs * nx / N).astype(int); fx = xs % (N / nx); fy = y % (N / ny); return row * nx + c, (fx < w) | (fy < w)


def save(name, a): Image.fromarray((np.clip(a, 0, 1) * 255).astype("u1")[::-1]).save(OUT / f"{name}.jpg", quality=92)


def cells(rng, n, stretch=(1, 1)):
    """Periodic Voronoi on the N x N tile: nearest and second-nearest seed distances (pixels) and the nearest seed's id."""
    from scipy.spatial import cKDTree
    P = rng.uniform(0, N, (n, 2)); sx, sy = stretch; Q = np.concatenate([P + (i * N, j * N) for i in (-1, 0, 1) for j in (-1, 0, 1)]); ids = np.tile(np.arange(n), 9)
    y, x = np.mgrid[0:N, 0:N]; d, k = cKDTree(Q * (1 / sx, 1 / sy)).query(np.c_[x.ravel() / sx, y.ravel() / sy], 2); return d[:, 0].reshape(N, N), d[:, 1].reshape(N, N), ids[k[:, 0]].reshape(N, N)


def embers_logs(rng):
    """The fire's bed and logs (rockhouse.heater: EMBERS, LOGS), 0.6 m tiles. Colour is albedo and, scaled, glow (Unreal GlowTex; Blender's emission):
    embers: broken coals glowing orange-red in their cracks and hollows under a skin of grey ash; logs: charred bark in alligator checks, a few
    of the checks glowing."""
    d1, d2, k = cells(rng, 300); gap = np.clip((d2 - d1) / 6, 0, 1); heat = rng.uniform(0, 1, 300)[k] ** .7; big = noise(rng, 140); fine = noise(rng, 2.5); ash = noise(rng, 9)
    t = np.clip(heat * (.55 + .45 * big) * (.75 + .25 * fine) * (1 - .5 * np.clip(d1 / 40, 0, 1)), 0, 1) * gap ** .6       # each coal hotter inside, the gaps between them dark
    hot = lerp(t, (0, (.03, .026, .024)), (.3, (.30, .045, .01)), (.6, (.80, .20, .03)), (.85, (1.0, .42, .07)), (1, (1.0, .56, .14)))
    cool = ((ash > .84) & (t < .45))[..., None]                                                    # soft grey ash on the cooler coals
    save("embers", np.where(cool, np.array([.36, .35, .33]) * (.6 + .4 * fine[..., None]), hot))
    d1, d2, k = cells(rng, 340, (2.2, 1)); chk = np.clip(1 - (d2 - d1) / 5, 0, 1); lit = (rng.uniform(0, 1, 340)[k] > .8) * np.clip((noise(rng, 90) - .5) / .2, 0, 1)
    char = lerp(.6 * noise(rng, 3) + .4 * (d1 / d1.max()), (0, (.022, .020, .019)), (1, (.075, .068, .062)))
    save("logs", np.where((chk > .35)[..., None], lerp(lit * np.clip((chk - .55) / .45, 0, 1), (0, (.012, .011, .010)), (.5, (.45, .09, .015)), (1, (.95, .36, .06))), char))


def fire(frames=4, n=512, seed=21):
    """The heater's flames: a frames x frames flipbook, n px a frame, looping, for the flame cards (rockhouse.heater.flame_cards) -> fire.png.
    Colour times brightness on black (Unreal adds it, Blender takes its brightness as alpha): deep orange at the root, yellow at the tips,
    redder at the edges, never white. Turbulence is periodic in height and in time, and it climbs two heights a loop, so the last frame runs into the first."""
    T = frames * frames; rng = np.random.default_rng(seed); kt, ky, kx = np.fft.fftfreq(T)[:, None, None], np.fft.fftfreq(n)[None, :, None], np.fft.fftfreq(n // 2)[None, None, :]
    def field(st, sy, sx):
        z = np.fft.ifftn(np.fft.fftn(rng.standard_normal((T, n, n // 2))) * np.exp(-2 * np.pi ** 2 * ((kt * st) ** 2 + (ky * sy) ** 2 + (kx * sx) ** 2))).real
        return (z - z.mean()) / z.std()
    big, small = field(1.2, 46, 26), field(.8, 14, 9); out = np.zeros((frames * n, frames * n, 3), np.float32)
    v = (np.arange(n)[:, None] + .5) / n; u = (np.arange(n)[None, :] + .5) / n - .5
    for f in range(T):
        sh = 2 * n * f // T; B = np.roll(big[f], sh, 0); S = np.roll(small[f], sh, 0)                  # features rise with the flame
        B = np.repeat(B, 2, 1)[:, :n]; S = np.repeat(S, 2, 1)[:, :n]
        xw = u + (.09 * B + .035 * S) * v                                                             # the flame sways more towards its tip
        wd = .27 * np.sqrt(np.clip(v / .05, 0, 1)) * (1 - v) ** .7 + 1e-4; e = np.clip(1 - np.abs(xw) / wd, 0, 1)
        top = sstep((1.0 - v - .30 * B * v - .14 * S) / .28)                                         # tongues break off the top
        tongue = (.5 + .5 * np.cos(2 * np.pi * (xw * 4.2 + .45 * B + .15 * S))) ** 1.5                                  # two or three licks side by side up top
        I = np.clip(e * 2.2 * (1 + .3 * S), 0, 1) ** .7 * top * (1 - sstep((v - .12) / .45) * .95 * (1 - tongue))
        col = lerp(np.clip(v * 1.1, 0, 1), (0, (1.0, .30, .035)), (.4, (1.0, .48, .09)), (.75, (1.0, .64, .16)), (1, (1.0, .74, .22)))
        col = col + (np.array([.80, .14, .02]) - col) * np.clip(1 - e * 2.5, 0, 1)[..., None] * .7   # redder where it thins at the edge
        a = (I * (.85 + .15 * (1 - v)))[..., None] * col; r, c = f // frames, f % frames
        out[r * n:(r + 1) * n, c * n:(c + 1) * n] = a
    srgb = np.where(out <= .0031308, 12.92 * out, 1.055 * np.clip(out, 0, 1) ** (1 / 2.4) - .055)
    Image.fromarray((np.clip(srgb, 0, 1) * 255 + .5).astype("u1")[::-1]).save(OUT / "fire.png")


def sstep(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)


def build():
    from .photo_textures import pale
    OUT.mkdir(parents=True, exist_ok=True); rng = np.random.default_rng(11)
    q, f, b, big = noise(rng, 3.0), noise(rng, 2.6), noise(rng, 1.8), noise(rng, 60)
    def granite(name, light, pink, dark, k=1.0):
        a = lerp(q, (0, np.multiply(light, .80)), (1, np.multiply(light, 1.08))); a = np.where((f > .70)[..., None], np.asarray(pink) * (.92 + .16 * q[..., None]), a); a = np.where((b > .86)[..., None], np.asarray(dark) * (.8 + .4 * q[..., None]), a); save(name, a * k * (.95 + .1 * big[..., None]))
    granite("granite_a", (.73, .72, .70), (.78, .70, .65), (.22, .22, .23)); granite("granite_b", (.62, .62, .63), (.70, .68, .67), (.18, .18, .19)); granite("granite_c", (.76, .68, .64), (.80, .64, .57), (.24, .22, .22)); granite("granite_d", (.70, .69, .68), (.74, .72, .70), (.28, .28, .29))
    granite("granite_roof_a", (.49, .50, .52), (.56, .55, .55), (.16, .16, .17)); granite("granite_roof_b", (.43, .45, .48), (.50, .50, .52), (.14, .14, .16)); granite("granite_roof_c", (.55, .52, .51), (.60, .53, .50), (.18, .17, .17)); granite("granite_roof_d", (.46, .47, .49), (.53, .53, .54), (.15, .15, .16))
    granite("counter", (.55, .56, .58), (.66, .66, .67), (.12, .12, .13))
    bed, spk = noise(rng, 160, 5), noise(rng, 1.4); ids, jt = grid(2, 2, 4); tint = rng.uniform(.90, 1.06, 16)[ids]
    a = lerp(.65 * bed + .35 * spk, (0, (.72, .56, .38)), (.5, (.80, .66, .47)), (1, (.88, .76, .58))) * tint[..., None]; a = pale(a); save("sandstone", np.where(jt[..., None], a * .55, a))
    def wood(name, c0, c1, planks=None):
        g = .6 * noise(rng, 190, 7) + .4 * noise(rng, 60, 1.6); a = lerp(g, (.1, c0), (.9, c1))
        if planks: ids, jt = grid(2, planks, 2); t = rng.uniform(.84, 1.08, 2 * planks)[ids]; a = np.where(jt[..., None], a * .45, a * t[..., None])
        save(name, a)
    wood("oak_floor", (.58, .42, .27), (.74, .57, .39), 8); wood("oak", (.60, .43, .28), (.75, .57, .39)); wood("wood", (.42, .28, .18), (.56, .40, .27)); wood("oak_door", (.50, .34, .21), (.64, .46, .30)); wood("lumber", (.76, .65, .48), (.87, .77, .60))
    ids, jt = grid(2, 2, 4); a = lerp(q, (0, (.60, .59, .58)), (1, (.74, .73, .71))); a = np.where((b > .88)[..., None], a * .7, a) * rng.uniform(.93, 1.04, 4)[ids][..., None]; save("flags", np.where(jt[..., None], a * .6, a))
    g1, g2, r1 = noise(rng, 2, 4), noise(rng, 14), noise(rng, 90); a = lerp(.6 * g1 + .4 * g2, (0, (.16, .21, .09)), (1, (.36, .41, .20))); rock = lerp(g2, (0, (.42, .41, .40)), (1, (.58, .55, .53))); m = np.clip((r1 - .74) / .04, 0, 1)[..., None]; save("ground", a * (1 - m) + rock * m)
    y, x = np.mgrid[0:N, 0:N]; wv = .5 + .25 * np.sin(x * 2 * np.pi / 8) * np.sin(y * 2 * np.pi / 8); save("weave", np.repeat((.86 + .14 * (.6 * wv + .4 * spk))[..., None], 3, -1))
    # oiled soapstone (the heater), a 2 m tile: Blender's material in sRGB (its linear grey-green .085-.20 reads .32-.49): soft clouding, fine mottle,
    # and thin pale talc veins, drawn out and fading in and out so they never close into rings
    cl, mo, vn, vm = noise(rng, 110), noise(rng, 5), noise(rng, 150, 45), noise(rng, 220); a = lerp(.75 * cl + .25 * mo, (0, (.31, .36, .35)), (.5, (.39, .44, .42)), (1, (.48, .53, .51)))
    vein = np.clip(1 - np.abs(vn - .5) / .007, 0, 1) ** 1.5 * np.clip((vm - .5) / .18, 0, 1); save("soapstone", a + (np.array([.58, .63, .61]) - a) * (.38 * vein)[..., None])
    save("ashlar", pale(lerp(.65 * bed + .35 * spk, (0, (.72, .56, .38)), (.5, (.80, .66, .47)), (1, (.88, .76, .58)))))        # the exposed walls' dressed faces: no joints (theirs are geometry), 1 m tile
    embers_logs(rng); fire()
    from . import photo_textures as ph                                                                                   # and the joint-free photo for Blender and Unreal
    if not (ph.DST / "P_ashlar.jpg").exists() and (ph.src("sandstone_blocks_08") / "color.jpg").exists(): ph.ashlar()
    return sorted(OUT.glob("*.jpg"))


if __name__ == "__main__": print(len(build()), "textures in", OUT)
