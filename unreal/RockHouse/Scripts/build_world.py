"""Builds every asset and the level from out/lightmaps, out/landscape and out/sounds (and out/house_v1, out/house_v3, out/house_v4).
setup.sh runs it in an editor with no window. It needs an open level, so the pythonscript commandlet will not do.
RH_STAGES=comma list limits the work: house,sounds,land,plants,level"""
import importlib, json, os, re, sys, random, struct
import unreal as U
sys.path.insert(0, os.path.join(U.Paths.convert_relative_path_to_full(U.Paths.project_dir()), "Scripts"))
import rh, materials; importlib.reload(rh); importlib.reload(materials)
from rh import *

STAGES = set((os.environ.get("RH_STAGES") or "house,sounds,land,apron,pieces,plants,level").split(",")); L, V, LM = OUT + "/landscape", OUT + "/viewer", OUT + "/lightmaps"
FT = 30.48; loc = lambda x, y, z: U.Vector(x * FT, -y * FT, z * FT); SMS = U.get_editor_subsystem(U.StaticMeshEditorSubsystem); has = os.path.exists
TILE = {"soapstone": (2, 2), "sandstone": (2.2, 1.2), "oak_floor": (4.2, 1.44), "oak": (1.6, .8), "wood": (1.6, .8), "oak_door": (1.6, .8), "lumber": (1.6, .8), "flags": (1.82, 1.22), "counter": (.8, .8), "weave": (.25, .25)}; ROUGH = {"granite": .5, "granite_roof": .55}; PH = OUT + "/textures_photo"; SHINE = dict(soapstone=1, lumber=1.3, flags=.55, counter=.35, oak=.8, oak_door=.8, wood=.75, oak_floor=.62, granite=1, granite_roof=1)
# least roughness by glTF material: the finishes the photo scans (all polished, about .02) cannot give. Flamed fins, hearth and pit treads; honed plinths and oculus ring.
# Mirror-black stone there read as steel plates and shimmered under the moving camera (2026-12-20)
FINISH = {**{f"V_granite_{k}": .74 for k in "abcd"}, **{f"V_granite_roof_{k}": .80 for k in "abcd"}, "V_granite_smooth": .42,      # sawn, split and flamed skin: the scans are polished slabs, and at .5 the roof mirrored the sun as a white sheet (2026-12-22)
          "V_granite_tread": .55, "V_counter_honed": .42, "V_flags": .32}        # honed floor flags: the polished-slab scan read as a mirror and shimmered
# the heater's fire (2026-12-20): flame cards' brightness (M_Fire Intensity), the glow of the embers and logs (times their colour), the point light
# in the flames (lumens, M_FireFlicker on it). Set against the baked hall at 4K HDR: the flames' cores stay below white
FIRE = dict(flames=2.6, embers=2.6, logs=1.6, light=110, light_z=1.0)


def noise_tex():
    """Tileable fractal noise, made once with numpy outside the editor."""
    return texture(OUT + "/textures/noise.png", kind="mask")


def glb_json(p):
    import struct
    with open(p, "rb") as f: h = f.read(20); return json.loads(f.read(struct.unpack("<I", h[12:16])[0]))


def srgb_factor(m): return m.get("pbrMetallicRoughness", {}).get("baseColorFactor", [1, 1, 1, 1])[:3]


WINDOW_OAK = (1.20, 1.36, 1.70)      # P_oak_floor's mean over P_oak's was (1.08, 1.14, 1.34): in the game's photographs the frames, in their shaded reveals, still came out redder and darker than the floor
ROOF_WARM = (1.029, .980, .941)      # v4's sorted roof: a touch warmer than v3's (roof.py: warm (1.05, 1, .96) at gain 1.13 against 1.15)
# taps, range knobs and island lights (2026-12-25, the owner: softer silver): darker and more satin than the model's steel, or they read white
SILVER = dict(tint=(.40, .43, .47), rough=.33)      # brushed silver: at .42 and above it reads white; the tint is cool against the warm rooms
if os.environ.get("RH_SILVER"): q = [float(v) for v in os.environ["RH_SILVER"].split(",")]; SILVER = dict(tint=tuple(q[:3]), rough=q[3])   # to compare settings: "r,g,b,rough"
# the sheets of stainless (range, hood, fridge, dishwasher): as modelled (light tint, rough .27) they mirror the oak and read as copper; a cool tint and a
# little more roughness make them neutral brushed steel (2026-12-25). Less metal read as white paint, less rough as copper again
STEEL = dict(metal=1., tint=(.34, .40, .50), rough=.36)
if os.environ.get("RH_STEEL"): q = [float(v) for v in os.environ["RH_STEEL"].split(",")]; STEEL = dict(metal=q[0], tint=tuple(q[1:4]), rough=q[4])   # "metal,r,g,b,rough"


def one_granite(out):
    """The photo every granite of this house wears, when its pieces.json names one (v2: one stone colour, owner 2026-12-25); else None."""
    f = out + "/pieces/pieces.json"; return json.load(open(f)).get("one_granite") if has(f) else None


def house(h):
    """One house with its baked light. h from rh.houses(): v2's assets go to House, Bake and MI/<slot>; v1's to House1, Bake1 and MI/v1_<slot>, v3's and v4's likewise."""
    if not has(h["out"] + "/lightmaps/ready.json"): U.log_warning(f"RH {h['label']}: no light bake yet, house not imported"); return
    sx, LM, OUTH = h["n"], h["out"] + "/lightmaps", h["out"]; pre = h["label"] + "_" if sx else ""; own = sx != "1"           # v2 and v3 share the pale sandstone and the flame cards
    one = one_granite(OUTH); noise = noise_tex(); M = materials.house(noise); glass = materials.glass(); private = materials.privacy_glass(); materials.fire(); flame = EAL.load_asset(f"{W}/M_Fire"); src = LM + "/house_lm.glb"; J = glb_json(src); A = json.load(open(LM + "/atlases.json")); ob = A["objects"]; ms = meshes(src, "House" + sx, prune=True); mats = {}
    bake = {a: (texture(f"{LM}/lm_lamps_{a}.exr", "Bake" + sx, "hdr", False), texture(f"{LM}/lm_sky_{a}.exr", "Bake" + sx, "hdr", False)) for a in A["atlases"]}
    img = {i: im.get("name", "") for i, im in enumerate(J.get("images", []))}; G = {m["name"]: m for m in J["materials"]}
    toned = {J["materials"][p["material"]]["name"] for me in J["meshes"] for p in me["primitives"] if "COLOR_0" in p["attributes"]}      # v4's sorted roof: each stone's tone is in its corners
    def mat(slot, atlas):
        if slot in ("V_glass_bath", "V_glass_door"): return private["switch"][0]           # v3's switchable glass
        if slot == "V_glass_frost": return private["frost"][0]
        if slot.startswith("V_glass"): return glass
        if slot == "V_fire" and own:                    # v2's flame cards (v1 keeps its glowing cones)
            if "fire" not in mats: mats["fire"] = instance("fire", flame, dict(Tex=texture(f"{OUTH}/textures/fire.png", kind="color_hq")), dict(Intensity=FIRE["flames"]))
            return mats["fire"]
        key = f"{pre}{slot}_{atlas}"
        if key in mats: return mats[key]
        m = G[slot]; p = m.get("pbrMetallicRoughness", {}); tx = {}; tint = srgb_factor(m); base = None
        scale = (1, 1)
        if "baseColorTexture" in p:
            base = img[J["textures"][p["baseColorTexture"]["index"]]["source"]]; f = f"{OUTH}/textures/{base}.jpg"; base = base.split(".")[0]; base = one if one and re.fullmatch(r"V_granite_([abcd]|smooth|roof_[abcd])", slot) else base; ph = json.load(open(PH + "/slots.json")); scale = (1, 1)
            if base in ph:
                tx.update(Tex=texture(f"{PH}/P_{base}{'_pale' if base == 'sandstone' and own else ''}.jpg", kind="color_hq"), Nrm=texture(f"{PH}/P_{base}_n.png", kind="normal_dx"), Rgh=texture(f"{PH}/P_{base}_r.jpg", kind="mask")); scale = [o / n for o, n in zip(TILE.get(base, (1, 1)), ph[base])]
            else: tx["Tex"] = texture(f, "Tex" + sx)
        if atlas in bake: tx["LampBake"], tx["SkyBake"] = bake[atlas]
        glow = m.get("emissiveFactor", [0, 0, 0]); s = m.get("extensions", {}).get("KHR_materials_emissive_strength", {}).get("emissiveStrength", 1); k = "granite_roof" if "granite_roof" in slot else "granite" if "granite" in slot else base or ""
        photo = "Nrm" in tx; sc = dict(Rough=SHINE.get(k, 1) if photo else p.get("roughnessFactor", 1), MinRough=FINISH.get(slot, 0), Metal=p.get("metallicFactor", 1), Bump=1 if photo else 0, Outdoor=1, Live=str(atlas).startswith("exterior"), LampScale=A["atlases"][atlas].get("lamp_scale", 1) if atlas in bake else 1, GlowLamps=1)
        if slot in ("V_embers", "V_logs") and own: sc.update(GlowTex=1, GlowLamps=0); glow = [FIRE[slot[2:]]] * 3; s = 1          # their colour is their glow, lamps on or off
        if slot == "V_screen": tx["Tex"] = texture(OUT + "/stills/exterior_south.png"); sc["GlowTex"] = 1; glow = [1.2, 1.2, 1.2]; tint = [1, 1, 1]; s = 1
        if own and str(atlas).startswith("furniture") and slot in ("V_brushed_steel", "V_chrome"): tint = SILVER["tint"]; sc["Rough"] = SILVER["rough"]
        if own and slot == "V_oak_window": tint = WINDOW_OAK     # v2's windows: the oak photo brought to the light floor photo's tone (owner, 2026-12-26)
        if own and slot == "V_stainless": tint = STEEL["tint"]; sc.update(Rough=STEEL["rough"], Metal=STEEL["metal"])
        warm = {}
        if slot in toned: sc["Tone"] = 1; warm = dict(ToneTint=(*((1, 1, 1) if one else ROOF_WARM), 1))
        mats[key] = instance(key, M, tx, sc, dict(**warm, UVScale=(*scale, 0, 0), Tint=(*tint, 1), Glow=(*[g * s for g in glow], 0))); return mats[key]
    for n, me in ms.items():
        a = ob.get(n) or ob.get(n.replace("H_", "H_", 1)); a = a.get("atlas") if isinstance(a, dict) else a
        names = [str(s.get_editor_property("imported_material_slot_name")) for s in me.get_editor_property("static_materials")]; first = next(s for s in names if s in G)
        gone = [i for i, s in enumerate(names) if s not in G]          # a re-import keeps the slots of materials the house no longer has (V_brass, 2026-12-22)
        if gone:
            SM = U.get_editor_subsystem(U.StaticMeshEditorSubsystem); used = {SM.get_lod_material_slot(me, 0, k) for k in range(me.get_num_sections(0))}; bad = [names[i] for i in gone if i in used]
            if bad: raise KeyError(f"{n}: faces use {bad}, not in {src}")
            U.log(f"RH {n}: unused old slots {[names[i] for i in gone]}")
        for i, s in enumerate(names): me.set_material(i, mat(s if s in G else first, a))
        finish(me, complex_=not n.startswith(("H_bannister_bal", "H_stair_bal")))   # v1 steel balusters only; v2 glass guards (*_glass) collide per triangle and BlockAll in level()
    U.log(f"RH house {h['label']} {len(ms)} meshes, {len(mats)} materials")


def finish(me, complex_=False, shadow_lod=None):
    b = me.get_editor_property("body_setup")
    if b: b.set_editor_property("collision_trace_flag", U.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE if complex_ else U.CollisionTraceFlag.CTF_USE_DEFAULT)
    me.set_editor_property("light_map_coordinate_index", 1); EAL.save_loaded_asset(me)


def sounds():
    for f in sorted(os.listdir(OUT + "/sounds")):
        n = f[:-4]; k = U.AssetImportTask(); [k.set_editor_property(a, b) for a, b in dict(filename=f"{OUT}/sounds/{f}", destination_path=f"{W}/Sound", destination_name=n, automated=True, replace_existing=True, save=False).items()]; AT.import_asset_tasks([k])
        w = EAL.load_asset(f"{W}/Sound/{n}"); w.set_editor_property("looping", not n.startswith(("thunder", "stone"))); EAL.save_loaded_asset(w)


def info(): return json.load(open(L + "/materials.json"))


def tset(d, big=2048):
    """Textures of one slot: {Tex, NormalTex, RoughTex}."""
    r = dict(Tex=texture(f"{L}/{d['albedo']}"), NormalTex=texture(f"{L}/{d['normal']}", kind="normal"))
    if "roughness" in d: r["RoughTex"] = texture(f"{L}/{d['roughness']}", kind="mask")
    return r


def land():
    noise = noise_tex(); I = info(); G = I["ground"]; four = {k: (*[tset(G[v])[q] for q in ("Tex", "NormalTex", "RoughTex")], G[v]["tile_size_m"]) for k, v in dict(rock="bedrock", forest="forest_floor", gravel="gravel", grass="meadow").items()}
    T = materials.terrain(noise, four); S = materials.ground(noise); lake = materials.lake(noise)
    surf = lambda n, g, **k: instance(n, S, tset(G[g]), dict(Tile=G[g]["metre_uv_scale"], **k))
    by = dict(setts=surf("setts", "setts", Puddles=.6, Melt=.12), stone=surf("stone", "drystone", Puddles=0), flagstone=surf("flagstone", "flagstone", Puddles=.4, Melt=.1), granite=surf("granite", "bedrock", Puddles=0), water=lake, terrain=T)
    for f in ("terrain_near", "terrain_far", "driveway", "path", "walls", "lake"):
        for n, me in meshes(f"{L}/{f}.glb", "Land").items():
            for i, s in enumerate(me.get_editor_property("static_materials")): me.set_material(i, by[str(s.get_editor_property("imported_material_slot_name")).split(".")[0]])
            finish(me, complex_=f not in ("lake", "terrain_far"))


def pieces(h):
    """The shell as loose stones and steel, from rockhouse/pieces.py. One M_Piece serves both houses: each instance names its data texture, build parameter (Slot) and place (Offset)."""
    if pieces_fresh(h["out"]) is False: raise RuntimeError(f"RH {h['out']}/pieces was made from an older house: run  uv run python -m rockhouse.pieces  (v3: ./build_v3.sh)")
    n = h["n"]; D = h["out"] + "/pieces"; data = texture(D + "/data.exr", "Tex" + n, kind="data"); M = materials.piece(texture(OUT + "/pieces/data.exr", kind="data"), noise_tex()); ph = json.load(open(PH + "/slots.json")); tint = dict(stainless=(.60, .61, .63, 1))
    own = dict(Slot={"": 0, "1": 1, "3": 2, "4": 3}[n]); at = dict(Offset=(h["dx"] * FT, 0, 0, 0))
    f = json.load(open(D + "/pieces.json")).get("marks"); one = one_granite(h["out"]); marks = texture(f"{D}/{f}", "Tex" + n, kind="data") if f else None
    for nm, me in meshes(D + "/pieces.glb", "Pieces" + n, prune=True).items():
        roof, sorted_ = {}, {}
        if marks and nm[2:].startswith("granite_roof"):      # the marked stones wear one photo whatever their slot's shade, so only their tone tells them apart
            rp = one or "granite_roof_a"; roof = dict(Marks=marks, RoofTex=texture(f"{PH}/P_{rp}.jpg", kind="color_hq"), RoofNrm=texture(f"{PH}/P_{rp}_n.png", kind="normal_dx"), RoofRgh=texture(f"{PH}/P_{rp}_r.jpg", kind="mask"))
            sorted_ = dict(RoofUV=(1 / ph[rp][0], 1 / ph[rp][1], 0, 0), RoofTint=(*((1, 1, 1) if one else ROOF_WARM), 1))
        k = nm[2:]; t = {"granite_smooth": "granite_d", "granite_sawn": "granite_d"}.get(k, k); name = f"piece{n}_{k}"
        if one and re.fullmatch(r"granite_([abcd]|smooth|sawn|roof_[abcd])", k): t = one
        if t == "sandstone": i = instance(name, M, dict(Data=data, Tex=texture(D + "/P_sawn.jpg", "Tex" + n), Nrm=texture(D + "/P_sawn_n.png", "Tex" + n, kind="normal"), Rgh=texture(D + "/P_sawn_r.jpg", "Tex" + n, kind="mask")), dict(Rough=1, **own), dict(UVScale=(1 / 1.6, 1 / 1.6, 0, 0), **at))
        elif t in ph: i = instance(name, M, dict(Data=data, Tex=texture(f"{PH}/P_{t}.jpg", kind="color_hq"), Nrm=texture(f"{PH}/P_{t}_n.png", kind="normal_dx"), Rgh=texture(f"{PH}/P_{t}_r.jpg", kind="mask"), **roof), dict(Rough=SHINE.get(k[:-2], 1), MinRough=.80 if "roof" in k else .74, Marked=int(bool(roof)), **own, **(dict(Vary=.04) if one else {})), dict(UVScale=(1 / ph[t][0], 1 / ph[t][1], 0, 0), **at, **sorted_))
        else: i = instance(name, M, dict(Data=data), dict(Rough=.32, Metal=1, **own), dict(Tint=tint[k], **at))
        [me.set_material(j, i) for j in range(len(me.get_editor_property("static_materials")))]; me.set_editor_property("positive_bounds_extension", U.Vector(9000, 9000, 3000)); me.set_editor_property("negative_bounds_extension", U.Vector(9000, 9000, 3000)); EAL.save_loaded_asset(me)
    G = info()["ground"]["bedrock"]; R = instance("rock_cut", materials.ground(noise_tex()), tset(G), dict(Puddles=0, Tile=G["metre_uv_scale"]))
    for nm, me in meshes(D + "/rock.glb", "Rock" + n, prune=True).items(): me.set_material(0, R); finish(me, complex_=True)
    U.log(f"RH pieces {h['label']} ready")


def apron(h):
    """Stone apron, walk and porch floor from the house model, which are not part of the light bake."""
    if h.get("instead"): return                            # v4 stands on v3's apron (level() gives it both tags)
    f = lambda k, kind: texture(f"{PH}/P_flags{k}", kind=kind); M = instance("apron", materials.ground(noise_tex()), dict(Tex=f(".jpg", "color_hq"), NormalTex=f("_n.png", "normal_dx"), RoughTex=f("_r.jpg", "mask")), dict(Puddles=.35), dict(Tint=(.62, .62, .62, 1)))
    for n, me in meshes(h["out"] + "/viewer/site.glb", "Site" + h["n"], prune=True).items():
        if n in ("S_apron", "S_walk", "S_porch"): [me.set_material(i, M) for i in range(len(me.get_editor_property("static_materials")))]; finish(me, complex_=True)
        else: EAL.delete_asset(me.get_path_name())
    if h["n"] in ("", "1"): cover(h)                         # v2 and v1 have openings in their aprons


def plants():
    F, B, IM = materials.foliage(), materials.bark(), materials.impostor(); S = json.load(open(L + "/seasons.json")); I = info()["meshes"]; R = materials.ground(noise_tex()); cache = {}
    def mat(name, slot):
        d = I[name]["slots"][slot]; sp = I[name].get("species"); key = ("lawn_" if name.startswith("lawn") else "") + os.path.basename(d["albedo"])[2:-4].replace("_albedo", "")
        if key in cache: return cache[key]
        if slot in ("leaf", "needle"):
            s = S[sp]; v = s["autumn"].get("variants"); v = list(v.values()) if v else None; m = s["atlas_mean_linear"]
            t3 = lambda q: [tuple(x) + (1,) for x in (q.get("targets_linear") or [[c * n for c, n in zip(t, m)] for t in q["tints"]])]; a, b = (t3(v[0]), t3(v[1 if len(v) > 1 else 0])) if v else ([tuple(m) + (1,)] * 3,) * 2; small = I[name]["height_m"] < 2.5
            vec = dict(Mean=(*m, 1), A0=a[0], A1=a[1], A2=a[2], B0=b[0], B1=b[1], B2=b[2], SpringTint=(*s["spring"]["tint"], 1), WinterTint=(*(s["winter"].get("tint") or [1, 1, 1]), 1))
            cache[key] = instance(key, F, tset(d), dict(Turns=1 if v else 0, Drops=float(s["drops_leaves"]), Keep=s["winter"].get("winter_keep", 0), HoldsSnow=.62 if slot == "needle" else .5, ShareA=v[0]["share"] / (v[0]["share"] + v[1]["share"]) if v and len(v) > 1 else 1, Sway=.35 if small else 1), dict(vec, Hue=(1.22, 1.02, .55, 1) if slot == "needle" else (.80, 1.02, .55, 1) if name.startswith("lawn") else (1.08, 1, .85, 1)))
        elif slot == "impostor": cache[key] = instance(key, IM, dict(Tex=tset(d)["Tex"]), dict(Rows=2 if S[sp]["evergreen"] else 4))
        elif slot == "bark" and "species" in I[name]: cache[key] = instance(key, B, tset(d))
        else: cache[key] = instance(key, R, tset(d), dict(Puddles=0))
        return cache[key]
    def dress(me, n): [me.set_material(i, mat(n, str(s.get_editor_property("imported_material_slot_name")).split(".")[0])) for i, s in enumerate(me.get_editor_property("static_materials"))]
    for n in I:
        if EAL.does_directory_exist(f"{W}/Plants/{n}"): EAL.delete_directory(f"{W}/Plants/{n}")
        ms = [list(meshes(f"{L}/{n}_LOD{i}.glb", f"Plants/{n}/L{i}").values())[0] for i in range(len(I[n]["tris"]))]; me = ms[0]
        for i, x in enumerate(ms[1:], 1): SMS.set_lod_from_static_mesh(me, i, x, 0, True)
        dress(me, n); SMS.set_lod_screen_sizes(me, {4: [1, .50, .22, .085], 3: [1, .25, .07], 2: [1, .16], 1: [1]}[len(ms)]); finish(me)
        if len(ms) == 4: dress(ms[3], n); finish(ms[3])
    U.log(f"RH plants {len(I)}")


ENVELOPE = ("cavity_insulation", "roof_insulation", "granite_ties", "granite_struts", "roof_keys")   # concept A (2026-12-18): the cellular glass and the stone ties and struts through it. In build mode the ties and struts come as granite pieces (out/pieces), drawn by material slot


def cover(h):
    """A flat slab face in the apron's stone just under the apron's top, over its whole rectangle: seen only through the openings of the apron (basement, areaway)
    while the house is hidden (ARHBuilder). v3's apron has no openings."""
    D = f"Cover{h['n']}"; a = [me for me in (EAL.load_asset(p) for p in EAL.list_assets(f"{W}/Site{h['n']}")) if me.get_name() == "S_apron"][0]; b = a.get_bounding_box()
    x0, x1, y0, y1, z = b.min.x / 100 + .02, b.max.x / 100 - .02, b.min.y / 100 + .02, b.max.y / 100 - .02, b.max.z / 100 - .012         # metres; glTF (x, up, south)
    pos = [(x0, z, y0), (x1, z, y0), (x1, z, y1), (x0, z, y1)]; data = b"".join(struct.pack("<3f", *p) for p in pos) + struct.pack("<12f", *(0, 1, 0) * 4) + b"".join(struct.pack("<2f", p[0] / 1.82, p[2] / 1.82) for p in pos) + struct.pack("<6H", 0, 2, 1, 0, 3, 2)
    acc = lambda view, n, kind, ct=5126, **k: dict(bufferView=view, componentType=ct, count=n, type=kind, **k)
    j = json.dumps(dict(asset=dict(version="2.0"), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(mesh=0, name="S_cover")], materials=[dict(name="V_cover")], buffers=[dict(byteLength=len(data))],
        bufferViews=[dict(buffer=0, byteOffset=o, byteLength=n) for o, n in ((0, 48), (48, 48), (96, 32), (128, 12))],
        accessors=[acc(0, 4, "VEC3", min=[x0, z, y0], max=[x1, z, y1]), acc(1, 4, "VEC3"), acc(2, 4, "VEC2"), acc(3, 6, "SCALAR", 5123)],
        meshes=[dict(name="S_cover", primitives=[dict(attributes=dict(POSITION=0, NORMAL=1, TEXCOORD_0=2), indices=3, material=0)])])).encode()
    j += b" " * (-len(j) % 4); data += b"\0" * (-len(data) % 4); f = f"{OUT}/cover{h['n'] or '2'}.glb"
    open(f, "wb").write(struct.pack("<4sII", b"glTF", 2, 28 + len(j) + len(data)) + struct.pack("<I4s", len(j), b"JSON") + j + struct.pack("<I4s", len(data), b"BIN\0") + data)
    M = EAL.load_asset(f"{W}/MI/apron")
    for me in meshes(f, D, prune=True).values(): me.set_material(0, M); finish(me, complex_=True)


def level():
    P = f"/Game/Maps/RockHouse"; LES = U.get_editor_subsystem(U.LevelEditorSubsystem); EAS = U.get_editor_subsystem(U.EditorActorSubsystem)
    if EAL.does_asset_exist(P): LES.load_level(P); [EAS.destroy_actor(a) for a in EAS.get_all_level_actors() if not isinstance(a, (U.WorldSettings, U.Brush))]
    else: LES.new_level(P)
    def put(me, folder, at=U.Vector(0, 0, 0)): a = EAS.spawn_actor_from_object(me, at); a.set_folder_path(folder); a.set_actor_label(me.get_name()); return a
    allm = lambda d: [x for x in (EAL.load_asset(p) for p in EAL.list_assets(f"{W}/{d}")) if isinstance(x, U.StaticMesh)] if EAL.does_directory_exist(f"{W}/{d}") else []
    for h in HOUSES:                                    # each house's meshes are in its own plan feet; v1 stands V1_DX ft east
        x, at, lb = h["n"], loc(h["dx"], 0, 0), h["label"]
        for me in allm("House" + x):
            if me.get_name().removeprefix("H_") in ENVELOPE: continue                                         # inside the walls and the roof: never shown (the scene does not export them)
            a = put(me, f"House {lb}", at); a.tags = ["House" + x] + (["Twin"] if "granite" in me.get_name() and "sill" not in me.get_name() and "granite_in" not in me.get_name() else []); c = a.static_mesh_component; n = me.get_name(); c.set_editor_property("cast_shadow", "glass" not in n)
            if "glass" in n: c.set_collision_profile_name("BlockAll")
            if n.startswith("F_"): c.set_editor_property("cast_shadow", True)
        for me in allm("Site" + x): put(me, "Land", at).tags = ["House" + x, "Site"] + [f"House{o['n']}" for o in HOUSES if x == "3" and o.get("instead")]           # apron, walk and porch floor: stay when the house is hidden, so the ground has no hole
        for me in allm("Cover" + x): put(me, "Land", at).tags = ["House" + x, "Cover"]
        for me in allm("Rock" + x): put(me, f"Pieces {lb}", at).tags = ["Pieces" + x]
        for me in allm("Pieces" + x):
            a = put(me, f"Pieces {lb}", at); a.tags = ["Pieces" + x] + (["Skin"] if "granite" in me.get_name() and "smooth" not in me.get_name() else []); c = a.static_mesh_component; c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION); c.set_editor_property("visible_in_ray_tracing", False); c.set_editor_property("affect_dynamic_indirect_lighting", False); c.set_editor_property("shadow_cache_invalidation_behavior", U.ShadowCacheInvalidationBehavior.ALWAYS)
    for me in allm("Land"): a = put(me, "Land"); (a.static_mesh_component.set_editor_property("cast_shadow", False) if "far" in me.get_name() or me.get_name() == "lake" else None)
    for h in HOUSES:                                    # the fire's light: warm, wavering (M_FireFlicker), inside the firebox; out with the house in build mode
        Hm = json.load(open(h["out"] + "/model.json")).get("heater")
        if not Hm: continue
        a = EAS.spawn_actor_from_class(U.PointLight, loc(Hm["c"][0] + h["dx"], Hm["c"][1], Hm["firebox"]["zf"] + FIRE["light_z"])); a.set_folder_path(f"House {h['label']}"); a.set_actor_label("heater_fire_light"); a.tags = ["House" + h["n"]]
        c = a.get_component_by_class(U.PointLightComponent); c.set_mobility(U.ComponentMobility.MOVABLE); h["n"] == "1" or c.set_editor_property("specular_scale", 0.)      # v2, v3: no flat orange disc mirrored in the great window
        c.set_editor_property("intensity_units", U.LightUnits.LUMENS); c.set_editor_property("intensity", FIRE["light"])
        c.set_editor_property("light_color", U.Color(r=255, g=148, b=66, a=255)); c.set_editor_property("attenuation_radius", 1200); c.set_editor_property("source_radius", 12); c.set_editor_property("cast_shadows", True)
        c.set_editor_property("light_function_material", EAL.load_asset(f"{W}/M_FireFlicker"))
    E = EAS.spawn_actor_from_class(U.RHEnvironment, U.Vector(0, 0, 0)); load = EAL.load_asset; snd = lambda n: load(f"{W}/Sound/{n}")
    for h in HOUSES:
        B = EAS.spawn_actor_from_class(U.RHBuilder, loc(h["dx"], 0, 0)); B.set_actor_label(f"Builder {h['label']}"); R = h["yards"] + [(h["dx"] - 4, -20, h["dx"] + h["L"] + 4, h["D"] + 14)]; bx = [min(r[0] for r in R), min(r[1] for r in R), max(r[2] for r in R), max(r[3] for r in R)]      # house and yards, world feet
        for k, v in dict(params=collection(), stone_sounds=[snd(f"stone{i}") for i in range(4)], suffix=h["n"], label=h["label"], instead=h.get("instead", False), origin=U.Vector(h["dx"], 0, 0), size=U.Vector(h["L"], h["D"], h["ridge"]), theater=U.Vector4(*h["theater"]),
                         yard_box=U.Vector4(bx[0] - 6, bx[1] - 6, bx[2] + 6, bx[3] + 6), place_names=list(h["spawns"]), place_spots=[U.Vector4(*v) for v in h["spawns"].values()]).items(): B.set_editor_property(k, v)
    noise = noise_tex(); sky = materials.sky(noise); pr = materials.precipitation(); private = materials.privacy_glass()
    for k, v in dict(params=collection(), glass_fast=materials.glass(), glass_lit=materials.glass_lit(), more_fast=[private[k][0] for k in ("switch", "frost")], more_lit=[private[k][1] for k in ("switch", "frost")], look_lut=texture(OUT + "/look/agx_lut.exr", kind="lut", wrap=False) if has(OUT + "/look/agx_lut.exr") else None, rain_material=pr["M_Rain"], snow_material=pr["M_SnowFall"], bolt_material=pr["M_Bolt"], rain_sound=snd("rain"), wind_sound=snd("wind"), bird_sound=snd("birds"), night_sound=snd("night"), thunder_near=[snd(f"thunder_near{i}") for i in range(3)], thunder_far=[snd(f"thunder_far{i}") for i in range(3)]).items(): E.set_editor_property(k, v)
    lamps = {h["label"]: json.load(open(h["out"] + "/viewer/layout.json"))["lights"] for h in HOUSES}
    if "v4" in lamps and lamps["v4"] != lamps["v3"]: raise RuntimeError("RH v4's lamps are not v3's: they share one set, so build both from the same code (delete out/house_v3 and out/house_v4's viewer files)")
    lights = [(h["dx"], l) for h in HOUSES if not h.get("instead") for l in lamps[h["label"]]]                     # v4's are v3's: once is enough
    E.set_editor_property("lamp_spots", [U.Vector4(l["p"][0] + dx, l["p"][1], l["p"][2], l["size"]) for dx, l in lights]); E.set_editor_property("lamp_watts", [l["w"] for dx, l in lights])
    d = E.get_editor_property("dome"); d.set_static_mesh(load("/Engine/BasicShapes/Sphere")); d.set_material(0, sky); d.set_editor_property("relative_scale3d", U.Vector(6000, 6000, 6000))
    if has(L + "/placement.json"):
        pl = json.load(open(L + "/placement.json")); fo = EAS.spawn_actor_from_class(U.RHForest, U.Vector(0, 0, 0)); tot = 0
        for k, items in pl.items():
            if k.startswith("_"): continue
            far = k.startswith("far_"); n = k[4:] if far else k; me = load(f"{W}/Plants/{n}/L{3 if far else 0}/{n}_LOD{3 if far else 0}")
            if not me: U.log_warning(f"RH no mesh for {k}"); continue
            flat = [float(x) for i in items for x in i[:5]]; fo.add_kind(me, flat, far); tot += len(items)
        U.log(f"RH placed {tot} plants")
    s = EAS.spawn_actor_from_class(U.PlayerStart, loc(56, 64, 2)); s.set_actor_rotation(U.Rotator(0, 0, 90), False); LES.save_current_level(); U.log("RH level saved")


HOUSES = houses(); U.log("RH houses " + ", ".join(f"{h['label']} at x {h['dx']:g} ft" for h in HOUSES))
for st in ("house", "sounds", "land", "apron", "pieces", "plants", "level"):
    if st not in STAGES: continue
    U.log(f"RH stage {st}")
    if st in ("house", "apron", "pieces"): [globals()[st](h) for h in HOUSES]
    else: globals()[st]()
U.log("RH done")
