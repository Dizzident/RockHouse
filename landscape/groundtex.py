"""Tileable ground and stone textures -> out/landscape/textures/T_<name>_{albedo,normal,rough}.png (2048, OpenGL normals) and materials.json."""
import json
import numpy as np
from PIL import Image
from world import OUT
S, T = OUT / "_src", OUT / "textures"; lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4); srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.clip(c, 0, None) ** (1 / 2.4) - .055)
# name: (scan, tile size m, mean sRGB, share of the scan's own hue kept, use)
G = dict(meadow=("Grass004", 1.8, (100, 108, 62), .55, "terrain remainder (1-R-G-B)"), forest_floor=("Ground023", 2.2, (94, 76, 58), .7, "terrain G"), bedrock=("Rock043L", 2.4, (150, 141, 132), .55, "terrain R, outcrops, gate piers (slot granite)"), gravel=("Gravel040", 1.5, (136, 128, 118), .5, "terrain B"), snow=("Snow010A", 2.0, (236, 239, 244), .5, "winter cover"),
         setts=("cobblestone_square", 1.2, (138, 131, 124), .8, "driveway (slot setts); v runs along the drive"), moss=("Moss002", 1.0, (84, 104, 44), .6, "north faces, rock hollows, shady ground"), leaf_litter=("ScatteredLeaves009", 1.7, (150, 104, 58), .8, "forest floor and meadow edge in autumn"), drystone=("rock_face_03", 1.6, (132, 124, 116), .3, "dry-stone walls, kerb (slot stone)"), flagstone=("Rock024", 1.6, (134, 130, 126), .6, "lake path (slot flagstone)"))


def main():
    m = {}
    for n, (a, size, mean, keep, use) in G.items():
        f = lambda k: np.asarray(Image.open(next((S / a).glob(f"*_{k}.jpg"))).convert("RGB").resize((2048, 2048), Image.LANCZOS)) / 255.; g = lin(f("Color")); l = (g @ (.2126, .7152, .0722))[..., None]; t = lin(np.array(mean) / 255.); c = keep * g / g.mean((0, 1)) * t + (1 - keep) * t * l / l.mean(); Image.fromarray((np.clip(srgb(c), 0, 1) * 255 + .5).astype("u1")).save(T / f"T_{n}_albedo.png"); Image.fromarray((f("NormalGL") * 255 + .5).astype("u1")).save(T / f"T_{n}_normal.png"); Image.fromarray((f("Roughness")[..., 0] * 255 + .5).astype("u1")).save(T / f"T_{n}_rough.png")
        m[n] = dict(albedo=f"textures/T_{n}_albedo.png", normal=f"textures/T_{n}_normal.png", roughness=f"textures/T_{n}_rough.png", tile_size_m=size, terrain_uv_scale=round(4 / size, 3), metre_uv_scale=round(1 / size, 3), use=use); print(n)
    pl = {}; TX = json.load(open(OUT / "_build/trees.json")); TX.update(json.load(open(OUT / "_build/plants.json"))); RK = json.load(open(OUT / "_build/rocks.json"))
    for k, d in TX.items():
        sp = d["species"]; ev = sp in ("whitepine", "whitespruce", "hemlock", "juniper"); s = "needle" if ev else "leaf"; bk = sp if (T / f"T_{sp}_bark.png").exists() else "shrub"; e = dict(species=sp, height_m=d["height_m"], radius_m=d["radius_m"], tris=d["tris"], slots={s: dict(albedo=f"textures/T_{sp}_{s}.png", normal=f"textures/T_{sp}_{s}_normal.png", alpha_cutoff=.4, two_sided=True)})
        if sp not in ("grass", "wildflowers", "bracken", "woodfern"): e["slots"]["bark"] = dict(albedo=f"textures/T_{bk}_bark.png", normal=f"textures/T_{bk}_bark_normal.png", roughness=f"textures/T_{bk}_bark_rough.png")
        if (OUT / f"{k}_LOD3.glb").exists(): e["slots"]["impostor"] = dict(albedo=f"textures/T_{sp}_impostor.png", normal=f"textures/T_{sp}_impostor_normal.png", alpha_cutoff=.35, two_sided=True); e["tris"] = d["tris"][:3] + [4]
        pl[k] = e
    for k, d in RK.items(): pl[k] = dict(height_m=d["height_m"], size_m=d["size_m"], tris=d["tris"], slots={"rock" if k[0] == "b" else "bark": dict(albedo=f"textures/T_{d['texture']}_albedo.png", normal=f"textures/T_{d['texture']}_normal.png", roughness=f"textures/T_{d['texture']}_rough.png")})
    json.dump(dict(normal_convention="OpenGL (+Y). Flip green for DirectX / Unreal.", ground=m, scene_slots=dict(terrain="blend of ground by vertex colour", water="yours", setts="setts", stone="drystone", granite="bedrock", flagstone="flagstone"), meshes=pl), open(OUT / "materials.json", "w"), indent=1)


if __name__ == "__main__": main()
