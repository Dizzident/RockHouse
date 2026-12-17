"""Cut single scanned leaves out of the CC0 atlases, stand them upright, grade them to a summer albedo, and pack them in sheets for cards.py."""
import json
import numpy as np
from PIL import Image
from scipy import ndimage as nd
from world import OUT

SRC, B = OUT / "_src", OUT / "_build"; C = 512
# sheet: (source atlas, leaf numbers, quarter turns, target mean sRGB, how much of the scan's own hue variation to keep)
S = dict(sugarmaple=("LeafSet010", [0, 1, 2, 3], 0, (84, 112, 46), .55), redmaple=("LeafSet010", [0, 2, 3, 2], 0, (86, 112, 62), .4), paperbirch=("LeafSet014", [0, 1, 2, 3, 4, 5], 0, (98, 124, 56), .5), redoak=("LeafSet030", [0, 3, 8, 9, 13, 14, 12, 5], 3, (74, 98, 42), .12),
         serviceberry=("LeafSet024", [0, 1, 2, 3, 4, 5], 0, (84, 112, 62), .6), dogwood=("LeafSet018", [0, 1, 2], 0, (88, 116, 54), .6), blueberry=("LeafSet022", [1, 2, 3, 5], 0, (82, 108, 66), .6), sweetfern=("LeafSet020", [0, 2, 4], 0, (92, 108, 58), .5),
         grass=("Foliage001", [0, 2, 3, 5, 6, 8, 1, 7], 0, (104, 122, 62), .7), seed=("Foliage002", [0, 1, 2, 3], 0, None, 1), daisy=("FlowerSet001", [0, 1, 2, 3, 4, 5], 0, None, 1))
lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4); srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.clip(c, 0, None) ** (1 / 2.4) - .055)


def leaves(a):
    c = np.asarray(Image.open(SRC / a / f"{a}_2K-JPG_Color.jpg").convert("RGB")) / 255.; o = np.asarray(Image.open(SRC / a / f"{a}_2K-JPG_Opacity.jpg").convert("L")) / 255.; h = o[::2, ::2] > .35; l, n = nd.label(nd.binary_dilation(h, iterations=2)); bx = nd.find_objects(l); z = nd.sum(h, l, range(1, n + 1)); out = []
    for i in range(n):
        if z[i] < 600: continue
        y, x = bx[i]; sl = (slice(y.start * 2, y.stop * 2), slice(x.start * 2, x.stop * 2)); m = np.kron(l[y, x] == i + 1, np.ones((2, 2)))[:sl[0].stop - sl[0].start, :sl[1].stop - sl[1].start]; cc, oo = c[sl], o[sl]; m = m[:oo.shape[0], :oo.shape[1]]; out.append((cc, oo * m))
    return out


def main():
    B.mkdir(parents=True, exist_ok=True); info = {}
    for nm, (a, ids, q, tgt, keep) in S.items():
        L = leaves(a); n = len(ids); nc = 4; nr = -(-n // nc); sheet = np.zeros((nr * C, nc * C, 4)); cells = []
        for k, i in enumerate(ids):
            c, o = L[i]; c, o = np.rot90(c, q), np.rot90(o, q); s = (C - 12) / max(o.shape); sz = (max(1, round(o.shape[1] * s)), max(1, round(o.shape[0] * s))); g = lin(c); m = o > .5
            if tgt is not None:
                lum = g @ (.2126, .7152, .0722); t = lin(np.array(tgt) / 255); r = np.clip(lum / lum[m].mean(), .35, 2.2)[..., None] ** .85; own = g / g[m].mean(0) * t; g = keep * np.clip(own, 0, t * 2.6) + (1 - keep) * t * r
            e = nd.distance_transform_edt(~m, return_distances=False, return_indices=True); g = g[tuple(e)]                # bleed colour past the edge
            im = np.dstack([np.asarray(Image.fromarray((srgb(np.clip(g[..., j], 0, 1)) * 255).astype("u1")).resize(sz, Image.LANCZOS)) / 255 for j in range(3)] + [np.asarray(Image.fromarray((o * 255).astype("u1")).resize(sz, Image.LANCZOS)) / 255]); y0, x0 = k // nc * C + 6, k % nc * C + 6; sheet[y0:y0 + sz[1], x0:x0 + sz[0]] = im
            b = np.flatnonzero(o[-max(4, o.shape[0] // 60):].max(0) > .5); cells.append(dict(u0=x0 / (nc * C), v1=1 - y0 / (nr * C), u1=(x0 + sz[0]) / (nc * C), v0=1 - (y0 + sz[1]) / (nr * C), aspect=o.shape[1] / o.shape[0], base=float(b.mean() / o.shape[1]) if len(b) else .5))
        Image.fromarray((np.clip(sheet, 0, 1) * 255).astype("u1")).save(B / f"leaves_{nm}.png"); info[nm] = cells
    d = np.asarray(Image.open(B / "leaves_daisy.png")) / 255.; c = d[..., :3]; sat = c.max(-1) - c.min(-1); pet = (1 - np.clip((sat - .2) / .15, 0, 1))[..., None]; lum = c.mean(-1, keepdims=True)                    # recolour the daisy scans: New England aster, black-eyed Susan
    for nm, p, q in (("aster", (.56, .42, .78), (.95, .8, .5)), ("susan", (1., .70, .07), (.22, .13, .08))): Image.fromarray((np.clip(np.dstack([pet * lum ** 1.6 * p + (1 - pet) * c * q, d[..., 3]]), 0, 1) * 255).astype("u1")).save(B / f"leaves_{nm}.png"); info[nm] = info["daisy"]
    json.dump(info, open(B / "leaves.json", "w"))


main()
