"""Shared helpers for building the project's assets with Unreal Python."""
import json, os, re
import unreal as U

ROOT = os.path.abspath(os.path.join(U.Paths.convert_relative_path_to_full(U.Paths.project_dir()), "../..")); OUT = ROOT + "/out"
W = "/Game/World"; EAL = U.EditorAssetLibrary; MEL = U.MaterialEditingLibrary; AT = U.AssetToolsHelpers.get_asset_tools()
F1, F2, F3, F4 = (getattr(U.CustomMaterialOutputType, f"CMOT_FLOAT{k}") for k in (1, 2, 3, 4)); MP = U.MaterialProperty
SCALARS = dict(Build=1, Yard=0, Build1=1, Yard1=0, Build3=1, Yard3=0, Build4=1, Yard4=0, Privacy=1, RayTraced=0, Spring=0, Autumn=0, LeafDrop=0, Snow=0, TreeSnow=0, Ice=0, Cloud=.15, Rain=0, SnowFall=0, Wet=0, Wind=.3, WindPhase=0, RainPhase=0, Storm=0, Flash=0, Lamps=1, SunUp=1, Day=1, Baked=1)
VECTORS = dict(Eye=(0, 0, 0, 0), SkyColor=(.6, .7, 1, 0), ToSun=(.4, .4, .8, 0), ToMoon=(0, .6, .7, 0), SunColor=(7, 6.6, 6, 0), LampColor=(1, .8, .6, 0))


def create(path, cls, factory):
    d, n = path.rsplit("/", 1)
    return EAL.load_asset(path) if EAL.does_asset_exist(path) else AT.create_asset(n, d, cls, factory)


def collection():
    p = f"{W}/MPC"; fresh = not EAL.does_asset_exist(p); c = create(p, U.MaterialParameterCollection, U.MaterialParameterCollectionFactoryNew())
    have = {str(x.get_editor_property("parameter_name")) for x in c.get_editor_property("scalar_parameters")} | {str(x.get_editor_property("parameter_name")) for x in c.get_editor_property("vector_parameters")}
    if fresh or have != set(SCALARS) | set(VECTORS):
        s, v = [], []
        for k, d in SCALARS.items(): x = U.CollectionScalarParameter(); x.set_editor_property("parameter_name", k); x.set_editor_property("default_value", float(d)); s.append(x)
        for k, d in VECTORS.items(): x = U.CollectionVectorParameter(); x.set_editor_property("parameter_name", k); x.set_editor_property("default_value", U.LinearColor(*d)); v.append(x)
        c.set_editor_property("scalar_parameters", s); c.set_editor_property("vector_parameters", v); EAL.save_loaded_asset(c)
    return c


class Mat:
    """A material made of a few inputs and HLSL blocks."""
    def __init__(s, name, **props):
        s.path = f"{W}/{name}"; s.m = create(s.path, U.Material, U.MaterialFactoryNew()); MEL.delete_all_material_expressions(s.m); s.cache = {}; s.y = 0
        for k, v in props.items(): s.m.set_editor_property(k, v)
    def node(s, cls, x=-900, **kw):
        s.y += 60; e = MEL.create_material_expression(s.m, getattr(U, "MaterialExpression" + cls), x, s.y); [e.set_editor_property(k, v) for k, v in kw.items()]; return e
    def once(s, key, f):
        if key not in s.cache: s.cache[key] = f()
        return s.cache[key]
    def p(s, name): return s.once("mpc" + name, lambda: s.node("CollectionParameter", collection=collection(), parameter_name=name))
    def scalar(s, name, v): return s.once(name, lambda: s.node("ScalarParameter", parameter_name=name, default_value=float(v)))
    def vector(s, name, v): return s.once(name, lambda: (s.node("VectorParameter", parameter_name=name, default_value=U.LinearColor(*v)), "RGB" if len(v) == 3 else "RGBA"))
    def texobj(s, name, tex, kind="COLOR"): return s.once(name, lambda: s.node("TextureObjectParameter", parameter_name=name, texture=tex, sampler_type=getattr(U.MaterialSamplerType, "SAMPLERTYPE_" + kind)))
    def uv(s, i=0): return s.once(f"uv{i}", lambda: s.node("TextureCoordinate", coordinate_index=i))
    def custom(s, code, out, extra=None, **inputs):
        e = s.node("Custom", x=-300, code=code, output_type=out); arr = []
        for k in inputs: c = U.CustomInput(); c.set_editor_property("input_name", k); arr.append(c)
        e.set_editor_property("inputs", arr)
        if extra:
            o = []
            for k, t in extra.items(): c = U.CustomOutput(); c.set_editor_property("output_name", k); c.set_editor_property("output_type", t); o.append(c)
            e.set_editor_property("additional_outputs", o)
        for k, n in inputs.items():
            n, pin = n if isinstance(n, tuple) else (n, "")
            if not MEL.connect_material_expressions(n, pin, e, k): U.log_error(f"RH cannot connect {k} in {s.path}")
        return e
    def out(s, **kw):
        for k, n in kw.items():
            n, pin = n if isinstance(n, tuple) else (n, "")
            if not MEL.connect_material_property(n, pin, getattr(MP, "MP_" + k)): U.log_error(f"RH cannot connect {k} of {s.path}")
    def done(s, *usage):
        for u in usage: MEL.set_base_material_usage(s.m, getattr(U.MaterialUsage, "MATUSAGE_" + u), True)
        err = MEL.recompile_material(s.m); EAL.save_loaded_asset(s.m)
        for e in err or []: U.log_error(f"RH {s.path}: {e}")
        return s.m


def instance(name, parent, tex=None, scalar=None, vector=None):
    i = create(f"{W}/MI/{name}", U.MaterialInstanceConstant, U.MaterialInstanceConstantFactoryNew()); MEL.set_material_instance_parent(i, parent); MEL.clear_all_material_instance_parameters(i)
    for k, v in (tex or {}).items():
        if v: MEL.set_material_instance_texture_parameter_value(i, k, v)
        else: U.log_error(f"RH {name}: texture {k} is missing")
    for k, v in (scalar or {}).items(): MEL.set_material_instance_scalar_parameter_value(i, k, float(v))
    for k, v in (vector or {}).items(): MEL.set_material_instance_vector_parameter_value(i, k, U.LinearColor(*v))
    MEL.update_material_instance(i); EAL.save_loaded_asset(i); return i


def texture(file, folder="Tex", kind="color", wrap=True):
    """Import one image. kind: color, color_hq (the house's photo scans: BC7, 8 bits a texel, against BC1's 4: no blocky gradients in the soapstone
    and oak at 4K), normal, normal_dx (both BC5), mask, hdr, data, lut (a colour grading LUT: 16 bit float, no mips, read as stored)."""
    n = os.path.splitext(os.path.basename(file))[0]; path = f"{W}/{folder}/{n}"
    stamp = str(int(os.path.getmtime(file))) + (":bc7" if kind == "color_hq" else ":ns" if kind == "hdr" else "")
    if EAL.does_asset_exist(path):
        t = EAL.load_asset(path)
        if EAL.get_metadata_tag(t, "rh") == stamp: return t
    k = U.AssetImportTask(); [k.set_editor_property(a, b) for a, b in dict(filename=file, destination_path=f"{W}/{folder}", destination_name=n, automated=True, replace_existing=True, save=False).items()]; AT.import_asset_tasks([k]); t = EAL.load_asset(path)
    if not t: U.log_error(f"RH import failed {file}"); return None
    C = U.TextureCompressionSettings; t.set_editor_property("srgb", kind in ("color", "color_hq")); t.set_editor_property("compression_settings", {"color": C.TC_DEFAULT, "color_hq": C.TC_BC7, "normal": C.TC_NORMALMAP, "normal_dx": C.TC_NORMALMAP, "mask": C.TC_MASKS, "hdr": C.TC_HDR_COMPRESSED, "data": C.TC_HDR_F32, "lut": C.TC_HDR}[kind])
    if kind == "normal": t.set_editor_property("flip_green_channel", True)
    if kind == "data": t.set_editor_property("mip_gen_settings", U.TextureMipGenSettings.TMGS_NO_MIPMAPS); t.set_editor_property("filter", U.TextureFilter.TF_NEAREST); t.set_editor_property("never_stream", True)
    if kind == "hdr": t.set_editor_property("mip_gen_settings", U.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE); t.set_editor_property("never_stream", True)      # a light map streamed in at a low mip mixes neighbouring islands: small stones turned white and grey (the ribs, 2026-12-23)
    if kind == "lut": t.set_editor_property("compression_settings", C.TC_HDR); t.set_editor_property("mip_gen_settings", U.TextureMipGenSettings.TMGS_NO_MIPMAPS); t.set_editor_property("lod_group", U.TextureGroup.TEXTUREGROUP_COLOR_LOOKUP_TABLE); t.set_editor_property("never_stream", True)
    a = U.TextureAddress.TA_WRAP if wrap else U.TextureAddress.TA_CLAMP; t.set_editor_property("address_x", a); t.set_editor_property("address_y", a); EAL.set_metadata_tag(t, "rh", stamp); EAL.save_loaded_asset(t); return t


def meshes(file, folder, prune=False):
    """Import a GLB as static meshes only (no materials or textures). Returns {name: mesh}. prune: the folder holds only this GLB, so delete meshes left there by an older import
    (the level places every mesh in the folder: a stale one stands inside the new house)."""
    d = f"{W}/{folder}"; stamp = str(int(os.path.getmtime(file))); tag = d + "/" + os.path.splitext(os.path.basename(file))[0]
    P = U.InterchangeGenericAssetsPipeline(); mp = P.get_editor_property("mesh_pipeline"); P.get_editor_property("material_pipeline").set_editor_property("import_materials", False); P.get_editor_property("material_pipeline").get_editor_property("texture_pipeline").set_editor_property("import_textures", False)
    for k, v in dict(build_nanite=False, generate_lightmap_u_vs=False, import_skeletal_meshes=False, collision=False).items():
        try: mp.set_editor_property(k, v)
        except Exception as e: U.log_warning(f"RH pipeline {k}: {e}")
    P.get_editor_property("common_meshes_properties").set_editor_property("recompute_normals", False); P.get_editor_property("common_meshes_properties").set_editor_property("recompute_tangents", True)
    t = U.AssetImportTask(); o = U.InterchangePipelineStackOverride(); o.add_pipeline(P) if hasattr(o, "add_pipeline") else o.set_editor_property("override_pipelines", [U.SoftObjectPath(P.get_path_name())])
    [t.set_editor_property(a, b) for a, b in dict(filename=file, destination_path=d, automated=True, replace_existing=True, save=False, options=o).items()]; AT.import_asset_tasks([t])
    r = {}
    for p in t.get_editor_property("imported_object_paths"):
        a = EAL.load_asset(p)
        if isinstance(a, U.StaticMesh): r[a.get_name()] = a
    if not r: U.log_error(f"RH no meshes from {file}")
    elif prune:
        for p in EAL.list_assets(d, recursive=False):
            a = EAL.load_asset(p)
            if isinstance(a, U.StaticMesh) and a.get_name() not in r: U.log(f"RH removing stale mesh {p}"); EAL.delete_asset(p)
    return r


def pieces_fresh(out):
    """rockhouse.pieces.fingerprint repeated: the sha1 over the files pieces.json names. False when the pieces were made from another house
    (in ray traced mode their granite is the finished skin: stale pieces stand inside the new walls and flicker). None for pieces made before
    the fingerprint (v1)."""
    import hashlib; J = json.load(open(out + "/pieces/pieces.json")); h = hashlib.sha1(); root = os.path.dirname(out)
    if "source" not in J: return None
    for f in J["source_files"]: q = os.path.join(root, f); h.update(f.encode() + b"\0" + (open(q, "rb").read() if os.path.exists(q) else b"-") + b"\0")
    if os.environ.get("RH_ROOF_BARS"): h.update(os.environ["RH_ROOF_BARS"].encode())
    return J["source"] == h.hexdigest()


V1_DX = float(re.search(r"^V1_DX = ([\d.]+)", open(ROOT + "/landscape/world.py").read(), re.M).group(1))      # one number for the landscape and the game


V3_DX = float(re.search(r"^V3_DX = (-?[\d.]+)", open(ROOT + "/landscape/world.py").read(), re.M).group(1))


def houses():
    """The houses in the world: v2 from out/ at the origin, the frozen v1 (build_v1.sh makes out/house_v1/out) V1_DX ft east and v3 (build_v3.sh makes out/house_v3)
    V3_DX ft, that is west. v4 (build_v3.sh v4 makes out/house_v4) is v3 with plainer finishes and stands
    where v3 stands (instead=True: never shown with it); it needs v3. RH_V1=0, RH_V3=0 and RH_V4=0 leave them out. A house appears once its stones and light bake exist; RH_V3=1 takes v3 before its bake (no house, only the rest), RH_V4=1 v4.
    n is the suffix of each house's assets and material parameters (Build, Build1); boxes are in world feet, x east, y north."""
    r = [dict(n="", label="v2", out=OUT, dx=0.)]; v1 = OUT + "/house_v1/out"
    if os.environ.get("RH_V1", "1") != "0" and os.path.exists(v1 + "/lightmaps/ready.json") and os.path.exists(v1 + "/pieces/pieces.json"): r.append(dict(n="1", label="v1", out=v1, dx=V1_DX))
    v3 = OUT + "/house_v3"; want = os.environ.get("RH_V3", "")
    if want != "0" and os.path.exists(v3 + "/pieces/pieces.json") and os.path.exists(v3 + "/viewer/layout.json") and (want == "1" or os.path.exists(v3 + "/lightmaps/ready.json")): r.append(dict(n="3", label="v3", out=v3, dx=V3_DX))
    v4 = OUT + "/house_v4"; want = os.environ.get("RH_V4", "")
    if any(h["n"] == "3" for h in r) and want != "0" and os.path.exists(v4 + "/pieces/pieces.json") and os.path.exists(v4 + "/viewer/layout.json") and (want == "1" or os.path.exists(v4 + "/lightmaps/ready.json")): r.append(dict(n="4", label="v4", out=v4, dx=V3_DX, instead=True))
    for h in r:
        M = json.load(open(h["out"] + "/model.json")); L, D = M["p"]["plan"]["length"], M["p"]["plan"]["depth"]; dx = h["dx"]
        h.update(L=L, D=D, ridge=M["ridge"], roofs=[(x0 + dx, y0, x1 + dx, y1) for x0, x1, y0, y1 in M["roof_zones"]], yards=[(x0 + dx, y0, x1 + dx, y1) for v in json.load(open(h["out"] + "/pieces/pieces.json"))["yards"].values() for x0, y0, x1, y1 in v],
                 theater=next((r["rects"][0] for r in M["rooms"] if r["name"] == "Movie theater"), (-99, -99, -99, -99)), spawns=json.load(open(h["out"] + "/viewer/layout.json"))["spawns"])
    return r
