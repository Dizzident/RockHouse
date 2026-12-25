"""v3 house: one picture of every room from a corner at eye height (two of the larger ones), to look over what game.py made. Never opens a window.
  blender -b out/house_v3/v3_look.blend -P concepts/v3_house/check_rooms.py -- [name ...]      -> out/house_v3/check/NAME.png
  blender -b out/house_v3/v3_look.blend -P concepts/v3_house/check_rooms.py -- gaps                  rays from every viewpoint: none may reach the sky
  .venv/bin/python concepts/v3_house/check_rooms.py sheets                                      -> out/house_v3/check/sheet_N.jpg"""
import math, os, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]; MAIN = Path(os.environ.get("RH_MAIN", ROOT)); D = Path(os.environ.get("RH_OUT") or MAIN / "out/house_v3") / "check"
M_ = .36 / .3048; F = .3048
# name: level, eye (x, y in modules), target (x, y in modules, z over the floor in ft), lens mm
SHOTS = {
    "Front porch": (0, (43.0, 36.0), (28, 27, 1.0), 20), "Side porch": (0, (8.0, 35.0), (17, 28, 0.6), 20), "Lake terrace": (0, (8.0, -13.0), (34, 2, 1.0), 18),
    "Arch shoulder": (0, (41.5, 7.5), (48.5, 4.2, 6.6), 35), "Bath 5 basin": (2, (43.6, 6.2), (48, 9.8, 2.6), 15), "Loft sofa": (2, (25.0, 19.0), (31.5, 7, 1.8), 16),
    "Great hall 1": (0, (23.6, 2.6), (34, 13, 5.0), 15), "Great hall 2": (0, (36.4, 14.4), (26, 4, 5.5), 15), "Kitchen 1": (0, (10.5, 2.6), (3, 12, 3.6), 16), "Kitchen 2": (0, (4.6, 11.6), (10, 4, 2.6), 15),
    "Dining": (0, (12.6, 2.4), (19, 11, 3.0), 16), "Foyer 1": (0, (36.4, 16.0), (26, 24, 3.5), 15), "Foyer 2": (0, (23.6, 15.6), (35, 23, 3.5), 15), "West hall": (0, (12.6, 17.0), (22, 17.3, 3.8), 17),
    "Pantry": (0, (7.6, 15.6), (4.6, 18.8, 3.0), 14), "Plant room 1": (0, (10.6, 23.4), (3, 24.6, 3.0), 14), "Plant room 2": (0, (8.0, 22.6), (4, 19.6, 2.4), 14), "Mudroom 1": (0, (13.2, 24.6), (19, 19.8, 3.0), 14), "Mudroom 2": (0, (14.4, 21.4), (21, 25.2, 3.6), 15),
    "Powder room": (0, (19.6, 19.6), (21.6, 23.0, 2.6), 14), "Stair hall": (0, (38.6, 15.8), (45, 24, 4.5), 15), "Main bedroom 1": (0, (39.0, 2.6), (55, 10, 3.0), 15), "Main bedroom 2": (0, (56.0, 13.8), (41, 5, 3.0), 15),
    "Dressing": (0, (57.6, 16.0), (50, 17.2, 3.0), 14), "Main bath 3": (0, (55.0, 24.2), (51.2, 20.6, 2.4), 14), "Main bath 1": (0, (54.8, 21.2), (49.6, 25, 2.6), 14), "Main bath 2": (0, (49.6, 25.0), (56, 19.6, 2.6), 14),
    "Bedroom 2": (1, (10.4, 2.6), (3.5, 12, 2.6), 15), "Closet 2": (1, (6.8, 17.8), (2.0, 16.0, 3.0), 14), "Bath 2 b": (1, (3.6, 20.4), (7.6, 24, 3.0), 14), "Bath 2": (1, (6.0, 21.2), (2.2, 25.6, 2.6), 14), "Lobby 2": (1, (9.6, 17.0), (9.6, 26, 3.6), 16),
    "Bedroom 3": (1, (21.4, 12.8), (13, 4, 2.6), 15), "Bath 3": (1, (16.6, 18.8), (12.6, 15.4, 2.4), 14), "Closet 3": (1, (18.3, 15.0), (22, 19, 3.4), 14), "Gallery": (1, (12.6, 24.6), (23, 23, 3.6), 16),
    "Library landing 1": (1, (36.4, 16.0), (25, 22, 3.6), 15), "Library landing 2": (1, (24.6, 24.4), (33, 10, 1.0), 15), "Upper stair hall": (1, (38.6, 14.8), (46, 20, 3.6), 14),
    "Office 1": (1, (38.8, 12.8), (46, 5, 3.0), 15), "Office 2": (1, (46.8, 2.6), (39.5, 11, 3.0), 15), "Bedroom 4": (1, (49.8, 2.6), (56, 12, 2.6), 15), "Dressing 4": (1, (50.4, 16.3), (57, 15.2, 3.2), 14), "Bath 4": (1, (54.6, 21.4), (49.6, 25, 2.6), 14),
    "Loft games": (2, (21.0, 18.5), (12.5, 8, 2.0), 15), "Loft screen": (2, (35.8, 7.4), (27, 21, 2.6), 15), "Loft studio": (2, (10.4, 18.0), (2.5, 7, 2.6), 15), "Attic hall": (2, (38.6, 12.8), (47, 21, 2.5), 14),
    "Bath 5": (2, (43.4, 10.6), (39.5, 6, 1.8), 14), "Bedroom 5 1": (2, (49.6, 20.0), (55.5, 7, 2.4), 15), "Bedroom 5 2": (2, (57.6, 8.0), (50, 20, 2.6), 15),
}


def render(names):
    import bpy
    from mathutils import Vector
    sc = bpy.context.scene; D.mkdir(parents=True, exist_ok=True)
    p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "OPTIX"; p.get_devices()
    for d in p.devices: d.use = d.type == "OPTIX"
    sc.render.engine = "CYCLES"; c = sc.cycles; c.device = "GPU"; c.samples = 64; c.use_denoising = True; c.denoiser = "OPTIX"; c.max_bounces = 9; c.diffuse_bounces = 5; c.transparent_max_bounces = 64; c.sample_clamp_indirect = 5; c.caustics_reflective = c.caustics_refractive = False; sc.render.use_persistent_data = True
    w = sc.world; w.use_nodes = True; t = w.node_tree; bg = next(n for n in t.nodes if n.type == "BACKGROUND"); bg.inputs[0].default_value = (.55, .68, .9, 1); bg.inputs[1].default_value = .8
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = *map(int, os.environ.get("RH_RES", "960x540").split("x")), 100; sc.view_settings.view_transform = "AgX"; sc.view_settings.exposure = 0
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); cam.data.clip_start = .05; sc.collection.objects.link(cam); sc.camera = cam
    for n in names or SHOTS:
        l, (ex, ey), (tx, ty, tz), lens = SHOTS[n]; z = (0, 10 * M_, 18 * M_)[l]
        e = Vector((ex * M_, ey * M_, z + 5.5)) * F; q = Vector((tx * M_, ty * M_, z + tz)) * F
        cam.location = e; cam.rotation_euler = (q - e).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = lens
        sc.render.filepath = str(D / (n.replace(" ", "_") + ".png")); bpy.ops.render.render(write_still=True); print("shot", n)


def gaps():
    """From every viewpoint and from points in the stair well, rays all round: one that meets nothing is a gap to the sky (panes and solids both stop it); one that ends
    in the space behind a lining (on stone there, or on a roof slab) is an open end that one can see into."""
    import bpy
    from mathutils import Vector
    sc = bpy.context.scene; bad = 0
    for x0, x1, y in ((30 * M_ - 2.1, 30 * M_ + 2.1, 29.7), (17.7, 21.3, 32.3)):        # the two outer doors stand open: shut their doorways for this count
        me = bpy.data.meshes.new("shut"); me.from_pydata([(a * F, y * F, c * F) for a, c in ((x0, -.2), (x1, -.2), (x1, 7.6), (x0, 7.6))], [], [(0, 1, 2, 3)]); sc.collection.objects.link(bpy.data.objects.new("shut", me))
    dg = bpy.context.evaluated_depsgraph_get()
    N = 20000; D_ = [Vector((math.cos(2.39996 * i) * math.sqrt(1 - z * z), math.sin(2.39996 * i) * math.sqrt(1 - z * z), z)) for i in range(N) for z in (1 - 2 * (i + .5) / N,)]
    V = [q for q in SHOTS.items() if not (q[0].endswith("porch") or q[0] == "Lake terrace")]
    V += [(f"well {l} {x} {y}", (l, (x, y))) for l, x, y in ((0, 43, 22), (0, 39.5, 25), (0, 46.5, 20), (1, 43, 22), (1, 46.5, 25), (1, 39.5, 20), (2, 43, 19), (2, 43, 21.5), (2, 46.5, 20))]
    head = 18 * M_; D = 28 * M_; y1 = 25 * M_; BAY = [((q + 1) * M_, r * M_) for q, r in zip((0, 11, 22, 37, 48), (11, 22, 37, 48, 59))]
    def behind(x, y, z):
        """In the .10 ft between a lining and its stone."""
        if not -.01 < z < head: return False
        long_ = any(a < x < b and (D - M_ - .099 < y < D - .86 and i != 2 or .86 < y < M_ + .099 and i != 2) for i, (a, b) in enumerate(BAY))   # also the reveals out to the frames; the great hall's glass and the set-back front stand between bare stone
        side = y1 < y < D - M_ and (22 * M_ - .099 < x < 22 * M_ + .003 or 38 * M_ - .003 < x < 38 * M_ + .099)
        end = M_ < y < D - M_ and (.86 < x < M_ + .099 or 59 * M_ - .099 < x < 60 * M_ - .86)
        return long_ or side or end
    slots = 0
    for n, (l, (ex, ey), *_) in V:
        e = Vector((ex * M_, ey * M_, (0, 10 * M_, 18 * M_)[l] + 5.5)) * F; miss, seen = [], []
        for d in D_:
            hit, p, _, _, o, _ = sc.ray_cast(dg, e, d)
            if not hit: miss.append(d)
            elif o.name.split(".")[0] != "lining" and (behind(*(p / F)) and o.name.startswith(("stones", "core", "joint", "granite", "sandstone")) or o.name in ("stones_roof", "granite_roof")): seen.append((o.name, tuple(round(v, 2) for v in p / F)))
        if miss: bad += 1; print("GAP", n, len(miss), [tuple(round(v, 2) for v in d) for d in miss[:4]])
        if seen: slots += 1; print("SLOT", n, len(seen), seen[::max(1, len(seen) // 5)][:6])
    print("viewpoints with gaps:", bad, "of", len(V), "; that see behind a lining:", slots)


def sheets():
    from PIL import Image, ImageDraw, ImageFont
    names = [n for n in SHOTS if (D / (n.replace(" ", "_") + ".png")).exists()]; W, H = 640, 360; font = ImageFont.load_default(size=24)
    floors = [[n for n in names if SHOTS[n][0] == 0], [n for n in names if SHOTS[n][0] > 0]]
    for k, L in enumerate(floors):
        cols = 4; S = Image.new("RGB", (cols * (W + 6), math.ceil(len(L) / cols) * (H + 6)), "white")
        for i, n in enumerate(L):
            im = Image.open(D / (n.replace(" ", "_") + ".png")).convert("RGB").resize((W, H)); g = ImageDraw.Draw(im); g.rectangle((0, 0, g.textlength(n, font=font) + 18, 34), fill=(255, 255, 255)); g.text((8, 4), n, fill=(20, 20, 20), font=font); S.paste(im, ((i % cols) * (W + 6), (i // cols) * (H + 6)))
        S.save(D / f"sheet_{k + 1}.jpg", quality=88); print(D / f"sheet_{k + 1}.jpg", S.size)


if __name__ == "__main__":
    if "sheets" in sys.argv: sheets()
    elif "gaps" in sys.argv: gaps()
    else: render(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
