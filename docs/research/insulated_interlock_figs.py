"""Sketches and charts for docs/research/insulated_interlock.md. Reads insulated_interlock_calc.json (run the calc first).

    uv run python docs/research/insulated_interlock_figs.py
Schematic only: proportions follow the kit wall bar (params stone_unit.wall, v2) but the tie, kerf and screen details are concept sketches.
"""
import json, math
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle

HERE = Path(__file__).parent; IMG = HERE / "img"; IMG.mkdir(exist_ok=True)
R = json.loads((HERE / "insulated_interlock_calc.json").read_text())
INK, SUB = "#191919", "#666666"
GRANITE, SAND, CG, FILL, TIE, AIR = "#9aa3ad", "#e3c79a", "#cfe3c8", "#f3efe2", "#3d4f63", "#ffffff"
S1, S2, S3 = "#257de0", "#f47230", "#00b894"
plt.rcParams.update({"font.size": 9, "axes.edgecolor": SUB, "axes.labelcolor": INK, "xtick.color": SUB, "ytick.color": SUB, "font.family": "DejaVu Sans"})

# kit wall bar, inches (params stone_unit.wall): t 11.5, course 21, lip 8, lap 7, land 6, gap 3/8, wash 10 deg
T, C, LIP, LAP, LAND, G = 11.5, 21.0, 8.0, 7.0, 6.0, 0.375; FALL = math.radians(10)


def granite_bar(n0, s0, kerf_s=None):
    """The bar with no tail (n inward from the weather face, s up). kerf_s: height of a horizontal kerf in the back face for the tie nose."""
    tf = LIP + G; top = C + LAP
    p = [(0, 0), (LIP, 0), (LIP, LAP + G), (T, LAP + G)]
    if kerf_s is not None: p += [(T, kerf_s), (T - 1.0, kerf_s), (T - 1.0, kerf_s + 1.0), (T, kerf_s + 1.0)]
    p += [(T, top), (tf, top), (tf, C), (LAND, C), (0, C - LAND * math.tan(FALL))]
    return [(n0 + a, s0 + b) for a, b in p]


def label(ax, x, y, txt, tx, ty, ha="left"):
    ax.annotate(txt, (x, y), (tx, ty), fontsize=8, color=INK, ha=ha, va="center", arrowprops=dict(arrowstyle="-", color=SUB, lw=0.6))


def section(ax, fill=False):
    """Vertical section, outside left, room right. Two and a bit courses."""
    gap, ins, scr = 0.75, (7.0 if not fill else 8.0), 1.5
    n_ins = T + gap + (scr + 0.375 if fill else 0); n_s = n_ins + ins; TS = 24.0
    for k in range(-1, 2):
        s0 = k * C
        ax.add_patch(Polygon(granite_bar(0, s0, kerf_s=C + LAP - 5.0), closed=True, fc=GRANITE, ec=INK, lw=0.8))
    sb = [k * C + C + LAP - 4.0 for k in range(-2, 2)]               # sandstone bed joints at the tie level (as the kit tail)
    for a, b in zip(sb[:-1], sb[1:]):
        ax.add_patch(Rectangle((n_s, a), TS, b - a, fc=SAND, ec=INK, lw=0.8))
        ax.add_patch(Rectangle((n_s, a), 3.0, 2.0, fc=AIR, ec=INK, lw=0.6))          # front-edge rebate that houses the tie end
    if fill:
        ax.add_patch(Rectangle((T + gap, sb[0]), scr, sb[-1] - sb[0], fc=SAND, ec=INK, lw=0.8, hatch="////"))
        for s in sb: ax.plot([T + gap, T + gap + scr], [s, s], color=INK, lw=0.8)
        ax.add_patch(Rectangle((n_ins, sb[0]), ins, sb[-1] - sb[0], fc=FILL, ec=SUB, lw=0.5, hatch=".."))
    else:
        ax.add_patch(Rectangle((n_ins, sb[0]), ins, sb[-1] - sb[0], fc=CG, ec=SUB, lw=0.5))
        for s in sb:
            for d in (0, 3.5): ax.plot([n_ins + d, n_ins + d + 3.5], [s + 1.6, s + 1.6], color=SUB, lw=0.4)
        ax.plot([n_ins + 3.5] * 2, [sb[0], sb[-1]], color=SUB, lw=0.4, ls=":")
    for s in sb[1:-1]:                                                # the tie: nose in the granite kerf, lug up into the sandstone rebate
        y0 = s; ks = s - 0.2
        tie = [(T - 0.9, ks + 0.1), (n_s + 2.6, y0), (n_s + 2.6, y0 + 1.9), (n_s + 1.4, y0 + 1.9), (n_s + 1.4, y0 + 1.6), (T - 0.9, ks + 0.1 + 1.6 + 0.6)]
        tie = [(T - 0.9, ks + 0.15), (n_s + 2.6, y0), (n_s + 2.6, y0 + 1.9), (n_s + 1.6, y0 + 1.9), (n_s + 1.6, y0 + 1.6), (T - 0.9, ks + 1.75)]
        ax.add_patch(Polygon(tie, closed=True, fc=TIE, ec=INK, lw=0.6, zorder=5))
        ax.add_patch(Rectangle((T + 0.25, ks + 0.12), 0.3, 0.35, fc=AIR, ec=None, zorder=6))     # drip notch
    ax.set_xlim(-40, n_s + TS + 22); ax.set_ylim(-30, 2 * C + 8); ax.set_aspect("equal"); ax.axis("off")
    s = sb[2]
    label(ax, 3, 30, "granite bar 11.5 in\nstands on its land", -39, 40)
    label(ax, T + gap / 2, -6, "drained gap 3/4 in", -39, -6)
    if fill:
        label(ax, T + gap + scr / 2, 10, "1 1/2 in stone screen,\none piece per course", -39, -20)
        label(ax, n_ins + ins / 2, 4, f"{ins:g} in loose fill (hydrophobic perlite),\ntopped up from the wall head", n_s - 6, -26)
    else:
        label(ax, n_ins + ins / 2, 4, f"{ins:g} in cellular glass,\ntwo dry-laid boards", n_s - 6, -26)
    label(ax, n_s + 12, 14, "24 in sandstone,\nbare and warm inside", n_s + 27, 14)
    label(ax, n_s - 2, s + 0.8, "stone tie 1 5/8 in sq.,\n2 per 36 in bar", n_s + 27, s + 12)
    label(ax, T - 0.5, s - 0.1, "tie nose in a kerf sawn\nalong the back of the bar", -39, 12)
    ax.text(-39, 2 * C + 5, "OUTSIDE", color=SUB, fontsize=8); ax.text(n_s + TS + 1, 2 * C + 5, "ROOM", color=SUB, fontsize=8)


def plan(ax, fill=False):
    """Plan at the tie level: one and a half granite bars, perpend baffles, two ties per bar."""
    gap, ins, scr = 0.75, (7.0 if not fill else 8.0), 1.5
    n_ins = T + gap + (scr + 0.375 if fill else 0); n_s = n_ins + ins; TS = 24.0; L = 90
    for x0 in (-18, 18, 54):
        ax.add_patch(Rectangle((x0 + 0.19, 0), 36 - 0.375, T, fc=GRANITE, ec=INK, lw=0.8))
        ax.add_patch(Rectangle((x0 + 36 - 0.25, 2.6), 0.5, 6.0, fc=INK, ec=None, angle=0))      # baffle in the perpend kerfs
        for xt in (x0 + 9, x0 + 27):
            ax.add_patch(Rectangle((xt - 0.8, T - 1.0), 1.6, n_s + 2.6 - (T - 1.0), fc=TIE, ec=INK, lw=0.5, zorder=5))
    for x0 in (-36, 0, 36): ax.add_patch(Rectangle((x0 + 0.19, n_s), 36 - 0.375, TS, fc=SAND, ec=INK, lw=0.8))
    if fill:
        for x0 in (-18, 18, 54): ax.add_patch(Rectangle((x0 + 0.1, T + gap), 36 - 0.2, scr, fc=SAND, ec=INK, lw=0.6, hatch="////"))
        ax.add_patch(Rectangle((-18, n_ins), L + 18, ins, fc=FILL, ec=SUB, lw=0.5, hatch=".."))
    else:
        for x0 in range(-18, 90, 24): ax.add_patch(Rectangle((x0, n_ins), 24, 3.5, fc=CG, ec=SUB, lw=0.5))
        for x0 in range(-30, 90, 24): ax.add_patch(Rectangle((x0, n_ins + 3.5), 24, 3.5, fc=CG, ec=SUB, lw=0.5))
    ax.set_xlim(-18, 72); ax.set_ylim(n_s + TS + 5, -12); ax.set_aspect("equal"); ax.axis("off")
    ax.text(-17, -8, "OUTSIDE", color=SUB, fontsize=8); ax.text(-17, n_s + TS + 1.5, "ROOM", color=SUB, fontsize=8, va="top")
    ax.annotate("", (9 - 0.8, -3), (27 + 0.8, -3), arrowprops=dict(arrowstyle="<->", color=SUB, lw=0.6)); ax.text(18, -4, "18 in", ha="center", fontsize=8, color=SUB)
    ax.annotate("", (-18 + 0.19, -7), (18 - 0.19, -7), arrowprops=dict(arrowstyle="<->", color=SUB, lw=0.6)); ax.text(0, -8, "36 in bar", ha="center", fontsize=8, color=SUB)


def concept_sheet(fill, name, title, sub):
    fig = plt.figure(figsize=(13, 6.4))
    a1 = fig.add_axes([0.0, 0.03, 0.56, 0.84]); a2 = fig.add_axes([0.60, 0.16, 0.39, 0.62])
    section(a1, fill); plan(a2, fill)
    fig.text(0.02, 0.95, title, fontsize=12, color=INK, weight="bold"); fig.text(0.02, 0.905, sub, fontsize=9, color=SUB)
    a1.set_title("Section (outside left)", fontsize=9, color=SUB, loc="left"); a2.set_title("Plan at the tie level", fontsize=9, color=SUB, loc="left")
    fig.savefig(IMG / name, dpi=150); plt.close(fig)


def reveal_sheet():
    """Three plan sketches of a window jamb with the insulation outboard, with psi and the coldest jamb surface from the calc."""
    rv = R["reveal"]; fig, axs = plt.subplots(1, 3, figsize=(11, 4.2))
    ttl = {"inner": "Window at the inner face (as now)", "lined": "Inner face, reveal lined", "outer": "Window in the insulation plane"}
    for ax, case in zip(axs, ("inner", "lined", "outer")):
        ins, gap = 5.5, 0.75; ys = 0; yi = 24; yg = yi + ins; ygr = yg + gap
        ax.add_patch(Rectangle((0, ys), 30, 24, fc=SAND, ec=INK, lw=0.8)); ax.add_patch(Rectangle((0, yi), 30, ins, fc=CG, ec=SUB, lw=0.5))
        ax.add_patch(Rectangle((0, ygr), 30, 11.5, fc=GRANITE, ec=INK, lw=0.8))
        wy = 0 if case != "outer" else 24
        ax.add_patch(Rectangle((-14, wy), 14, 2.75, fc=S1, ec=INK, lw=0.6))
        if case == "lined":
            ax.add_patch(Rectangle((-3.5, 2.75), 2.0, ygr + 11.5 - 2.75, fc=CG, ec=SUB, lw=0.5)); ax.add_patch(Rectangle((-1.5, 2.75), 1.5, ygr + 11.5 - 2.75, fc=GRANITE, ec=INK, lw=0.6))
        ax.set_xlim(-15, 31); ax.set_ylim(ygr + 13, -6); ax.set_aspect("equal"); ax.axis("off")
        ax.text(-14, -3, "ROOM", fontsize=8, color=SUB); ax.text(-14, ygr + 12, "OUTSIDE", fontsize=8, color=SUB)
        ax.set_title(ttl[case], fontsize=9, color=INK, loc="left")
        ax.text(1, ygr + 6, f"psi {rv[case]['psi']:.2f} W/mK\ncoldest jamb {rv[case]['tsi_min_jamb']:.0f} C at -35 C", fontsize=8, color=INK, va="center",
                bbox=dict(fc="white", ec=SUB, lw=0.5))
    fig.suptitle("Window jambs with the insulation between granite and sandstone (plan, 2-D finite volumes)", x=0.02, ha="left", fontsize=11, color=INK)
    fig.savefig(IMG / "ii_reveals.png", dpi=150, bbox_inches="tight"); plt.close(fig)


def sufficiency_chart():
    """Inner surface temperature at -35 C against U, normal and still air, with the criteria."""
    import numpy as np
    U = np.linspace(0.1, 2.4, 200); TI, TO = 21, -35
    t = lambda U, rsi: TI - (TI - TO) * rsi / (1 / U - 0.13 + rsi)
    tg = R["targets"]; fig, ax = plt.subplots(figsize=(8, 4.4))
    ax.plot(U, t(U, 0.13), color=S1, lw=2); ax.plot(U, t(U, 0.25), color=S2, lw=2)
    ax.text(1.55, t(1.55, 0.13) + 1.0, "moving air (Rsi 0.13)", color=INK, ha="left", fontsize=8, rotation=-14)
    ax.text(1.25, t(1.25, 0.25) - 1.0, "still air: corners, behind furniture (Rsi 0.25)", color=INK, ha="left", va="top", fontsize=8, rotation=-26)
    for y, txt in ((17, "comfort: surface 17 C (within ~4 K of the room)"), (tg["mould_80_surface_35"], "mould: surface RH 80% at 35% room RH"), (tg["dewpoint_35"], "condensation at 35% room RH")):
        ax.axhline(y, color=SUB, lw=0.7, ls="--"); ax.text(0.12, y + 0.5, txt, fontsize=8, color=SUB)
    for x, txt in ((0.277, "lining\n0.28"), (1 / 3.08, ""), (0.55, "0.55"), (2.299, "bare\n2.30")):
        ax.axvline(x, color="#cccccc", lw=0.7)
        if txt: ax.text(x + (0.02 if x < 2 else -0.02), -7.5, txt, fontsize=8, color=SUB, va="bottom", ha="left" if x < 2 else "right")
    ax.text(1 / 3.08 + 0.02, 22.0, "NBC 9.36\n0.325", fontsize=8, color=SUB, va="top")
    ax.set_xlabel("Wall U (W/m2K)"); ax.set_ylabel("Inner surface at -35 C outside (C)"); ax.set_ylim(-8, 22.5); ax.set_xlim(0.1, 2.4)
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    ax.set_title("What 'sufficient' means for the bare-stone rooms", loc="left", fontsize=11, color=INK)
    fig.tight_layout(); fig.savefig(IMG / "ii_sufficient.png", dpi=150); plt.close(fig)


def options_chart(rows):
    """Horizontal bars: U reached by each idea at a stated thickness, against the two targets."""
    fig, ax = plt.subplots(figsize=(8, 5.2)); rows = rows[::-1]
    y = range(len(rows))
    ax.barh(list(y), [r[1] for r in rows], color=[S1 if r[2] else "#b8bfc7" for r in rows], height=0.6)
    for i, r in enumerate(rows): ax.text(min(r[1], 2.25) + 0.03, i, f"{r[1]:.2f}", va="center", fontsize=8, color=INK)
    ax.set_yticks(list(y)); ax.set_yticklabels([r[0] for r in rows], fontsize=8)
    ax.axvline(1 / 3.08, color=S2, lw=1.2, ls="--"); ax.text(1 / 3.08 - 0.02, len(rows) - 0.4, "code 0.325", color=INK, fontsize=8, ha="right")
    ax.axvline(0.55, color=S3, lw=1.2, ls="--"); ax.text(0.57, len(rows) - 0.4, "comfort 0.55", color=INK, fontsize=8)
    ax.set_xlim(0, 2.4); ax.set_xlabel("Wall U with bridging (W/m2K)")
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    fig.suptitle("U each idea reaches (thickness in brackets)\nblue: insulation outboard of the sandstone, stone on stone, no sealant; grey: everything else", x=0.01, ha="left", fontsize=10, color=INK)
    fig.tight_layout(rect=(0, 0, 1, 0.93)); fig.savefig(IMG / "ii_options.png", dpi=150); plt.close(fig)


if __name__ == "__main__":
    concept_sheet(False, "ii_concept_A_tied_cellular_glass.png", "A. Point-tied skin, cellular glass between the leaves",
                  f"7 in cellular glass, two 1 5/8 in granite ties per bar: U {R['concept']['7.0 in CG']['U']:.2f} W/m2K with ties and air-gap allowance")
    concept_sheet(True, "ii_concept_B_screened_fill.png", "B. Point-tied skin, replaceable loose fill behind a stone screen",
                  f"8 in hydrophobic perlite: U about {R['concept']['8.0 in perlite']['U'] + 0.03:.2f} W/m2K; pumice instead needs about 19 in")
    reveal_sheet(); sufficiency_chart()
    c = R["concept"]; th = R["thickness_U0.30"]
    rows = [("Bare wall today (0)", 2.30, False), ("Interior slip lining, now (8 3/8 in)", 0.277, False),
            ("Kit tail through 5.5 in cellular glass", R["continuous_tail_fv_140mm"]["U_tail"], True),
            ("A. Point ties + cellular glass (7 in)", c["7.0 in CG"]["U"], True), ("B. Point ties + perlite behind screen (8 in + 1.5)", c["8.0 in perlite"]["U"] + 0.03, True),
            ("Point ties + pumice gravel (20 in)", 0.30, True), ("Low-e stainless cells, new (6 x 13 mm)", R["lowe_cells"]["polished stainless 0.10 | 13 mm"]["U_6cells"] + 0.04, True),
            ("Low-e cells once dusty", R["lowe_cells"]["dusty / no low-e 0.9 | 13 mm"]["U_6cells"] + 0.04, True),
            ("VIP 25 mm, design (replace ~40 y)", R["vacuum"]["VIP_25mm"]["U_design"] + 0.04, False), ("VIP 25 mm, failed", R["vacuum"]["VIP_25mm"]["U_failed"] + 0.04, False),
            ("Vacuum gap between bare stones (best case)", R["vacuum"]["U_vac_gap_bare"] + R["vacuum"]["pillars"][-1]["dU_pillars"], False),
            ("Hollow-cored sandstone + perlite (19.5 in)", R["hollow_core"]["web 1.5 in"]["U"], True),
            ("Pumice-stone middle leaf (12 in)", 1 / (0.13 + 0.61 / 2.3 + 12 * 0.0254 / 0.18 + 0.13), True)]
    options_chart(rows)
    print("figures written to", IMG)
