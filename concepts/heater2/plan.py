"""Top-down plan of each second-round heater option in the hall: walls, glass, doors, the two spiral stairs, the gallery and bridge overhead,
the heater, its seating, and the walking routes from the front door, each drawn 4 ft wide and checked for clear width.

    uv run python -m concepts.heater2.plan            # writes out/heater_concepts2/<n>_<name>_plan.png and routes.json
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                            # noqa: E402
from matplotlib.patches import Polygon, Circle, Rectangle                  # noqa: E402
from shapely.geometry import LineString, Polygon as SP, Point             # noqa: E402

from concepts.heater2 import layout as L                                   # noqa: E402

OUT = Path("/games/Projects/RockHouse/out/heater_concepts2")
COL = dict(heater="#2b2b2e", column="#2b2b2e", bench="#d9b47c", hearth="#6b6b6e", seat="#a0522d", table="#3c3c3c", rug="#e9dccb", deck="#bcd4e6", pit="#c9a36a")
SOLID = ("heater", "column", "bench", "seat", "table", "pit")


def routes(k):
    R = dict(L.ROUTES)
    if k == 2: R["to the platform"] = R.pop("to the south glass")[:-2] + [(67.8, 12), (68, 5.5)]
    if k == 3: R["to the south glass"] = [(56, 47), (61, 30), (66.5, 24), (67.5, 12), (67.7, 3.0)]
    if k == 4: R["to the south glass"] = [(56, 47), (61, 30), (64.5, 24), (64.5, 12), (64, 5), (58, 2.5)]
    return R


def obstacles(k):
    """What the option puts on the floor (the spiral wells and walls are as built, so their pinch points are not this study's)."""
    obs = []
    for kind, P in L.footprints(k):
        if kind in SOLID: obs.append((kind, SP(P)))
    return obs


def check(k):
    """Clear width of each route past the new work: twice the least distance from its centre line to anything the option adds (99: nothing near)."""
    obs = obstacles(k); out = {}
    for name, P in routes(k).items():
        ln = LineString(P); d = min(ln.distance(g) for _, g in obs); near = min(obs, key=lambda o: ln.distance(o[1]))[0]
        out[name] = dict(clear_ft=round(min(2 * d, 99), 1), nearest=near, ok=2 * d >= L.ROUTE_MIN)
    return out


def hall(ax):
    g = "#8c8c8c"
    for x0, x1 in ((36, 38), (74, 76)): ax.add_patch(Rectangle((x0, -2), x1 - x0, 53.5, color=g))
    ax.add_patch(Rectangle((36, -2), 40, 2.7, color=g)); ax.add_patch(Rectangle((36, 49.3), 40, 2.2, color=g))
    for a, b in L.BAYS: ax.add_patch(Rectangle((a, -.6), b - a, 1.3, color="white")); ax.plot([a, b], [-.22, -.22], color="#5aa0d0", lw=3)
    ax.add_patch(Rectangle((L.DOOR[0], 49.2), L.DOOR[1] - L.DOOR[0], 2.4, color="white")); ax.text(L.AX, 50.4, "front door", ha="center", va="center", fontsize=8)
    for nm, (s, a, b) in L.XDOORS.items():
        x = 36 if s == "W" else 74; ax.add_patch(Rectangle((x - .05, a), 2.1, b - a, color="white")); ax.text(x + (-0.3 if s == "W" else 2.3), (a + b) / 2, nm.split()[0], rotation=90, ha="right" if s == "W" else "left", va="center", fontsize=7)
    for (c, r, s) in L.SPIRALS:
        ax.add_patch(Circle(c, r, fill=False, ec="#444", lw=1.2)); ax.add_patch(Circle(c, .35, color="#444")); ax.text(c[0], c[1] + r + .5, "spiral stair", ha="center", fontsize=7)
    for q in L.GALLERY + [L.BRIDGE]: ax.add_patch(Rectangle(q[:2], q[2] - q[0], q[3] - q[1], fill=False, ls="--", ec="#5a7fa0", lw=1))
    ax.text(41.7, 16, "gallery above (z 12-14)", rotation=90, ha="center", va="center", fontsize=7, color="#5a7fa0"); ax.text(L.AX, 27.3, "bridge above", ha="center", fontsize=7, color="#5a7fa0")
    ax.add_patch(Circle(*L.CHANDELIER, fill=False, ls=":", ec="#b08a2e")); ax.text(L.AX + 3.4, 8.0, "ring light above", fontsize=6, color="#b08a2e")
    ax.plot([L.AX, L.AX], [0.7, 49.3], color="#bbb", lw=.6, ls="-."); ax.text(57.3, 1.6, "south glass: the view", fontsize=7, color="#3a7ab0")


def draw(k):
    fig, ax = plt.subplots(figsize=(10.4, 10.5)); hall(ax)
    R = routes(k); C = check(k)
    for name, P in R.items():
        band = LineString(P).buffer(L.ROUTE_MIN / 2, cap_style=2); xs, ys = band.exterior.xy; ok = C[name]["ok"]
        ax.fill(xs, ys, color="#5cb85c" if ok else "#d9534f", alpha=.16, lw=0); ax.plot(*zip(*P), color="#3d8b3d" if ok else "#c9302c", lw=.8, ls="--")
    order = ["rug", "deck", "hearth", "pit", "bench", "heater", "column", "seat", "table"]
    for kind, P in sorted(L.footprints(k), key=lambda s: order.index(s[0])):
        ax.add_patch(Polygon(P, closed=True, fc=COL[kind], ec="k" if kind in SOLID else "none", lw=.6, alpha=.55 if kind == "deck" else .95, zorder=3))
    if k == 1: ax.text(L.AX, 31.6, "bridge widens to a round landing", ha="center", fontsize=7, color="#3a5f80", zorder=4)
    if k in (2, 4): ax.annotate("flue hidden in the cross wall, raked\nto a stack on the ridge", xy=(37, (2.0 if k == 2 else 6.0)), xytext=(39, 44.0 if k == 2 else 43), fontsize=7, arrowprops=dict(arrowstyle="->", lw=.7))
    if k in (1, 3): ax.text(*(L.O1["c"] if k == 1 else L.O3["col"]), "", fontsize=6)
    from matplotlib.patches import Patch
    lab = dict(heater="heater / chimney column", bench="stone bench", seat="seating", table="table", rug="rug", hearth="black stone hearth", deck="bridge landing (above)", pit="sunken pit")
    kinds = []; [kinds.append(kd) for kd, _ in L.footprints(k) if kd not in kinds and kd != "column"]
    ax.legend(handles=[Patch(fc=COL[kd], ec="k", lw=.4, label=lab[kd]) for kd in kinds] + [Patch(fc="#5cb85c", alpha=.3, label="4 ft route, clear")], loc="upper left", bbox_to_anchor=(1.01, 1.0), fontsize=8, framealpha=.9)
    worst = min(C.values(), key=lambda v: v["clear_ft"])
    ax.set_title(f"{L.NAMES[k]}: {L.TITLES[k]}\nroutes from the front door, 4 ft wide (green = clear); narrowest {worst['clear_ft']:.1f} ft", fontsize=10)
    ax.set_xlim(35, 77); ax.set_ylim(-2.5, 52); ax.set_aspect("equal"); ax.set_xlabel("x, ft (east)"); ax.set_ylabel("y, ft (north)"); ax.grid(alpha=.15)
    fig.tight_layout(); p = OUT / f"{L.NAMES[k]}_plan.png"; fig.savefig(p, dpi=150); plt.close(fig); return p, C


def main():
    OUT.mkdir(parents=True, exist_ok=True); allc = {}
    for k in (1, 2, 3, 4):
        p, C = draw(k); allc[L.NAMES[k]] = C; print(p, {n: c["clear_ft"] for n, c in C.items()})
    (OUT / "routes.json").write_text(json.dumps(allc, indent=1))


if __name__ == "__main__":
    main()
