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
    json.dump(J, open(DST / "slots.json", "w"), indent=1)
    used = sorted({v[0] for v in SLOTS.values()}); open(DST / "SOURCES.md", "w").write("# Photographic surfaces (CC0 1.0)\n\n" + "\n".join(f"- {a}: https://{'ambientcg.com/view?id=' if a[0].isupper() else 'polyhaven.com/a/'}{a}" for a in used) + "\n")


if __name__ == "__main__":
    names = sys.argv[1:] or sorted({v[0] for v in SLOTS.values()})
    with ThreadPoolExecutor(6) as ex: print(list(ex.map(lambda a: (ambientcg if a[0].isupper() else polyhaven)(a), names)))
    convert()
