"""Card renders -> textures/T_<name>_leaf.png (RGBA, colour bled under the cut-out) and T_<name>_leaf_normal.png, plus card statistics."""
import json, sys
import numpy as np
from PIL import Image
from scipy import ndimage as nd
from world import OUT
B, T = OUT / "_build", OUT / "textures"; T.mkdir(exist_ok=True); srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.clip(c, 0, None) ** (1 / 2.4) - .055)
st = json.loads((B / "cards.json").read_text()) if (B / "cards.json").exists() else {}
for f in sorted(B.glob("card_*_color.npy")):
    n = f.name[5:-10]
    if sys.argv[1:] and n not in sys.argv[1:]: continue
    c = np.load(f).astype("f4"); m = np.load(B / f"card_{n}_normal.npy").astype("f4"); a = np.clip(c[..., 3], 0, 1); s = a > .25; un = lambda q: q[..., :3] / np.maximum(q[..., 3:], 1e-3); e = tuple(nd.distance_transform_edt(~s, return_distances=False, return_indices=True)); col = un(c)[e]; nr = un(m)[e] * 2 - 1; nr /= np.maximum(np.linalg.norm(nr, axis=-1, keepdims=True), 1e-6); nr[..., 2] = np.abs(nr[..., 2])
    w = .35 + .65 * np.exp(-nd.distance_transform_edt(~s) / 24)[..., None]; nr = nr * w + (1 - w) * np.array([0, 0, 1.]); nr /= np.linalg.norm(nr, axis=-1, keepdims=True); mean = col[s].mean(0); far = np.exp(-np.maximum(nd.distance_transform_edt(~s) - 6, 0) / 40)[..., None]; col = col * far + mean * (1 - far)
    name = "leaf" if n not in ("whitepine", "whitespruce", "hemlock", "juniper") else "needle"; Image.fromarray((np.clip(np.dstack([srgb(col), a]), 0, 1) * 255 + .5).astype("u1")).save(T / f"T_{n}_{name}.png", compress_level=6); Image.fromarray(((nr * .5 + .5) * 255 + .5).astype("u1")).save(T / f"T_{n}_{name}_normal.png")
    h = c.shape[0] // 2; st[n] = dict(size_m=json.loads((B / f'card_{n}.json').read_text()), mean_albedo_linear=[round(float(x), 4) for x in mean], coverage=[round(float((a[(k // 2) * h:(k // 2 + 1) * h, (k % 2) * h:(k % 2 + 1) * h] > .4).mean()), 3) for k in range(4)]); print(n, st[n])
json.dump(st, open(B / "cards.json", "w"), indent=1)
