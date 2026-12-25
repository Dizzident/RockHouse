"""v3 study: the drawings, cut out of the same solids that are checked and priced: plan, two sections, two elevations.
`python concepts/v3/draw.py [plan|sections|elevations ...]` writes out/v3/drawings/*.png and *.pdf. Feet."""
import math, sys
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Arc, PathPatch, Polygon as MP, Rectangle
from matplotlib.path import Path as MPath
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union
sys.path.insert(0, str(Path(__file__).parent))
from blocks import DOORS, ROOT, House
from export import HEATER, STAIR, arch, end_wall, geoms
from plan import BEST, Plan
from quant import zones
from row import Section
OUT = ROOT / "out/v3/drawings"; F = .3048
INK, SOFT, SAND, GRAN, OAK, GLASS, PLAS = "#23262a", "#7c8084", "#d9c7a5", "#a9a5a2", "#d8b98c", "#a9d3e6", "#8f8a80"
SOIL, RUB, FLAG, FILL, HEAVY, ROCK = "#8b9a5b", "#b9b3a8", "#8f8b88", "#e3cdb6", "#c3b7a4", "#cfd0d2"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8, "axes.linewidth": 0, "pdf.fonttype": 42})
ft = lambda v: f"{int(round(v * 12)) // 12}'-{int(round(v * 12)) % 12}\""


def path(g):
    V, C = [], []
    for r in (g.exterior, *g.interiors): c = np.array(r.coords); V.append(c); C += [MPath.MOVETO] + [MPath.LINETO] * (len(c) - 2) + [MPath.CLOSEPOLY]
    return MPath(np.concatenate(V), C)


def fill(ax, g, fc, ec=INK, lw=.5, z=2, **k):
    for q in geoms(g): ax.add_patch(PathPatch(path(q), fc=fc, ec=ec, lw=lw, zorder=z, **k))


def cut(m, axis, at):
    """What a plane x = at or y = at cuts out of a solid: (y, z) or (x, z)."""
    b = m.bounding_box(); a = "xy".index(axis)
    if not b[a] + 1e-6 < at < b[a + 3] - 1e-6: return None
    R = np.array([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0]], float) if axis == "x" else np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0]], float); q = m.transform(R).slice(at if axis == "x" else -at).to_polygons(); return unary_union([Polygon(p) for p in q if len(p) > 2]) if q else None


def face(p, side, tol=.6):
    """The outline of a stone seen from outside, if it is at the front."""
    m = p["m"].to_mesh(); v = np.asarray(m.vert_properties)[:, :3].astype(float); t = np.asarray(m.tri_verts); y = v[:, 1].min() if side == "S" else v[:, 1].max(); f = t[(np.abs(v[t][:, :, 1] - y) < 1e-4).all(1)]; return y, unary_union([Polygon(v[a][:, [0, 2]]).buffer(1e-4) for a in f])


def dim(ax, a, b, at, txt=None, axis="x", off=.9, fs=7, c=SOFT):
    """A dimension from a to b on the line `at`."""
    p = [(a, at), (b, at)] if axis == "x" else [(at, a), (at, b)]; ax.plot(*zip(*p), c=c, lw=.6, zorder=6)
    for u, v in p: ax.plot([u - .5, u + .5], [v - .5, v + .5], c=c, lw=.8, zorder=6)
    m = (a + b) / 2; t = txt or ft(abs(b - a)); (ax.text(m, at + off, t, ha="center", va="center", fontsize=fs, color=INK, zorder=7) if axis == "x" else ax.text(at - off, m, t, ha="center", va="center", rotation=90, fontsize=fs, color=INK, zorder=7))


def person(ax, x, z=0., h=5.75, c="#4d5257"): ax.add_patch(plt.Circle((x, z + h - .4), .38, fc=c, ec="none", zorder=5)); ax.add_patch(MP([(x - .75, z + h - .95), (x + .75, z + h - .95), (x + .5, z + 2.7), (x + .42, z), (x + .06, z), (x, z + 2.5), (x - .06, z), (x - .42, z), (x - .5, z + 2.7)], fc=c, ec="none", zorder=5))
def sheet(w, h, title, sub): f = plt.figure(figsize=(w, h), facecolor="white"); f.text(.03, .965, title, fontsize=17, color=INK, va="top", weight="bold"); f.text(.03, .933, sub, fontsize=9.5, color=SOFT, va="top"); return f
def axis(f, r, x, y): ax = f.add_axes(r); ax.set_xlim(*x); ax.set_ylim(*y); ax.set_aspect("equal"); ax.axis("off"); return ax
def save(f, n): OUT.mkdir(parents=True, exist_ok=True); f.savefig(OUT / f"{n}.png", dpi=200); f.savefig(OUT / f"{n}.pdf"); plt.close(f); print("wrote", OUT / f"{n}.png")
def scale(ax, x, y, n=20, col=INK): [ax.add_patch(Rectangle((x + 5 * i, y), 5, .5, fc=col if i % 2 == 0 else "white", ec=col, lw=.6, zorder=6)) for i in range(n // 5)]; [ax.text(x + d, y + .9, f"{d}", ha="center", fontsize=6.5, color=col, zorder=9) for d in range(0, n + 1, 10)]; ax.text(x + n + 1.2, y - .1, f"ft  ({n * F:.1f} m)", fontsize=6.5, color=col, zorder=9)


# ------------------------------------------------------------ plan
def furniture(p):
    """(outline, how: 'soft' fabric, 'oak', 'fix' plumbing) on plan."""
    L = []; b = lambda x0, y0, x1, y1, k="oak", r=0.: L.append((box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)).buffer(-r).buffer(r) if r else box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)), k)); m, a, R = p.m, p.a, {n: r["box"] for n, r in p.rooms.items()}
    b(-m + .15, 6.2, -m + 3.35, 16.4, "soft", .3); [b(-5.6, y, -2.9, y + 2.8, "soft", .3) for y in (6.9, 12.6)]; [b(x, 7.2, x + 2.8, 9.9, "soft", .3) for x in (3.2, 7.9)]; b(6.3, 8.0, 7.6, 9.3); b(-10.6, 8.8, -7.4, 13.8); b(m - 1.15, 19, m - .05, 26.3); b(m - 1.5, 9.2, m - .05, 13.3); [b(-m + .3, y, -m + 1.9, y + 1.5) for y in (4.4, 16.7)]
    yb = R["Kitchen and dining"][3]; ct = yb - 2.1; b(28.9, ct, 32.6, yb); b(32.65, ct, 36, yb, "fix"); b(36.05, ct, 48.9, yb); b(39.95, ct, 42.95, yb, "fix"); b(35.4, 7.9, 46.4, 11.8); b(42, 9.4, 44.4, 10.9, "fix"); [b(36.6 + 2.15 * i, 6.5, 38 + 2.15 * i, 7.8, "soft", .3) for i in range(4)]; b(25.6, 3.2, 29.2, 12.4)
    [b(x, y - .8, x + 1.5, y + .8, "soft", .2) for y in (4.4, 6.7, 8.95, 11.2) for x in (23.8, 29.5)]; [b(sg * u, .05, sg * v, 1.75, "soft") for sg in (-1, 1) for u, v in ((21.9, 29.9), (34.1, 46.4))]
    b(-36.5, 8.2, -30.1, 15.0, "soft", .3); b(-36.4, 13.2, -33.5, 14.7, "white", .3); b(-33.1, 13.2, -30.2, 14.7, "white", .3); [b(x, 13.7, x + 1.45, 15.0) for x in (-38, -30.0)]; b(-47.2, 5.4, -44.5, 8.2, "soft", .3)
    for sg in (-1, 1):
        b(sg * (a + .1), 42.8, sg * (a + 6.9), 48.0, "soft", .3); [b(sg * (a + .4), y, sg * (a + 1.9), y + 2.2, "white", .3) for y in (43.0, 45.6)]; b(sg * (a + .1), p.yb + .05, sg * 29.5, p.yb + 2.1); b(sg * 31.4, 46.6, sg * 34.1, 50.6)
        b(sg * 34.75, 42.8, sg * 41.6, 48.0, "soft", .3); [b(sg * 35.1, y, sg * 36.6, y + 2.2, "white", .3) for y in (43.0, 45.6)]; b(sg * 44.6, 49.2, sg * 49.7, 51.6)
        x0, x1 = 20.1, 29.6; b(sg * x0, p.yv + .05, sg * (x0 + 2.7), p.yb - .5, "fix"); b(sg * (x0 + 3.6), p.yv + .05, sg * (x0 + 5.0), p.yv + 2.3, "fix", .3); b(sg * (x0 + 3.2), p.yb - 2.25, sg * (x0 + 7.0), p.yb - .47); x0 = 49.9; b(sg * x0, p.yv + .05, sg * (x0 - 2.9), p.yb - .5, "fix"); b(sg * (x0 - 3.7), p.yv + .05, sg * (x0 - 5.1), p.yv + 2.3, "fix", .3); b(sg * (x0 - 3.3), p.yb - 2.25, sg * (x0 - 7.6), p.yb - .47)
    x0, y0, x1, y1 = R["Primary bath"]; b(x1 - 1.9, y0 + 3.2, x1 - .05, y1 - .1); [b(x1 - 1.6, y, x1 - .4, y + 1.7, "white", .3) for y in (y0 + 4.2, y0 + 7.6)]; b(x0 + .1, y1 - 3.2, x0 + 5.6, y1 - .2, "fix", .6); b(x0 + .1, y0 + .1, x0 + 4.4, y0 + 4.2, "fix"); b(x0 + 6.7, y1 - 2.4, x0 + 8.1, y1 - .1, "fix", .3)
    x0, y0, x1, y1 = R["Primary closet"]; b(x0 + .05, y0 + .05, x0 + 2, y1 - .05); b(x1 - 2, y0 + 3.2, x1 - .05, y1 - .05); b(x0 + 2.1, y1 - 2, x1 - 2.1, y1 - .05); x0, y0, x1, y1 = R["Pantry"]; b(x0 + 3.7, y0 + .05, x1 - .05, y0 + 1.6); b(x0 + .05, y1 - 1.6, x1 - .05, y1 - .05); x0, y0, x1, y1 = R["Linen"]; b(x0 + .05, y0 + .05, x1 - 1, y0 + 1.6)
    x0, y0, x1, y1 = R["Office"]; b(x0 + .1, y0 + .1, x0 + 1.4, y1 - 4.4); b(x0 + .3, y1 - 3.8, x0 + 5.6, y1 - 1.4); b(x0 + 2.4, y1 - 5.6, x0 + 4.2, y1 - 3.9, "soft", .3); x0, y0, x1, y1 = R["Powder"]; b(x0 + .1, y1 - 2.4, x0 + 1.6, y1 - .1, "fix", .3); b(x0 + .05, y0 + 1.6, x0 + 1.5, y0 + 3.8); x0, y0, x1, y1 = R["Coats"]; b(x0 + .05, y0 + 3., x0 + 2, y1 - .05); x0, y0, x1, y1 = R["Laundry"]; b(x0 + 4, y1 - 2.3, x0 + 6.3, y1 - .05, "fix"); b(x0 + .1, y1 - 2.3, x0 + 3.9, y1 - .05); b(x1 - 2, y0 + .05, x1 - .05, y0 + 3.4)
    x0, y0, x1, y1 = R["Mudroom"]; b(x0 + .05, y1 - 7.4, x0 + 1.6, y1 - .1) if False else b(x0 + 3.5, y0 + .05, x0 + 6.6, y0 + 1.7); b(x1 - 1.7, y0 + 2, x1 - .05, y1 - .2); b(4.75, 33, 6.15, 38.4); x0, y0, x1, y1 = R["Plant room"]; [b(x1 - 2.6, y0 + .3 + 2.7 * i, x1 - .3, y0 + 2.6 + 2.7 * i, "fix", .4) for i in range(3)]; b(x0 + .3, y0 + .3, x0 + 3.4, y0 + 2.6, "fix"); b(x0 + 4, y0 + .3, x0 + 7, y0 + 2.6, "fix"); return L


NAMES = {"Bedroom W1": "Bedroom 2", "Bedroom W2": "Bedroom 3", "Bedroom E1": "Bedroom 4", "Bedroom E2": "Bedroom 5", "Primary bedroom": "Main bedroom", "Primary closet": "Closet", "Primary bath": "Main bath"}


def plan(h, p):
    s = h.s; f = sheet(17, 11.6, "House under a hill: plan", f"Study v3.  {p.fin:,.0f} ft² ({p.fin * F * F:.0f} m²) finished on one level with a library loft, {p.beds} bedrooms, {p.baths} baths.  The lake is at the foot of the sheet.  Rooms in the outer vaults are measured to where there is 6'-8\" of height.")
    ax = axis(f, [.02, .03, .96, .88], (-66, 63), (-17.5, 65)); L = p.L; yS, yN = -h.brk - h.south, L + h.brk + h.north
    fill(ax, box(-58, yS - 9.5, 58, yS + .1).buffer(0), "#eceae4", "none", z=0); ax.add_patch(Rectangle((-42.5, yS - 9.2), 85, 9.2 + h.south, fc="#e4e1da", ec="none", zorder=.5)); ax.add_patch(Rectangle((-9, L), 26, 12.8, fc="#e4e1da", ec="none", zorder=.5))
    fill(ax, box(-p.foot, 0, p.foot, L), "#faf8f3", "none", z=1); [fill(ax, box(*sorted((sg * p.o, sg * p.foot))[:1], 0, sorted((sg * p.o, sg * p.foot))[1], L), "#efe9dc", "none", z=1.1) for sg in (-1, 1)]
    for sg in (-1, 1):                                                                   # the outer arches cut at the floor, and the porch piers
        x0 = p.foot; fill(ax, box(*sorted((sg * x0, sg * (x0 + s.ta * 1.03)))[:1], -.0, sorted((sg * x0, sg * (x0 + s.ta * 1.03)))[1], L), SAND, z=3)
        for a, b in ((yS, -h.brk), (L + h.brk, yN)): fill(ax, box(*sorted((sg * x0, sg * (x0 + s.ta * 1.03)))[:1], a, sorted((sg * x0, sg * (x0 + s.ta * 1.03)))[1], b), GRAN, z=3); fill(ax, box(*sorted((sg * p.m, sg * p.a))[:1], a, sorted((sg * p.m, sg * p.a))[1], b), GRAN, z=3)
        D = [box(-99, a, 99, b) for a, b in DOORS[0 if sg < 0 else 1]]; fill(ax, box(*sorted((sg * p.m, sg * p.a))[:1], 0, sorted((sg * p.m, sg * p.a))[1], L).difference(unary_union(D)), SAND, z=3)
        for a, b in ((yS, yS + h.tf), (yN - h.tf, yN)): fill(ax, box(*sorted((sg * (x0 + 1.55), sg * 62))[:1], a, sorted((sg * (x0 + 1.55), sg * 62))[1], b), GRAN, z=2.8, alpha=.75)
    W = p.walls(); D = p.openings(); hole = unary_union([box(x - w / 2, y - .5, x + w / 2, y + .5) if a == "x" else box(x - .5, y - w / 2, x + .5, y + w / 2) for _, _, k, x, y, a, w in D if k in ("leaf", "open")]); fill(ax, W.difference(hole), PLAS, INK, .4, 3)
    for i in range(3):                                                                   # the end walls: glass, oak panels, door leaves
        for sd, y in (("S", 0.), ("N", L)):
            fr, gl, pan, lf = end_wall(s, i, sd); line = LineString([(-99, 3.), (99, 3.)]); q = lambda g: [(k.bounds[0], k.bounds[2]) for k in getattr(g.intersection(line), "geoms", [g.intersection(line)]) if not k.is_empty]
            for g, c, t in ((pan, OAK, .3), (fr, OAK, .28), (gl, GLASS, .1), (lf, OAK, .16)): [ax.add_patch(Rectangle((a, y - t), b - a, 2 * t, fc=c, ec=INK, lw=.35, zorder=3.2)) for a, b in q(g)]
    for sg in (-1, 1): ax.plot([sg * p.o] * 2, [0, L], c=SOFT, lw=.6, ls=(0, (6, 3)), zorder=2)
    for g, k in furniture(p): fill(ax, g, {"soft": "#e9e4da", "oak": "#ecd9bb", "fix": "#dfe7ea", "white": "white"}[k], "#8d8779", .45, 2.5)
    hx = HEATER["box"]; fill(ax, box(*hx), "#6f7a74", z=3); fill(ax, box(-1.45, hx[1], 1.45, hx[3]), "#f0a868", "none", z=3.1); c, r = STAIR["c"], STAIR["r"]; ax.add_patch(plt.Circle(c, r, fc="#ecd9bb", ec=INK, lw=.6, zorder=3)); [ax.plot([c[0], c[0] + r * math.cos(t)], [c[1], c[1] + r * math.sin(t)], c=INK, lw=.35, zorder=3.1) for t in np.radians(STAIR["start"] + STAIR["turn"] * np.arange(14))]; ax.annotate("up", (c[0] + 1.0, c[1] - 2.0), (c[0] + 1.75, c[1] - 1.1), fontsize=5.6, color=INK, ha="center", va="center", zorder=9); ax.add_patch(plt.Circle(c, .2, fc=INK, zorder=3.2))
    for a, b, k, x, y, ax_, w in D:                                                        # swings
        if k != "leaf": continue
        ar = p.rooms[b]["box"]; into = 1 if ((ar[1] + ar[3]) / 2 > y if ax_ == "x" else (ar[0] + ar[2]) / 2 > x) else -1; q = w - .15
        if ax_ == "x": x0 = x - q / 2; ax.plot([x0, x0], [y, y + into * q], c=INK, lw=.9, zorder=4); ax.add_patch(Arc((x0, y), 2 * q, 2 * q, theta1=0 if into > 0 else 270, theta2=90 if into > 0 else 360, ec=SOFT, lw=.5, zorder=4))
        else: y0 = y - q / 2; ax.plot([x, x + into * q], [y0, y0], c=INK, lw=.9, zorder=4); ax.add_patch(Arc((x, y0), 2 * q, 2 * q, theta1=0 if into > 0 else 90, theta2=90 if into > 0 else 180, ec=SOFT, lw=.5, zorder=4))
    AT = {"Great room": (7.4, 13.4), "Kitchen and dining": (40.6, 13.9), "Primary bedroom": (-41.5, 10.6), "Primary bath": (-42.8, 20.7), "Primary closet": (-29.8, 20.4), "Pantry": (32.0, 22.4), "Plant room": (43.6, 25.3), "Foyer": (2.6, 45.6), "Office": (-10.4, 43.9), "Mudroom": (11.2, 46.2), "Laundry": (11.0, 34.9), "Bedroom W1": (-30.6, 41.6), "Bedroom E1": (30.6, 41.6), "Bedroom W2": (-46., 43.6), "Bedroom E2": (46., 43.6), "Linen": (-44.4, 29.6), "Gallery": (0, 29.), "Hall W": (-29.5, 29.), "Hall E": (29.5, 29.)}
    for n, r in p.rooms.items():
        x0, y0, x1, y1 = r["box"]; u = r["use"]
        if u in ("lobby", "loft") or n.startswith("Hall S"): continue
        x, y = AT.get(n, ((x0 + x1) / 2, (y0 + y1) / 2)); big = p.area(n) > 180 and u != "hall"; nm = NAMES.get(n, n); nm = "Bath" if n.endswith(" bath") and n != "Primary bath" else "Hall" if n.startswith("Hall") else nm; nm = "WC" if n == "Powder" else nm
        if u in ("wc", "store", "bath") and n != "Primary bath": ax.text(x, y, nm, ha="center", va="center", fontsize=6.6, color=INK, zorder=8); continue
        ax.text(x, y + (.75 if u != "hall" or n == "Foyer" else 0), nm, ha="center", va="center", fontsize=10.5 if big else 7.6, color=INK, weight="bold" if big else "normal", zorder=8)
        if u != "hall" or n == "Foyer": ax.text(x, y - .75, f"{ft(x1 - x0)} × {ft(y1 - y0)}", ha="center", va="center", fontsize=7.4 if big else 6.2, color=SOFT, zorder=8)
    lf = p.rooms["Library loft"]["box"]; ax.add_patch(Rectangle(lf[:2], lf[2] - lf[0], lf[3] - lf[1], fc="none", ec="#a0703a", lw=1, ls=(0, (5, 3)), zorder=5)); ax.annotate("library loft over,\n" + f"{ft(lf[2] - lf[0])} × {ft(lf[3] - lf[1])}, {p.area('Library loft'):.0f} ft²", (lf[0] + .1, 25.0), (-14.6, 22.2), fontsize=6.8, color="#7a5327", ha="center", va="center", arrowprops=dict(arrowstyle="-", color="#a0703a", lw=.6), zorder=9)
    ax.text(0, 17.3, "masonry heater,\nfire seen from both sides", ha="center", va="center", fontsize=6.4, color=INK, zorder=9); [ax.text(sg * (p.o + p.foot) / 2, 33, "low strip under the curve: wardrobes, ducts, tanks", rotation=90, fontsize=6.2, color=SOFT, ha="center", va="center", zorder=6) for sg in (-1, 1)]
    [ax.text(x, yS - 4.4, t, ha="center", fontsize=8, color=SOFT) for x, t in ((0, "terrace to the lake"),)]; ax.text(4, L + 11.4, "walk to the drive", ha="center", fontsize=8, color=SOFT); [ax.text(sg * 35.5, y, "porch", ha="center", va="center", fontsize=7, color=SOFT) for sg in (-1, 1) for y in (yS + 1.4, yN - 1.4)]; [ax.text(x, L / 2, "hill", rotation=90, ha="center", va="center", fontsize=9, color="#6d7a45") for x in (-63.5, 60.8)]
    dim(ax, -p.foot, -p.a, yN + 3.4, ft(p.foot - p.a) + " at the floor"); dim(ax, -p.a, -p.m, yN + 3.4, ft(s.T), off=1.9); dim(ax, -p.m, p.m, yN + 3.4, off=.9); dim(ax, p.m, p.a, yN + 3.4, ft(s.T), off=1.9); dim(ax, p.a, p.foot, yN + 3.4, ft(p.foot - p.a)); dim(ax, 0, L, -57.6, axis="y"); dim(ax, yS, yN, -59.6, axis="y"); scale(ax, 33, -15.5); ax.annotate("", (60.5, -9.5), (60.5, -14.5), arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.2)); ax.text(60.5, -8.9, "N", ha="center", fontsize=9, weight="bold"); save(f, "plan")


# ------------------------------------------------------------ sections
def layers(h, ax, X, crown, clip, along=False, y=None):
    """The hill over a line: soil, rubble drain, flags on clay, light fill."""
    s = h.s


def sections(h, p):
    s = h.s; f = sheet(17, 11.6, "House under a hill: sections", "Study v3.  Every stone shown is one of the stones of the structural model.  No steel, no mortar needed to stand; lime beds only spread the load."); ax = axis(f, [.02, .47, .96, .44], (-95, 95), (-9, 29)); y = 11.; X = np.linspace(-94, 94, 700); zt = np.maximum(s.ztop(X), s.rock + .02)
    def hill(ax, X, zt, under, th=(1.0, .6, .45, .25), z=1):
        """Bands from the top down to the outline `under`."""
        a = zt.copy(); cols = (SOIL, RUB, FLAG, "#b0785a")
        for t, c in zip(th, cols): b = np.maximum(under, a - t); ax.fill_between(X, b, a, where=a > b + 1e-3, color=c, lw=0, zorder=z); a = b
        ax.fill_between(X, under, a, where=a > under + 1e-3, color=FILL, lw=0, zorder=z); ax.plot(X, zt, c="#5f6f33", lw=1, zorder=z + .1)
    ax.add_patch(Rectangle((-95, -9), 190, 9 + s.rock, fc=ROCK, ec="none", zorder=0)); ax.plot([-95, 95], [s.rock] * 2, c=SOFT, lw=.8, zorder=1.2); hill(ax, X, zt, np.full_like(X, s.rock)); Z = zones(s); plt.rcParams["hatch.linewidth"] = .35
    for k, hatch in (("flank", "oo"), ("valley", "OO")): fill(ax, Z[k], HEAVY, "#a3988a", 0, 1.05, hatch=hatch)
    [fill(ax, g, FILL, "none", z=1.06) for g in [Z["light"], *Z["wrap"]]]
    for i, sg in ((0, -1), (2, 1)):                                                         # the foot stones: skewbacks let half a foot into the rock
        a = s.th[i] + s.no[0 if i == 0 else 1] * s.dl; A, B = [(s.xc[i] + sg * r * math.sin(a), s.zc[i] + r * math.cos(a)) for r in (s.R - .25, s.R + s.t + .25)]; fill(ax, Polygon([A, B, (B[0], s.rock - .5), (A[0], s.rock - .5)]), SAND, INK, .55, 3)
    zw = [s.hs + s.haunch * (c - s.hs) for c in s.crown]; v = s.hs - .2 + .55 * (s.crown[0] + s.t - s.hs)
    A = unary_union([arch(s, i, 0.) for i in range(3)]); fill(ax, unary_union([arch(s, i, s.rock, r=.01) for i in range(3)]).intersection(box(-99, s.rock, 99, 0)), "#e2ddd2", "none", z=1.5); fill(ax, A, "white", "none", z=1.5); ax.plot([-p.foot, p.foot], [0, 0], c=INK, lw=1.2, zorder=4)
    for q in h.S:
        if q["part"] in ("S", "N") and "poly" in q: continue
        g = cut(q["m"], "y", y)
        if g is not None and not g.is_empty: fill(ax, g, SAND if q["mat"] == "sandstone" else GRAN, INK, .55, 3)
    e = end_wall(s, 1, "S"); [fill(ax, g, c, "#b9b3a5", .3, 1.8, alpha=.55) for i in range(3) for g, c in zip(end_wall(s, i, "S"), (OAK, GLASS, OAK, OAK))]                      # the lake glass beyond
    person(ax, -9.5); person(ax, 6.5); person(ax, 30.4); person(ax, -26.5); fill(ax, box(35.4, .3, 46.4, 3.0), OAK, z=4); fill(ax, box(-47.2, 0, -44.5, 2.7), "#e3dccf", z=4); fill(ax, box(-16.7, 0, -13.5, 2.7), "#e3dccf", z=4)
    [fill(ax, box(*sorted((sg * p.o, sg * (p.o + .15)))[:1], 0, sorted((sg * p.o, sg * (p.o + .15)))[1], 6.6), OAK, z=4) for sg in (-1, 1)]; [ax.text(sg * 51.7, 2.6, "low\nstrip", ha="center", va="center", fontsize=5.6, color=SOFT, zorder=5) for sg in (-1, 1)]
    for x, z, t in ((0, 11.4, "Great room"), (33.8, 9.4, "Kitchen and dining"), (-33.8, 9.4, "Main bedroom")): ax.text(x, z, t, ha="center", fontsize=9, color=INK, weight="bold", zorder=6, bbox=dict(fc="white", ec="none", alpha=.75, pad=1.2))
    dim(ax, 0, s.crown[1], 3.6, axis="y"); dim(ax, 0, s.crown[2], 24.2, axis="y"); dim(ax, 0, s.hs, -20.9 + 38, axis="y") if False else None; dim(ax, -p.m, p.m, -4.2); dim(ax, p.a, p.foot, -4.2); dim(ax, -p.foot, -p.a, -4.2); dim(ax, -s.toe[1], s.toe[1], -7.3, f"{ft(2 * s.toe[1])} from foot to foot of the hill")
    lab = [(-60, 25.6, "meadow on 12 in of soil", (-45, float(s.ztop(-45)) - .4)), (-36, 26.6, "7 in of rubble: the drain", (-30, float(s.ztop(-30)) - 1.3)), (-12, 26.6, "lapped granite flags on 3 in of clay", (-14, float(s.ztop(-14)) - 1.9)), (18, 26.6, "light fill of fired clay: the insulation", (17.5, 17.2)), (46, 25.6, "vaults: one shape of stone, 18 in thick", (41, 13.4)), (72, 21.5, "foot stone let into the rock", (55.0, -2.1)), (-76, 20.0, "rock fill in the flank", (-66, 4)), (-86, 14.6, "light fill\nround the leg", (-54.6, 6.2)), (-4, 24.4, "", (0, 0)), (0, -99, "heavy rubble in the valley", (0, 0))]
    lab = [q for q in lab if q[2] and q[1] > -9] + [(-21.6, 23.9, "heavy rubble in the valleys", (-18.2, 11.4))]
    for x, z, t, to in lab: ax.annotate(t, to, (x, z), fontsize=7.2, color=INK, ha="center", va="center", arrowprops=dict(arrowstyle="-", color=INK, lw=.5), zorder=9)
    ax.text(-94, 27.6, "Across, through the great room", fontsize=11, weight="bold", color=INK); ax.text(-90, -6, "bedrock", fontsize=7.5, color=SOFT); scale(ax, 62, -7.6)
    # along the middle
    ax = axis(f, [.02, .03, .96, .42], (-38, 90), (-8, 26.5)); L = p.L; yS, yN = -h.brk - h.south, L + h.brk + h.north; ax.add_patch(Rectangle((-38, -9), 150, 9 + s.rock + .02, fc=ROCK, ec="none", zorder=0)); Y = np.linspace(yS, yN, 500); z0 = float(s.ztop(0)); pz = float(h.parapet(0)); a0, a1 = yS + h.tf, yN - h.tf; inn = (Y > a0) & (Y < a1); strip = (Y < yS + h.south) | (Y > yN - h.north); Y_ = Y[inn]; hill(ax, Y_, np.minimum(z0, pz - .35 + np.minimum(Y_ - a0, a1 - Y_) / 2), np.where(strip[inn], pz - .6, s.crown[1] + s.t - .02)); [ax.add_patch(Rectangle((a, s.rock), b - a, -s.rock - .12, fc="#dedad0", ec="none", zorder=.8)) for a, b in ((-38, yS + 5.6), (yN - 5.6, 90))]
    ax.add_patch(Rectangle((-h.brk + .1, s.rock), L + 2 * h.brk - .2, -s.rock, fc="#e2ddd2", ec="none", zorder=1.5)); ax.plot([-.3, L + .3], [0, 0], c=INK, lw=1.2, zorder=4); ax.plot([-38, yS + 5.2], [-.1] * 2, c=INK, lw=.8, zorder=4); ax.plot([yN - 5.2, 90], [-.1] * 2, c=INK, lw=.8, zorder=4)
    m1 = [(a, b) for a, b in ((0, L),)]; [ax.add_patch(Rectangle((a, 0), b - a, s.crown[1], fc="#f4eee1", ec="none", zorder=1.5)) for a, b in m1]
    for q in h.S:                                                                          # the east side beyond: walls and vault in elevation
        if q["part"] == "E" or q["kind"] in ("wall", "saddle", "wedge") and q["m"].bounding_box()[0] > 0 and q["part"] not in ("S", "N"): b = q["m"].bounding_box(); ax.add_patch(Rectangle((b[1], b[2]), b[4] - b[1], b[5] - b[2], fc="#eadfc8", ec="#bfb49d", lw=.4, zorder=1.8)) if b[0] < 19 and q["kind"] != "vault" else None
    for q in h.S:
        g = cut(q["m"], "x", .013)
        if g is not None and not g.is_empty: fill(ax, g, SAND if q["mat"] == "sandstone" else GRAN, INK, .55, 3)
    [ax.add_patch(Rectangle((y, .06), .32, s.crown[1] - .1, fc=GLASS if k else OAK, ec=INK, lw=.4, zorder=3.4)) for y, k in ((-.36, 1), (L + .04, 0))]; ax.add_patch(Rectangle((L + .04, 8.3), .32, s.crown[1] - 8.35, fc=GLASS, ec=INK, lw=.4, zorder=3.5))
    hb = HEATER["box"]; yc = (hb[1] + hb[3]) / 2; fl = HEATER["flue"]; fill(ax, box(hb[1], 0, hb[3], HEATER["h"]), "#6f7a74", z=4); fill(ax, box(hb[1], 1.55, hb[3], 3.75), "#f0a868", z=4.1); fill(ax, box(yc - fl, HEATER["h"], yc + fl, s.crown[1] + .03), "#6f7a74", z=3.6); fill(ax, box(yc - .9, s.crown[1] + .03, yc + .9, z0 + 3.2), GRAN, z=3.8); fill(ax, box(yc - .33, 5.4, yc + .33, z0 + 3.2), "white", SOFT, .3, 4.2)
    lf = p.rooms["Library loft"]["box"]; fill(ax, box(lf[1], 8.9, lf[3], 9.2), OAK, z=4); [fill(ax, box(u, 8.15, u + .5, 8.9), OAK, z=4) for u in np.arange(lf[1] + .1, lf[3], 2.9)]; ax.plot([lf[1] + .1] * 2, [9.2, 12.6], c="#5b93ad", lw=1.2, zorder=4); person(ax, 29.5, 9.2); person(ax, 5.5); person(ax, 12.6); person(ax, 45); person(ax, -9, -.1); person(ax, 63, -.1)
    c, r = STAIR["c"], STAIR["r"]; ax.plot([c[1]] * 2, [0, 12.8], c="#8c9196", lw=2.2, zorder=3.8); [ax.plot([c[1], c[1] + r * math.sin(math.radians(STAIR["start"] + STAIR["turn"] * (i - .5)))], [9.2 * i / 14] * 2, c="#b58d57", lw=2.2, zorder=3.9, solid_capstyle="butt") for i in range(1, 14)]
    for u, t in ((12, "Great room"), (45.4, "Foyer"), (31.6, "")): ax.text(u, 13.6 if t == "Great room" else 14.9, t, ha="center", fontsize=9, weight="bold", color=INK, zorder=6)
    ax.text(30.6, 16.1, "Library loft", ha="center", fontsize=8, weight="bold", color=INK, zorder=6, bbox=dict(fc="white", ec="none", alpha=.7, pad=1)); ax.text(29, 3.4, "gallery", ha="center", fontsize=7, color=SOFT, zorder=6); dim(ax, 0, L, -4.6); dim(ax, yS, yN, -6.6); dim(ax, 0, z0, 58.8, f"{ft(z0)} to the top of the hill", axis="y", off=-1.4, fs=6.5)
    for x, z, t, to in ((-20, 21, "granite porch rings, 7 in clear\nof the warm vaults", (-3.4, 18.2)), (-22, 12, "the glass stands in\nthe insulated joint", (-.2, 11)), (72, 21.5, "granite front wall", (yN - .7, 19.9)), (74, 17.0, "rough quarry blocks behind it\ntake the push of the hill", (yN - 3.4, 19.4)), (36, 25.0, "chimney of granite, no steel", (yc + .9, z0 + 2.2))): ax.annotate(t, to, (x, z), fontsize=7.2, color=INK, ha="center", va="center", arrowprops=dict(arrowstyle="-", color=INK, lw=.5), zorder=9)
    ax.text(-37, 25.2, "Along the middle, lake at the left", fontsize=11, weight="bold", color=INK); ax.text(-36, -6, "bedrock", fontsize=7.5, color=SOFT); ax.text(-30, 1.0, "terrace", fontsize=7.5, color=SOFT); ax.text(78, 1.0, "walk", fontsize=7.5, color=SOFT); save(f, "sections")


# ------------------------------------------------------------ elevations
def elevations(h, p):
    s = h.s; f = sheet(17, 9.6, "House under a hill: the two fronts", "Study v3.  Split granite blocks with room to vary; sawn granite rings; everything behind them stays warm and dry.")
    for k, (sd, t) in enumerate((("S", "To the lake"), ("N", "To the drive"))):
        ax = axis(f, [.02, .47 - .44 * k, .96, .43], (-95, 95), (-5.5, 27.5)); sg = 1 if sd == "S" else -1; M = lambda g: g if sg > 0 else __import__("shapely").affinity.scale(g, -1, 1, origin=(0, 0)); X = np.linspace(-94, 94, 500); zt = np.maximum(s.ztop(X), s.rock + .9); ax.fill_between(X, s.rock, zt, color="#b8c48b", lw=0, zorder=1); rng = np.random.default_rng(4)
        for x in rng.uniform(-90, 90, 520): z = float(np.maximum(s.ztop(x), s.rock + .9)); q = rng.uniform(.4, 1.3) * (2 if abs(x) < 56 and rng.random() < .35 else 1); ax.plot([x, x + rng.uniform(-.3, .3)], [z - .1, z + q], c=rng.choice(["#6f7f3d", "#87964e", "#5d6d35"]), lw=.7, zorder=.9)
        for i in range(3): [fill(ax, M(g), c, INK, .35, 2, alpha=a) for g, c, a in zip(end_wall(s, i, sd), (OAK, GLASS, "#e4cfac", OAK), (1, .9, 1, 1))]
        S = [face(q, sd) + (q,) for q in h.S if q["part"] == sd]; yo = min(q[0] for q in S) if sd == "S" else max(q[0] for q in S)
        for y, g, q in S:
            if abs(y - yo) < .02: fill(ax, M(g), "#bdb8b4" if "poly" in q else "#d2cecb", INK, .55, 3)
        ax.add_patch(Rectangle((-95, -5.5), 190, 5.4, fc="#dcdacf", ec="none", zorder=3.5)); ax.plot([-95, 95], [-.1] * 2, c=INK, lw=.8, zorder=3.6); person(ax, -6 * sg + 0, -.1); person(ax, 24.5, -.1)
        ax.text(-94, 25.4, t, fontsize=11, weight="bold", color=INK); dim(ax, -s.xc[2] - 13.77, -p.a, -2.6, ft(2 * 13.766)) if False else None; dim(ax, 0, float(h.parapet(0)), 78, axis="y", off=-1.6); ax.plot([2, 78.6], [float(h.parapet(0))] * 2, c=SOFT, lw=.5, ls=":", zorder=5); scale(ax, 62, -2.7)
        dim(ax, -s.toe[1], s.toe[1], -4.4, f"{ft(2 * s.toe[1])} from foot to foot of the hill", off=.75) if k == 0 else None
    save(f, "elevations")


if __name__ == "__main__":
    s = Section(**BEST); h = House(s); p = Plan(s, h.L)
    for n in sys.argv[1:] or ("plan", "sections", "elevations"): globals()[n](h, p)
