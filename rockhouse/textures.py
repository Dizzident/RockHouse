"""Seamless textures for viewers that cannot run Blender's procedural materials: uv run python -m rockhouse.textures -> out/textures/*.jpg
Noise is filtered in the frequency domain, so every image tiles exactly."""
import numpy as np
from PIL import Image
from .model import ROOT

OUT = ROOT / "out" / "textures"; N = 1024
# material: tile size in metres (u, v), used by the exporter for UVs
TILE = {"soapstone": (2, 2), "granite": (1, 1), "sandstone": (2.2, 1.2), "ashlar": (1, 1), "oak_floor": (4.2, 1.44), "oak": (1.6, .8), "wood": (1.6, .8), "oak_door": (1.6, .8), "lumber": (1.6, .8), "flags": (1.82, 1.22), "counter": (.8, .8), "ground": (9, 9), "fabric": (.5, .5), "rug": (.8, .8)}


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


def build():
    OUT.mkdir(parents=True, exist_ok=True); rng = np.random.default_rng(11)
    q, f, b, big = noise(rng, 3.0), noise(rng, 2.6), noise(rng, 1.8), noise(rng, 60)
    def granite(name, light, pink, dark, k=1.0):
        a = lerp(q, (0, np.multiply(light, .80)), (1, np.multiply(light, 1.08))); a = np.where((f > .70)[..., None], np.asarray(pink) * (.92 + .16 * q[..., None]), a); a = np.where((b > .86)[..., None], np.asarray(dark) * (.8 + .4 * q[..., None]), a); save(name, a * k * (.95 + .1 * big[..., None]))
    granite("granite_a", (.73, .72, .70), (.78, .70, .65), (.22, .22, .23)); granite("granite_b", (.62, .62, .63), (.70, .68, .67), (.18, .18, .19)); granite("granite_c", (.76, .68, .64), (.80, .64, .57), (.24, .22, .22)); granite("granite_d", (.70, .69, .68), (.74, .72, .70), (.28, .28, .29))
    granite("granite_roof_a", (.49, .50, .52), (.56, .55, .55), (.16, .16, .17)); granite("granite_roof_b", (.43, .45, .48), (.50, .50, .52), (.14, .14, .16)); granite("granite_roof_c", (.55, .52, .51), (.60, .53, .50), (.18, .17, .17)); granite("granite_roof_d", (.46, .47, .49), (.53, .53, .54), (.15, .15, .16))
    granite("counter", (.55, .56, .58), (.66, .66, .67), (.12, .12, .13))
    bed, spk = noise(rng, 160, 5), noise(rng, 1.4); ids, jt = grid(2, 2, 4); tint = rng.uniform(.90, 1.06, 16)[ids]
    a = lerp(.65 * bed + .35 * spk, (0, (.72, .56, .38)), (.5, (.80, .66, .47)), (1, (.88, .76, .58))) * tint[..., None]; save("sandstone", np.where(jt[..., None], a * .55, a))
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
    save("ashlar", lerp(.65 * bed + .35 * spk, (0, (.72, .56, .38)), (.5, (.80, .66, .47)), (1, (.88, .76, .58))))        # the exposed walls' dressed faces: no joints (theirs are geometry), 1 m tile
    from . import photo_textures as ph                                                                                   # and the joint-free photo for Blender and Unreal
    if not (ph.DST / "P_ashlar.jpg").exists() and (ph.SRC / "sandstone_blocks_08" / "color.jpg").exists(): ph.ashlar()
    return sorted(OUT.glob("*.jpg"))


if __name__ == "__main__": print(len(build()), "textures in", OUT)
