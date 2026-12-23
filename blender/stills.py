"""blender -b out/rockhouse.blend -P blender/stills.py -- [scale%] [samples] [name ...]   ->  out/stills/*.png"""
import sys
import os
from pathlib import Path
import bpy
from mathutils import Vector

F = 0.3048; OUT = Path(__file__).resolve().parent.parent / "out" / "stills"; OUT.mkdir(parents=True, exist_ok=True)
# name: (eye, target, lens mm, exposure), feet
SHOTS = {
    "aerial": ((-60, -90, 55), (56, 25, 22), 30, 0.0), "dining": ((78, 40, 5.6), (95, 28, 3.5), 17, 1.6), "lounge": ((56, 42, -8.6), (56, 22, -10.5), 17, 1.8),
    "exterior_south": ((-28, -118, 10), (54, 14, 22), 26, 0.0), "exterior_north": ((124, 146, 8), (52, 44, 20), 24, .5),
    "entry": ((49, 82, 5), (57, 50, 9), 24, .5), "entry_stairs": ((58, 46, 5.4), (70, 38, 9), 17, 1.3), "great_hall": ((64, 31, 5.6), (50, 4, 10), 17, 1.2), "great_hall_up": ((44.5, 3, 5.5), (62, 40, 16), 17, 1.2),
    "kitchen": ((92.5, 24, 5.6), (107, 8, 4), 18, 1.5), "kitchen_range": ((97, 15, 5.4), (111, 13, 4.2), 18, 1.5), "pantry": ((101.8, 26.6, 5.5), (106.5, 48.5, 5.3), 16, 1.5),
    "gallery": ((56, 25.5, 19.6), (56, 3, 11), 17, 1.2), "bedroom": ((95.5, 3, 19.6), (103, 21, 16.5), 17, 1.5), "ensuite": ((33.5, 12.5, 19.6), (22, 2, 16), 14, 1.4),
    "attic": ((68, 4, 33.6), (48, 30, 30), 16, 1.4), "heater_entry": ((56, 46.5, 5.6), (56, 20, 10.5), 17, 1.2), "heater_sofa": ((59.6, 13.6, 2.9), (55.2, 20.5, 4.6), 16, 1.3),
    "heater_landing": ((51.4, 15.6, 19.4), (56, 20, 19.5), 14, 1.3), "rec_flue": ((46.5, 7.5, 33.4), (55.5, 22, 45), 15, 1.4), "wine_cellar": ((24, 27.5, -8.5), (32, 45, -10), 16, 2.0), "theater": ((31, 2.5, -7.2), (3, 15, -8.5), 17, 2.2), "porch": ((34, -36, 5), (58, 0, 12), 20, .3),
}


def aim(cam, eye, tgt, lens):
    e, t = Vector(eye) * F, Vector(tgt) * F; cam.location = e; cam.rotation_euler = (t - e).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = lens


def look(sc):
    for l in ("AgX - Medium High Contrast", "Medium High Contrast"):
        try: sc.view_settings.look = l; return
        except TypeError: pass


def gpu():
    p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "OPTIX"; p.get_devices()
    for d in p.devices: d.use = d.type == "OPTIX"
    bpy.context.scene.cycles.device = "GPU"


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []; scale, spp = int(a[0]) if a else 100, int(a[1]) if len(a) > 1 else 192
    gpu(); s = bpy.context.scene; look(s); s.render.resolution_percentage = scale; s.cycles.samples = spp
    for n in a[2:] or SHOTS:
        e, t, l, x = SHOTS[n]; aim(s.camera, e, t, l); s.view_settings.exposure = x - (.4 if x > 1.1 else 0); s.render.filepath = str(OUT / f"{n}.png") if scale == 100 else os.path.join(os.environ.get("PREVIEW_DIR", str(OUT)), f"preview_{n}.png"); bpy.ops.render.render(write_still=True)
