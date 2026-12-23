"""Tiny drafting layer: draw once in feet, emit a 24x36 PDF page and a DXF (model space 1:1 in inches + paper layout)."""
from rockhouse.stonedata import label
import math
import textwrap
import ezdxf
from ezdxf.enums import TextEntityAlignment as TA
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MPoly, PathPatch
from matplotlib.path import Path as MPath
import shapely.geometry as sg
from shapely.ops import unary_union

plt.rcParams.update({"font.family": ["Liberation Sans", "DejaVu Sans"], "hatch.linewidth": 0.25, "pdf.fonttype": 42})
W, H = 36.0, 24.0
TB = 3.6                      # title block width

# layer: (aci colour, pdf colour, lineweight pt, linetype)
LAYERS = {
    "cut": (7, "#111111", 1.5, "-"), "edge": (7, "#222222", 0.7, "-"), "light": (8, "#777777", 0.35, "-"), "joint": (9, "#9a9a9a", 0.25, "-"),
    "hidden": (8, "#555555", 0.5, "--"), "center": (1, "#b03030", 0.35, "-."), "dim": (5, "#1f4e79", 0.35, "-"), "text": (7, "#111111", 0.3, "-"),
    "steel": (4, "#0b5c74", 1.0, "-"), "glass": (4, "#2b8cbe", 0.8, "-"), "water": (5, "#1668c7", 1.1, "-"), "furn": (8, "#8a8a8a", 0.4, "-"),
    "hatch": (9, "#888888", 0.2, "-"), "red": (1, "#c0392b", 1.3, "-"), "view": (8, "#999999", 0.1, "-"),
}
# material: (pdf fill, pdf hatch, dxf pattern, dxf scale)
MATS = {
    "sandstone": ("#efe0bf", "...", "AR-SAND", 1.0), "granite": ("#c9ccd1", "///", "ANSI31", 18.0), "steel": ("#0b5c74", None, "SOLID", 1),
    "wood": ("#f6efe2", None, "ANSI32", 6.0), "insul": ("#fbe9ef", "xx", "ANSI37", 8.0), "rock": ("#dcd8d2", "\\\\", "ANSI33", 30.0),
    "gravel": ("#ecebe8", "oo", "GRAVEL", 6.0), "white": ("white", None, None, 1), "grey": ("#f2f2f2", None, None, 1), "roof": ("#e4e6ea", None, None, 1),
    "void": ("#5b6068", None, None, 1), "soapstone": ("#aebcb8", None, "SOLID", 1), "glass": ("#cfe6f3", None, None, 1), "counter": ("#b9bdc4", None, None, 1), "none": (None, None, None, 1),
    "open": (None, "//", "ANSI31", 40.0), "recess": ("#b4b9c0", None, None, 1), "pier": ("#e4e6ea", None, None, 1), "beyond": ("#eeeeee", None, None, 1),
}


def ftin(v, frac=2):
    """12.5 -> 12'-6\" (nearest 1/frac inch)."""
    sgn = "-" if v < -1e-9 else ""; t = round(abs(v) * 12 * frac) / frac
    f = int(t // 12); i = t - 12 * f; whole = int(i); fr = i - whole
    s = f"{whole}" + (f" {int(round(fr * frac))}/{frac}" if fr > 1e-6 else "")
    return f"{sgn}{f}'-{s}\""


def inch(v, frac=8):
    t = round(v * frac); w, r = divmod(t, frac); g = math.gcd(r, frac) if r else 1
    return (f"{w}" if w or not r else "") + ((" " if w else "") + f"{r // g}/{frac // g}" if r else "") + '"'


class View:
    def __init__(self, sheet, title, at, size, window, scale, label=None, clip=True, unit="ft"):
        """at/size: paper inches (lower-left). window: model (x0, y0) at lower-left. scale: paper inches per model unit."""
        self.sheet, self.title, self.at, self.size, self.s, self.unit = sheet, title, at, size, scale, unit
        self.x0, self.y0 = window; self.label = label
        self.u2in = 12.0 if unit == "ft" else 1.0
        self.ox = sheet.next_off; sheet.next_off += size[0] / scale * self.u2in * 1.4 + 600
        self.msp = sheet.doc.modelspace(); self.ax = sheet.ax
        self._k = 0                                              # later shapes sit on top of earlier ones, hatch included
        self.clip = sg.box(window[0], window[1], window[0] + size[0] / scale, window[1] + size[1] / scale) if clip else None
        if title: sheet.view_title(self)
        vp_h = size[1] / scale * self.u2in; vp_w = size[0] / scale * self.u2in
        sheet.layout.add_viewport(center=(at[0] + size[0] / 2, at[1] + size[1] / 2), size=size,
                                  view_center_point=(self.ox + vp_w / 2, vp_h / 2), view_height=vp_h)

    def P(self, x, y): return self.at[0] + (x - self.x0) * self.s, self.at[1] + (y - self.y0) * self.s
    def D(self, x, y): return self.ox + (x - self.x0) * self.u2in, (y - self.y0) * self.u2in

    def line(self, pts, layer="edge", lw=None, ls=None, color=None):
        if len(pts) < 2: return
        geo = sg.LineString(pts)
        if self.clip is not None:
            geo = geo.intersection(self.clip)
        for g in getattr(geo, "geoms", [geo]):
            if g.is_empty or g.geom_type != "LineString": continue
            c = list(g.coords); q = [self.P(*p[:2]) for p in c]; L = LAYERS[layer]
            self.ax.plot(*zip(*q), color=color or L[1], lw=lw or L[2], ls=ls or L[3], solid_capstyle="butt", solid_joinstyle="miter", zorder=3)
            self.msp.add_lwpolyline([self.D(*p[:2]) for p in c], dxfattribs={"layer": layer})

    def poly(self, geo, mat="none", layer="edge", lw=None, z=2, outline=True, hatch=True):
        """geo: shapely geometry or point list."""
        if not hasattr(geo, "geom_type"): geo = sg.Polygon(geo)
        if not geo.is_valid: geo = geo.buffer(0)
        if self.clip is not None: geo = geo.intersection(self.clip)
        fill, hp, dp, ds = MATS[mat]; L = LAYERS[layer]; self._k += 1; z = z + self._k * 2e-4
        for g in getattr(geo, "geoms", [geo]):
            if g.is_empty or g.geom_type != "Polygon": continue
            rings = [g.exterior] + list(g.interiors); V, C = [], []
            for r in rings:
                q = [self.P(*p[:2]) for p in r.coords]; V += q; C += [MPath.MOVETO] + [MPath.LINETO] * (len(q) - 2) + [MPath.CLOSEPOLY]
            path = MPath(V, C)
            if fill: self.ax.add_patch(PathPatch(path, fc=fill, ec="none", lw=0, zorder=z))
            if hp and hatch: self.ax.add_patch(PathPatch(path, fc="none", ec="#8f8f8f", hatch=hp, lw=0, zorder=z + 5e-5))
            if outline: self.ax.add_patch(PathPatch(path, fc="none", ec=L[1], lw=lw or L[2], ls=L[3], zorder=z + 1e-4))
            for r in rings:
                if outline: self.msp.add_lwpolyline([self.D(*p[:2]) for p in r.coords], close=True, dxfattribs={"layer": layer})
            if dp and hatch:
                h = self.msp.add_hatch(color=9, dxfattribs={"layer": "hatch"})
                if dp != "SOLID": h.set_pattern_fill(dp, scale=ds if self.unit == "ft" else ds / 8)
                for r in rings: h.paths.add_polyline_path([self.D(*p[:2]) for p in r.coords], is_closed=True)

    def rect(self, x0, y0, x1, y1, mat="none", layer="edge", **k): self.poly(sg.box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)), mat, layer, **k)

    def arc(self, c, r, a0, a1, layer="light"):
        n = max(6, int(abs(a1 - a0) / 6))
        self.line([(c[0] + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), c[1] + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)], layer)

    def circle(self, c, r, layer="edge", mat="none"): self.poly(sg.Point(c).buffer(r, 24), mat, layer)

    def text(self, x, y, s, h=0.1, ha="center", va="center", rot=0, bold=False, color="#111111", bg=False, layer="text"):
        px, py = self.P(x, y)
        if self.clip is not None and not self.clip.buffer(.35 / self.s).contains(sg.Point(x, y)): return
        s = label(s); self.ax.text(px, py, s, fontsize=h * 72 / 0.72 * 0.72, ha=ha, va=va, rotation=rot, rotation_mode="anchor", fontweight="bold" if bold else "normal", color=color, zorder=8,
                     linespacing=1.15, bbox=dict(fc="white", ec="none", pad=0.6, alpha=.85) if bg else None)
        al = {"left": 1, "center": 2, "right": 3}[ha] + {"top": 0, "center": 3, "bottom": 6, "baseline": 6}[va]
        self.msp.add_mtext(s.replace("\n", "\\P"), dxfattribs={"layer": layer, "char_height": h * self.u2in / self.s * .72, "insert": self.D(x, y), "attachment_point": al, "rotation": rot, "style": "Arial"})

    def note(self, tip, at, s, h=0.095, ha="left"):
        """Leader note. Text sits beside 'at'."""
        self.line([tip, at], "dim", lw=.5)
        px, py = self.P(*tip); self.ax.plot([px], [py], marker="o", ms=2.6, color=LAYERS["dim"][1], zorder=7)
        d = 0.06 / self.s * (1 if ha == "left" else -1)
        self.text(at[0] + d, at[1], s, h, ha=ha, bg=True)

    def dim(self, a, b, off, axis="x", text=None, metric=True, h=0.085):
        """Linear dimension; off is the model coordinate of the dimension line on the other axis."""
        if axis == "x": p, q, e1, e2, m = (a[0], off), (b[0], off), a, b, abs(b[0] - a[0])
        else: p, q, e1, e2, m = (off, a[1]), (off, b[1]), a, b, abs(b[1] - a[1])
        u = m if self.unit == "ft" else m / 12
        t = text or (ftin(u) if self.unit == "ft" else inch(m))
        if metric: t += f" [{u * 304.8:,.0f}]"
        L = LAYERS["dim"]
        for s_, e_ in ((p, e1), (q, e2), (p, q)):
            A, B = self.P(*s_), self.P(*e_); self.ax.plot([A[0], B[0]], [A[1], B[1]], color=L[1], lw=L[2], zorder=4)
        for r in (p, q):
            X, Y = self.P(*r); self.ax.plot([X - .045, X + .045], [Y - .045, Y + .045], color=L[1], lw=.9, zorder=5)
        mx, my = self.P((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        kw = dict(fontsize=h * 72 * .95, color=L[1], zorder=8, ha="center", va="bottom")
        if axis == "x": self.ax.text(mx, my + .025, t, **kw)
        else: self.ax.text(mx - .025, my, t, rotation=90, rotation_mode="anchor", **kw)
        st = {"dimtxt": h * self.u2in / self.s, "dimasz": .06 * self.u2in / self.s, "dimexe": .04 * self.u2in / self.s, "dimexo": 0, "dimgap": .03 * self.u2in / self.s, "dimtad": 1, "dimclrt": 5, "dimclrd": 5, "dimclre": 5}
        self.msp.add_linear_dim(base=self.D(*p), p1=self.D(*e1), p2=self.D(*e2), angle=0 if axis == "x" else 90, text=t, override=st, dxfattribs={"layer": "dim"}).render()

    def chain(self, xs, off, ref, axis="x", **k):
        for a, b in zip(xs[:-1], xs[1:]):
            if axis == "x": self.dim((a, ref), (b, ref), off, "x", **k)
            else: self.dim((ref, a), (ref, b), off, "y", **k)

    def bubble(self, x, y, s, r=0.17):
        px, py = self.P(x, y); self.ax.add_patch(plt.Circle((px, py), r, fc="white", ec=LAYERS["center"][1], lw=.8, zorder=7))
        self.ax.text(px, py, s, fontsize=9, ha="center", va="center", zorder=8, fontweight="bold")
        d = self.D(x, y); self.msp.add_circle(d, r * self.u2in / self.s, dxfattribs={"layer": "center"})
        self.msp.add_text(s, height=.12 * self.u2in / self.s, dxfattribs={"layer": "center", "style": "Arial"}).set_placement(d, align=TA.MIDDLE_CENTER)

    def level(self, x, z, s, side=1):
        """Elevation marker."""
        px, py = self.P(x, z); self.ax.plot([px, px + side * .9], [py, py], color=LAYERS["dim"][1], lw=.5, zorder=4)
        self.ax.add_patch(MPoly([(px, py), (px + side * .09, py + .11), (px - side * .09, py + .11)], fc=LAYERS["dim"][1], ec="none", zorder=6))
        u = self.u2in / self.s
        self.line([(x, z), (x + side * .9 / self.s, z)], "dim")
        self.text(x + side * .14 / self.s, z + .02 / self.s, s, .085, ha="left" if side > 0 else "right", va="bottom", color=LAYERS["dim"][1])


class Sheet:
    def __init__(self, no, title, proj):
        self.no, self.title, self.proj = no, title, proj; self.next_off = 0.0; self.nview = 0
        self.fig = plt.figure(figsize=(W, H)); self.ax = self.fig.add_axes([0, 0, 1, 1]); self.ax.set_xlim(0, W); self.ax.set_ylim(0, H); self.ax.axis("off")
        self.doc = ezdxf.new("R2013", setup=True); self.doc.units = ezdxf.units.IN; self.doc.header["$LTSCALE"] = 24
        if "Arial" not in self.doc.styles: self.doc.styles.add("Arial", font="arial.ttf")
        for k, (aci, _, lw, ls) in LAYERS.items():
            self.doc.layers.add(k, color=aci, linetype={"--": "DASHED", "-.": "CENTER"}.get(ls, "Continuous"), lineweight=min([13, 18, 25, 35, 50, 70], key=lambda v: abs(v - lw * 35)))
        self.layout = self.doc.layouts.get("Layout1"); self.layout.page_setup(size=(W, H), margins=(0, 0, 0, 0), units="inch")
        self._frame()

    # paper-space helpers (inches)
    def pline(self, pts, lw=.8, color="#111111"):
        self.ax.plot(*zip(*pts), color=color, lw=lw, zorder=6); self.layout.add_lwpolyline(pts, dxfattribs={"layer": "edge"})

    def ptext(self, x, y, s, h=.12, ha="left", va="top", bold=False, color="#111111", rot=0, wrap=None):
        if wrap: s = "\n".join(textwrap.fill(l, wrap, subsequent_indent="   " if l[:2].strip().rstrip(".").isdigit() or l[:1] == "-" else "") for l in s.split("\n"))
        s = label(s); self.ax.text(x, y, s, fontsize=h * 72, ha=ha, va=va, fontweight="bold" if bold else "normal", color=color, rotation=rot, zorder=8, linespacing=1.3)
        al = {"left": 1, "center": 2, "right": 3}[ha] + {"top": 0, "center": 3, "bottom": 6}[va]
        self.layout.add_mtext(s.replace("\n", "\\P"), dxfattribs={"char_height": h * .72, "insert": (x, y), "attachment_point": al, "rotation": rot, "style": "Arial", "layer": "text"})

    def table(self, x, y, cols, rows, widths, h=.1, title=None, rh=None, hl=None):
        """Top-left anchored table; returns y of the bottom edge."""
        rh = rh or h * 1.9; tw = sum(widths)
        if title: self.ptext(x, y, title, .16, bold=True); y -= .3
        self.ax.add_patch(plt.Rectangle((x, y - rh), tw, rh, fc="#e3e8ee", ec="none", zorder=1))
        for k, r in enumerate([cols] + rows):
            yy = y - k * rh; cx = x
            if hl and k and hl(r): self.ax.add_patch(plt.Rectangle((x, yy - rh), tw, rh, fc="#fdecea", ec="none", zorder=1))
            for c, w in zip(r, widths): self.ptext(cx + .06, yy - rh / 2, str(c), h, va="center", bold=k == 0); cx += w
            self.pline([(x, yy), (x + tw, yy)], .35, "#888888")
        yb = y - (len(rows) + 1) * rh; self.pline([(x, yb), (x + tw, yb)], .6)
        cx = x
        for w in [0] + widths: cx += w; self.pline([(cx, y), (cx, yb)], .35, "#888888")
        return yb

    def image(self, path, x, y, w, h):
        img = plt.imread(path); r_ = img.shape[1] / img.shape[0]; h0 = h; w, h = min(w, h * r_), min(h, w / r_); y += h0 - h; self.ax.imshow(img, extent=(x, x + w, y, y + h), zorder=1, aspect="auto", interpolation="lanczos"); self.ax.set_xlim(0, W); self.ax.set_ylim(0, H)
        self.pline([(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y)], .8)

    def view_title(self, v):
        self.nview += 1; x, y = v.at[0], v.at[1] - .12
        self.ax.add_patch(plt.Circle((x + .2, y - .16), .18, fc="white", ec="#111111", lw=1, zorder=7)); self.ax.text(x + .2, y - .16, str(self.nview), ha="center", va="center", fontsize=11, fontweight="bold", zorder=8)
        self.ptext(x + .48, y - .02, v.title.upper(), .15, bold=True)
        self.ptext(x + .48, y - .22, f"SCALE: {v.label}" if v.label else "NOT TO SCALE", .095)
        self.pline([(x + .48, y - .2), (x + max(3.2, .48 + len(v.title) * .135), y - .2)], .8)

    def _frame(self):
        p = self.proj; x = W - .5 - TB
        for r in ((.5, .5, W - .5, H - .5), (x, .5, W - .5, H - .5)): self.pline([(r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3]), (r[0], r[1])], 1.6)
        c = x + TB / 2
        self.ptext(c, H - .8, p["name"].upper(), .34, ha="center", bold=True); self.ptext(c, H - 1.3, "Granite, sandstone and stainless residence", .115, ha="center")
        self.ptext(c, H - 1.55, p["address"], .1, ha="center", wrap=40)
        self.pline([(x, H - 2.1), (W - .5, H - 2.1)])
        self.ptext(c, H - 2.25, "ISSUED FOR ENGINEERING REVIEW\nNOT FOR CONSTRUCTION", .145, ha="center", bold=True, color="#b02a1e")
        self.ptext(x + .12, H - 2.95, "These drawings are unsealed. The structure is outside Part 9 prescriptive rules. An Ontario professional engineer must verify, revise and seal the design, and an architect or qualified designer must confirm code compliance, before any permit application or construction. Climatic and seismic values are provisional.", .095, wrap=49)
        self.pline([(x, H - 4.6), (W - .5, H - 4.6)])
        self.ptext(x + .12, H - 4.7, "PROFESSIONAL SEAL", .09); self.pline([(x, H - 7.8), (W - .5, H - 7.8)])
        self.ptext(x + .12, H - 7.9, "GENERAL", .09, bold=True)
        self.ptext(x + .12, H - 8.1, "Dimensions: feet-inches [millimetres].\nDo not scale drawings.\nDatum 0'-0\" = finished main floor.\nStone sizes are finished sizes.\nMetal in or touching stone: duplex 2205.", .1)
        self.pline([(x, 4.0), (W - .5, 4.0)])
        self.ptext(x + .12, 3.9, "SHEET TITLE", .085); self.ptext(x + .12, 3.68, self.title.upper(), .17, bold=True, wrap=26)
        self.pline([(x, 2.35), (W - .5, 2.35)])
        self.ptext(x + .12, 2.28, f"Date: {p['date']}\nVersion: {p.get('version', '')}    Revision: {p['rev']}\nDrawn: RockHouse parametric model", .095)
        self.pline([(x, 1.5), (W - .5, 1.5)]); self.ptext(c, 1.0, self.no, .5, ha="center", va="center", bold=True)

    def side_notes(self, lines, title="NOTES", legend=None):
        """Notes in the free part of the title-block column."""
        x, y = W - .5 - TB + .12, H - 9.35
        if legend:
            legend(self, x, y); y -= 1.75
        self.ptext(x, y, title, .12, bold=True)
        self.ptext(x, y - .25, "\n".join(lines), .097, wrap=48)

    def save(self, pdf, dxf_dir):
        pdf.savefig(self.fig); plt.close(self.fig)
        self.doc.saveas(dxf_dir / f"{self.no}_{self.title.replace(' ', '_').replace('/', '-').replace(',', '').replace(':', '').lower()}.dxf")
