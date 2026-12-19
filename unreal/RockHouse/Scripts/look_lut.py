"""Blender's look for the game: a colour grading LUT that turns Unreal's filmic tone curve into Blender's AgX view with the "AgX - Medium High Contrast" look.

  blender -b -P unreal/RockHouse/Scripts/look_lut.py        ->  out/look/agx_lut.exr (256 x 16, the 16^3 LUT Unreal applies after its tone curve)

Unreal grades in this order (PostProcessCombineLUTs.usf): scene linear -> AP1 -> filmic tone curve -> sRGB -> sRGB encoding -> this LUT -> display; and with HDR output
the graded SDR picture goes through its "automatic HDR" ACES expansion, so the same LUT serves the HDR monitor. Each LUT entry is the AgX display value of the scene
colour that Unreal's curve sends to that entry: the curve (ported below, default film settings, BlueCorrection 0, ExpandGamut 0, as ARHEnvironment sets them) is
inverted by Newton steps, and Blender's own OpenColorIO config does the AgX part. Exposure is left to the game (manual exposure = Blender's exposure setting)."""
import os
import sys
from pathlib import Path
import numpy as np
import bpy
import PyOpenColorIO as O

ROOT = Path(__file__).resolve().parents[3]; OUT = ROOT / "out" / "look"; N = 16; LOOK = "AgX - Medium High Contrast"


def prim(r, g, b, w):
    """RGB to XYZ from xy primaries and white."""
    xyz = lambda p: np.array([p[0] / p[1], 1, (1 - p[0] - p[1]) / p[1]]); M = np.stack([xyz(r), xyz(g), xyz(b)], 1); return M * np.linalg.solve(M, xyz(w))


D65, D60 = (.3127, .3290), (.32168, .33767); BR = np.array([[.8951, .2664, -.1614], [-.7502, 1.7135, .0367], [.0389, -.0685, 1.0296]])
def cat(a, b): s = lambda p: BR @ np.array([p[0] / p[1], 1, (1 - p[0] - p[1]) / p[1]]); return np.linalg.inv(BR) @ np.diag(s(b) / s(a)) @ BR
SRGB = prim((.64, .33), (.30, .60), (.15, .06), D65); AP1 = prim((.713, .293), (.165, .830), (.128, .044), D60); AP0 = prim((.7347, .2653), (0, 1), (.0001, -.077), D60)
S2AP1 = np.linalg.inv(AP1) @ cat(D65, D60) @ SRGB; AP12S = np.linalg.inv(S2AP1); AP12AP0 = np.linalg.inv(AP0) @ AP1; AP02AP1 = np.linalg.inv(AP12AP0); Y1 = AP1[1]
SLOPE, TOE, SHOULDER, BLACK, WHITE = .88, .55, .26, 0., .04


def film(c):
    """FilmToneMap (TonemapCommon.ush) on AP1 colours, rows of 3."""
    a0 = c @ AP12AP0.T; mx, mn = a0.max(1), a0.min(1); sat = (np.maximum(mx, 1e-10) - np.maximum(mn, 1e-10)) / np.maximum(mx, 1e-2); r, g, b = a0.T
    yc = (r + g + b + 1.75 * np.sqrt(np.maximum(b * (b - g) + g * (g - r) + r * (r - b), 0))) / 3; x = (sat - .4) / .2; t = np.maximum(1 - abs(.5 * x), 0); s = .5 * (1 + np.sign(x) * (1 - t * t))
    gg = .05 * s; glow = np.where(yc <= 2 / 3 * .08, gg, np.where(yc >= .16, 0, gg * (.08 / np.maximum(yc, 1e-10) - .5))); a0 = a0 * (1 + glow)[:, None]; r, g, b = a0.T
    hue = np.where((r == g) & (g == b), 0, np.degrees(np.arctan2(np.sqrt(3) * (g - b), 2 * r - g - b))) % 360; ch = np.where(hue > 180, hue - 360, hue); u = np.clip(1 - abs(2 * ch / 135), 0, 1); hw = (u * u * (3 - 2 * u)) ** 2
    a0[:, 0] += hw * sat * (.03 - a0[:, 0]) * (1 - .82); w = np.maximum(a0 @ AP02AP1.T, 0); w = (w @ Y1)[:, None] + .96 * (w - (w @ Y1)[:, None])
    ts, ss = 1 + BLACK - TOE, 1 + WHITE - SHOULDER; bt = (.18 + BLACK) / ts - 1; tm = np.log10(.18) - .5 * np.log((1 + bt) / (1 - bt)) * (ts / SLOPE); sm_ = (1 - TOE) / SLOPE - tm; shm = SHOULDER / SLOPE - sm_
    L = np.log10(np.maximum(w, 1e-30)); st = SLOPE * (L + sm_); toe = -BLACK + 2 * ts / (1 + np.exp((-2 * SLOPE / ts) * (L - tm))); sh = 1 + WHITE - 2 * ss / (1 + np.exp((2 * SLOPE / ss) * (L - shm)))
    toe = np.where(L < tm, toe, st); sh = np.where(L > shm, sh, st); q = np.clip((L - tm) / (shm - tm), 0, 1); q = 1 - q if shm < tm else q; q = (3 - 2 * q) * q * q; o = toe + (sh - toe) * q; o = (o @ Y1)[:, None] + .93 * (o - (o @ Y1)[:, None]); return np.maximum(o, 0)


def unreal(x):
    """Scene linear Rec.709 -> the linear value Unreal feeds the LUT (before its sRGB encoding, which is exact and done outside)."""
    return np.clip(np.maximum(film(x @ S2AP1.T) @ AP12S.T, 0), 0, 1)


def invert(y):
    """Scene colours x with unreal(x) = y, by damped Newton steps in log space from a grey start of the same luminance."""
    lum = y @ np.array([.2126, .7152, .0722]); grey = np.logspace(-6, 3, 4000); ug = unreal(np.repeat(grey[:, None], 3, 1))[:, 1]; x = np.repeat(np.interp(lum, ug, grey)[:, None], 3, 1) * (y + .02) / (lum[:, None] + .02)
    z = np.log(np.maximum(x, 1e-6)); e = 1e-4
    for it in range(80):
        f = unreal(np.exp(z)) - y; J = np.stack([(unreal(np.exp(z + e * np.eye(3)[k])) - unreal(np.exp(z))) / e for k in range(3)], 2)
        d = np.linalg.solve(np.transpose(J, (0, 2, 1)) @ J + 1e-6 * np.eye(3), (np.transpose(J, (0, 2, 1)) @ f[..., None]))[..., 0]; z = np.clip(z - np.clip(d, -1, 1), np.log(1e-6), np.log(4e3))
    err = abs(unreal(np.exp(z)) - y).max(1); return np.exp(z), err


def agx(x):
    """Blender: scene linear Rec.709 -> sRGB display values through the AgX view and the look (exposure 0)."""
    C = O.Config.CreateFromFile(next(str(q) for q in (Path(bpy.utils.resource_path(k)) / "datafiles" / "colormanagement" / "config.ocio" for k in ("LOCAL", "SYSTEM")) if q.exists())); v = O.DisplayViewTransform(); v.setSrc("Linear Rec.709"); v.setDisplay("sRGB"); v.setView("AgX")
    p = O.LegacyViewingPipeline(); p.setDisplayViewTransform(v); p.setLooksOverrideEnabled(True); p.setLooksOverride(LOOK); cpu = p.getProcessor(C).getDefaultCPUProcessor(); a = np.ascontiguousarray(x, "f4").copy(); cpu.applyRGB(a); return a


def srgb(l): return np.where(l <= .0031308, l * 12.92, 1.055 * np.power(np.maximum(l, 0), 1 / 2.4) - .055)
def lin(c): return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def main():
    OUT.mkdir(parents=True, exist_ok=True); g = np.arange(N) / (N - 1); b, gg, r = np.meshgrid(g, g, g, indexing="ij"); code = np.stack([r, gg, b], -1).reshape(-1, 3)    # Unreal's unwrapped layout: x = r + 16 b, y = g
    x, err = invert(lin(code)); out = np.clip(agx(x), 0, 1); print(f"LUT {N}^3: inversion error max {err.max():.4f}, median {np.median(err):.2e}, {int((err > .01).sum())} entries off by more than 1 %")
    for v in (.0, .01, .05, .18, .5, 1, 4, 16): yv = unreal(np.array([[v, v, v]])); print(f"  grey {v:6.2f}: Unreal filmic {srgb(yv)[0, 0]:.3f}  AgX {agx(np.array([[v, v, v]]))[0, 0]:.3f}")
    img = out.reshape(N, N, N, 3).transpose(1, 0, 2, 3).reshape(N, N * N, 3)                 # rows g, columns b * 16 + r
    import OpenImageIO as oi
    s = oi.ImageSpec(N * N, N, 3, "half"); s.attribute("compression", "zip"); f = OUT / "agx_lut.exr"; o = oi.ImageOutput.create(str(f)); o.open(str(f), s); o.write_image(np.ascontiguousarray(img, "f4")); o.close(); print("wrote", f)


if __name__ == "__main__": main()
