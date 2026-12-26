"""uv run python -m rockhouse.photo_textures   CC0 photographic surfaces for the Unreal version -> out/textures_photo/_src/<asset>_<res>/
Only image files are taken from the downloads, by base name. Each scan comes at 2K or 4K, whichever keeps every slot it feeds at or under
TEXEL m a texel (FOV 85 at 3840 px: one pixel is .72 mm at 1.5 m), see `res` and README "Texture detail at 4K"."""
import io, json, re, ssl, sys, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; DST = ROOT / "out/textures_photo"; SRC = DST / "_src"; UA = {"User-Agent": "Mozilla/5.0 (asset-fetch)"}
CA = next((p for p in ("/etc/ssl/certs/ca-certificates.crt", "/etc/pki/tls/certs/ca-bundle.crt") if Path(p).exists()), None); TLS = ssl.create_default_context(cafile=CA)
get = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=300, context=TLS).read()
TEXEL = .00075                                                              # m a texel at most where it can be had: a pixel at 1.5 m on a 4K screen


NEAR = {"counter": .6, "weave": .6}                                         # m: seen closer than 1.5 m (counter tops, seats); TEXEL scales with the distance


def res(a):
    """2048 or 4096: the scan's size, the smallest that keeps every slot made from it at TEXEL (at its viewing distance) or finer."""
    return 4096 if any(v[0] == a and max(v[1]) / 2048 > TEXEL * NEAR.get(k, 1.5) / 1.5 for k, v in SLOTS.items()) else 2048


def src(a): return SRC / f"{a}_{res(a) // 1024}k"


def polyhaven(a):
    d = src(a)
    if d.exists() and any(d.iterdir()): return a
    f = json.loads(get(f"https://api.polyhaven.com/files/{a}")); d.mkdir(parents=True, exist_ok=True); k_ = f"{res(a) // 1024}k"
    for k, o in (("Diffuse", "color"), ("nor_dx", "normal"), ("Rough", "rough")): (d / f"{o}.jpg").write_bytes(get(f[k][k_]["jpg"]["url"]))
    return a


def ambientcg(a):
    d = src(a)
    if d.exists() and any(d.iterdir()): return a
    z = zipfile.ZipFile(io.BytesIO(get(f"https://ambientcg.com/get?file={a}_{res(a) // 1024}K-JPG.zip"))); d.mkdir(parents=True, exist_ok=True)
    for n in z.namelist():
        for k, o in (("_Color.jpg", "color"), ("_NormalDX.jpg", "normal"), ("_Roughness.jpg", "rough")):
            if Path(n).name.endswith(k): (d / f"{o}.jpg").write_bytes(z.read(n))
    return a


# slot: (asset, tile size in metres (u, v), quarter turns, sRGB tint, joints copied from the generated texture)
SLOTS = {"sandstone": ("sandstone_blocks_08", (3, 3), 0, (1.16, 1.10, 1.00), None), "granite_a": ("Granite002A", (1.1, 1.1), 0, (.80, .80, .82), None), "granite_b": ("Granite001A", (1.1, 1.1), 0, (.86, .89, .93), None), "granite_c": ("Granite005A", (1.3, 1.3), 0, (.88, .89, .87), None), "granite_d": ("Granite002A", (.8, .8), 1, (.69, .68, .68), None),
         "oak": ("oak_veneer_01", (1.8, 1.8), 1, (1.12, 1.05, .98), None), "oak_door": ("oak_veneer_01", (1.8, 1.8), 1, (1.0, .92, .84), None), "wood": ("oak_veneer_01", (1.6, 1.6), 1, (.66, .55, .47), None), "oak_floor": ("WoodFloor051", (2.6, 2.6), 0, (1.22, 1.12, 1.0), None), "flags": ("Granite002A", (1.82, 1.22), 0, (.98, .96, .93), "flags"), "counter": ("Granite003A", (1.4, 1.4), 0, (.62, .62, .64), None), "weave": ("Fabric036", (.5, .5), 0, (1.18, 1.18, 1.18), None),
         "lumber": ("oak_veneer_01", (1.6, 1.6), 1, (1.28, 1.42, 1.5), None),   # pale framing lumber (it had only the 1K procedural)
         "soapstone": ("Marble009", (2, 2), 0, None, None)}                # the heater; colour and roughness made by soapstone()
for k in "abcd": SLOTS[f"granite_roof_{k}"] = (*SLOTS[f"granite_{k}"][:3], tuple(x * .86 for x in SLOTS[f"granite_{k}"][3]), None)


def soapstone(c, r, n):
    """The heater's oiled soapstone from a serpentine scan (Marble009, a dark verde): its pattern kept, its colour moved to the grey-green the
    owner approved (2026-12-19; out/textures/soapstone.jpg, mean sRGB .39 .44 .43), by rank: mottled body, paler cloud, thin pale talc veins and a
    few dark inclusions. Roughness: an oiled satin, about .25 to .42, the talc veins drier than the body. The scan is polished flat, so the relief
    is made here: the soft talc veins worn a hair below the body, and the body's fine grain. Returns (colour, roughness, normal), DirectX green."""
    import numpy as np
    from scipy.ndimage import gaussian_filter
    def rank(x):
        f = x.ravel(); o = np.empty(f.size, np.float32); o[np.argsort(f, kind="stable")] = np.linspace(0, 1, f.size, dtype=np.float32); return o.reshape(x.shape)
    t = rank(c @ np.float32([.3, .59, .11])); g = rank(gaussian_filter(c[..., 1] - (c[..., 0] + c[..., 2]) / 2, 3, mode="wrap")); k = c.shape[0] / 4096
    P, C = [0, .02, .35, .75, .93, .985, 1], np.float32([(.19, .23, .23), (.29, .34, .33), (.36, .41, .40), (.43, .48, .46), (.49, .54, .52), (.58, .63, .60), (.68, .72, .69)])
    a = np.stack([np.interp(t, P, C[:, i]) for i in range(3)], -1).astype(np.float32) + ((g - .5) * np.float32(.03))[..., None] * np.float32([-.4, .8, -.1])
    vein = np.clip((t - .9) / .1, 0, 1); rr = .29 + .10 * vein - .03 * (1 - t) + .08 * (rank(r[..., 0]) - .5)
    h = -.6 * gaussian_filter(vein, 2.5 * k, mode="wrap") + .4 * (gaussian_filter(t, .8 * k, mode="wrap") - gaussian_filter(t, 6 * k, mode="wrap"))
    dy, dx = np.gradient(h); s = .07 / max(float(np.percentile(np.hypot(dx, dy), 98)), 1e-6)   # 98% of the slopes under 4 degrees
    m = np.stack([-dx * s, -dy * s, np.ones_like(h)], -1) + (n - np.float32([0, 0, 1]))                      # DirectX: green is -dh/d(row), rows running down the image
    return a, rr[..., None].astype(np.float32), m


def bedding(c, seed=7):
    """Sandstone as it comes from the quarry: the scan is nearly one flat colour (sd .01), so a wall of it read as painted board (2026-12-22). Adds what a
    3 m tile of bed has: broad paler and rustier clouds, thin laminae along the bed (rows), and grain; a little less yellow. The mean lightness is kept.
    Every stone shows its own part of the tile (export_viewer), so the clouds are what tells one stone from the next."""
    import numpy as np
    from PIL import Image
    from scipy.ndimage import gaussian_filter
    r = np.random.default_rng(seed); H, W = c.shape[:2]
    def noise(n, s):                                                        # periodic, sd 1: made on an n x n grid, blurred s cells (rows, columns), enlarged with its wrap
        a = gaussian_filter(r.standard_normal((n, n)), s, mode="wrap"); a = (a - a.mean()) / a.std(); k = 4; b = np.pad(a, k, mode="wrap").astype(np.float32); m = W // n
        return np.asarray(Image.fromarray(b).resize((b.shape[1] * m, b.shape[0] * m), Image.BICUBIC))[k * m:k * m + H, k * m:k * m + W]
    cloud = noise(256, (17, 22)); rust = noise(256, (12, 20)); lam = (noise(1024, (1.6, 26)) * .5 + noise(1024, (5, 44)) * .5) * np.clip(.5 + .6 * noise(256, (16, 30)), 0, 1.4); grain = noise(2048, .7) if W >= 2048 else 0
    g = c @ np.float32([.3, .59, .11]); c = c + (g[..., None] - c) * np.float32(.16)
    v = 1 + .042 * cloud + .013 * lam + .030 * grain; t = np.clip(rust * .5 + .3, 0, 1.4)[..., None]
    return c * v[..., None] * (1 + t * np.float32([.006, -.024, -.070]))


def pale(c, sat=.42, value=1.12):
    """The pale stone the owner chose (2026-12-22, "avoid gold colors"): the golden sandstone scan with less colour and a little more light. Works on
    linear light; c in sRGB. v2 only: v1 keeps its golden stone (P_sandstone.jpg beside P_sandstone_pale.jpg)."""
    import numpy as np
    c = np.clip(c, 0, 1); l = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4); m = l.max(-1, keepdims=True); l = np.clip((m - (m - l) * sat) * value, 0, 1)
    return np.where(l <= .0031308, l * 12.92, 1.055 * l ** (1 / 2.4) - .055).astype(np.float32)


def convert():
    import numpy as np
    from PIL import Image
    from scipy.ndimage import gaussian_filter
    Image.MAX_IMAGE_PIXELS = None; J = {}
    for slot, (a, size, turn, tint, joints) in SLOTS.items():
        im = lambda n: np.asarray(Image.open(src(a) / f"{n}.jpg").convert("RGB"), np.float32) / 255
        c, n, r = im("color"), im("normal") * 2 - 1, im("rough")[..., :1]; k = c.shape[0] / 2048                 # k: the scan's size against the 2K these steps were tuned on
        for _ in range(turn): c, r, n = np.rot90(c), np.rot90(r), np.rot90(n); n = np.stack([n[..., 1], -n[..., 0], n[..., 2]], -1)     # turning the picture turns the bumps (DirectX green)
        if slot == "soapstone": c, r, n = soapstone(c, r, n)
        else: c = c * np.float32(tint)
        if slot == "sandstone": c = bedding(c)
        if joints:
            g = np.asarray(Image.open(ROOT / f"out/textures/{joints}.jpg").convert("L").resize(c.shape[1::-1], Image.LANCZOS), np.float32) / 255; line = np.zeros(g.shape, np.float32); ok = g < .62 * np.median(g); rows = ok.mean(1) > .55; h, w = g.shape; line[rows] = 1
            for y0, y1 in ((0, h // 2), (h // 2, h)): line[y0:y1][:, ok[y0:y1].mean(0) > .55] = 1
            line = gaussian_filter(line, 1.2 * k, mode="wrap"); line /= max(line.max(), 1e-6)
            c = c * (1 - .62 * line[..., None]); n[..., 0] += np.gradient(line, axis=1) * 2.2 * k; n[..., 1] += np.gradient(line, axis=0) * 2.2 * k; r = r * (1 - line[..., None]) + .9 * line[..., None]
        n /= np.linalg.norm(n, axis=-1, keepdims=True); sv = lambda x, f: Image.fromarray((x.clip(0, 1) * 255 + .5).astype("u1")).save(DST / f, quality=94)
        sv(c, f"P_{slot}.jpg"); slot == "sandstone" and sv(pale(c), "P_sandstone_pale.jpg"); sv(n * .5 + .5, f"P_{slot}_n.png"); sv(np.repeat(r, 3, -1), f"P_{slot}_r.jpg"); J[slot] = size; print(slot, c.shape, f"{max(size) / c.shape[0] * 1000:.2f} mm a texel")
        del c, n, r
    json.dump(J, open(DST / "slots.json", "w"), indent=1); ashlar(); even()
    used = sorted({v[0] for v in SLOTS.values()}); open(DST / "SOURCES.md", "w").write("# Photographic surfaces (CC0 1.0)\n\n" + "\n".join(f"- {a} ({res(a) // 1024}K): https://{'ambientcg.com/view?id=' if a[0].isupper() else 'polyhaven.com/a/'}{a}" for a in used) + "\n")


def even(keep=.35, mean=.245):
    """v2's one granite (owner, 2026-12-25): P_granite_even from P_granite_a, the same scan with only `keep` of its cloudy streaks, so no pattern repeats across a
    wall or the roof, brought to one mid grey (`mean`, linear)."""
    import numpy as np; from PIL import Image; from scipy.ndimage import gaussian_filter
    Image.MAX_IMAGE_PIXELS = None; S = SLOTS["granite_a"][1][0]
    lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4); srgb = lambda l: np.where(l <= .0031308, l * 12.92, 1.055 * np.maximum(l, 1e-6) ** (1 / 2.4) - .055)
    def low(x, cm=1.6):                                                      # x blurred over cm centimetres, the tile's edges joined
        k = 8; H, W = x.shape; b = gaussian_filter(x.reshape(H // k, k, W // k, k).mean((1, 3)), cm / 100 / S * W / k, mode="wrap"); p = 4; q = np.pad(b, p, mode="wrap").astype(np.float32)
        return np.asarray(Image.fromarray(q).resize((q.shape[1] * k, q.shape[0] * k), Image.BICUBIC))[p * k:p * k + H, p * k:p * k + W]
    save = lambda a, n: Image.fromarray((a.clip(0, 1) * 255 + .5).astype("u1")).save(DST / f"P_granite_even{n}.jpg", quality=94)
    c = lin(np.asarray(Image.open(DST / "P_granite_a.jpg").convert("RGB"), np.float32) / 255).astype(np.float32); o = []
    for i in range(3): x = c[..., i]; b = low(x); o.append(x * (b.mean() / b) ** (1 - keep))
    o = np.stack(o, -1); o *= c.mean((0, 1)) / o.mean((0, 1)); o *= mean / o.mean(); save(srgb(o), "")
    r = np.asarray(Image.open(DST / "P_granite_a_r.jpg").convert("L"), np.float32) / 255; b = low(r); save(np.repeat((r + (b.mean() - b) * (1 - keep))[..., None], 3, -1), "_r")
    (DST / "P_granite_even_n.png").write_bytes((DST / "P_granite_a_n.png").read_bytes())
    J = json.load(open(DST / "slots.json")) if (DST / "slots.json").exists() else {}; J["granite_even"] = list(SLOTS["granite_a"][1]); json.dump(J, open(DST / "slots.json", "w"), indent=1)
    return o.mean((0, 1)).round(4).tolist()


def ashlar(asset="sandstone_blocks_08", tint=(1.16, 1.10, 1.00), hw=34, flat=.45):
    """Joint-free dressed sandstone (slot "ashlar", same 3 m tile as "sandstone") for the exposed walls, whose real joints are geometry
    (rockhouse.scene bare_faces). The photo's bed joints and perpends are tracked as dark lines, every block is brought to the mean colour,
    and each joint (hw px either side, arrises included) is filled with the stone of the block beside it, moved across (no mirror images);
    then broad shading (24 px blur) flattened by the power `flat`. Pixel sizes are for a 2K scan and scale with it."""
    import numpy as np
    from PIL import Image
    from scipy.ndimage import gaussian_filter, median_filter
    Image.MAX_IMAGE_PIXELS = None; im = lambda n: np.asarray(Image.open(src(asset) / f"{n}.jpg").convert("RGB"), np.float32) / 255
    c, n, r = im("color"), im("normal") * 2 - 1, im("rough"); H, W = c.shape[:2]; sc = H / 2048; hw = int(round(hw * sc)); L = gaussian_filter(c.mean(-1), 2 * sc, mode="wrap"); hp = L - gaussian_filter(L, 12 * sc, mode="wrap")
    def lines(prof, sep):                                                    # centres of the dark lines in a profile (wrapping)
        out = []
        for i in np.argsort(prof):
            if prof[i] > prof.mean() - 2.5 * prof.std(): break
            if all(min(abs(i - j), len(prof) - abs(i - j)) > sep for j in out): out.append(int(i))
        return sorted(out)
    def track(a, at, lo, hi, step=int(32 * sc), win=int(30 * sc)):                               # the line near `at` across a[lo:hi] (rows of a), strip by strip
        idx = np.arange(lo, hi); P = []
        for k in range(0, len(idx), step):
            q = a[idx[k:k + step] % a.shape[0]].mean(0); w = np.arange(at - win, at + win + 1); P.append(w[np.argmin(q[w % a.shape[1]])])
        P = median_filter(np.array(P, float), 5, mode="wrap" if hi - lo == a.shape[0] else "nearest"); return np.round(np.interp(np.arange(len(idx)), np.arange(len(P)) * step + step / 2, P)).astype(int)
    Y = lines(hp.mean(1), H // 8); beds = [track(hp.T, y, 0, W) for y in Y]; X = []
    for k, y in enumerate(Y):                                                # perpends, course by course
        y1 = Y[(k + 1) % len(Y)] + (H if k + 1 == len(Y) else 0); rows = np.arange(y + 3 * hw, y1 - 3 * hw) % H
        X.append((y, y1, [track(hp, x, y, y1) for x in lines(hp[rows].mean(0), W // 16)]))
    cell = np.zeros((H, W), np.int32); jt = np.zeros((H, W), bool); xs = np.arange(W)
    for k, (y0, y1, P) in enumerate(X):
        for i, yy in enumerate(range(y0, y1)):
            row = yy % H; xc = sorted(int(p[i]) for p in P) or [0]
            for j, x in enumerate(xc): cell[row, np.arange(x, xc[(j + 1) % len(xc)] + (W if j + 1 == len(xc) else 0)) % W] = 100 * k + j
            for x in xc: jt[row, np.arange(x - hw, x + hw + 1) % W] = True
    for yc in beds:
        for t in range(-hw, hw + 1): jt[(yc + t) % H, xs] = True
    m = c.reshape(-1, 3)[~jt.ravel()].mean(0, dtype=np.float64)                 # float64 sums: float32 ones drift by percents over 16M texels
    for q in np.unique(cell):
        sel = cell == q; ok = sel & ~jt; c[sel] *= (m / c[ok].mean(0, dtype=np.float64)).astype(np.float32) if ok.sum() > 100 else 1
    def fill(A, centre, along, other, flip, e=12 * sc):                          # A[centre + t, other] (|t| <= hw) from the stone 3 hw beyond the joint, faded in over e px at each edge
        T = lambda i: (i % A.shape[0], other) if along == 0 else (other, i % A.shape[1])
        for t in range(-hw, hw + 1):
            w = np.clip((hw - abs(t)) / e, 0, 1); A[T(centre + t)] = w * A[T(centre + t - 3 * hw)] + (1 - w) * A[T(centre + t)]
    for y0, y1, P in X:                                                      # perpends within their course, then the bed joints right across
        rows = np.arange(y0, y1) % H
        for p in P:
            for A, f in ((c, None), (n, 0), (r, None)): fill(A, p, 1, rows, f)
    for yc in beds:
        for A, f in ((c, None), (n, 1), (r, None)): fill(A, yc, 0, xs, f)
    Lb = np.stack([gaussian_filter(c[..., i], 24 * sc, mode="wrap") for i in range(3)], -1); c *= (Lb.mean((0, 1), dtype=np.float64).astype(np.float32) / Lb) ** flat           # soften the grey arris bands and seams the fill leaves
    c = pale(bedding(c * np.float32(tint))); n /= np.linalg.norm(n, axis=-1, keepdims=True); sv = lambda x, f: Image.fromarray((x.clip(0, 1) * 255 + .5).astype("u1")).save(DST / f, quality=94)
    sv(c, "P_ashlar.jpg"); sv(n * .5 + .5, "P_ashlar_n.png"); sv(r, "P_ashlar_r.jpg")
    J = json.load(open(DST / "slots.json")) if (DST / "slots.json").exists() else {}; J["ashlar"] = list(SLOTS["sandstone"][1]); json.dump(J, open(DST / "slots.json", "w"), indent=1)
    return len(Y), sum(len(P) for *_, P in X)


if __name__ == "__main__" and sys.argv[1:] == ["even"]: print("granite_even: mean linear", even()); sys.exit()
if __name__ == "__main__" and sys.argv[1:] == ["ashlar"]: print("ashlar: bed joints, perpends removed", ashlar()); sys.exit()
if __name__ == "__main__":
    names = sys.argv[1:] or sorted({v[0] for v in SLOTS.values()})
    with ThreadPoolExecutor(6) as ex: print(list(ex.map(lambda a: (ambientcg if a[0].isupper() else polyhaven)(a), names)))
    convert()
