"""One sheet per building, to scale: plan, section, front and side, with a 6 ft person. Cut from the same stones that are priced and checked.
`python concepts/small_building/draw.py [A B C A_piers]`   writes out/small_building/sheet_NAME.png and says if any two labels overlap."""
import math, sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, FancyBboxPatch, PathPatch, Polygon as MP, Rectangle
from matplotlib.path import Path as MPath
from manifold3d import Manifold
import shell as SH, fit
from shell import B, M_, OUT

INK, SOFT, GRAN, CUT, GLASS, OAK, LIGHT = "#24282b", "#7d8386", "#b9bdc0", "#5f666b", "#a9c8d4", "#d8bf94", "#eceae5"
TITLES = {"A": "A  Stone Room", "A_piers": "A  Stone Room, the variant with two piers", "B": "B  Hut: sauna, studio or bunkie", "C": "C  Guest cabin with sleeping loft"}
ft = lambda v: f"{int(round(v * 12)) // 12} ft {int(round(v * 12)) % 12} in"
FRONT = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0]], float)      # x, z, depth toward the viewer (from the south)
EAST = np.array([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0]], float)        # y, z, depth (from the east)
WEST = np.array([[0, -1, 0, 0], [0, 0, 1, 0], [-1, 0, 0, 0]], float)


def patch(A, polys, **k):
    """polys: the rings of one cross section; holes are holes."""
    if not polys: return
    V, C = [], []
    for r in polys: r = np.asarray(r); V += list(r) + [r[0]]; C += [MPath.MOVETO] + [MPath.LINETO] * (len(r) - 1) + [MPath.CLOSEPOLY]
    A.add_patch(PathPatch(MPath(V, C), **k))


def project(A, m, M, z, **k): patch(A, m.transform(M).project().to_polygons(), zorder=z, **k)
def box3(x0, y0, z0, x1, y1, z1): return Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def person(A, x, z0=0.):
    """6 ft."""
    k = dict(fc="#3d4a52", ec="none", zorder=900); A.add_patch(Circle((x, z0 + 5.55), .45, **k)); A.add_patch(FancyBboxPatch((x - .62, z0 + 2.75), 1.24, 2.25, boxstyle="round,pad=0,rounding_size=.35", **k))
    for s in (-1, 1): A.add_patch(Rectangle((x + s * .12 - (.42 if s < 0 else 0), z0), .42, 2.9, **k))


def dim(A, p, q, text, off=(0, 0), rot=0):
    A.annotate("", p, q, arrowprops=dict(arrowstyle="<->", color=INK, lw=.9, shrinkA=0, shrinkB=0), zorder=950)
    A.text((p[0] + q[0]) / 2 + off[0], (p[1] + q[1]) / 2 + off[1], text, ha="center", va="center", rotation=rot, fontsize=11, color=INK, zorder=960)


def items(name, h):
    """Every solid with its colour, for the elevations."""
    out = [(p["m"], GRAN) for p in SH.closed(h, name).S] + [(box3(*c), GRAN) for c in fit.chimney(name, h)]
    for f, u0, u1, z0, z1 in fit.openings(h):
        if name.startswith("A"): continue
        t = .62; at = dict(S=t, N=h.D - t - .12, W=h.X[0] - M_ / 2 + t, E=h.X[1] + M_ / 2 - t - .12)[f]
        bx = (lambda a, b, c, d: box3(a, at, c, b, at + .12, d)) if f in "SN" else (lambda a, b, c, d: box3(at, a, c, at + .12, b, d))
        out.append((bx(u0, u1, z0, z1), GLASS)); fr = .22
        out += [(bx(*q) if f != "S" else box3(q[0], at - .15, q[2], q[1], at, q[3]), OAK) for q in ((u0, u0 + fr, z0, z1), (u1 - fr, u1, z0, z1), (u0, u1, z1 - fr, z1), (u0, u1, z0, z0 + fr))]
        if f == "S": out += [(box3(-1.6, at - .2, .05, 1.6, at - .05, 6.9), OAK), (box3(u0, at - .18, 6.9, u1, at - .04, 7.1), OAK), (box3(1.05, at - .28, 2.9, 1.2, at - .2, 3.7), CUT), (box3(-1.95, at - .2, 0, -1.6, at - .05, z1), OAK), (box3(1.6, at - .2, 0, 1.95, at - .05, z1), OAK)]
    return out


def elevation(A, name, h, M, title):
    L = sorted(items(name, h) + [(box3(q[1], q[2], q[3], q[4], q[5], q[6]), OAK) for q in fit.furniture(name, h) if q[0] not in ("flue",)], key=lambda e: e[0].transform(M).bounding_box()[5])
    for n, (m, c) in enumerate(L):
        behind = M is FRONT and m.bounding_box()[1] > M_ - .1 and m.bounding_box()[5] <= h.head + .1                       # seen only through an opening: darker
        project(A, m, M, 10 + n * .01, fc=("#6d7378" if c == GRAN else "#8d7a58") if behind else c, ec="#3a3f43" if c == GRAN else "#6c6253", lw=.9 if c == GRAN else .5)
    A.set_title(title, fontsize=14, loc="left", color=INK)


def heights(h): return max(p["m"].bounding_box()[5] for p in h.S)


def sheet(name):
    h = SH.build(name); A_ = name.startswith("A"); W = h.X[1] - h.X[0] + M_; D = h.D; top = heights(h); ch = fit.chimney(name, h); peak = max([c[5] for c in ch], default=top)
    ix0, iy0, ix1, iy1 = fit.inner(h) if A_ else fit.lined(h)
    fig, ax = plt.subplots(2, 2, figsize=(17, 16), gridspec_kw=dict(height_ratios=[1.15, 1])); fig.patch.set_facecolor("white")
    # ---------------- plan, cut 4 ft over the floor
    A = ax[0, 0]; zc = 4.0
    A.add_patch(Rectangle((h.X[0] + M_ / 2, M_ if not name == "A" else 0), h.X[1] - h.X[0] - M_, D - M_ - (M_ if not name == "A" else 0), fc="#f6f4ef", ec="none", zorder=0))
    for p in h.S:
        if p["kind"] == "bench": project(A, p["m"], np.eye(3, 4), 3, fc="#d3d6d8", ec=INK, lw=.8)
        else:
            c = p["m"].slice(zc).to_polygons()
            if c: patch(A, c, fc=CUT, ec="white", lw=1.0, zorder=5)
    if not A_:
        rx0, ry0, rx1, ry1 = fit.inner(h); patch(A, [[(rx0, ry0), (rx1, ry0), (rx1, ry1), (rx0, ry1)], [(ix0, iy0), (ix0, iy1), (ix1, iy1), (ix1, iy0)]], fc=OAK, ec=INK, lw=.5, zorder=2)
        for q in fit.furniture(name, h):
            if q[0] in ("loft", "loft_rail", "loft_post", "loft_bar", "loft_shoe", "flue", "rung", "mattress", "pillow") and not (name == "B" and q[0] == "mattress") or q[0] in ("desk_leg", "table_leg", "fridge"): continue
            A.add_patch(Rectangle((q[1], q[2]), q[4] - q[1], q[5] - q[2], fc="white" if q[0] not in ("bath_wall", "bath_side", "stove", "bath_door") else (CUT if q[0] == "stove" else OAK), ec=SOFT, lw=.9, zorder=4))
        for f, u0, u1, z0, z1 in fit.openings(h):
            if not (z0 < zc < z1): continue
            x = dict(W=h.X[0] - M_ / 2 + .68, E=h.X[1] + M_ / 2 - .68).get(f); y = dict(S=.68, N=D - .68).get(f)
            if f == "S": A.plot([u0, -1.6], [y, y], color="#3c7f9b", lw=2.5, zorder=8); A.plot([1.6, u1], [y, y], color="#3c7f9b", lw=2.5, zorder=8); t = np.linspace(0, math.pi / 2, 30); A.plot([-1.6, -1.6], [y, y + 3.2], color=INK, lw=1.4, zorder=8); A.plot(-1.6 + 3.2 * np.sin(t), y + 3.2 * np.cos(t), color=SOFT, lw=.8, zorder=8)
            elif f == "N": A.plot([u0, u1], [y, y], color="#3c7f9b", lw=2.5, zorder=8)
            else: A.plot([x, x], [u0, u1], color="#3c7f9b", lw=2.5, zorder=8)
    if name == "C":
        A.plot([ix0, ix1], [9.9, 9.9], color=INK, lw=1, ls=(0, (6, 4)), zorder=7)
        for x, y, t in ((-3.3, 6.0, f"living room\n{ft(ix1 - ix0)} x {ft(iy1 - iy0)}\nwith the rooms behind"), (-3.4, 14.7, "shower room"), (3.9, 13.4, "kitchenette"), (2.5, 10.7, "loft over (dashed)")): A.text(x, y, t, ha="center", va="center", fontsize=10.5, color=INK, zorder=9)
        A.text(ix0 + 1.2, D / 2 - 2.2, "stove", ha="center", fontsize=10.5, color=INK, zorder=9)
    elif name == "B":
        A.text(0, 5.6, f"inside\n{ft(ix1 - ix0)} x {ft(iy1 - iy0)}", ha="center", va="center", fontsize=11, color=INK, zorder=9); A.text(ix0 + 1.3, D / 2 - 2.2, "stove", ha="center", fontsize=10.5, color=INK, zorder=9)
        A.text(ix1 - 1.4, iy1 - 3.3, "bed", ha="center", fontsize=10.5, color=INK, zorder=9); A.text(ix0 + 2.9, iy1 - 1.1, "table", ha="center", va="center", fontsize=10.5, color=INK, zorder=9)
    else:
        A.text(0, 6.3, f"inside\n{ft(ix1 - ix0)} x {ft(iy1 - M_ * (name != 'A'))}", ha="center", va="center", fontsize=11, color=INK, zorder=9)
        A.text(0, D - M_ - 1.2, "stone bench, 14 in high", ha="center", va="center", fontsize=10.5, color=INK, zorder=9)
    x0 = -W / 2; dim(A, (x0, -1.6), (-x0, -1.6), ft(W), (0, -.75)); dim(A, (x0 - 1.6, 0), (x0 - 1.6, D), ft(D), (-.75, 0), 90)
    s = fit.openings(h); op = [o for o in s if o[0] == "S"]
    if name == "A": dim(A, (ix0, 2.2), (ix1, 2.2), f"open side {ft(ix1 - ix0)}", (-2.4, .65))
    elif op: dim(A, (op[0][1], 2.0 if not A_ else 2.2), (op[0][2], 2.0 if not A_ else 2.2), f"opening {ft(op[0][2] - op[0][1])}", (-1.8, .65))
    A.plot([0, 0], [-.7, D + 1.3], color="#b0413e", lw=1, ls=(0, (10, 3, 2, 3)), zorder=6); A.text(0, D + 1.9, "section", ha="center", fontsize=10, color="#b0413e")
    for t in A.texts:
        if t.get_text() and 0 < t.get_position()[1] < D: t.set_bbox(dict(fc="white", ec="none", pad=1.5, alpha=.92))
    A.text(0, -3.6, "south (front)", ha="center", fontsize=11, color=SOFT); A.set_title("Plan, cut 4 ft over the floor" if not A_ else "Plan", fontsize=14, loc="left", color=INK)
    A.set_xlim(x0 - 3.5, -x0 + 2); A.set_ylim(-4.4, D + 3)
    # ---------------- section through the middle, looking west
    A = ax[0, 1]; g = -2 * M_
    A.add_patch(Rectangle((-3.5, g - 1.0), D + 7, 1.0, fc="#8d8a84", ec=INK, lw=.8, hatch="//", zorder=1)); A.add_patch(Rectangle((M_ if name != "A" else 0, g), D - M_ - (M_ if name != "A" else 0), -g, fc="#d9d3c4", ec="none", zorder=2))
    A.add_patch(Rectangle((M_ if name != "A" else 0, -.42), D - M_ * (2 if name != "A" else 1), .42, fc=GRAN if A_ else OAK, ec=INK, lw=.7, zorder=60))
    far = [(p["m"].trim_by_plane((-1, 0, 0), 0.), GRAN) for p in SH.closed(h, name).S if p["m"].bounding_box()[0] < 0 and p["kind"] != "slab" and p["kind"] != "ridge"]
    far += [(box3(*q[1:7]), OAK) for q in fit.furniture(name, h) if q[1] < 0 or q[0] in ("counter", "counter_base", "loft")]
    if not A_:
        for f, u0, u1, z0, z1 in fit.openings(h):
            if f == "W": far.append((box3(h.X[0] + M_ / 2 - .05, u0, z0, h.X[0] + M_ / 2, u1, z1), GLASS))
    far = [(m, c) for m, c in far if not m.is_empty()]
    for n, (m, c) in enumerate(sorted(far, key=lambda e: e[0].bounding_box()[3])): project(A, m, EAST, 10 + n * .01, fc="#dfe1e2" if c == GRAN else c, ec="#8b9092", lw=.8)
    cutM = np.array([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0]], float)
    for p in SH.closed(h, name).S: patch(A, p["m"].transform(cutM).slice(0.01).to_polygons(), fc=CUT, ec="white", lw=1.0, zorder=80)
    if not A_:
        under = lambda y, d: h.P0[1] + (min(y, D - y) - h.P0[0]) * h.c / h.r - d / math.cos(math.atan2(h.c, h.r)) - .1
        ys = [M_, D / 2, D - M_]; out_ = [(y, under(y, .1)) for y in ys]; in_ = [(y, under(y, .95)) for y in ys]
        patch(A, [out_ + in_[::-1]], fc=OAK, ec=INK, lw=.6, zorder=85); [A.add_patch(Rectangle((y, 0), fit.LINE, h.head, fc=OAK, ec=INK, lw=.6, zorder=70)) for y in (M_, D - M_ - fit.LINE)]
        for f, u0, u1, z0, z1 in fit.openings(h):
            if f == "S": A.add_patch(Rectangle((M_, z0), fit.LINE, z1 - z0, fc="white", ec="none", zorder=71)); A.plot([.68, .68], [z0, z1], color="#3c7f9b", lw=2.5, zorder=90)
            if f == "N": continue
    person(A, D * .36 if not name == "C" else 6.2)
    dim(A, (-2.2, 0), (-2.2, top), "", (0, 0)); A.text(-2.85, top / 2, f"ridge {ft(top)} over the floor", rotation=90, ha="center", va="center", fontsize=11, color=INK)
    dim(A, (D + 1.6, 0), (D + 1.6, h.head), f"eaves {ft(h.head)}", (.65, 0), 90)
    if name == "C": dim(A, (13.0, fit.LOFT_Z), (13.0, fit.LOFT_Z + 0 + (h.P0[1] + (6.0 - h.P0[0]) - 1.5 - fit.LOFT_Z)), "", (0, 0)); head = h.P0[1] + (6.0 - h.P0[0]) - 1.5 - fit.LOFT_Z; A.text(13.4, fit.LOFT_Z + head * .7, f"{ft(head)}\nunder the lining", ha="left", va="center", fontsize=10, color=INK, zorder=960, bbox=dict(fc="white", ec="none", pad=1.5)); A.text(12.3, 9.7, f"loft floor {ft(fit.LOFT_Z)} up", ha="right", fontsize=10.5, color=INK, zorder=960, bbox=dict(fc="white", ec="none", pad=1.5))
    A.text(D + 1.0, g - 1.75, "sound rock, cleaned", ha="right", fontsize=10.5, color=INK); A.text(D / 2 if A_ else D / 2, -1.35, "gravel" if A_ else "insulation on gravel", ha="center", va="center", fontsize=10, color=INK, zorder=99)
    A.text(-3.4, -.55, "floor", ha="left", va="center", fontsize=10, color=SOFT)
    A.set_title("Section, looking west", fontsize=14, loc="left", color=INK); A.set_xlim(-4.2, D + 3.5); A.set_ylim(g - 2.4, peak + 1)
    # ---------------- front and side
    for A, M, title, width, who in ((ax[1, 0], FRONT, "Front, from the south", W, -W / 2 - 2.6), (ax[1, 1], EAST, "Side, from the east", D, -3.0)):
        elevation(A, name, h, M, title); left = -W / 2 if M is FRONT else 0
        A.add_patch(Rectangle((left - 5, g), width + 10, -g, fc="#d9d3c4", ec="none", zorder=500, alpha=1)); A.plot([left - 5, left + width + 5], [0, 0], color=INK, lw=1.2, zorder=600)
        A.text(left + width / 2, g / 2, "below the floor: footing stones and gravel", ha="center", va="center", fontsize=10, color=INK, zorder=950)
        person(A, who)
        lo, hi = (min(p["m"].bounding_box()[0] for p in h.S), max(p["m"].bounding_box()[3] for p in h.S)) if M is FRONT else (min(p["m"].bounding_box()[1] for p in h.S), max(p["m"].bounding_box()[4] for p in h.S))
        dim(A, (lo, g - .7), (hi, g - .7), f"{ft(hi - lo)} over the roof", (0, -.75))
        dim(A, (hi + 1.5, 0), (hi + 1.5, top), "", (0, 0)); A.text(hi + 2.2, top / 2, ft(top), rotation=90, ha="center", va="center", fontsize=11, color=INK)
        if M is EAST and ch: A.text(D / 2 + 2.0, peak - .3, f"chimney top {ft(peak)}", ha="left", va="center", fontsize=10.5, color=INK, zorder=960)
        A.set_xlim(left - 6, left + width + 6); A.set_ylim(g - 2.4, peak + 1)
    for A in ax.ravel(): A.set_aspect("equal"); A.axis("off")
    q = f"{TITLES[name]}:  {ft(W)} x {ft(D)} outside, ridge {ft(top)}"
    fig.suptitle(q, x=.03, ha="left", fontsize=20, color=INK); fig.text(.03, .012, "Proposal, not a design. Grey: split-face granite, as modelled stone by stone. Dark: cut. Person 6 ft. Scale differs from sheet to sheet.", fontsize=11, color=SOFT)
    fig.tight_layout(rect=(0, .02, 1, .965)); fig.canvas.draw(); R = fig.canvas.get_renderer()
    L = [*fig.texts, *[t for a in fig.axes for t in [*a.texts, a.title, getattr(a, "_left_title")]]]; T = [(t.get_text(), t.get_window_extent(R)) for t in L if t.get_text().strip()]
    bad = [(a[0], b[0]) for i, a in enumerate(T) for b in T[i + 1:] if a[1].overlaps(b[1])]
    fig.savefig(OUT / f"sheet_{name}.png", dpi=120); plt.close(fig); print(name, "labels that overlap:", bad or "none")


if __name__ == "__main__":
    for n in sys.argv[1:] or ["A", "B", "C", "A_piers"]: sheet(n)
