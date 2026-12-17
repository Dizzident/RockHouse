"""Runs inside the Unreal editor: imports out/viewer and builds /Game/RockHouse/RockHouse.
Feet (x east, y north, z up) become centimetres with y flipped, because Unreal is left-handed."""
import json
import os
import re
import unreal

FT = 30.48
data = re.search(r'-RockHouseData="?([^"]+?)"?(?:\s+-|$)', unreal.SystemLibrary.get_command_line()); DATA = data.group(1) if data else os.path.join(unreal.Paths.project_dir(), "../../out/viewer")
LAY = json.load(open(os.path.join(DATA, "layout.json"))); MAP = "/Game/RockHouse/RockHouse"; EAL = unreal.EditorAssetLibrary
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); ACT = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); MESH = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
vec = lambda x, y, z: unreal.Vector(x * FT, -y * FT, z * FT)


def load(name):
    """Import one glb through Interchange and return its static meshes."""
    t = unreal.AssetImportTask(); t.filename = os.path.join(DATA, name + ".glb"); t.destination_path = f"/Game/RockHouse/{name}"; t.automated = t.save = t.replace_existing = True
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t]); out = []
    for p in EAL.list_assets(t.destination_path, recursive=True):
        a = EAL.load_asset(p)
        if isinstance(a, unreal.StaticMesh): out.append(a)
    if not out: raise RuntimeError(f"no meshes came from {t.filename}")
    return out


def place(mesh, tag, collide=True):
    a = ACT.spawn_actor_from_object(mesh, unreal.Vector(0, 0, 0)); a.set_actor_label(mesh.get_name()); a.set_folder_path(tag)
    if collide: b = mesh.get_editor_property("body_setup"); b.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE); EAL.save_loaded_asset(mesh)
    else: a.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    return a


def main():
    if EAL.does_asset_exist(MAP): EAL.delete_asset(MAP)
    src = next((p.split(".")[0] for p in EAL.list_assets("/Game/VRTemplate", recursive=True) if p.lower().split(".")[0].endswith("vrtemplatemap")), None)
    if not src: raise RuntimeError("VRTemplateMap not found")
    LES.new_level_from_template(MAP, src)                                                    # keeps the template's navigation volume, which VR teleport needs
    for a in ACT.get_all_level_actors():
        if isinstance(a, unreal.NavMeshBoundsVolume):
            o, e = a.get_actor_bounds(False); want = (95 * FT, 65 * FT, 24 * FT); s = a.get_actor_scale3d(); a.set_actor_scale3d(unreal.Vector(s.x * want[0] / e.x, s.y * want[1] / e.y, s.z * want[2] / e.z)); a.set_actor_location(vec(56, 18, 6), False, False)
        elif not isinstance(a, (unreal.WorldSettings, unreal.Brush, unreal.RecastNavMesh)): ACT.destroy_actor(a)
    for m in load("house"): place(m, "House")
    for m in load("site"): place(m, "Site")
    for k in range(4):
        mesh = load(f"spruce{k}")[0]; host = ACT.spawn_actor_from_class(unreal.Actor, unreal.Vector(0, 0, 0)); host.set_actor_label(f"Spruce{k}"); host.set_folder_path("Site"); sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem); root = sub.k2_gather_subobject_data_for_instance(host)[0]
        h, _ = sub.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=root, new_class=unreal.HierarchicalInstancedStaticMeshComponent)); c = unreal.SubobjectDataBlueprintFunctionLibrary.get_object(unreal.SubobjectDataBlueprintFunctionLibrary.get_data(h)); c.set_static_mesh(mesh); c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        c.add_instances([unreal.Transform(vec(x, y, z), unreal.Rotator(0, 0, -r * 57.2958), unreal.Vector(sx, sx, sz)) for kk, x, y, z, sx, sz, r in LAY["trees"] if kk == k], False)
    d = LAY["sun_dir"]; sun = ACT.spawn_actor_from_class(unreal.DirectionalLight, vec(0, 0, 90), unreal.MathLibrary.make_rot_from_x(unreal.Vector(d[0], -d[1], d[2]))); sc = sun.light_component; sc.set_mobility(unreal.ComponentMobility.MOVABLE); sc.set_intensity(6.0); sc.set_editor_property("atmosphere_sun_light", True)
    ACT.spawn_actor_from_class(unreal.SkyAtmosphere, vec(0, 0, 0)); ACT.spawn_actor_from_class(unreal.ExponentialHeightFog, vec(0, 0, -10)); sky = ACT.spawn_actor_from_class(unreal.SkyLight, vec(0, 0, 60)); sky.light_component.set_mobility(unreal.ComponentMobility.MOVABLE); sky.light_component.set_editor_property("real_time_capture", True)
    for L in LAY["lights"]:                                                                   # downlights: short range, no shadows, so VR can afford them
        a = ACT.spawn_actor_from_class(unreal.SpotLight, vec(*L["p"]), unreal.Rotator(0, -90, 0)); c = a.spot_light_component; c.set_mobility(unreal.ComponentMobility.MOVABLE); c.set_editor_property("intensity_units", unreal.LightUnits.LUMENS); c.set_intensity(L["w"] * 45); c.set_outer_cone_angle(70); c.set_attenuation_radius(28 * FT if L["p"][2] > 20 else 18 * FT); c.set_light_color(unreal.LinearColor(1, .84, .66)); c.set_cast_shadows(False); a.set_folder_path("Lights")
    pp = ACT.spawn_actor_from_class(unreal.PostProcessVolume, vec(0, 0, 0)); pp.set_editor_property("unbound", True)
    for i, (n, (x, y, z, yaw)) in enumerate(LAY["spawns"].items(), 1): s = ACT.spawn_actor_from_class(unreal.PlayerStart, vec(x, y, z + 3.1), unreal.Rotator(0, 0, -yaw)); s.set_actor_label(n); s.set_editor_property("player_start_tag", f"Room{i}"); s.set_folder_path("Rooms")
    LES.save_current_level(); unreal.log("ROCKHOUSE IMPORT DONE")


main(); unreal.SystemLibrary.quit_editor()
