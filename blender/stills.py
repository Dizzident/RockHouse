"""blender -b out/rockhouse.blend -P blender/stills.py -- [scale%] [samples] [name ...]   ->  out/stills/*.png"""
import sys
import os
from pathlib import Path
import bpy
from mathutils import Vector

F = 0.3048; OUT = Path(__file__).resolve().parent.parent / "out" / "stills"; OUT.mkdir(parents=True, exist_ok=True)
# name: (eye, target, lens mm, exposure), feet
SHOTS = {
    "exterior_south": ((-28, -118, 10), (54, 10, 22), 26, 0.0), "exterior_north": ((122, 128, 8), (52, 30, 20), 24, .5),
    "entry": ((56, 72, 4.5), (56, 36, 7), 26, .6), "great_hall": ((70, 33, 5.6), (52, 4, 10), 17, 1.2), "great_hall_up": ((44.5, 3, 5.5), (66, 32, 13), 17, 1.2),
    "kitchen": ((92.5, 24, 5.6), (107, 8, 4), 18, 1.5), "kitchen_range": ((97, 15, 5.4), (111, 13, 4.2), 18, 1.5), "pantry": ((105.9, 26.0, 5.6), (106.5, 35, 4.2), 16, 1.5),
    "balcony": ((71, 30.5, 19.6), (50, 8, 13), 17, 1.2), "bedroom": ((97.2, 21.5, 19.6), (107, 8, 17), 17, 1.5), "theater": ((31, 2.5, -7.2), (3, 15, -8.5), 17, 2.2), "porch": ((34, -36, 5), (58, 0, 12), 20, .3),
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
