"""Round 3 plans and sections (matplotlib), and the contact sheet of each variant.

    uv run python -m concepts.heater3.drawings          # <n>_<name>_plan.png, _section.png, sheet_<n>.png, routes.json
"""
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                            # noqa: E402
from matplotlib.patches import Polygon, Circle, Rectangle, Patch          # noqa: E402
from shapely.geometry import LineString, Polygon as SP, Point             # noqa: E402

from concepts.heater2 import layout as L2                                  # noqa: E402
from concepts.heater2 import calc as C2                                    # noqa: E402
from concepts.heater3 import form as FM                                    # noqa: E402

OUT = Path("/games/Projects/RockHouse/out/heater_concepts3")
UP = {1: "#8c7a63", 2: "#7a3d1c", 3: "#6f7a5c", 4: "#8c7a63"}


def mids(v):
    """Midpoints of the gaps between the pit rim and each spiral well: the routes pass there."""
    cx, cy = v["c"]; R = v["pit"]["r_rim"]; out = []
    for (sx, sy), r in FM.SPIRALS:
        d = math.hypot(sx - cx, sy - cy); ux, uy = (sx - cx) / d, (sy - cy) / d; a, b = R, d - r; m = (a + b) / 2; out.append((cx + ux * m, cy + uy * m))
    return out


def routes(v):
    (wx, wy), (ex, ey) = mids(v); cx, cy = v["c"]; R = v["pit"]["r_rim"]; G = FM.gap_angles(v)
    ent = (cx, cy + R + 1.0) if 90 in G else (cx + (R + 1.0) * math.cos(math.radians(45)), cy + (R + 1.0) * math.sin(math.radians(45)))
    return {"to D15 library": [(56, 47), (56, 37), (wx, wy), (41.8, 24.0), (38.4, 12.25)], "to D10 corridor": [(56, 47), (56, 37), (wx, wy), (38.4, 27)],
            "to D16 breakfast": [(56, 47), (66, 44.6), (72.4, 41.6), (73.6, 38.0)], "to A01 kitchen": [(56, 47), (56, 37), (ex, ey), (70.2, 24.0), (73.6, 13)],
            "to west spiral": [(56, 47), (52.5, 38), (50.5, 34.6)], "to east spiral": [(56, 47), (59.5, 38), (61.5, 34.6)],
            "to the south glass": [(56, 47), (56, 37), (ex, ey), (70.2, 24.0), (69.8, 12), (67.5, 5), (60, 3.0)], "into the pit": [(56, 47), (56, 37), ent]}


def check(v):
    """Clear width of each route past the pit (twice the least distance from its centre line to the rim), and the clear gap between the
    rim and each spiral well, through which the west and east routes pass (the stairs and doors themselves are as built)."""
    pit = Point(*v["c"]).buffer(v["pit"]["r_rim"], 128); out = {}
    for n, Pts in routes(v).items():
        d = LineString(Pts if n != "into the pit" else Pts[:-1]).distance(pit); out[n] = dict(clear_ft=round(min(2 * d, 99), 2), ok=2 * d >= 3.99)
    for (c, r), nm in zip(FM.SPIRALS, ("gap: pit to west spiral", "gap: pit to east spiral")):
        g = math.hypot(c[0] - v["c"][0], c[1] - v["c"][1]) - r - v["pit"]["r_rim"]; out[nm] = dict(clear_ft=round(g, 2), ok=g >= 3.99)
    return out


def hall(ax, v):
    g = "#8c8c8c"
    for x0, x1 in ((36, 38), (74, 76)): ax.add_patch(Rectangle((x0, -2), x1 - x0, 53.5, color=g))
    ax.add_patch(Rectangle((36, -2), 40, 2.7, color=g)); ax.add_patch(Rectangle((36, 49.3), 40, 2.2, color=g))
    for a, b in FM.BAYS: ax.add_patch(Rectangle((a, -.6), b - a, 1.3, color="white")); ax.plot([a, b], [-.22, -.22], color="#5aa0d0", lw=3)
    ax.add_patch(Rectangle((51.5, 49.2), 9, 2.4, color="white")); ax.text(56, 50.4, "front door", ha="center", va="center", fontsize=8)
    for nm, (s, a, b) in L2.XDOORS.items():
        x = 36 if s == "W" else 74; ax.add_patch(Rectangle((x - .05, a), 2.1, b - a, color="white")); ax.text(x + (-0.3 if s == "W" else 2.3), (a + b) / 2, nm.split()[0], rotation=90, ha="right" if s == "W" else "left", va="center", fontsize=7)
    for (c, r) in FM.SPIRALS: ax.add_patch(Circle(c, r, fill=False, ec="#444", lw=1.2)); ax.add_patch(Circle(c, .35, color="#444")); ax.text(c[0], c[1] + r + .5, "spiral stair", ha="center", fontsize=7)
    for q in FM.GALLERY: ax.add_patch(Rectangle(q[:2], q[2] - q[0], q[3] - q[1], fill=False, ls="--", ec="#5a7fa0", lw=1))
    cx, cy = v["c"]; a = math.degrees(math.asin((22 - cy) / FM.LANDING_R)); xc = (FM.LANDING_R ** 2 - (22 - cy) ** 2) ** .5
    ax.plot([44.7, cx - xc], [22, 22], [cx + xc, 67.3], [22, 22], color="#5a7fa0", ls="--", lw=1); ax.plot([44.7, 67.3], [28, 28], color="#5a7fa0", ls="--", lw=1)
    A = FM.arc(cx, cy, FM.LANDING_R, 180 - a, 360 + a, 64); ax.plot(*zip(*A), color="#5a7fa0", ls="--", lw=1); ax.add_patch(Circle((cx, cy), FM.WELL_R, fill=False, ls="--", ec="#5a7fa0", lw=1))
    ax.text(cx + 6.2, 26.4, "bridge and round landing above (z 12-14),\noculus round the column", fontsize=6.5, color="#3a5f80")
    ax.text(41.7, 12, "gallery above", rotation=90, ha="center", va="center", fontsize=7, color="#5a7fa0"); ax.text(57.3, 1.6, "south glass: the view", fontsize=7, color="#3a7ab0")


def plan(k):
    v = FM.variant(k); P = v["pit"]; cx, cy = v["c"]; fig, ax = plt.subplots(figsize=(11.2, 10.5)); hall(ax, v); C = check(v)
    for n, Pts in routes(v).items():
        band = LineString(Pts).buffer(2.0, cap_style=2); xs, ys = band.exterior.xy; ok = C[n]["ok"] and (C["gap: pit to west spiral"]["ok"] and C["gap: pit to east spiral"]["ok"])
        ax.fill(xs, ys, color="#5cb85c" if ok else "#d9534f", alpha=.14, lw=0); ax.plot(*zip(*Pts), color="#3d8b3d" if ok else "#c9302c", lw=.8, ls="--")
    ax.add_patch(Circle((cx, cy), P["r_rim"], fc="#d9b47c", ec="k", lw=.7, zorder=3)); ax.add_patch(Circle((cx, cy), P["r_back"], fc="#e8dcc6", ec="k", lw=.5, zorder=3))
    for q in range(4):
        ax.add_patch(Polygon(FM.quadrant(v, P["r_front"], P["r_back"], q, P["gap"] + .2, 48), fc=UP[k], ec="k", lw=.5, zorder=4))
        ax.add_patch(Polygon(FM.quadrant(v, P["r_back"] - 1.25, P["r_back"] - .8, q, P["gap"] + .2, 48), fc="none", ec="#222", lw=.3, zorder=4))
    for G in FM.gap_angles(v):
        d = math.radians(G); g = P["gap"] / 2; yt = P["r_back"] - 1.3; yo = (P["r_rim"] ** 2 - g * g) ** .5
        Q = [(cx + math.cos(d) * yt - math.sin(d) * w, cy + math.sin(d) * yt + math.cos(d) * w) for w in (-g, g)] + [(cx + math.cos(d) * yo - math.sin(d) * g, cy + math.sin(d) * yo + math.cos(d) * g), (cx + math.cos(d) * yo + math.sin(d) * g, cy + math.sin(d) * yo - math.cos(d) * g)]
        ax.add_patch(Polygon(Q, fc="#b9ad9b", ec="k", lw=.4, zorder=4))
    ax.add_patch(Circle((cx, cy), P["hearth_r"], fc="#3a3a3c", ec="none", alpha=.85, zorder=4))
    ax.add_patch(Polygon(FM.outline(v, 0.0), fc="#d9b47c", ec="k", lw=.8, zorder=5)); ax.add_patch(Polygon(FM.outline(v, 15.0), fill=False, ec="#5a3d1e", lw=.9, ls="-", zorder=6))
    if v["cap"]: ax.add_patch(Polygon([FM.point(v, 2 * math.pi * i / 96, sec=(v["cap"]["a"], v["cap"]["a"], v["cap"]["n"], v["phi"], 24))[:2] for i in range(96)], fill=False, ec="#5a3d1e", lw=.7, ls=":", zorder=6))
    if v["coffer"]: ax.add_patch(Circle((cx, cy), v["coffer"], fill=False, ec="#c99a2e", lw=.8, ls=":", zorder=6))
    for s in (1, -1): ax.add_patch(Rectangle((cx - .7, cy + s * v["b0"] - (.12 if s > 0 else 0)), 1.4, .12, color="#ff8c1a", zorder=7))
    worst = min((q for n_, q in C.items() if not n_.startswith("gap")), key=lambda q: q["clear_ft"])
    ax.legend(handles=[Patch(fc=UP[k], ec="k", label="quadrant sofas\n(seat 17 in above the pit floor)"), Patch(fc="#d9b47c", ec="k", label="stone rim and hearth base"), Patch(fc="#b9ad9b", ec="k", label="aisle tread, half way down"),
                       Patch(fc="#3a3a3c", label="black granite hearth ring"), Patch(fc="#ff8c1a", label="glass fire doors"), Patch(fc="none", ec="#5a3d1e", label="column above the flare"),
                       Patch(fc="#5cb85c", alpha=.3, label="4 ft route, clear")], loc="upper left", bbox_to_anchor=(1.01, 1.0), fontsize=8)
    ax.set_title(f"{v['name']}: {v['title']}. Pit {2 * P['r_rim']:.1f} ft across, centred ({cx:g}, {cy:g})\nroutes from the front door, 4 ft wide; narrowest past the pit {worst['clear_ft']:.2f} ft; rim to spiral wells {C['gap: pit to west spiral']['clear_ft']:.2f} ft", fontsize=10)
    ax.set_xlim(35, 77); ax.set_ylim(-2.5, 52); ax.set_aspect("equal"); ax.grid(alpha=.15); ax.set_xlabel("x, ft (east)"); ax.set_ylabel("y, ft (north)")
    fig.tight_layout(); p = OUT / f"{v['name']}_plan.png"; fig.savefig(p, dpi=150); plt.close(fig); return p, C


def y_extent(v, z, cap_t=None):
    """Half-width of the loft along y (the section line x = cx) at height z: the section's radius at 90 degrees, by bisection on u."""
    def pt(u): return FM.point(v, u, z) if cap_t is None else FM.point(v, u, sec=(*FM.capital(v, cap_t)[1:2] * 2, FM.capital(v, cap_t)[2], v["phi"], 0))
    lo, hi = 0.0, math.pi; f = lambda u: pt(u)[0] - v["c"][0]
    for _ in range(60):
        m = (lo + hi) / 2
        if f(m) > 0: lo = m
        else: hi = m
    return pt(lo)[1] - v["c"][1]


def section(k):
    v = FM.variant(k); P = v["pit"]; cx, cy = v["c"]; fig, ax = plt.subplots(figsize=(9.5, 12.5)); st = "#d9b47c"; ink = "#333"
    zp = lambda y: C2.z_plank(y); zt = lambda y: C2.SZ.z_top(y)
    Y = [-.5 + .25 * i for i in range(203)]; ax.fill_between(Y, [zp(y) for y in Y], [zt(y) for y in Y], color="#9a9a9a", lw=0); ax.text(8, zt(8) + 1, "granite roof on sandstone planks", fontsize=7, rotation=40)
    for z0, z1, lab in ((-2.0, 0.0, "main floor"), (12.1, 14.0, None), (24.0, 28.0, "ceiling / attic floor")):
        if lab: ax.add_patch(Rectangle((.7, z0), 48.6, z1 - z0, color="#cfcfcf", zorder=1)); ax.text(1.0, (z0 + z1) / 2, lab, fontsize=7, va="center")
    ax.add_patch(Rectangle((-.5, -14.6), 50.5, .6, color="#bbb")); ax.text(1, -14.3, "basement floor on rock", fontsize=7, va="center")
    R = P["r_rim"]; ax.add_patch(Rectangle((cy - R, -2.7), 2 * R, 2.76, color="white", zorder=2))                               # the pit cut
    ax.add_patch(Rectangle((cy - R, -2.6), 2 * R, .85, color=st, zorder=3)); ax.add_patch(Rectangle((cy - R - .2, -4.1), 2 * R + .4, 1.5, color=st, zorder=3))                  # basin and ring beam
    for s in (-1, 1):
        for yy in (cy + s * (R - .75),): ax.add_patch(Rectangle((yy - 1.0, -14.0), 2.0, 9.9, color=st, alpha=.75, zorder=2))
        ax.add_patch(Rectangle((min(cy + s * P["r_back"], cy + s * R), -2.6), abs(R - P["r_back"]), P["rim_top"] + 2.6, color=st, ec=ink, lw=.5, zorder=4))
        y0, y1 = sorted((cy + s * P["r_front"], cy + s * P["r_back"]))                                                         # sofas beyond the cut (in the aisle plane they are seen, not cut)
        ax.add_patch(Rectangle((y0, FM.FL), y1 - y0, P["seat"] - FM.FL, fc=UP[k], alpha=.35, ec="none", zorder=3)); yb0, yb1 = sorted((cy + s * (P["r_back"] - .8), cy + s * P["r_back"]))
        ax.add_patch(Rectangle((yb0, P["seat"]), yb1 - yb0, P["back_top"] - P["seat"], fc=UP[k], alpha=.35, ec="none", zorder=3))
    ax.add_patch(Rectangle((cy - v["b0"] - .3, -14.0), 2 * v["b0"] + .6, 11.4, color=st, alpha=.75, zorder=2)); ax.text(cy + 2.4, -9, "hearth pier\nto rock", fontsize=7)
    ax.text(cy + R + .4, -8.5, "8 stone piers\nunder a ring beam", fontsize=7)
    # the loft, cut on the axis
    Zs = [FM.FL + i * .05 for i in range(int(((v["cap"]["z"] if v["cap"] else 25.2) - FM.FL) / .05) + 1)]; H = [(y_extent(v, z), z) for z in Zs]
    if v["cap"]:
        for i in range(1, 61): t = i / 60; z, a, n = FM.capital(v, t); H.append((y_extent(v, 0, t), z))
    poly = [(cy + h, z) for h, z in H] + [(cy - h, z) for h, z in H[::-1]]; ax.add_patch(Polygon(poly, fc=st, ec=ink, lw=.9, zorder=5))
    ax.add_patch(Rectangle((cy - v["at"], 24.0), 2 * v["at"], 4.0, fc=st, ec=ink, lw=.6, zorder=5))                                        # through the ceiling and attic floor, collared
    fb = FM.FB; ax.add_patch(Rectangle((cy - fb["d"] / 2 - .21, fb["zf"] - .21), fb["d"] + .42, fb["h"] + .42, fc="#c98a5a", ec=ink, lw=.5, zorder=6)); ax.add_patch(Rectangle((cy - fb["d"] / 2, fb["zf"]), fb["d"], fb["h"], fc="#ffb347", ec="none", zorder=6))
    for s in (-1, 1): ax.add_patch(Rectangle((cy + s * v["b0"] - (.06 if s > 0 else 0), fb["zf"] + fb["dz"]), .06, fb["door"][1], color="#5aa0d0", zorder=7))
    ax.add_patch(Rectangle((cy - 1.25, 2.85), 2.5, 3.6, fc="#e8c9a8", ec=ink, lw=.4, ls="--", zorder=6)); ax.text(cy + 3.2, 4.2, "bell chamber; gases fall through\nchannels at the E and W ends,\nrun under the hearth floor,\nrise in the riser to the flue", fontsize=6.5, zorder=8)
    ax.add_patch(Rectangle((cy - 1.1, -1.55), 2.2, 1.2, fc="#e8c9a8", ec=ink, lw=.4, ls="--", zorder=6)); ax.text(cy - R + .2, -1.25, "plenum, cleanouts\nunder lifting flags", fontsize=6, zorder=8)
    ax.add_patch(Rectangle((cy - .67, 7.0), 1.33, 21.0, fc="#555", alpha=.5, zorder=6)); ax.text(cy + 1.9, 18.5, "12 x 16 in flue\nin the column", fontsize=6.5, zorder=8)
    # the landing and its oculus, the guards, the ceiling coffer
    rr, wr = FM.LANDING_R, FM.WELL_R
    for a, b in ((cy - rr, cy - wr), (cy + wr, 28.0)): ax.add_patch(Rectangle((a, 12.1), b - a, 1.9, fc="#c4a57a", ec=ink, lw=.5, zorder=6))
    for y in (cy - rr + .1, cy - wr - .55, cy + wr + .55, 28.0 - .1): ax.plot([y, y], [14.0, 17.43], color="#5aa0d0", lw=1.2, zorder=7)
    ax.text(cy - rr - 4.6, 15.5, "round landing,\nglass guards", fontsize=7); ax.text(cy + 2.0, 12.9, "oculus", fontsize=6.5, zorder=8)
    if v["coffer"]: ax.add_patch(Rectangle((cy - v["coffer"], 24.0), 2 * v["coffer"], 1.1, color="white", zorder=3)); ax.plot([cy - v["coffer"] + .1, cy + v["coffer"] - .1], [24.95, 24.95], color="#ffb000", lw=2, zorder=7); ax.text(cy + v["coffer"] + .3, 24.6, "coffer, cove light", fontsize=6.5)
    if v["halo"]: ax.plot([cy - 2.35, cy + 2.35], [19.0, 19.0], "o", color="#ffb000", ms=4, zorder=7); ax.text(cy - 9.5, 19.3, "ring light (moved)", fontsize=6.5)
    if v["cap"]: ax.text(cy + v["cap"]["a"] + .3, 22.6, "trumpet capital, halo slot", fontsize=6.5)
    # the rec room: shell plumb 9 ft, raked 30 degrees to the ridge line, plumb to the roof; collar beam; stack astride the ridge
    off = 25.0 - cy; z0 = 28.0; z1 = z0 + 9.0; z2 = z1 + off / math.tan(math.radians(30)); z3 = zp(25.0) - .2; w = 1.75
    shell = [(cy - w, z0), (cy - w, z1), (25.0 - w, z2), (25.0 - w, z3), (25.0 + w, z3), (25.0 + w, z2), (cy + w, z1), (cy + w, z0)]
    ax.add_patch(Polygon(shell, fc=st, ec=ink, lw=.7, zorder=5)); ax.add_patch(Rectangle((23.5, 45.0), 3.0, 2.0, fc="#b8955f", ec=ink, lw=.5, zorder=6)); ax.text(27.2, 45.6, "stone collar beam between the rib leaves", fontsize=6.5)
    ax.add_patch(Rectangle((23.0, z3), 4.0, 72.9 - z3, fc="#8d8d8d", ec=ink, lw=.6, zorder=6)); ax.add_patch(Rectangle((22.6, 72.9), 4.8, .67, fc="#8d8d8d", ec=ink, lw=.6, zorder=6)); ax.text(27.8, 70.5, "4 x 4 ft granite stack astride the ridge", fontsize=6.5)
    ax.text(cy + 2.3, 33.5, f"rec room: hollow shell, offset {off:.1f} ft\nto the ridge in a 30 degree rake", fontsize=6.5)
    for c, r in FM.SPIRALS: pass
    ax.set_xlim(-1, 50.5); ax.set_ylim(-15, 76); ax.set_aspect("equal"); ax.grid(alpha=.12); ax.set_xlabel("y, ft (north); section on the hall axis x = 56, looking west"); ax.set_ylabel("z, ft")
    ax.set_title(f"{v['name']}: section through the pit, the hearth loft, the landing, the ceiling and the rec room", fontsize=10)
    fig.tight_layout(); p = OUT / f"{v['name']}_section.png"; fig.savefig(p, dpi=130); plt.close(fig); return p


def sheet(k):
    v = FM.variant(k); n = v["name"]; views = ["entry", "seated", "upstairs", "ceiling", "plan", "section"]
    fig = plt.figure(figsize=(27, 10.4)); gs = fig.add_gridspec(2, 4, width_ratios=[1, 1, .95, .62], wspace=.02, hspace=.08, left=.005, right=.995, bottom=.01, top=.93)
    slots = [gs[0, 0], gs[0, 1], gs[1, 0], gs[1, 1], gs[:, 2], gs[:, 3]]
    for s, vw in zip(slots, views):
        p = OUT / f"{n}_{vw}.png"; ax = fig.add_subplot(s); ax.axis("off")
        if p.exists(): ax.imshow(plt.imread(p)); ax.set_title(vw, fontsize=12)
    fig.suptitle(f"Round 3, {n}: {v['title']} - {v['note']}", fontsize=15); p = OUT / f"sheet_{k}.png"; fig.savefig(p, dpi=80); plt.close(fig); return p


def main(sheets_only=False):
    import sys
    OUT.mkdir(parents=True, exist_ok=True); allc = {}
    for k in FM.VARIANTS:
        if "--sheets" not in sys.argv: p, C = plan(k); allc[FM.VARIANTS[k]["name"]] = C; print(p, {q: c["clear_ft"] for q, c in C.items()}); print(section(k))
        print(sheet(k))
    if allc: (OUT / "routes.json").write_text(json.dumps(allc, indent=1))


if __name__ == "__main__":
    main()
