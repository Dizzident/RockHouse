"""uv run python -m rockhouse.photo_textures   CC0 photographic surfaces for the Unreal version -> out/textures_photo/_src/<asset>/
Only image files are taken from the downloads, by base name."""
import io, json, re, ssl, sys, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; DST = ROOT / "out/textures_photo"; SRC = DST / "_src"; UA = {"User-Agent": "Mozilla/5.0 (asset-fetch)"}
CA = next((p for p in ("/etc/ssl/certs/ca-certificates.crt", "/etc/pki/tls/certs/ca-bundle.crt") if Path(p).exists()), None); TLS = ssl.create_default_context(cafile=CA)
get = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=180, context=TLS).read()


def polyhaven(a):
    d = SRC / a
    if d.exists() and any(d.iterdir()): return a
    f = json.loads(get(f"https://api.polyhaven.com/files/{a}")); d.mkdir(parents=True, exist_ok=True)
    for k, o in (("Diffuse", "color"), ("nor_dx", "normal"), ("Rough", "rough")): (d / f"{o}.jpg").write_bytes(get(f[k]["2k"]["jpg"]["url"]))
    return a


def ambientcg(a):
    d = SRC / a
    if d.exists() and any(d.iterdir()): return a
    z = zipfile.ZipFile(io.BytesIO(get(f"https://ambientcg.com/get?file={a}_2K-JPG.zip"))); d.mkdir(parents=True, exist_ok=True)
    for n in z.namelist():
        for k, o in (("_Color.jpg", "color"), ("_NormalDX.jpg", "normal"), ("_Roughness.jpg", "rough")):
            if Path(n).name.endswith(k): (d / f"{o}.jpg").write_bytes(z.read(n))
    return a


# slot: (asset, tile size in metres (u, v), quarter turns, sRGB tint, joints copied from the generated texture)
SLOTS = {"sandstone": ("sandstone_blocks_08", (3, 3), 0, (1.16, 1.10, 1.00), None), "granite_a": ("Granite002A", (1.1, 1.1), 0, (.80, .80, .82), None), "granite_b": ("Granite001A", (1.1, 1.1), 0, (.92, .86, .84), None), "granite_c": ("Granite005A", (1.3, 1.3), 0, (.86, .86, .86), None), "granite_d": ("Granite002A", (.8, .8), 1, (.62, .63, .66), None),
         "oak": ("oak_veneer_01", (1.8, 1.8), 1, (1.12, 1.05, .98), None), "oak_door": ("oak_veneer_01", (1.8, 1.8), 1, (1.0, .92, .84), None), "wood": ("oak_veneer_01", (1.6, 1.6), 1, (.66, .55, .47), None), "oak_floor": ("WoodFloor051", (2.6, 2.6), 0, (1.22, 1.12, 1.0), None), "flags": ("Granite002A", (1.82, 1.22), 0, (.98, .96, .93), "flags"), "counter": ("Granite003A", (1.4, 1.4), 0, (.62, .62, .64), None), "weave": ("Fabric036", (.5, .5), 0, (1.18, 1.18, 1.18), None)}
for k in "abcd": SLOTS[f"granite_roof_{k}"] = (*SLOTS[f"granite_{k}"][:3], tuple(x * .86 for x in SLOTS[f"granite_{k}"][3]), None)


def convert():
    import numpy as np
    from PIL import Image
    from scipy.ndimage import gaussian_filter
    J = {}
    for slot, (a, size, turn, tint, joints) in SLOTS.items():
        im = lambda n: np.asarray(Image.open(SRC / a / f"{n}.jpg").convert("RGB"), float) / 255
        c, n, r = im("color"), im("normal") * 2 - 1, im("rough")[..., :1]
        for _ in range(turn): c, r, n = np.rot90(c), np.rot90(r), np.rot90(n); n = np.stack([n[..., 1], -n[..., 0], n[..., 2]], -1)     # turning the picture turns the bumps (DirectX green)
        c = c * tint
        if joints:
            g = np.asarray(Image.open(ROOT / f"out/textures/{joints}.jpg").convert("L").resize(c.shape[1::-1], Image.LANCZOS), float) / 255; line = np.zeros(g.shape); ok = g < .62 * np.median(g); rows, cols = ok.mean(1) > .55, None; h, w = g.shape; line[rows] = 1
            for y0, y1 in ((0, h // 2), (h // 2, h)): line[y0:y1][:, ok[y0:y1].mean(0) > .55] = 1
            line = gaussian_filter(line, 1.2, mode="wrap"); line /= max(line.max(), 1e-6); cell = np.ones(g.shape)
            c = c * (1 - .62 * line[..., None]); n[..., 0] += np.gradient(line, axis=1) * 2.2; n[..., 1] += np.gradient(line, axis=0) * 2.2; r = r * (1 - line[..., None]) + .9 * line[..., None]
        n /= np.linalg.norm(n, axis=-1, keepdims=True); sv = lambda x, f: Image.fromarray((x.clip(0, 1) * 255 + .5).astype("u1")).save(DST / f, quality=94)
        sv(c, f"P_{slot}.jpg"); sv(n * .5 + .5, f"P_{slot}_n.png"); sv(np.repeat(r, 3, -1), f"P_{slot}_r.jpg"); J[slot] = size; print(slot, c.shape)
    json.dump(J, open(DST / "slots.json", "w"), indent=1); ashlar()
    used = sorted({v[0] for v in SLOTS.values()}); open(DST / "SOURCES.md", "w").write("# Photographic surfaces (CC0 1.0)\n\n" + "\n".join(f"- {a}: https://{'ambientcg.com/view?id=' if a[0].isupper() else 'polyhaven.com/a/'}{a}" for a in used) + "\n")


def ashlar(src="sandstone_blocks_08", tint=(1.16, 1.10, 1.00), hw=34, flat=.45):
    """Joint-free dressed sandstone (slot "ashlar", same 3 m tile as "sandstone") for the exposed walls, whose real joints are geometry
    (rockhouse.scene bare_faces). The photo's bed joints and perpends are tracked as dark lines, every block is brought to the mean colour,
    and each joint (hw px either side, arrises included) is filled with the stone of the block beside it, moved across (no mirror images);
    then broad shading (24 px blur) flattened by the power `flat`."""
    import numpy as np
    from PIL import Image
    from scipy.ndimage import gaussian_filter, median_filter
    im = lambda n: np.asarray(Image.open(SRC / src / f"{n}.jpg").convert("RGB"), float) / 255
    c, n, r = im("color"), im("normal") * 2 - 1, im("rough"); H, W = c.shape[:2]; L = gaussian_filter(c.mean(-1), 2, mode="wrap"); hp = L - gaussian_filter(L, 12, mode="wrap")
    def lines(prof, sep):                                                    # centres of the dark lines in a profile (wrapping)
        out = []
        for i in np.argsort(prof):
            if prof[i] > prof.mean() - 2.5 * prof.std(): break
            if all(min(abs(i - j), len(prof) - abs(i - j)) > sep for j in out): out.append(int(i))
        return sorted(out)
    def track(a, at, lo, hi, step=32, win=30):                               # the line near `at` across a[lo:hi] (rows of a), strip by strip
        idx = np.arange(lo, hi); P = []
        for k in range(0, len(idx), step):
            q = a[idx[k:k + step] % a.shape[0]].mean(0); w = np.arange(at - win, at + win + 1); P.append(w[np.argmin(q[w % a.shape[1]])])
        P = median_filter(np.array(P, float), 5, mode="wrap" if hi - lo == a.shape[0] else "nearest"); return np.round(np.interp(np.arange(len(idx)), np.arange(len(P)) * step + step / 2, P)).astype(int)
    Y = lines(hp.mean(1), H // 8); beds = [track(hp.T, y, 0, W) for y in Y]; X = []
    for k, y in enumerate(Y):                                                # perpends, course by course
        y1 = Y[(k + 1) % len(Y)] + (H if k + 1 == len(Y) else 0); rows = np.arange(y + 3 * hw, y1 - 3 * hw) % H
        X.append((y, y1, [track(hp, x, y, y1) for x in lines(hp[rows].mean(0), W // 16)]))
    cell = np.zeros((H, W), int); jt = np.zeros((H, W), bool); xs = np.arange(W)
    for k, (y0, y1, P) in enumerate(X):
        for i, yy in enumerate(range(y0, y1)):
            row = yy % H; xc = sorted(int(p[i]) for p in P) or [0]
            for j, x in enumerate(xc): cell[row, np.arange(x, xc[(j + 1) % len(xc)] + (W if j + 1 == len(xc) else 0)) % W] = 100 * k + j
            for x in xc: jt[row, np.arange(x - hw, x + hw + 1) % W] = True
    for yc in beds:
        for t in range(-hw, hw + 1): jt[(yc + t) % H, xs] = True
    m = c.reshape(-1, 3)[~jt.ravel()].mean(0)
    for q in np.unique(cell):
        sel = cell == q; ok = sel & ~jt; c[sel] *= m / c[ok].mean(0) if ok.sum() > 100 else 1
    def fill(A, centre, along, other, flip, e=12):                          # A[centre + t, other] (|t| <= hw) from the stone 3 hw beyond the joint, faded in over e px at each edge
        T = lambda i: (i % A.shape[0], other) if along == 0 else (other, i % A.shape[1])
        for t in range(-hw, hw + 1):
            w = np.clip((hw - abs(t)) / e, 0, 1); A[T(centre + t)] = w * A[T(centre + t - 3 * hw)] + (1 - w) * A[T(centre + t)]
    for y0, y1, P in X:                                                      # perpends within their course, then the bed joints right across
        rows = np.arange(y0, y1) % H
        for p in P:
            for A, f in ((c, None), (n, 0), (r, None)): fill(A, p, 1, rows, f)
    for yc in beds:
        for A, f in ((c, None), (n, 1), (r, None)): fill(A, yc, 0, xs, f)
    Lb = np.stack([gaussian_filter(c[..., i], 24, mode="wrap") for i in range(3)], -1); c *= (Lb.mean((0, 1)) / Lb) ** flat           # soften the grey arris bands and seams the fill leaves
    c = c * tint; n /= np.linalg.norm(n, axis=-1, keepdims=True); sv = lambda x, f: Image.fromarray((x.clip(0, 1) * 255 + .5).astype("u1")).save(DST / f, quality=94)
    sv(c, "P_ashlar.jpg"); sv(n * .5 + .5, "P_ashlar_n.png"); sv(r, "P_ashlar_r.jpg")
    J = json.load(open(DST / "slots.json")) if (DST / "slots.json").exists() else {}; J["ashlar"] = list(SLOTS["sandstone"][1]); json.dump(J, open(DST / "slots.json", "w"), indent=1)
    return len(Y), sum(len(P) for *_, P in X)


if __name__ == "__main__" and sys.argv[1:] == ["ashlar"]: print("ashlar: bed joints, perpends removed", ashlar()); sys.exit()
if __name__ == "__main__":
    names = sys.argv[1:] or sorted({v[0] for v in SLOTS.values()})
    with ThreadPoolExecutor(6) as ex: print(list(ex.map(lambda a: (ambientcg if a[0].isupper() else polyhaven)(a), names)))
    convert()
