"""blender -b -P sheet.py -- species_or_key ... : eye-level season sheets, out/landscape/preview/<species>.jpg (summer, autumn, bare/snow)."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent))
from bl import *
info = json.load(open(OUT / "_build/trees.json")); pl = json.load(open(OUT / "_build/plants.json")); info.update(pl); SETS = dict(shrubs=["serviceberry_A", "serviceberry_B", "dogwood_A", "dogwood_B"], groundcover=["sweetfern_A", "juniper_A", "juniper_B", "blueberry_A", "blueberry_B", "bracken_A", "bracken_B", "woodfern_A", "woodfern_B"], meadow=["grass_A", "grass_B", "grass_C", "aster_A", "goldenrod_A", "daisy_A", "susan_A"]); args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []; lod = 0
if args and args[0].startswith("lod"): lod = int(args.pop(0)[3])
for sp in args or ["whitepine", "hemlock", "whitespruce", "sugarmaple", "redmaple", "paperbirch", "redoak", "sapling", "shrubs", "groundcover", "meadow"]:
    bpy.ops.wm.read_factory_settings(use_empty=True); ks = SETS.get(sp) or [k for k in info if k.startswith(sp)]; ev = sp not in SETS and SE[info[ks[0]]["species"]]["evergreen"]; seasons = ["summer", "snow"] if ev else ["summer", "autumn", "winter"]; W = sum(2 * info[k]["radius_m"] + (1.2 if sp not in SETS else .3) for k in ks); H = max(info[k]["height_m"] for k in ks); X = 0; sc = setup(int(1000 * len(seasons) * min(1.25, max(.75, W / H))), 1000, 48)
    g = NT("gr"); p = g.n("BsdfPrincipled"); p.inputs["Base Color"].default_value = (.10, .11, .06, 1); p.inputs["Roughness"].default_value = 1; g.l(p.outputs[0], g.out.inputs[0]); bpy.ops.mesh.primitive_plane_add(size=4000); bpy.context.object.data.materials.append(g.m); gap = W * 1.06
    for j, s in enumerate(seasons):
        x = j * gap
        for i, k in enumerate(ks): r = info[k]["radius_m"] + (.6 if sp not in SETS else .15); b = info[k]["species"]; x += r; obj(plant(k, b, lod, s, variant(b, s, i), .25 if s == "autumn" else 0.), (x, 0, 0), .7 * i); x += r
    tw = gap * len(seasons); view = max(tw, H * 1.2); sc.render.resolution_x = min(3600, int(1000 * view / (H * 1.16))); sc.render.resolution_y = int(sc.render.resolution_x * H * 1.16 / view); d = view / 2 / (18 / 40) * 1.0; c = camera((tw / 2, -d, 1.65), (tw / 2, 0, 1.65), 40); c.data.shift_y = (H * .5 - 1.65) / view
    sc.render.filepath = str(OUT / f"preview/{sp}{'' if lod == 0 else f'_LOD{lod}'}.jpg"); bpy.ops.render.render(write_still=True)
