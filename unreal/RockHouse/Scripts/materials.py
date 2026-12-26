"""Master materials. Light indoors and on stone = colour x (lamp bake x lamps + sky bake x sky colour) + live sun."""
import json, os
import unreal as U
from rh import *

COMMON = """
#define LUM(c) dot(c, float3(.3, .59, .11))
"""
NOISE = "float2 q = {p}; float nz = Texture2DSample(Noise, NoiseSampler, q).r;"


def keep(*names):
    """Skip building when the function's source is unchanged since the saved assets were made."""
    import hashlib, inspect
    def wrap(fn):
        def run(*a):
            h = hashlib.md5((inspect.getsource(fn) + COMMON + NOISE + SEASON + WIND + SNOWTOP + PIECE + ROOFMARKS + ROOMS + UNDER + repr(sorted(SCALARS) + sorted(VECTORS)) + repr([x.get_name() if hasattr(x, "get_name") else str(x) for x in a])).encode()).hexdigest(); paths = [f"{W}/{n}" for n in names]
            if all(EAL.does_asset_exist(q) and EAL.get_metadata_tag(EAL.load_asset(q), "rh") == h for q in paths): m = [EAL.load_asset(q) for q in paths]; return m[0] if len(m) == 1 else dict(zip(names, m))
            r = fn(*a)
            for q in paths: x = EAL.load_asset(q); EAL.set_metadata_tag(x, "rh", h); EAL.save_loaded_asset(x)
            U.log(f"RH built {names}"); return r
        return run
    return wrap


def white(): return EAL.load_asset("/Engine/EngineResources/WhiteSquareTexture")
def white_mask(): return texture(OUT + "/textures/white.png", kind="mask")
def black(): return EAL.load_asset("/Engine/EngineResources/Black")
def flat(): return EAL.load_asset("/Engine/EngineMaterials/DefaultNormal")


@keep("M_House")
def house(noise):
    g = Mat("M_House"); wn, wp, cv = g.node("VertexNormalWS"), g.node("WorldPosition"), g.node("CameraVectorWS")
    lm = g.node("TextureSampleParameter2D", parameter_name="LampBake", texture=black_hdr(), sampler_type=U.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR); sk = g.node("TextureSampleParameter2D", parameter_name="SkyBake", texture=black_hdr(), sampler_type=U.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    for t in (lm, sk): MEL.connect_material_expressions(g.uv(1), "", t, "UVs")
    vc = g.node("VertexColor")
    c = g.custom(COMMON + """
float2 u = UV * UVScale.xy; float3 A = Texture2DSample(Tex, TexSampler, u).rgb * Tint; A *= lerp(1, lerp(VC * ToneTint * 1.5, 1, VA), Tone); float3 N; N.xy = (Texture2DSample(Nrm, NrmSampler, u).rg * 2 - 1) * Bump; N.z = sqrt(saturate(1 - dot(N.xy, N.xy)));
float open = smoothstep(.36, .62, LUM(Sk)); float nz = Texture2DSample(Noise, NoiseSampler, WP.xy / 700).r, nf = Texture2DSample(Noise, NoiseSampler, WP.xy / 90 + WP.z / 130).r;
float R = max(saturate(Rough * Texture2DSample(Rgh, RghSampler, u).r), MinRough), M = Metal; R = max(R, .5 * open * Stone * (1 - M));
float wet = Wet * open * Stone; A *= lerp(1, .55, wet * .9); R = lerp(R, .16 + .25 * nf, wet * .85); N = lerp(N, float3(0, 0, 1), wet * .5 * saturate(WN.z));
float snow = saturate((WN.z - .38 + (nz - .5) * .35) * 4) * open * smoothstep(0, .6, Snow * 1.5 - nz * .5); snow = max(snow, saturate((WN.z + .12) * 2) * (nf > .62) * .35 * open * Snow);
A = lerp(A, float3(.80, .84, .90), snow); R = lerp(R, .8, snow); M *= 1 - snow; N = lerp(N, float3(0, 0, 1), snow);
float live = Live * Rays; float3 L = Lm * LampScale * LampC + Sk * SkyC * (1 - live); float3 F0 = lerp(.04, A, M); float nv = saturate(dot(WN, CV));
float4 r = R * float4(-1, -.0275, -.572, .022) + float4(1, .0425, 1.04, -.04); float a4 = min(r.x * r.x, exp2(-9.28 * nv)) * r.x + r.y; float2 AB = float2(-1.04, 1.04) * a4 + r.zw;
Em = Baked * (A * (1 - M) * L + (F0 * AB.x + AB.y) * L * lerp(1.0, .8, R) * lerp(1, smoothstep(.30, .45, R), Rays)) + Glow * lerp(1, Lamps, GlowLamps) * lerp(1, A, GlowTex);
Ro = R; Me = M; No = N; AO = 1 - Baked * (1 - live); Sp = lerp(.5, .12, saturate((MinRough - .6) * 8) * (1 - .8 * wet)); return A;     // rough-sawn granite: its pits shade the grazing sun (2026-12-22: the roof shone white)
""", F3, dict(Em=F3, Ro=F1, Me=F1, No=F3, AO=F1, Sp=F1), Tex=g.texobj("Tex", white()), UV=g.uv(0), Tint=g.vector("Tint", (1, 1, 1)), Nrm=g.texobj("Nrm", flat(), "NORMAL"), Rgh=g.texobj("Rgh", white_mask(), "MASKS"), UVScale=g.vector("UVScale", (1, 1, 0)), Bump=g.scalar("Bump", 1), Rough=g.scalar("Rough", .5), MinRough=g.scalar("MinRough", 0), Metal=g.scalar("Metal", 0), Stone=g.scalar("Outdoor", 1), Live=g.scalar("Live", 0), Noise=g.texobj("Noise", noise, "MASKS"),
        WN=wn, WP=wp, CV=cv, Lm=(lm, "RGB"), Sk=(sk, "RGB"), LampScale=g.scalar("LampScale", 1), LampC=(g.p("LampColor"), ""), SkyC=(g.p("SkyColor"), ""), Wet=g.p("Wet"), Snow=g.p("Snow"), Lamps=g.p("Lamps"), Baked=g.p("Baked"), Rays=g.p("RayTraced"), Glow=g.vector("Glow", (0, 0, 0)), GlowLamps=g.scalar("GlowLamps", 1), GlowTex=g.scalar("GlowTex", 0),
        VC=(vc, ""), VA=(vc, "A"), Tone=g.scalar("Tone", 0), ToneTint=g.vector("ToneTint", (1, 1, 1)))
    g.out(BASE_COLOR=(c, "return"), EMISSIVE_COLOR=(c, "Em"), ROUGHNESS=(c, "Ro"), METALLIC=(c, "Me"), NORMAL=(c, "No"), AMBIENT_OCCLUSION=(c, "AO"), SPECULAR=(c, "Sp")); return g.done()


def black_hdr(): return texture(OUT + "/lightmaps/lm_lamps_exterior.exr", "Bake", "hdr", False)


WIND = """
float g = VC.g * Sway; float3 o = float3(0, 0, 0); float t = Phase; float k = dot(WP.xy, float2(.0011, .0017)) + PR * 6.28;
float gust = .55 + .45 * sin(t * .31 + k * .6); o.xy = float2(.83, .55) * (sin(t * .9 + k) * .7 + .45) * gust * g * 34 * Wind; o.z = -abs(o.x) * .12;
o += float3(sin(t * 5.1 + WP.y * .05 + VC.r * 40), cos(t * 4.3 + WP.x * .05 + VC.r * 60), sin(t * 4.7 + WP.x * .06)) * g * 2.2 * Flutter * Wind;
CLEARED
"""
# While a house is in pieces, anything growing where its stone is stacked shrinks into the ground. Each house has its own Yard parameter (Yard, Yard1, Yard3, Yard4); v3 and v4 share their yards, so the largest counts.
HOUSES = houses()
CLEARED = "float yd = 0; " + "".join(f"if (At.x > {(x0 - 4) * 30.48:.0f} && At.x < {(x1 + 4) * 30.48:.0f} && -At.y > {(y0 - 4) * 30.48:.0f} && -At.y < {(y1 + 4) * 30.48:.0f}) yd = max(yd, Yard{h['n']}); " for h in HOUSES for x0, y0, x1, y1 in h["yards"]) + "return yd > 0 ? lerp(o, At - float3(0, 0, 60) - WP, yd) : o;"
# Rooms and roofs of every house, in feet: glass mirrors the room when seen from inside, and rain and snow stop under the roofs
ROOMS = " || ".join(f"(e.x > {h['dx'] - 1:g} && e.x < {h['dx'] + h['L'] + 1:g} && e.y < .5 && e.y > {-h['D'] - .5:g} && e.z < {h['ridge']:.0f}) || (q.x > {h['dx'] + 1:g} && q.x < {h['dx'] + h['L'] - 1:g} && q.y < -1 && q.y > {1 - h['D']:g} && q.z < {h['ridge']:.0f})" for h in HOUSES)
UNDER = " || ".join(f"(ft.x > {x0 - .5:g} && ft.x < {x1 + .5:g} && ft.y > {y0 - .5:g} && ft.y < {y1 + .5:g} && z < {h['ridge'] + 1:.0f})" for h in HOUSES for x0, y0, x1, y1 in h["roofs"])
WIND = WIND.replace("CLEARED", CLEARED)


def root(g):
    """World position of this plant's foot."""
    return g.once("root", lambda: (lambda t: (MEL.connect_material_expressions(g.node("Constant3Vector", constant=U.LinearColor(0, 0, 0, 0)), "", t, ""), t)[1])(g.node("TransformPosition", transform_source_type=U.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_LOCAL, transform_type=U.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD)))


def yards(g): return dict(Yard=g.p("Yard"), Yard1=g.p("Yard1"), Yard3=g.p("Yard3"), Yard4=g.p("Yard4"))      # one for each house (rh.houses)


def wind(g, flutter): return g.custom(WIND, F3, At=root(g), **yards(g), VC=(g.node("VertexColor"), ""), WP=g.node("WorldPosition"), PR=g.node("PerInstanceRandom"), Phase=g.p("WindPhase"), Wind=g.p("Wind"), Sway=g.scalar("Sway", 1), Flutter=g.scalar("Flutter", flutter))


SEASON = """
float r = VC.r, pr = frac(PR * 7.31), l = LUM(T.rgb) / max(LUM(Mean), .001); float3 a0 = pr < ShareA ? A0 : B0, a1 = pr < ShareA ? A1 : B1, a2 = pr < ShareA ? A2 : B2; float3 fall = (r < .5 ? lerp(a0, a1, r * 2) : lerp(a1, a2, r * 2 - 1)) * l;
float turn = saturate(Autumn * 1.35 - frac(PR * 3.7) * .35) * Turns; fall = lerp(LUM(fall), fall, .84) * .92; float3 C = T.rgb * Hue * lerp(1, SpringTint, Spring); C = lerp(C, fall, turn); C = lerp(C, C * WinterTint, Snow);
"""


PIECE = """
int r = UV.y < 0 ? (int)round(-UV.y - 1) : (int)round(UV.y) - 2, i = (int)round(UV.x) * 4; float4 a = Data.Load(int3(i, r, 0)), b = Data.Load(int3(i + 1, r, 0)), q = Data.Load(int3(i + 2, r, 0)), s = Data.Load(int3(i + 3, r, 0));
float k = saturate((Build - a.w) / b.w), f = smoothstep(0, .74, k), g = smoothstep(.74, 1, k); q *= q.w < 0 ? -1 : 1; float an = acos(min(q.w, 1)) * (1 - smoothstep(.08, .62, k)); q = float4(q.xyz / sqrt(max(1 - q.w * q.w, 1e-8)) * sin(an), cos(an));
#define TURN(v) ((v) + 2 * cross(q.xyz, cross(q.xyz, (v)) + q.w * (v)))
"""


# The marks of the sorted roofs' refused granite, v2's and v4's (pieces/marks.exr, 8 texels a stone): tone, one vein, two knots, a rusty bloom, as blender/roof_rejects.py draws them
# in Blender. p: metres, x east, y north, z up, the point where the stone sits, so the marks ride with it. Octaves finer than a pixel fade to their mean (w: a
# pixel's size). The mark colours are Blender's times .72, as the game's roof photo is that much darker than the one Blender uses.
ROOFMARKS = """
if (Marked > .5) { float4 t0 = Marks.Load(int3(i * 2, r, 0)); if (t0.a > .5) {
    struct RJ {
        float grad(int3 c, float3 f) { uint3 u = uint3(c + 32768); uint h = (u.x * 1597334673u) ^ (u.y * 3812015801u) ^ (u.z * 2798796415u); h = (h * (h ^ (h >> 15))) >> 28;
            float a = h < 8 ? f.x : f.y, b = h < 4 ? f.y : (h == 12 || h == 14 ? f.x : f.z); return ((h & 1) ? -a : a) + ((h & 2) ? -b : b); }
        float perlin(float3 q) { int3 c = (int3)floor(q); float3 f = q - floor(q), t = f * f * f * (f * (f * 6 - 15) + 10);
            float4 lo = float4(grad(c, f), grad(c + int3(1, 0, 0), f - float3(1, 0, 0)), grad(c + int3(0, 1, 0), f - float3(0, 1, 0)), grad(c + int3(1, 1, 0), f - float3(1, 1, 0)));
            float4 hi = float4(grad(c + int3(0, 0, 1), f - float3(0, 0, 1)), grad(c + int3(1, 0, 1), f - float3(1, 0, 1)), grad(c + int3(0, 1, 1), f - float3(0, 1, 1)), grad(c + int3(1, 1, 1), f - float3(1, 1, 1)));
            float4 z = lerp(lo, hi, t.z); float2 y = lerp(z.xy, z.zw, t.y); return .982 * lerp(y.x, y.y, t.x); }
        float noise(float3 p, float s, int detail, float rough, float w) { float sum = 0, amp = 1, all = 0, fr = s;
            for (int o = 0; o <= detail; ++o) { float seen = saturate(2 - 2 * fr * w); if (seen > 0) sum += amp * seen * perlin(p * fr + o * 17.31); all += amp; amp *= rough; fr *= 2; }
            return .5 + .5 * sum / all; }
    } N3;
    float3 p = float3(WP.x - Off.x, Off.y - WP.y, WP.z - Off.z) / 100; float w = max(length(ddx(p)), length(ddy(p)));
    float4 pl = Marks.Load(int3(i * 2 + 1, r, 0)), v = Marks.Load(int3(i * 2 + 2, r, 0));
    float2 ur = (m.x > m.y && m.x > m.z ? X.yz : m.y > m.z ? X.xz : X.xy) * RoofUV.xy + frac(id * .377), dx = ddx(X.xy + X.z) * RoofUV.x, dy = ddy(X.xy + X.z) * RoofUV.x;
    A = Texture2DSampleGrad(RoofTex, RoofTexSampler, ur, dx, dy).rgb * RoofTint * t0.rgb; n = (Texture2DSampleGrad(RoofNrm, RoofNrmSampler, ur, dx, dy).rg * 2 - 1) * Bump;
    R = saturate(Rough * Texture2DSampleGrad(RoofRgh, RoofRghSampler, ur, dx, dy).r);
    float grain = smoothstep(.35, .68, N3.noise(p, 38, 3, .6, w));
    if (abs(v.g) > .05) {
        float d = dot(p, pl.xyz) - pl.w + (N3.noise(p, 1.6, 4, .6, w) - .5) * .16 + (N3.noise(p, 14, 3, .6, w) - .5) * .025, wide = v.r * (N3.noise(p, 2.7, 2, .6, w) * 1.9 + .1);
        float k1 = saturate(1 - abs(d) / (wide + .0001)); k1 = saturate(pow(k1, .55) * (grain * .55 + .5)) * (smoothstep(.3, .6, N3.noise(p, 3.3, 3, .6, w)) * .5 + .5);
        A = lerp(A, (v.g > 0 ? float3(.86, .84, .80) : float3(.075, .077, .083)) * .72, k1 * abs(v.g) * (v.g > 0 ? .92 : .90));
    }
    for (int j = 3; j < 5; ++j) { float4 kn = Marks.Load(int3(i * 2 + j, r, 0)); if (kn.a > .001) {
        float qq = distance(p, kn.xyz) / (kn.a + .0001) + (N3.noise(p, 17, 5, .65, w) - .5) * 1.1;
        A = lerp(A, float3(.045, .046, .05) * .72, (1 - smoothstep(.65, 1.15, qq)) * (grain * .4 + .58)); } }
    float4 ru = Marks.Load(int3(i * 2 + 5, r, 0)); if (ru.a > .001) {
        float qq = distance(p, ru.xyz) / (ru.a + .0001) + (N3.noise(p, 5, 7, .7, w) - .5) * 1.7;
        A = lerp(A, A * float3(.80, .52, .38), (1 - smoothstep(.15, 1.15, qq)) * (smoothstep(.3, .7, N3.noise(p, 11, 5, .6, w)) * .6 + .4) * .95);
    }
} }
"""


@keep("M_Piece")
def piece(data, noise):
    """One stone or steel member among thousands. Each vertex knows its piece; the data texture holds where that piece belongs, where it waits, and when it moves.
    It flies to a point above its seat, then slides down the last few feet the way the mason would lower it: a wall bar drops its tail into the sandstone bed joint,
    a baffle into the kerfs of its joint, a roof bar its heel into the plank rebate. Every kind in out/pieces/pieces.json (granite_baffle, granite_head and granite_plank included)
    is drawn by material slot (granite_*, granite_roof_*, granite_smooth, sandstone, stainless) in build_world.pieces(), so new kinds need no change here."""
    g = Mat("M_Piece", tangent_space_normal=False); d = g.texobj("Data", data, "LINEAR_COLOR"); here = g.node("WorldPosition"); still = g.node("WorldPosition", world_position_shader_offset=U.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS)
    # Each house has its own Build parameter (Slot 0: Build, 1: Build1, 2: Build3, 3: Build4) and sits Offset (cm) from the origin its data texture was written for
    build = g.custom("return Slot > 2.5 ? B3 : Slot > 1.5 ? B2 : lerp(B0, B1, Slot);", F1, B0=g.p("Build"), B1=g.p("Build1"), B2=g.p("Build3"), B3=g.p("Build4"), Slot=g.scalar("Slot", 0)); off = g.vector("Offset", (0, 0, 0))
    move = g.custom(PIECE + """float3 C = a.xyz * 100 + Off, over = C + s.xyz * 100, P = k <= .74 ? lerp(b.xyz * 100 + Off, over, f) + float3(0, 0, s.w * 400 * f * (1 - f)) : lerp(over, C, g); return k >= 1 ? 0 : TURN(WP - C) + P - WP;""", F3, Data=d, UV=g.uv(0), Build=build, Off=off, WP=still)
    c = g.custom(COMMON + PIECE + """
float3 X = float3(WP.x, -WP.y, WP.z) / 100, m = abs(WN); float2 u; float3 T, B2; if (m.x > m.y && m.x > m.z) { u = X.yz; T = float3(0, -1, 0); B2 = float3(0, 0, 1); } else if (m.y > m.z) { u = X.xz; T = float3(1, 0, 0); B2 = float3(0, 0, 1); } else { u = X.xy; T = float3(1, 0, 0); B2 = float3(0, -1, 0); }
float id = UV.x + r * 128; u = u * UVScale.xy + frac(id * .377); float3 A = Texture2DSample(Tex, TexSampler, u).rgb * Tint * lerp(1 - Vary, 1 + Vary, frac(id * .618)); float2 n = (Texture2DSample(Nrm, NrmSampler, u).rg * 2 - 1) * Bump;
float R = saturate(Rough * Texture2DSample(Rgh, RghSampler, u).r);""" + ROOFMARKS + """float3 N = normalize(TURN(WN + T * n.x - B2 * n.y)); A *= lerp(1, .6, Wet * .9 * (1 - Metal)); R = lerp(R, .28, Wet * .7); float nz = Texture2DSample(Noise, NoiseSampler, WP.xy / 700).r; float sn = saturate((N.z - .38 + (nz - .5) * .35) * 4) * smoothstep(0, .6, Snow * 1.5 - nz * .5); No = N; Ro = max(lerp(R, .8, sn), lerp(MinRough, .24, Wet)); Me = Metal * (1 - sn); return lerp(A, float3(.80, .84, .90), sn);
""", F3, dict(Ro=F1, Me=F1, No=F3), Data=d, UV=g.uv(0), Build=build, WP=still, WN=g.node("VertexNormalWS"), Tex=g.texobj("Tex", white()), Nrm=g.texobj("Nrm", flat(), "NORMAL"), Rgh=g.texobj("Rgh", white_mask(), "MASKS"), UVScale=g.vector("UVScale", (1, 1, 0)), Tint=g.vector("Tint", (1, 1, 1)), Vary=g.scalar("Vary", .07), Bump=g.scalar("Bump", 1), Rough=g.scalar("Rough", 1), Metal=g.scalar("Metal", 0), MinRough=g.scalar("MinRough", .3), Noise=g.texobj("Noise", noise, "MASKS"), Wet=g.p("Wet"), Snow=g.p("Snow"),
        Off=off, Marked=g.scalar("Marked", 0), Marks=g.texobj("Marks", data, "LINEAR_COLOR"), RoofTex=g.texobj("RoofTex", white()), RoofNrm=g.texobj("RoofNrm", flat(), "NORMAL"), RoofRgh=g.texobj("RoofRgh", white_mask(), "MASKS"), RoofUV=g.vector("RoofUV", (1, 1, 0)), RoofTint=g.vector("RoofTint", (1, 1, 1)))
    g.out(BASE_COLOR=(c, "return"), ROUGHNESS=(c, "Ro"), METALLIC=(c, "Me"), NORMAL=(c, "No"), WORLD_POSITION_OFFSET=move); return g.done()


@keep("M_Foliage")
def foliage():
    g = Mat("M_Foliage", blend_mode=U.BlendMode.BLEND_MASKED, shading_model=U.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE, two_sided=True, opacity_mask_clip_value=.33, use_alpha_to_coverage=True)
    t = g.node("TextureSampleParameter2D", parameter_name="Tex", texture=white()); MEL.connect_material_expressions(g.uv(0), "", t, "UVs")
    n = g.node("TextureSampleParameter2D", parameter_name="NormalTex", texture=flat(), sampler_type=U.MaterialSamplerType.SAMPLERTYPE_NORMAL); MEL.connect_material_expressions(g.uv(0), "", n, "UVs")
    c = g.custom(COMMON + SEASON + """
float snow = saturate((WN.z + .25) * 1.4) * saturate(TreeSnow * 1.35 - VC.r * .45) * Holds; C = lerp(C, float3(.80, .85, .92), snow);
float ao = lerp(.42, 1, VC.b); C *= lerp(1, .8, Wet); Al = T.a * (r < LeafDrop * Drops * 1.12 - Keep ? 0 : 1); Sub = C * float3(1.15, 1.1, .6) * ao * (1 - snow * .6) * Through; Ao = ao; Ro = lerp(.62, .32, Wet * .7); return C;
""", F3, dict(Al=F1, Sub=F3, Ao=F1, Ro=F1), T=(t, "RGBA"), VC=(g.node("VertexColor"), ""), PR=g.node("PerInstanceRandom"), WN=g.node("VertexNormalWS"), Mean=g.vector("Mean", (.07, .12, .03)), Hue=g.vector("Hue", (1, 1, 1)), ShareA=g.scalar("ShareA", .5), Turns=g.scalar("Turns", 0), Drops=g.scalar("Drops", 0), Keep=g.scalar("Keep", 0), Holds=g.scalar("HoldsSnow", .7), Through=g.scalar("Through", .8),
        A0=g.vector("A0", (1, 1, 1)), A1=g.vector("A1", (1, 1, 1)), A2=g.vector("A2", (1, 1, 1)), B0=g.vector("B0", (1, 1, 1)), B1=g.vector("B1", (1, 1, 1)), B2=g.vector("B2", (1, 1, 1)), SpringTint=g.vector("SpringTint", (1, 1, 1)), WinterTint=g.vector("WinterTint", (1, 1, 1)),
        Autumn=g.p("Autumn"), Spring=g.p("Spring"), LeafDrop=g.p("LeafDrop"), Snow=g.p("Snow"), TreeSnow=g.p("TreeSnow"), Wet=g.p("Wet"))
    g.out(BASE_COLOR=(c, "return"), OPACITY_MASK=(c, "Al"), SUBSURFACE_COLOR=(c, "Sub"), AMBIENT_OCCLUSION=(c, "Ao"), ROUGHNESS=(c, "Ro"), NORMAL=(n, "RGB"), SPECULAR=g.scalar("Spec", .25), WORLD_POSITION_OFFSET=wind(g, 1)); return g.done("INSTANCED_STATIC_MESHES")


@keep("M_Bark")
def bark():
    g = Mat("M_Bark"); t = g.node("TextureSampleParameter2D", parameter_name="Tex", texture=white()); n = g.node("TextureSampleParameter2D", parameter_name="NormalTex", texture=flat(), sampler_type=U.MaterialSamplerType.SAMPLERTYPE_NORMAL); r = g.node("TextureSampleParameter2D", parameter_name="RoughTex", texture=white_mask(), sampler_type=U.MaterialSamplerType.SAMPLERTYPE_MASKS)
    c = g.custom("""float snow = saturate((WN.z - .25) * 2.2) * TreeSnow; snow = max(snow, saturate(dot(WN.xy, float2(-.8, .5)) - .55) * .8 * TreeSnow); float3 C = lerp(T * lerp(1, .6, Wet), float3(.8, .85, .92), snow); Ro = lerp(Rt * lerp(1, .6, Wet), .8, snow); Ao = lerp(.5, 1, VC.b); return C;""", F3, dict(Ro=F1, Ao=F1), T=(t, "RGB"), Rt=(r, "R"), WN=g.node("VertexNormalWS"), VC=(g.node("VertexColor"), ""), TreeSnow=g.p("TreeSnow"), Wet=g.p("Wet"))
    g.out(BASE_COLOR=(c, "return"), ROUGHNESS=(c, "Ro"), AMBIENT_OCCLUSION=(c, "Ao"), NORMAL=(n, "RGB"), WORLD_POSITION_OFFSET=wind(g, 0)); return g.done("INSTANCED_STATIC_MESHES")


@keep("M_Impostor")
def impostor():
    """Two crossed pictures of a whole tree. Atlas rows: broadleaf summer, autumn, bare, snow; evergreen summer, snow."""
    g = Mat("M_Impostor", blend_mode=U.BlendMode.BLEND_MASKED, two_sided=True, opacity_mask_clip_value=.33); pr = g.node("PerInstanceRandom")
    u = g.custom("""float r; if (Rows > 3) { r = Autumn * 1.35 - frac(PR * 3.7) * .35 > .5 ? 1 : 0; if (Drop > .35 + PR * .5) r = TreeSnow > .3 + PR * .4 ? 3 : 2; } else r = TreeSnow > .25 + PR * .4 ? 1 : 0; return UV + float2(0, r / Rows);""", F2, UV=g.uv(0), Rows=g.scalar("Rows", 4), PR=pr, Autumn=g.p("Autumn"), Drop=g.p("LeafDrop"), TreeSnow=g.p("TreeSnow"))
    t = g.node("TextureSampleParameter2D", parameter_name="Tex", texture=white()); MEL.connect_material_expressions(u, "", t, "UVs")
    c = g.custom("Al = T.a; return T.rgb * lerp(.85, 1.15, frac(PR * 9.1)) * lerp(1, .8, Wet) * lerp(1, float3(1.6, 1.5, 1.2), Spring * (Rows > 3));", F3, dict(Al=F1), T=(t, "RGBA"), PR=pr, Wet=g.p("Wet"), Spring=g.p("Spring"), Rows=g.scalar("Rows", 4))
    n = g.custom("return normalize(lerp(WN * (F > 0 ? 1 : -1), float3(0, 0, 1), .55));", F3, WN=g.node("VertexNormalWS"), F=g.node("TwoSidedSign")); g.m.set_editor_property("tangent_space_normal", False)
    g.out(BASE_COLOR=(c, "return"), OPACITY_MASK=(c, "Al"), NORMAL=n, ROUGHNESS=g.scalar("Rough", .85), SPECULAR=g.scalar("Spec", .15), WORLD_POSITION_OFFSET=g.custom("float3 o = 0; " + CLEARED, F3, At=root(g), **yards(g), WP=g.node("WorldPosition"))); return g.done("INSTANCED_STATIC_MESHES")


SNOWTOP = """
float nz = Texture2DSample(Noise, NoiseSampler, WP.xy / 900).r, nf = Texture2DSample(Noise, NoiseSampler, WP.xy / 130).r; float puddle = Wet * smoothstep(.56, .68, nz) * Puddles * saturate(WN.z * 8 - 7);
C *= lerp(1, .62, Wet); R = lerp(R, .45, Wet * .6); R = lerp(R, .05, puddle); C *= 1 - .35 * puddle; N = lerp(N, float3(0, 0, 1), puddle);
float s = smoothstep(0, .5, Snow * 1.6 - nz * .75 - Melt) * saturate((WN.z - .45) * 4); C = lerp(C, float3(.80, .84, .90) * (.95 + .08 * nf), s); R = lerp(R, .72, s); N = lerp(N, normalize(float3((nf - .5) * .25, (nz - .5) * .25, 1)), s);
"""


@keep("M_Surface")
def ground(noise):
    """One textured surface with snow, wet and puddles: driveway, path, walls, boulders, apron."""
    g = Mat("M_Surface"); t = g.node("TextureSampleParameter2D", parameter_name="Tex", texture=white()); n = g.node("TextureSampleParameter2D", parameter_name="NormalTex", texture=flat(), sampler_type=U.MaterialSamplerType.SAMPLERTYPE_NORMAL); r = g.node("TextureSampleParameter2D", parameter_name="RoughTex", texture=white_mask(), sampler_type=U.MaterialSamplerType.SAMPLERTYPE_MASKS); u = g.custom("return UV * Tile;", F2, UV=g.uv(0), Tile=g.scalar("Tile", 1))
    for x in (t, n, r): MEL.connect_material_expressions(u, "", x, "UVs")
    c = g.custom("float3 C = T * Tint; float3 N = Nt; float R = max(Rt, .58);" + SNOWTOP + "Ro = R; No = N; return C;", F3, dict(Ro=F1, No=F3), T=(t, "RGB"), Nt=(n, "RGB"), Rt=(r, "R"), Tint=g.vector("Tint", (1, 1, 1)), WN=g.node("VertexNormalWS"), WP=g.node("WorldPosition"), Noise=g.texobj("Noise", noise, "MASKS"), Puddles=g.scalar("Puddles", .5), Melt=g.scalar("Melt", 0), Wet=g.p("Wet"), Snow=g.p("Snow"))
    g.out(BASE_COLOR=(c, "return"), ROUGHNESS=(c, "Ro"), NORMAL=(c, "No"), WORLD_POSITION_OFFSET=g.custom("float3 o = 0; " + CLEARED.replace("float3(0, 0, 60)", "float3(0, 0, 260)"), F3, At=root(g), **yards(g), WP=g.node("WorldPosition"))); return g.done("INSTANCED_STATIC_MESHES")


@keep("M_Terrain")
def terrain(noise, tx):
    """Grass, forest floor, rock and gravel by vertex colour. tx: {kind: (albedo, normal, rough, metres)}"""
    g = Mat("M_Terrain"); wp = g.node("WorldPosition"); inp = {}; code = "float3 C = 0, N = 0; float R = 0; float4 w = float4(VC.r, VC.g, VC.b, saturate(1 - VC.r - VC.g - VC.b)); float br = Texture2DSample(Noise, NoiseSampler, WP.xy / 2300).r; float bs = Texture2DSample(Noise, NoiseSampler, WP.xy / 260).r; w = pow(max(w, 0) + .0001, 1) * (1 + (float4(bs, br, 1 - bs, 1 - br) - .5) * 1.2); w = max(w - max(max(w.x, w.y), max(w.z, w.w)) * .35, 0); w /= dot(w, 1);\n"
    for i, (k, ch) in enumerate((("rock", "x"), ("forest", "y"), ("gravel", "z"), ("grass", "w"))):
        a, n, r, m = tx[k]; inp[f"A{i}"] = g.texobj(f"A{i}", a); inp[f"N{i}"] = g.texobj(f"N{i}", n, "NORMAL"); inp[f"Q{i}"] = g.texobj(f"Q{i}", r, "MASKS")
        code += f"{{ float2 u = WP.xy / {m * 100:.1f}; float2 u2 = u * .23 + br * .07; float3 c = lerp(Texture2DSample(A{i}, A{i}Sampler, u).rgb, Texture2DSample(A{i}, A{i}Sampler, u2).rgb, .42); C += c * w.{ch}; float3 n; n.xy = Texture2DSample(N{i}, N{i}Sampler, u).xy * 2 - 1; n.z = sqrt(saturate(1 - dot(n.xy, n.xy))); N += n * w.{ch}; R += Texture2DSample(Q{i}, Q{i}Sampler, u).r * w.{ch}; }}\n"
    code += "C *= lerp(.82, 1.18, br); float3 dry = LUM(C) * float3(1.55, 1.18, .55); C = lerp(C, dry, w.w * (Autumn * .55 + Snow * .6)); C = lerp(C, C * float3(.85, 1.12, .7), w.w * Spring * .5); C = lerp(C, float3(.36, .13, .03) * (.4 + bs), w.y * Autumn * smoothstep(.45, .62, bs) * .75); N = normalize(N); R = lerp(R, max(R, .92), w.w); C *= lerp(1, float3(.62, .74, .50), w.w * (1 - Snow));\n" + SNOWTOP + "Ro = R; No = N; return C;"
    c = g.custom(COMMON + code, F3, dict(Ro=F1, No=F3), VC=(g.node("VertexColor"), ""), WP=wp, WN=g.node("VertexNormalWS"), Noise=g.texobj("Noise", noise, "MASKS"), Puddles=g.scalar("Puddles", .35), Melt=g.scalar("Melt", 0), Wet=g.p("Wet"), Snow=g.p("Snow"), Autumn=g.p("Autumn"), Spring=g.p("Spring"), **inp)
    g.out(BASE_COLOR=(c, "return"), ROUGHNESS=(c, "Ro"), NORMAL=(c, "No"), SPECULAR=g.scalar("Spec", .15)); g.m.set_editor_property("tangent_space_normal", True); return g.done()


@keep("M_Lake")
def lake(noise):
    g = Mat("M_Lake"); c = g.custom("""
float2 u = WP.xy; float t = Phase; float3 n = 0; float s = .35 + Wind; float d = length(CP - WP) / 100; float fade = 1 / (1 + d * .012);
float amp = .06 + .94 * exp(-d / 55);
for (int i = 0; i < 4; ++i) { float f = 1.0 / (2600.0 / pow(2.1, i)); float2 dir = float2(cos(i * 1.9 + .4), sin(i * 1.9 + .4)); float2 p = u * f + dir * t * (.018 + .012 * i); float e = .006; float a = Texture2DSample(Noise, NoiseSampler, p).r; n.xy += float2(a - Texture2DSample(Noise, NoiseSampler, p + float2(e, 0)).r, a - Texture2DSample(Noise, NoiseSampler, p + float2(0, e)).r) * (6 - i) * (i == 0 ? 1 : amp); }
float3 N = normalize(float3(n.xy * s * 2.0 * amp, 1)); float ring = 0;
if (Rain > .01 && d < 60) { float2 c = u / 55; float2 id = floor(c), q = frac(c) - .5; float h = frac(sin(dot(id, float2(12.9, 78.2))) * 43758.5), ph = frac(t * .9 + h); float r = length(q); ring = sin((r - ph * .5) * 60) * exp(-pow((r - ph * .5) * 18, 2)) * (1 - ph) * Rain; N = normalize(N + float3(q / max(r, .01) * ring * .6, 0)); }
float nz = Texture2DSample(Noise, NoiseSampler, u / 3000).r, nf = Texture2DSample(Noise, NoiseSampler, u / 240).r; float ice = smoothstep(.15, .6, Ice); float cover = ice * saturate(.45 + nz * 1.1);
float3 C = lerp(float3(.010, .020, .021), lerp(float3(.20, .27, .30), float3(.80, .84, .90), cover), ice); Ro = lerp(lerp(.06, .30, saturate(Wind * .4 + d * .004)), lerp(.12, .75, cover), ice); No = normalize(lerp(N, float3((nf - .5) * .2, (nz - .5) * .2, 1), ice)); return C;
""", F3, dict(Ro=F1, No=F3), WP=g.node("WorldPosition"), CP=g.node("CameraPositionWS"), Noise=g.texobj("Noise", noise, "MASKS"), Phase=g.p("RainPhase"), Wind=g.p("Wind"), Rain=g.p("Rain"), Ice=g.p("Ice"))
    g.out(BASE_COLOR=(c, "return"), ROUGHNESS=(c, "Ro"), NORMAL=(c, "No")); return g.done()


@keep("M_Sky")
def sky(noise):
    g = Mat("M_Sky", shading_model=U.MaterialShadingModel.MSM_UNLIT, two_sided=True, is_sky=True); at = g.node("SkyAtmosphereViewLuminance"); sd = g.node("SkyAtmosphereLightDiskLuminance")
    c = g.custom(COMMON + """
float3 D = normalize(WP - CP); float up = saturate(D.z); float3 C = At * 1.0 + Disk * (1 - smoothstep(.2, .8, Cloud));
float night = 1 - Day; float3 c = floor(D * 190); float3 f = frac(D * 190) - .5; float h = frac(sin(dot(c, float3(12.9898, 78.233, 37.719))) * 43758.5453); C += (h > .9965) * saturate(1 - length(f) * 3.2) * (.25 + h * 1.2 - 1) * 3.0 * night * saturate(D.z * 5) * (1 - Cloud);
float m = dot(D, normalize(ToMoon)); C += night * (1 - Cloud) * (smoothstep(.99988, .99992, m) * float3(1.1, 1.08, 1.0) + pow(saturate(m), 900) * .10 * float3(.6, .7, 1)); C += night * float3(.0035, .006, .014);
float2 p = D.xy / (D.z + .12) * .33; float2 dr = float2(.0016, .0009) * Phase; float a = Texture2DSample(Noise, NoiseSampler, p * .55 + dr).r * .60 + Texture2DSample(Noise, NoiseSampler, p * 1.7 + dr * 1.7).r * .28 + Texture2DSample(Noise, NoiseSampler, p * 5.1 + dr * 2.6).r * .12;
float a2 = Texture2DSample(Noise, NoiseSampler, p * .55 + dr + ToSun.xy * .03).r * .65 + Texture2DSample(Noise, NoiseSampler, p * 1.7 + dr * 1.7 + ToSun.xy * .03).r * .35;
float th = lerp(.74, -.35, Cloud); float dens = smoothstep(th, th + lerp(.22, .34, Cloud), a) * smoothstep(-.02, .10, D.z); float over = smoothstep(.6, .95, Cloud);
float lit = saturate(.62 + (a - a2) * 3.2); float toward = pow(saturate(dot(D, normalize(ToSun))), 6); float3 cs = SunC / 7.5 * SunUp * (lit * .95 + toward * .7) + SkyC * lerp(.62, .72 - .42 * Storm, over) * lerp(.75, 1.12, a); cs = lerp(cs, SkyC * lerp(.5, 1.0, a) * (1 - .5 * Storm), over);
float fl = Flash * (.35 + .9 * Texture2DSample(Noise, NoiseSampler, p * .4 + .37).r) * (.35 + Cloud); cs += float3(.62, .72, 1) * fl * lerp(.14, .8, Day); C = lerp(C, cs, dens * lerp(.94, 1, over)); C = lerp(C, SkyC * (.60 + Flash * .3), saturate(1 - D.z * 7) * over * .85);
return max(C, 0);
""", F3, At=at, Disk=sd, WP=g.node("WorldPosition"), CP=g.node("CameraPositionWS"), Noise=g.texobj("Noise", noise, "MASKS"), Cloud=g.p("Cloud"), Day=g.p("Day"), Phase=g.p("WindPhase"), ToSun=(g.p("ToSun"), ""), ToMoon=(g.p("ToMoon"), ""), SunC=(g.p("SunColor"), ""), SkyC=(g.p("SkyColor"), ""), SunUp=g.p("SunUp"), Storm=g.p("Storm"), Flash=g.p("Flash"))
    g.out(EMISSIVE_COLOR=c); return g.done()


@keep("M_Fire", "M_FireFlicker")
def fire():
    """The heater's flames (2026-12-20): additive, unlit, two-sided cards. Each card's uv is one cell of the 4 x 4 flipbook (rockhouse.textures.fire,
    rockhouse.heater.flame_cards); the card plays the loop from that cell, Fps frames a second, cross-fading each frame into the next, and its
    brightness wavers a little on two slow beats of its own. Tex holds colour times brightness (sRGB), no white in it: Intensity sets how bright
    it burns on the HDR screen. M_FireFlicker is the light function that makes the fire's point light waver with it."""
    g = Mat("M_Fire", blend_mode=U.BlendMode.BLEND_ADDITIVE, shading_model=U.MaterialShadingModel.MSM_UNLIT, two_sided=True)
    c = g.custom("""
float2 c = floor(UV * 4), l = frac(UV * 4); float id = (3 - c.y) * 4 + c.x; float t = T * Fps + id * 5.3; float f0 = floor(t), a = t - f0;
float k0 = fmod(id + f0, 16), k1 = fmod(id + f0 + 1, 16);
float2 u0 = (float2(fmod(k0, 4), 3 - floor(k0 / 4)) + l) / 4, u1 = (float2(fmod(k1, 4), 3 - floor(k1 / 4)) + l) / 4;
float3 f = lerp(Texture2DSample(Tex, TexSampler, u0).rgb, Texture2DSample(Tex, TexSampler, u1).rgb, smoothstep(0, 1, a));
float w = .86 + .09 * sin(T * 6.1 + id * 2.3) + .05 * sin(T * 13.7 + id * 1.1); return f * Intensity * w;
""", F3, UV=g.uv(0), T=g.node("Time"), Tex=g.texobj("Tex", white()), Fps=g.scalar("Fps", 10), Intensity=g.scalar("Intensity", 6))
    g.out(EMISSIVE_COLOR=c); g.done()
    g = Mat("M_FireFlicker", material_domain=U.MaterialDomain.MD_LIGHT_FUNCTION)
    g.out(EMISSIVE_COLOR=g.custom("float s = sin(T * 6.1) * .5 + sin(T * 9.7 + 1.3) * .3 + sin(T * 15.3 + 2.1) * .2; return (.82 + .18 * s).xxx;", F3, T=g.node("Time"))); g.done()


@keep("M_Glass")
def glass():
    """Headset and fast mode (forward shading, no ray tracing): an unlit stand-in. Seen from a room it mirrors a tinted lamp colour instead of the sky."""
    g = Mat("M_Glass", blend_mode=U.BlendMode.BLEND_TRANSLUCENT, shading_model=U.MaterialShadingModel.MSM_UNLIT, two_sided=True); c = g.custom("""
float nv = abs(dot(normalize(WN), CV)); float f = .05 + .95 * pow(1 - nv, 5); float3 R = reflect(-CV, normalize(WN)); float3 sky = lerp(SkyC * .30, SkyC, smoothstep(-.15, .35, R.z)); float3 e = CP / 30.48, q = WP / 30.48;
bool room = """ + ROOMS + """;   // seen from a room, or standing in one: glass mirrors the room, not the sky
if (room) sky = LampC * float3(.40, .30, .21) + SkyC * .02; Al = saturate(f * .9 + .03); return (sky * f * .9 + float3(.0004, .0008, .0007) * LampC) / Al;
""", F3, dict(Al=F1), WP=g.node("WorldPosition"), CP=g.node("CameraPositionWS"), WN=g.node("VertexNormalWS"), CV=g.node("CameraVectorWS"), SkyC=(g.p("SkyColor"), ""), LampC=(g.p("LampColor"), ""))
    g.out(EMISSIVE_COLOR=(c, "return"), OPACITY=(c, "Al")); return g.done()


@keep("M_GlassLit")
def glass_lit():
    """Monitor mode (deferred, Lumen): thin translucent glass, swapped in by ARHEnvironment. Fresnel of IOR 1.5 (F0 .04, specular .5), Lumen front layer reflections
    of the rooms and the sky, and low-iron 10 mm glass behind it: each pass through a pane keeps .955 .965 .962 of the light head on, less at a slant (path 1 / cos).
    Every pane and guard is a closed solid and the thin translucent model already stands for both its faces, so only the faces turned to the eye are drawn (one-sided):
    a second, blurrier reflection from the far face would haze the view. The narrow edge faces still catch the light, so the guards show their edges.
    By day a real room is 3 to 5 stops darker than the landscape outside, so its mirror image in a window hardly shows; the game (like the Blender stills) exposes
    the rooms brighter than that, which would leave the windows hazed with the room. So a window seen from inside by day mirrors at a fifth of the glass F0
    (F0 .008; Unreal also scales the grazing term below F0 .02, so grazing views keep about 40 %). At night, from outside, and on the guards inside, it is plain glass."""
    g = Mat("M_GlassLit", blend_mode=U.BlendMode.BLEND_TRANSLUCENT, shading_model=U.MaterialShadingModel.MSM_THIN_TRANSLUCENT, translucency_lighting_mode=U.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING, two_sided=False, allow_front_layer_translucency=True)
    t = g.node("ThinTranslucentMaterialOutput"); tint = g.vector("Transmittance", (.955, .965, .962))
    if not MEL.connect_material_expressions(tint[0], "RGB", t, "TransmittanceColor") and not MEL.connect_material_expressions(tint[0], "RGB", t, "Transmittance Color"): U.log_error("RH cannot connect the glass transmittance")
    k = lambda v: g.node("Constant", r=v); inside = " || ".join(f"(e.x > {h['dx'] - 1:g} && e.x < {h['dx'] + h['L'] + 1:g} && e.y < .5 && e.y > {-h['D'] - .5:g} && e.z < {h['ridge']:.0f})" for h in HOUSES)
    deep = " || ".join(f"(q.x > {h['dx'] + 1:g} && q.x < {h['dx'] + h['L'] - 1:g} && q.y < -1 && q.y > {1 - h['D']:g})" for h in HOUSES)
    sp = g.custom(f"""float3 e = CP / 30.48, q = WP / 30.48; bool window = !({deep}), indoors = {inside};
return Spec * lerp(1, Muted, Day * (window && indoors));     // a window seen from a room by day""", F1, WP=g.node("WorldPosition"), CP=g.node("CameraPositionWS"), Day=g.p("Day"), Spec=g.scalar("Specular", .5), Muted=g.scalar("DayRoomMirror", .2))
    g.out(BASE_COLOR=g.node("Constant3Vector", constant=U.LinearColor(0, 0, 0, 0)), METALLIC=k(0.), SPECULAR=sp, ROUGHNESS=g.scalar("Roughness", .03), OPACITY=k(0.)); return g.done()


@keep("M_Privacy", "M_PrivacyLit")
def privacy():
    """v3's switchable glass (V_glass_bath, V_glass_door) and its always-frosted pane (V_glass_frost, the instance with Always=1). Privacy 0 clear, 1 frosted (the state without
    power, so the default). Frosted is a white surface that lets light through and no shape: opaque, its own light by day (sky and sun) and by night (the lamps). Clear is the
    plain glass of each mode: M_Glass in the headset and fast mode, M_GlassLit with ray tracing (ARHEnvironment swaps them, as for the other glass)."""
    FROST = """
float P = max(Privacy, Always); float3 e = CP / 30.48, q = WP / 30.48; bool room = """ + ROOMS + """;
// frosted: white, lit from behind by the day and from either side by the lamps; seen from a room by day it is the brightest thing on the wall
float3 day = lerp(SkyC, dot(SkyC, float3(.33, .34, .33)).xxx, .5) * (room ? .55 : .30) + SunC / 7.5 * SunUp * (room ? .07 : .14);
float3 F = day + LampC * float3(1.0, .82, .62) * (room ? .48 : .10) * (1 - .8 * Day); float grain = .97 + .06 * frac(sin(dot(floor(WP * .9), float3(12.9, 78.2, 37.7))) * 43758.5); F *= grain;
"""
    g = Mat("M_Privacy", blend_mode=U.BlendMode.BLEND_TRANSLUCENT, shading_model=U.MaterialShadingModel.MSM_UNLIT, two_sided=True)
    common = lambda g: dict(WP=g.node("WorldPosition"), CP=g.node("CameraPositionWS"), SkyC=(g.p("SkyColor"), ""), SunC=(g.p("SunColor"), ""), LampC=(g.p("LampColor"), ""), SunUp=g.p("SunUp"), Day=g.p("Day"), Privacy=g.p("Privacy"), Always=g.scalar("Always", 0))
    c = g.custom(FROST + """float nv = abs(dot(normalize(WN), CV)); float f = .05 + .95 * pow(1 - nv, 5); float3 R = reflect(-CV, normalize(WN)); float3 sky = lerp(SkyC * .30, SkyC, smoothstep(-.15, .35, R.z));
if (room) sky = LampC * float3(.40, .30, .21) + SkyC * .02; float Ac = saturate(f * .9 + .03); float3 clear = (sky * f * .9 + float3(.0004, .0008, .0007) * LampC) / Ac;
Al = lerp(Ac, 1, P); return lerp(clear, F, P);
""", F3, dict(Al=F1), WN=g.node("VertexNormalWS"), CV=g.node("CameraVectorWS"), **common(g))
    g.out(EMISSIVE_COLOR=(c, "return"), OPACITY=(c, "Al")); a = g.done()
    g = Mat("M_PrivacyLit", blend_mode=U.BlendMode.BLEND_TRANSLUCENT, shading_model=U.MaterialShadingModel.MSM_THIN_TRANSLUCENT, translucency_lighting_mode=U.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING, two_sided=False, allow_front_layer_translucency=True)
    t = g.node("ThinTranslucentMaterialOutput"); c = g.custom(FROST + """Op = P; Ro = lerp(.03, .65, P); T = float3(.955, .965, .962) * (1 - P); Sp = lerp(.5 * lerp(1, .2, Day * room), .25, P); return F * P;""", F3, dict(Op=F1, Ro=F1, T=F3, Sp=F1), **common(g))
    if not MEL.connect_material_expressions(c, "T", t, "TransmittanceColor") and not MEL.connect_material_expressions(c, "T", t, "Transmittance Color"): U.log_error("RH cannot connect the privacy glass transmittance")
    g.out(BASE_COLOR=g.node("Constant3Vector", constant=U.LinearColor(0, 0, 0, 0)), METALLIC=g.node("Constant", r=0.), EMISSIVE_COLOR=(c, "return"), OPACITY=(c, "Op"), ROUGHNESS=(c, "Ro"), SPECULAR=(c, "Sp")); b = g.done()
    return {"M_Privacy": a, "M_PrivacyLit": b}


def privacy_glass():
    """(fast, lit) instances of the two kinds of pane: {"switch": (..), "frost": (..)}."""
    m = privacy(); return {k: tuple(instance(f"privacy_{k}{q}", m[n], scalar=dict(Always=a)) for q, n in (("", "M_Privacy"), ("_lit", "M_PrivacyLit"))) for k, a in (("switch", 0), ("frost", 1))}


@keep("M_Rain", "M_SnowFall", "M_Bolt")
def precipitation():
    r = {}
    # The mesh holds unit-cube points; wrap them round the viewer, let them fall, and drop anything under the roof.
    base = """
float3 B = float3({b}, {b}, {h}); float3 q = LP; float sp = {speed} * (.8 + .4 * S.x); float3 drift = float3(.83, .55, 0) * Wind * {drift}; q -= (Eye - drift * T) / B; q.z -= T * sp / B.z; float3 P = (frac(q) - .5) * B; {wobble}
float3 wp = Eye + P; float2 ft = float2(wp.x, -wp.y) / 30.48; float z = wp.z / 30.48; bool under = """ + UNDER + """;
float keep = (S.y < Amt) && !under;
"""
    for n, col, b, h, speed, drift, wob, shape, alpha in (
            ("M_Rain", "SkyC * .75 + .05", 1500, 1100, 820, 330, "", "float3 ax = normalize(float3(.83, .55, 0) * Wind * 330 - float3(0, 0, 820)); float3 sd = normalize(cross(ax, -P)); P += sd * (UV.x - .5) * .55 + ax * (UV.y - .5) * 26;", "saturate(1 - abs(UV.x - .5) * 2) * .17 * smoothstep(60, 200, D) * (1 - smoothstep(500, 760, D))"),
            ("M_SnowFall", "SkyC * .95 + .02", 1300, 1000, 105, 190, "P.xy += float2(sin(T * 1.3 + S.x * 60), cos(T * 1.1 + S.x * 90)) * 14;", "float3 f = normalize(P); float3 sd = normalize(cross(float3(0, 0, 1), f)); P += (sd * (UV.x - .5) + cross(f, sd) * (UV.y - .5)) * (.7 + 1.1 * S.x);", "smoothstep(1, .35, length(UV - .5) * 2) * .92 * smoothstep(50, 160, D) * (1 - smoothstep(480, 650, D))")):
        g = Mat(n, blend_mode=U.BlendMode.BLEND_TRANSLUCENT, shading_model=U.MaterialShadingModel.MSM_UNLIT, two_sided=True); wp = g.node("WorldPosition"); eye = (g.p("Eye"), "")
        o = g.custom(base.format(b=b, h=h, speed=speed, drift=drift, wobble=wob) + shape + "return keep ? Eye + P - WP : float3(0, 0, -100000);", F3, LP=g.node("LocalPosition"), UV=g.uv(0), S=g.uv(1), Eye=eye, WP=wp, T=g.p("RainPhase"), Wind=g.p("Wind"), Amt=g.p("Rain" if n == "M_Rain" else "SnowFall"))
        a = g.custom(f"float D = distance(WP, Eye); return {alpha};", F1, UV=g.uv(0), WP=wp, Eye=eye); e = g.custom(f"return {col} + Flash * .8;", F3, SkyC=(g.p("SkyColor"), ""), Flash=g.p("Flash")); g.out(EMISSIVE_COLOR=e, OPACITY=a, WORLD_POSITION_OFFSET=o); r[n] = g.done()
    g = Mat("M_Bolt", blend_mode=U.BlendMode.BLEND_ADDITIVE, shading_model=U.MaterialShadingModel.MSM_UNLIT, two_sided=True); g.out(EMISSIVE_COLOR=g.custom("float x = abs(UV.x - .5) * 2; return (float3(.75, .82, 1) * exp(-x * x * 5) * 14 + exp(-x * x * 60) * 90) * saturate(Flash * 2);", F3, UV=g.uv(0), Flash=g.p("Flash"))); r["M_Bolt"] = g.done()
    if not EAL.does_asset_exist(f"{W}/M_Glow"):                         # held by a C++ class, so it can only be made once
        g = Mat("M_Glow", shading_model=U.MaterialShadingModel.MSM_UNLIT, two_sided=True); g.out(EMISSIVE_COLOR=g.vector("Color", (1.6, .75, .2))); g.done()
    return r
