"""Plan diagrams and checks for the walkway concept: per option a main-floor, second-floor and basement-bay plan (plan_<opt>.png), one sheet
of all four (plans.png), and the numbers for the README (checks.json): the open basement area, the stairs' share of the entry views, the line of
sight from the door to the fire, headroom over the top flight under the roof ribs, the landing at every step-off, and door and services clashes.

    uv run python -m concepts.walkway.plan
"""
import json
import math
from math import cos, sin, radians, degrees, atan2, asin, hypot
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                             # noqa: E402
import numpy as np                                                          # noqa: E402
from matplotlib.patches import Circle, Polygon, Rectangle, Wedge          # noqa: E402

from concepts.walkway import walk as W                                     # noqa: E402
from rockhouse.model import House, spiral_fins                              # noqa: E402
import rockhouse.services as SV                                             # noqa: E402

OUT = Path(W.OUT); H = House()
RIB_LEAVES = [(48.5, 49.5), (50.5, 51.5), (60.5, 61.5), (62.5, 63.5)]      # twin rib leaves on the hall frame lines x 50 and 62
HEAD = 6.5                                                                  # 1.98 m, the minimum the stair study used (ASSUMED OBC 9.8.4.7)
INK, STONE, OAK, GLASS, RED, GREEN = "#2b2622", "#c9a77a", "#d8b98a", "#3a8fb7", "#c0392b", "#2e8b57"


def stair_dicts(opt):
    out = []
    for st, side in zip(H.stairs, "WE"):
        s = dict(st); s["c"] = W.stairs(opt)[side]; out.append(s)
    return out


# ---------------------------------------------------------------- numbers
def open_area(opt, res=.1):
    """The basement's north half (storage wall y 25.25 to the north wall, stone face to stone face): clear floor, and the largest clear rectangle.
    Fixed pieces block (stairs to the glass helix r 5.06, bar, back bar, wine walls, piers or the round room); loose furniture does not."""
    x0, x1, y0, y1 = W.WALL_W, W.WALL_E, W.STORAGE_N, W.BASE_N
    xs = np.arange(x0 + res / 2, x1, res); ys = np.arange(y0 + res / 2, y1, res); X, Y = np.meshgrid(xs, ys); free = np.ones_like(X, bool)
    for c in W.stairs(opt).values(): free &= np.hypot(X - c[0], Y - c[1]) > 5.06
    for r in W.fixed_pieces(opt).values(): free &= ~((X > r[0]) & (X < r[2]) & (Y > r[1]) & (Y < r[3]))
    if opt == "D": free &= np.hypot(X - W.HC[0], Y - W.HC[1]) > W.ROUND["r1"]
    else:
        for px, py in W.PIERS: free &= ~((abs(X - px) < 1) & (abs(Y - py) < 1))
    area = free.sum() * res * res
    k = int(round(1.0 / res)); off = [(i, j) for i in range(-k, k + 1) for j in range(-k, k + 1) if i * i + j * j <= k * k]
    def shift(a, i, j, fill):
        b = np.full_like(a, fill); H_, W_ = a.shape
        b[max(i, 0):H_ + min(i, 0), max(j, 0):W_ + min(j, 0)] = a[max(-i, 0):H_ + min(-i, 0), max(-j, 0):W_ + min(-j, 0)]; return b
    er = free.copy()
    for i, j in off: er &= shift(free, i, j, False)
    use = np.zeros_like(free)
    for i, j in off: use |= shift(er, i, j, False)
    usable = use.sum() * res * res
    # largest all-clear rectangle (histogram method)
    hgt = np.zeros(free.shape[1], int); best = (0, None)
    for i, row in enumerate(free):
        hgt = np.where(row, hgt + 1, 0); st = []
        for j in range(len(hgt) + 1):
            hh = hgt[j] if j < len(hgt) else 0; s = j
            while st and st[-1][1] >= hh:
                s, h0 = st.pop(); a = h0 * (j - s)
                if a > best[0]: best = (a, (xs[s] - res / 2, ys[i - h0 + 1] - res / 2, xs[j - 1] + res / 2, ys[i] + res / 2))
            st.append((s, hh))
    return dict(area_sqft=round(area), usable_sqft=round(usable), bay_sqft=round((x1 - x0) * (y1 - y0)), largest_rect=[round(v, 1) for v in best[1]], largest_rect_sqft=round(best[0] * res * res),
                round_room_sqft=round(math.pi * W.ROUND["r0"] ** 2 - 25) if opt == "D" else None), free


def view_share(opt):
    """Share of the entry views' width the two stairs take (plan angles from the eye, glass helix r 5.06)."""
    out = {}
    for view in ("entry", "entry_wide"):
        (ex, ey, _), _, lens, _, _ = W.CAMERAS[view]; half = degrees(math.atan(18 / lens)); tot = 0
        for c in W.stairs(opt).values():
            d = hypot(c[0] - ex, c[1] - ey); b = abs(degrees(atan2(c[0] - ex, ey - c[1]))); r = degrees(asin(min(1, 5.06 / d)))
            tot += max(0, min(half, b + r) - max(-half, b - r))
        out[view] = round(100 * tot / (2 * half))
    return out


def sight(opt):
    """Door (eye at 56, 47, 5.5) to the fire (56, 20, about 2 ft above the pit floor): what stands within 1 ft of the line."""
    hits = []
    for t in np.linspace(0, 1, 200):
        x, y = 56.0, 47.0 + (21.5 - 47.0) * t
        for side, c in W.stairs(opt).items():
            if hypot(x - c[0], y - c[1]) < 5.06 + 1: hits.append(f"{side} stair")
    return sorted(set(hits)) or "nothing"


def rib_z(x, y):
    return min([H.rib_intrados(y) for a, b in RIB_LEAVES if a <= x <= b] + [H.z_plank(y)])


def headroom(opt):
    """Clear height over every fin of the top flight (second floor to attic), from the tread top up to the roof plank or a rib leaf,
    at radii 1-4.8 ft across the tread; the stair's crown ring (z 35.25, r 4.62) and the attic well rim against the ribs."""
    out = {}
    for s, side in zip(stair_dicts(opt), "WE"):
        cx, cy = s["c"]; worst = (99, None); low = 0
        for f in spiral_fins(s):
            if f["z"] <= 14.0: continue
            bad = False
            for r in (1.0, 2.0, 3.0, 4.0, 4.8):
                a = radians(f["am"]); x, y = cx + r * cos(a), cy + r * sin(a); hr = rib_z(x, y) - f["z"]
                if hr < worst[0]: worst = (hr, dict(fin=f["k"], z=round(f["z"], 2), r=r, x=round(x, 2), y=round(y, 2)))
                bad |= hr < HEAD
            low += bad
        ring = min(rib_z(cx + 4.62 * cos(radians(t)), cy + 4.62 * sin(radians(t))) for t in range(360)) - 35.8
        rim = min(rib_z(cx + W.WELL * cos(radians(t)), cy + W.WELL * sin(radians(t))) for t in range(360)) - 28.0
        out[side] = dict(min_ft=round(worst[0], 2), at=worst[1], fins_under_6_5=low, crown_clear_ft=round(ring, 2), attic_rim_vs_rib_ft=round(rim, 2))
    return out


def landings(opt):
    """At each step-off (the middle of the well-guard gap; the basement: where you step on), how deep the floor runs out from the well rim before
    a wall (main, attic, basement) or the leg's edge (second floor)."""
    out = {}
    for s, side in zip(stair_dicts(opt), "WE"):
        cx, cy = s["c"]; d = {}
        for lv in ("basement", "main", "second", "attic"):
            a = s["exits"][lv] if lv == "basement" else sum(s["gaps"][lv]) / 2; u, v = cos(radians(a)), sin(radians(a))
            r = W.WELL
            while r < 30:
                x, y = cx + r * u, cy + r * v
                north = W.BASE_N if lv == "basement" else W.WALL_N
                if not (W.WALL_W < x < W.WALL_E and y < north): break
                if lv == "second":
                    lx = W.LEG_X[side]; ye = W.leg_end() if opt != "A" else W.OLD_TIP
                    if not (lx[0] <= x <= lx[1] and 0 <= y <= ye) and not (44.7 <= x <= 67.3 and 22 <= y <= 28): break
                r += .05
            d[lv] = dict(angle=round((a + 180) % 360 - 180, 1), depth_ft=round(r - W.WELL, 2))
        out[side] = d
    return out


def clear_y():
    """How far north a corner stair (x 44.6) can stand before its top (crown ring) or the top flight's headroom meets the rib leaves."""
    best = None
    for cy in np.arange(34.6, 43.41, .1):
        s = dict(H.stairs[0]); s["c"] = (44.6, float(cy)); ok = True
        for f in spiral_fins(s):
            if f["z"] <= 14.0: continue
            for r in (1.0, 2.0, 3.0, 4.0, 4.8):
                a = radians(f["am"]); ok &= rib_z(44.6 + r * cos(a), cy + r * sin(a)) - f["z"] >= HEAD
        ok &= min(rib_z(44.6 + 4.62 * cos(radians(t)), cy + 4.62 * sin(radians(t))) for t in range(360)) - 35.8 >= .25
        ok &= min(rib_z(44.6 + W.WELL * cos(radians(t)), cy + W.WELL * sin(radians(t))) for t in range(360)) - 28.0 >= 0
        if ok: best = round(float(cy), 1)
    return best


def doors(opt):
    res = {}
    for name, (wall, y0, y1, z) in W.XDOORS.items():
        xw = W.WALL_W if wall == "W" else W.WALL_E; gap = min(hypot(xw - c[0], max(y0 - c[1], 0, c[1] - y1)) - 5.06 for c in W.stairs(opt).values())
        res[name] = dict(gap_to_stair_ft=round(gap, 2), blocked=gap < 3.0)
    return res


def services(opt):
    hits = {}
    for r in SV.RUNS:
        for a, b in zip(r["pts"], r["pts"][1:]):
            for side, c in W.stairs(opt).items():
                for t in np.linspace(0, 1, 120):
                    x, y, z = (a[i] + (b[i] - a[i]) * t for i in range(3))
                    if hypot(x - c[0], y - c[1]) < W.WELL + .5 and (-2.5 < z < .5 or 23.5 < z < 28.5):
                        hits.setdefault(f"{side} well", set()).add(f"{r['id']} ({r['kind']} {r['size']}, z {z:.1f})"); break
    return {k: sorted(v) for k, v in hits.items()}


# ---------------------------------------------------------------- drawing
def walls(ax, lv, opt):
    ax.add_patch(Rectangle((W.WALL_W - 1.5, -1.5), W.WALL_E - W.WALL_W + 3, 53.0, fc=STONE, ec="none", zorder=0))
    ax.add_patch(Rectangle((W.WALL_W, 0), W.WALL_E - W.WALL_W, W.WALL_N if lv != "basement" else W.BASE_N, fc="white", ec=INK, lw=1.2, zorder=1))
    if lv == "basement": return
    for n, (c, z0, z1) in W.WINDOWS.items():
        if (lv == "main") != (z0 < 14): continue
        filled = opt == "C" and n in W.FILLED
        ax.add_patch(Rectangle((c - 4.5, 50.0), 9.0, 1.5, fc=STONE if filled else "#bfe3f2", ec=INK, lw=.8, hatch="xx" if filled else None, zorder=2))
        ax.text(c, 52.2, n + (" filled" if filled else ""), ha="center", va="bottom", fontsize=6.5, color=INK)
    if lv == "main": ax.add_patch(Rectangle((51.5, 50.0), 9.0, 1.5, fc="#8b5a2b", ec=INK, lw=.8, zorder=2)); ax.text(56, 52.2, "D01 door", ha="center", va="bottom", fontsize=6.5)


def stairs_draw(ax, lv, opt):
    for s, side in zip(stair_dicts(opt), "WE"):
        c = s["c"]
        ax.add_patch(Circle(c, W.WELL, fc="#eef4f7" if lv != "basement" else "none", ec=GLASS, lw=.8, ls="--", zorder=3))
        ax.add_patch(Circle(c, 5.0, fc="#7d7f80", ec=INK, lw=.6, alpha=.55, zorder=4)); ax.add_patch(Circle(c, .16, fc=INK, zorder=5))
        a = s["exits"][lv] if lv in s["exits"] else None
        if a is not None:
            u, v = cos(radians(a)), sin(radians(a)); ok = landings(opt)[side][lv]["depth_ft"] >= 3.0
            ax.annotate("", xy=(c[0] + 7.2 * u, c[1] + 7.2 * v), xytext=(c[0] + 3.0 * u, c[1] + 3.0 * v), arrowprops=dict(arrowstyle="-|>", color=GREEN if ok else RED, lw=1.6), zorder=6)


def heater(ax, lv, opt):
    if lv == "main":
        ax.add_patch(Circle(W.HC, W.PIT_R, fc="#efe6d6", ec=INK, lw=.8, zorder=2)); ax.add_patch(Circle(W.HC, W.COL_R, fc="#5f6e6a", ec=INK, zorder=3))
        ax.plot([56, 56], [47, 21.5], color="#e67e22", lw=1.2, ls=":", zorder=6); ax.text(56.6, 38, "door to fire", fontsize=6, color="#e67e22", rotation=90)
    elif lv == "second":
        ax.add_patch(Circle(W.HC, 6.0, fc=OAK, ec=INK, lw=.6, zorder=2)); ax.add_patch(Circle(W.HC, W.COL_R, fc="#5f6e6a", ec=INK, zorder=3))
    else:
        if opt == "D":
            R = W.ROUND
            ax.add_patch(Circle(W.HC, R["r0"], fc="white", ec="none", zorder=2.5))           # the partitions inside are cut away
            for a0, a1 in ((90 + 12.3, 180 - 12.3), (180 + 12.3, 360 + 90 - 12.3)): ax.add_patch(Wedge(W.HC, R["r1"], a0, a1, width=R["r1"] - R["r0"], fc=STONE, ec=INK, lw=.8, zorder=3))
            ax.add_patch(Circle(W.HC, W.TABLE["r"], fc="#3b3b3d", ec=INK, lw=.6, zorder=3)); ax.text(56, 7.0, "round room\n%d sq ft" % (math.pi * R["r0"] ** 2 - 25), ha="center", fontsize=6.5, zorder=7)
        else:
            for px, py in W.PIERS: ax.add_patch(Rectangle((px - 1, py - 1), 2, 2, fc=STONE, ec=INK, lw=.8, zorder=3))
            ax.add_patch(Circle(W.HC, 11.0, fc="none", ec=INK, lw=.5, ls=":", zorder=3))
        hp = W.HEARTH_PIER; ax.add_patch(Rectangle((hp[0], hp[1]), hp[2] - hp[0], hp[3] - hp[1], fc=STONE, ec=INK, lw=.8, zorder=4))


def gallery(ax, opt):
    for side in "WE":
        lx = W.LEG_X[side]
        if opt == "A":
            ax.add_patch(Rectangle((lx[0], 0), lx[1] - lx[0], W.OLD_TIP, fc=OAK, ec=INK, lw=.8, zorder=2))
        else:
            ax.add_patch(Rectangle((lx[0], 0), lx[1] - lx[0], 28.0, fc=OAK, ec=INK, lw=.8, zorder=2)); ax.add_patch(Polygon(W.leg_poly(side), fc=OAK, ec=INK, lw=.8, zorder=2))
    b = W.BRIDGE; ax.add_patch(Rectangle((b[0], b[1]), b[2] - b[0], b[3] - b[1], fc=OAK, ec=INK, lw=.8, zorder=2))
    ax.text(56, 25, "bridge", ha="center", va="center", fontsize=6.5, zorder=7)


def basement(ax, opt, free):
    ax.add_patch(Rectangle((55.75, 0), .5, 17.5, fc=INK, zorder=2)); ax.add_patch(Rectangle((56.25, 24.75), 17.75, .5, fc=INK, zorder=2))
    ax.text(47, 8, "theater lobby", ha="center", fontsize=6.5); ax.text(65, 12, "storage", ha="center", fontsize=6.5)
    ax.imshow(np.where(free, 1.0, np.nan), extent=(W.WALL_W, W.WALL_E, W.STORAGE_N, W.BASE_N), origin="lower", cmap="Greens", vmin=0, vmax=3, alpha=.6, zorder=1.5)
    for n, r in W.fixed_pieces(opt).items():
        ax.add_patch(Rectangle((r[0], r[1]), r[2] - r[0], r[3] - r[1], fc="#6d4c41" if "bar" in n else "#6b2737", ec=INK, lw=.5, zorder=3))
    for name, (wall, y0, y1, z) in W.XDOORS.items():
        if z >= 0: continue
        xw = W.WALL_W if wall == "W" else W.WALL_E; bl = doors(opt)[name]["blocked"]
        ax.plot([xw, xw], [y0, y1], color=RED if bl else GREEN, lw=4, zorder=6); ax.text(xw + (1 if wall == "W" else -1), (y0 + y1) / 2, name.split()[0], fontsize=6, color=RED if bl else GREEN, ha="left" if wall == "W" else "right", va="center", zorder=7)


def draw(opt, ax3):
    oa, free = open_area(opt)
    for ax, lv, title in zip(ax3, ("main", "second", "basement"), ("Main floor", "Second floor", "Basement (middle bay)")):
        walls(ax, lv, opt); heater(ax, lv, opt)
        if lv == "second": gallery(ax, opt)
        if lv == "main":
            for name, (wall, y0, y1, z) in W.XDOORS.items():
                if z != 0: continue
                xw = W.WALL_W if wall == "W" else W.WALL_E; bl = doors(opt)[name]["blocked"]
                ax.plot([xw, xw], [y0, y1], color=RED if bl else GREEN, lw=4, zorder=6); ax.text(xw + (1 if wall == "W" else -1), (y0 + y1) / 2, name.split()[0], fontsize=6, color=RED if bl else GREEN, ha="left" if wall == "W" else "right", va="center", zorder=7)
            for side in "WE":                                               # the legs overhead
                P = W.leg_poly(side) if opt != "A" else W.rect(*(W.LEG_X[side][0], 22.0, W.LEG_X[side][1], W.OLD_TIP))
                ax.add_patch(Polygon(P, fc="none", ec="#8d6e63", lw=.7, ls=":", zorder=5))
        if lv == "basement": basement(ax, opt, free); ax.text(56, 41.0, f"clear {oa['area_sqft']} sq ft ({oa['usable_sqft']} usable)", ha="center", fontsize=8, weight="bold", color=GREEN, zorder=8)
        stairs_draw(ax, lv, opt)
        ax.set_xlim(W.WALL_W - 2.5, W.WALL_E + 2.5); ax.set_ylim(-2, 55); ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([]); ax.set_title(title, fontsize=9)
    return oa


def main():
    OUT.mkdir(parents=True, exist_ok=True); checks = {}
    for opt, name in W.OPTIONS.items():
        fig, ax3 = plt.subplots(1, 3, figsize=(12, 6.2)); oa = draw(opt, ax3)
        fig.suptitle(f"{opt}  {name}", fontsize=12, x=.02, ha="left"); fig.text(.02, .02, "green arrow: step-off with a landing 3 ft deep or more; red: less (into a wall or a corner). "
                                                                                      "Basement: green = clear floor in the north half; dark = fixed (bar, wine walls); doors red where a stair stands within 3 ft.", fontsize=7)
        fig.tight_layout(rect=(0, .04, 1, .95)); fig.savefig(OUT / f"plan_{opt}.png", dpi=130); plt.close(fig)
        checks[opt] = dict(name=name, open_area=oa, view_share_pct=view_share(opt), sight=sight(opt), headroom=headroom(opt), landings=landings(opt), doors=doors(opt), services=services(opt),
                           girder_cantilever_ft=round((W.NEW["W"][1] - (W.WELL + .12) - 28.0) if opt != "A" else H.gallery_girder_end - 28.0, 1))
        print(opt, json.dumps(checks[opt], indent=1))
    checks["max_stair_y_clear_of_ribs"] = clear_y(); print("max y", checks["max_stair_y_clear_of_ribs"])
    (OUT / "checks.json").write_text(json.dumps(checks, indent=1))
    from PIL import Image                                                   # one sheet of the four
    ims = [Image.open(OUT / f"plan_{o}.png").convert("RGB") for o in W.OPTIONS]; w, h = ims[0].size; S = Image.new("RGB", (2 * w, 2 * h), "white")
    for i, im in enumerate(ims): S.paste(im, ((i % 2) * w, (i // 2) * h))
    S.save(OUT / "plans.png"); print("SHEET", OUT / "plans.png")


if __name__ == "__main__":
    main()
