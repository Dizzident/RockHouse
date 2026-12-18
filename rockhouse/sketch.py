"""Quick plan sketches of any version, one PNG per floor, rooms labelled with name and area.

  uv run python -m rockhouse.sketch [out/v2/sketch]"""
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle, Circle, Wedge
from .model import House, ROOT

LEVELS = ("basement", "main", "second", "attic")
FILL = {"finished": "#f3ede4", "unfinished": "#dcdcdc"}


def draw(h, level, ax):
    for n, m, x0, y0, x1, y1 in h.stone_walls:
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc="#c9b48f" if m == "sandstone" else "#7d7f86", ec="none"))
    for g, side, x0, x1, yi, yo in h.piers:
        a, b = sorted((yi, yo)); ax.add_patch(Rectangle((x0, a), x1 - x0, b - a, fc="#7d7f86", ec="none"))
    if level == "second":                                    # the H: everything in the hall but the galleries and the bridge is open to below
        a, b = h.hall_x[0] + h.fin, h.hall_x[1] - h.fin; br = next(r for r in h.rooms if r.name == "Bridge").rects[0]
        ax.add_patch(Rectangle((a, h.fin), b - a, h.D - 2 * h.fin, fc="white", ec="#8a7f70", lw=.5, hatch="//"))
        for y in ((h.fin + br[1]) / 2, (br[3] + h.D) / 2 + 6): ax.text((a + b) / 2, y, "OPEN TO HALL BELOW", ha="center", va="center", fontsize=7, color="#8a7f70")
    for r in h.rooms:
        if r.level != level: continue
        for q in r.rects: ax.add_patch(Rectangle((q[0], q[1]), q[2] - q[0], q[3] - q[1], fc=FILL[r.finish] if r.name not in ("Open to below",) else "white", ec="#8a7f70", lw=.5, hatch="//" if r.name == "Open to below" else None))
        q = max(r.rects, key=lambda q: (q[2] - q[0]) * (q[3] - q[1]))
        txt = r.name if r.name == "Open to below" else f"{r.name}\n{r.area:,.0f} ft²\n{r.ceiling:g}' clg"
        ax.text((q[0] + q[2]) / 2, (q[1] + q[3]) / 2, txt, ha="center", va="center", fontsize=5.5 if (q[2] - q[0]) < 12 else 7)
    for w in h.partitions:
        if w.level == level: ax.add_patch(Rectangle((w.x0, w.y0), w.x1 - w.x0, w.y1 - w.y0, fc="#444", ec="none"))
    for d in h.doors:
        if d.level == level: ax.plot([d.x - d.w / 2, d.x + d.w / 2] if d.axis == "x" else [d.x, d.x], [d.y, d.y] if d.axis == "x" else [d.y - d.w / 2, d.y + d.w / 2], color="#b33", lw=2)
    for s in getattr(h, "stairs", []):
        if level in s["levels"]:
            if s["kind"] == "spiral":
                ax.add_patch(Circle(s["c"], s["r"], fc="none", ec="#246", lw=1)); ax.add_patch(Circle(s["c"], .4, fc="#246"))
                ax.text(s["c"][0], s["c"][1] - s["r"] - 1.2, s["name"], ha="center", fontsize=6, color="#246")
            elif s["kind"] == "curved":                          # annular sector, with every tread line
                (cx, cy), r0, r1 = s["c"], s["r0"], s["r1"]; t = np.radians(np.linspace(s["a0"], s["a1"], 60))
                ax.add_patch(Polygon(np.r_[np.c_[cx + r1 * np.cos(t), cy + r1 * np.sin(t)], np.c_[cx + r0 * np.cos(t[::-1]), cy + r0 * np.sin(t[::-1])]], fc="#e8eef5", ec="#246", lw=1))
                for a in np.radians(np.linspace(s["a0"], s["a1"], s["n"])): ax.plot([cx + r0 * np.cos(a), cx + r1 * np.cos(a)], [cy + r0 * np.sin(a), cy + r1 * np.sin(a)], color="#246", lw=.4)
                up = s["a1"] if s["turn"] == "ccw" else s["a0"]; am = np.radians((s["a0"] + s["a1"]) / 2)
                ax.text(cx + (r1 + 1.5) * np.cos(am), cy + (r1 + 1.5) * np.sin(am), s["name"] + "\nUP to gallery", ha="center", fontsize=6, color="#246")
            else:
                x0, y0, x1, y1 = s["rect"]; ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc="#e8eef5", ec="#246", lw=1))
                vert = s["down"][1] == "y"; k = np.linspace(y0 if vert else x0, y1 if vert else x1, s["n"])
                for v in k: ax.plot([x0, x1] if vert else [v, v], [v, v] if vert else [y0, y1], color="#246", lw=.4)
                up = {"+y": "UP ↓", "-y": "UP ↑", "+x": "UP ←", "-x": "UP →"}[s["down"]] if s["z1"] > h.lv[level] - .1 and level == s["levels"][0] else "DN"
                ax.text((x0 + x1) / 2, (y0 + y1) / 2, s["name"] + "\n" + up, ha="center", va="center", fontsize=5.5, color="#246", rotation=90 if vert else 0)
    for o in h.openings:
        if o.level != level or o.wall not in ("S", "N", "W", "E"): continue
        t = h.tw
        if o.wall in "SN": y = -t if o.wall == "S" else h.D; ax.add_patch(Rectangle((o.c - o.w / 2, y), o.w, t, fc="#9cd3f0" if o.kind != "door" else "#b33", ec="none"))
        else: x = -t if o.wall == "W" else h.L; ax.add_patch(Rectangle((x, o.c - o.w / 2), t, o.w, fc="#9cd3f0", ec="none"))
    ax.set_xlim(-22, h.L + 22); ax.set_ylim(-22, h.D + 22); ax.set_aspect("equal"); ax.axis("off")
    tot = sum(r.area for r in h.rooms if r.level == level and r.finish == "finished")
    ax.set_title(f"{level.upper()} floor: {tot:,.0f} ft² finished", fontsize=10)


def main(out=ROOT / "out/v2/sketch"):
    h = House(); out.mkdir(parents=True, exist_ok=True)
    for lv in LEVELS:
        if not any(r.level == lv for r in h.rooms): continue
        f, ax = plt.subplots(figsize=(16, 8.5)); draw(h, lv, ax); f.tight_layout(); f.savefig(out / f"{lv}.png", dpi=110); plt.close(f)
    print("sketches in", out)


if __name__ == "__main__": main(ROOT / sys.argv[1] if len(sys.argv) > 1 else ROOT / "out/v2/sketch")
