"""Plan diagram of the entry hall with each spiral-stair concept at its proposed west/east positions.

uv run python concepts/stairs/plan.py   ->  /games/Projects/RockHouse/out/stair_concepts/stair_plan_footprints.png
Values mirror the constants in the four concept scripts (feet, house coordinates, +y north).
"""
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle, Wedge, Polygon

OUT = Path("/games/Projects/RockHouse/out/stair_concepts")
F = 0.3048
INK, INK2, GRID = "#191919", "#666666", "#d9d9d9"
STAIR, WELL = "#257de0", "#f47230"
RISERS = 22

# name, centre (west), stair radius, inner radius (newel/eye/column), well radius (ft), risers per turn, 2nd-floor landing (deg), extras
CONCEPTS = [
    dict(key="A_stone_newel", title="A  Stone newel", c=(44.6, 34.6), r=5.0, ri=0.75, well=(5 * F + 0.11) / F, per_turn=RISERS / 1.5, land=-110, inner="newel 18 in"),
    dict(key="B_open_eye_helix", title="B  Open-eye helix", c=(45.6, 33.7), r=6.0, ri=1.5, well=(6 * F + 0.11) / F, per_turn=None, land=-120, inner="3 ft open eye", eye=True),
    dict(key="C_glass_lantern", title="C  Glass lantern", c=(45.2, 34.6), r=5.5, ri=0.40 / F, well=(5.5 * F + 0.20) / F, per_turn=RISERS, land=-110, inner="column 31.5 in", lantern=(5.5 * F + 0.135) / F),
    dict(key="D_floating_fins", title="D  Floating fins", c=(44.6, 34.6), r=5.0, ri=0.095 / F, well=(5 * F + 0.11) / F, per_turn=13, land=-110, inner="newel 7.5 in"),
]


def landings(cn):
    """Step-off direction at basement / main / second / attic (deg, +x east, ccw)."""
    rot = 0.0 if cn["per_turn"] is None else (RISERS / cn["per_turn"]) * 360.0
    a2 = cn["land"]
    return {"B": a2 - 2 * rot, "M": a2 - rot, "2": a2, "A": a2 + rot}


def hall(ax):
    ax.add_patch(Rectangle((38.7, 0.7), 34.6, 48.6, fill=False, lw=1.2, ec=INK))
    ax.plot([38.7, 73.3], [32, 32], color=INK2, lw=0.6, ls=(0, (2, 3)))
    ax.text(56, 32.4, "entry (north) | great hall (south), main floor", ha="center", va="bottom", fontsize=6.5, color=INK2)
    for x0 in (38.7, 67.3):
        ax.add_patch(Rectangle((x0, 0.7), 6.0, 28.8, fc="#f2f2f2", ec=INK2, lw=0.6, hatch="////", alpha=1.0))
    ax.add_patch(Rectangle((44.7, 22.0), 22.6, 6.0, fc="#f2f2f2", ec=INK2, lw=0.6, hatch="////"))
    ax.text(41.7, 12, "gallery\n(+14 ft)", ha="center", va="center", fontsize=6.5, color=INK2, rotation=90)
    ax.text(56, 25, "bridge (+14 ft)", ha="center", va="center", fontsize=6.5, color=INK2)
    ax.add_patch(Rectangle((54.0, 48.9), 4.0, 0.8, fc=INK, ec=INK)); ax.text(56, 50.3, "front door", ha="center", fontsize=6.5, color=INK)
    # existing curved stairs, to be replaced
    for c, a0, a1 in (((57.5, 29.5), 110.94, 180.0), ((54.5, 29.5), 0.0, 69.06)):
        ax.add_patch(Wedge(c, 18.5, a0, a1, width=4.5, fill=False, ec=INK2, lw=0.6, ls=(0, (1, 2))))
    ax.text(56, 46.0, "existing curved stairs (dotted) removed", ha="center", fontsize=6, color=INK2)


def stair(ax, cn, cx, mirror):
    cy = cn["c"][1]; sgn = -1 if mirror else 1
    ax.add_patch(Circle((cx, cy), cn["well"], fill=False, ec=WELL, lw=0.9, ls=(0, (4, 2))))
    if cn.get("lantern"): ax.add_patch(Circle((cx, cy), cn["lantern"], fill=False, ec=STAIR, lw=1.6))
    ax.add_patch(Circle((cx, cy), cn["r"], fc=STAIR, alpha=0.18, ec=STAIR, lw=1.0))
    ax.add_patch(Circle((cx, cy), cn["ri"], fc="white" if cn.get("eye") else STAIR, ec=STAIR, lw=0.8))
    groups = {}
    for lab, a in landings(cn).items():
        groups.setdefault(round(a % 360, 1), []).append(lab)
    for a, labs in groups.items():
        a = math.radians(a if not mirror else 180 - a)
        L = cn["r"] + 1.6; tip = (cx + L * math.cos(a), cy + L * math.sin(a)); bas = (cx + (cn["r"] - 1.4) * math.cos(a), cy + (cn["r"] - 1.4) * math.sin(a))
        ax.annotate("", xy=tip, xytext=bas, arrowprops=dict(arrowstyle="-|>", color=INK, lw=0.8, mutation_scale=7))
        ax.text(tip[0] + 1.3 * math.cos(a), tip[1] + 1.3 * math.sin(a), " ".join(sorted(labs, key="BM2A".index)), fontsize=6.5,
                ha="center", va="center", color=INK, fontweight="bold", bbox=dict(fc="white", ec="none", pad=0.6, alpha=0.85))


def main():
    fig, axs = plt.subplots(2, 2, figsize=(13, 15.5), dpi=130)
    for ax, cn in zip(axs.flat, CONCEPTS):
        hall(ax); cx = cn["c"][0]
        stair(ax, cn, cx, False); stair(ax, cn, 112 - cx, True)
        a = json.loads((OUT / f"{cn['key']}_audit.json").read_text()) if (OUT / f"{cn['key']}_audit.json").exists() else {}
        txt = (f"{cn['title']}\n{2 * cn['r']:.0f} ft dia, {cn['inner']}; well {2 * cn['well']:.1f} ft"
               + (f"; lantern {2 * cn['lantern']:.1f} ft" if cn.get("lantern") else "") +
               f"\ncentres ({cx}, {cn['c'][1]}) and ({112 - cx:.1f}, {cn['c'][1]})")
        if a: txt += (f"\n{a['treads_per_turn']} treads/turn, rise {a['riser_mm']:.0f} mm, run@300 {a['run_at_300mm_mm']:.0f} mm,"
                      f" headroom {a['headroom_min_mm'] / 1000:.2f} m, clear width {a['clear_width_mm'] / 1000:.2f} m")
        ax.set_title(txt, loc="left", fontsize=8.5, color=INK)
        ax.set_xlim(36, 76); ax.set_ylim(-1, 52); ax.set_aspect("equal")
        ax.set_xticks(range(40, 76, 5)); ax.set_yticks(range(0, 52, 5)); ax.tick_params(labelsize=6.5, colors=INK2)
        ax.grid(color=GRID, lw=0.4); ax.set_axisbelow(True)
        for s in ax.spines.values(): s.set_color(GRID)
    fig.text(0.5, 0.012, "Plan, feet (house coordinates, north up).  Blue: stair footprint (filled = treads, ring = newel/eye/column; thick ring = glass lantern).  "
             "Orange dashed: floor well.\nArrows: step-off direction at B basement / M main / 2 second floor (gallery tip) / A attic.  "
             "East stair is the mirror image about x = 56.", ha="center", fontsize=8, color=INK)
    fig.suptitle("RockHouse entry hall - spiral stair concepts at the gallery tips", fontsize=12, color=INK, x=0.02, ha="left")
    fig.tight_layout(rect=(0, 0.035, 1, 0.98))
    OUT.mkdir(parents=True, exist_ok=True); p = OUT / "stair_plan_footprints.png"; fig.savefig(p); print(p)


if __name__ == "__main__":
    main()
