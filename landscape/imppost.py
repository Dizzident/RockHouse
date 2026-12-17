"""Impostor renders -> textures/T_<species>_impostor{,_normal}.png."""
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as nd
from world import OUT
B, T = OUT / "_build", OUT / "textures"; srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.clip(c, 0, None) ** (1 / 2.4) - .055)
for f in sorted(B.glob("imp_*_color.npy")):
    n = f.name[4:-10]; c, m = np.load(f).astype("f4"), np.load(B / f"imp_{n}_normal.npy").astype("f4"); a = np.clip(c[..., 3], 0, 1); s = a > .15; e = tuple(nd.distance_transform_edt(~s, return_distances=False, return_indices=True)); col = (c[..., :3] / np.maximum(c[..., 3:], 1e-3))[e]; nr = (m[..., :3] / np.maximum(m[..., 3:], 1e-3))[e] * 2 - 1; nr /= np.maximum(np.linalg.norm(nr, axis=-1, keepdims=True), 1e-5)
    a = np.clip(a * 1.35, 0, 1)                                       # keep fine twigs above the cut-off
    Image.fromarray((np.clip(np.dstack([srgb(col), a]), 0, 1) * 255 + .5).astype("u1")).save(T / f"T_{n}_impostor.png"); Image.fromarray(((nr * .5 + .5) * 255 + .5).astype("u1")).save(T / f"T_{n}_impostor_normal.png"); print(n, c.shape)
