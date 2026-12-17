"""Minimal GLB writer: several named materials per mesh, normals, UV0, linear RGBA8 vertex colour. Input is z-up; feet or metres set by `scale`."""
import json, struct
from pathlib import Path
import numpy as np

FT = .3048


class Mesh:
    """Accumulates (positions, normals, uv, colour, triangles) per material slot."""
    def __init__(self): self.parts = {}
    def add(self, mat, v, n, uv, c, f):
        v = np.asarray(v, float).reshape(-1, 3); f = np.asarray(f, int).reshape(-1, 3)
        if not len(f): return self
        c = np.asarray(c, float); c = np.broadcast_to(c, (len(v), 4)) if c.ndim == 1 else c
        p = self.parts.setdefault(mat, []); p.append((v, np.asarray(n, float).reshape(-1, 3), np.asarray(uv, float).reshape(-1, 2), c, f)); return self
    def merged(self):
        out = {}
        for m, ps in self.parts.items():
            o = np.cumsum([0] + [len(p[0]) for p in ps]); out[m] = [np.concatenate([p[k] for p in ps]) for k in range(4)] + [np.concatenate([p[4] + o[i] for i, p in enumerate(ps)])]
        return out
    def tris(self): return sum(len(p[4]) for ps in self.parts.values() for p in ps)


ALPHA = {"leaf", "needle", "impostor", "grass", "flower"}


def write(path, meshes, scale=1.0):
    """meshes: {node name: Mesh}. One glTF node + mesh per entry, one primitive per material slot."""
    buf = bytearray(); views, acc, gm, nodes, mats, mi = [], [], [], [], [], {}
    def put(a, target, comp, typ, norm=False, mm=False):
        while len(buf) % 4: buf.append(0)
        views.append(dict(buffer=0, byteOffset=len(buf), byteLength=a.nbytes, target=target)); buf.extend(a.tobytes()); d = dict(bufferView=len(views) - 1, componentType=comp, count=len(a), type=typ)
        if norm: d["normalized"] = True
        if mm: d["min"] = a.min(0).tolist(); d["max"] = a.max(0).tolist()
        acc.append(d); return len(acc) - 1
    tot = 0
    for name, M in meshes.items():
        pr = []
        for m, (v, n, uv, c, f) in M.merged().items():
            if m not in mi:
                mi[m] = len(mats); d = dict(name=m, pbrMetallicRoughness=dict(baseColorFactor=[1, 1, 1, 1], metallicFactor=0, roughnessFactor=.85))
                if m in ALPHA: d.update(alphaMode="MASK", alphaCutoff=.4, doubleSided=True)
                mats.append(d)
            q = lambda a: np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1).astype("<f4")
            n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9); bad = ~np.isfinite(n).all(1) | (np.abs(n).sum(1) < .5); n[bad] = (0, 0, 1); assert np.isfinite(v).all() and np.isfinite(uv).all(), (path, m)
            at = dict(POSITION=put(q(v * scale), 34962, 5126, "VEC3", mm=True), NORMAL=put(q(n), 34962, 5126, "VEC3"), TEXCOORD_0=put(uv.astype("<f4"), 34962, 5126, "VEC2"),
                      COLOR_0=put((np.clip(c, 0, 1) * 255 + .5).astype("u1"), 34962, 5121, "VEC4", norm=True))
            idx = put(f.reshape(-1).astype("<u4" if len(v) > 65535 else "<u2"), 34963, 5125 if len(v) > 65535 else 5123, "SCALAR"); pr.append(dict(attributes=at, indices=idx, material=mi[m])); tot += len(f)
        gm.append(dict(name=name, primitives=pr)); nodes.append(dict(name=name, mesh=len(gm) - 1))
    while len(buf) % 4: buf.append(0)
    J = json.dumps(dict(asset=dict(version="2.0", generator="landscape/glb.py"), scene=0, scenes=[dict(nodes=list(range(len(nodes))))], nodes=nodes, meshes=gm, materials=mats, accessors=acc, bufferViews=views, buffers=[dict(byteLength=len(buf))]), separators=(",", ":")).encode()
    J += b" " * (-len(J) % 4); Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "wb") as h: h.write(struct.pack("<III", 0x46546C67, 2, 28 + len(J) + len(buf)) + struct.pack("<II", len(J), 0x4E4F534A) + J + struct.pack("<II", len(buf), 0x004E4942) + bytes(buf))
    return tot


def read(path):
    """Back to {node: {mat: (v, n, uv, c, f)}} in glTF axes; used by the checks."""
    b = Path(path).read_bytes(); n = struct.unpack("<I", b[12:16])[0]; J = json.loads(b[20:20 + n]); B = b[28 + n:]; T = {5126: "<f4", 5121: "u1", 5123: "<u2", 5125: "<u4"}; K = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4)
    def g(i): a = J["accessors"][i]; o = J["bufferViews"][a["bufferView"]].get("byteOffset", 0); r = np.frombuffer(B, T[a["componentType"]], a["count"] * K[a["type"]], o); return r.reshape(-1, K[a["type"]]) if a["type"] != "SCALAR" else r
    return {nd["name"]: {J["materials"][p["material"]]["name"]: (g(p["attributes"]["POSITION"]), g(p["attributes"]["NORMAL"]), g(p["attributes"]["TEXCOORD_0"]), g(p["attributes"]["COLOR_0"]) / 255, g(p["indices"]).reshape(-1, 3)) for p in J["meshes"][nd["mesh"]]["primitives"]} for nd in J["nodes"]}
