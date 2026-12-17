"""Plans, elevations and building sections."""
import math
import shapely.geometry as sg
import shapely.affinity as sa
from shapely.ops import unary_union
from .engine import Sheet, View, ftin

S316, S14, S38, S12 = 3 / 16, 1 / 4, 3 / 8, 1 / 2
LV = {"basement": "Basement", "main": "Main floor", "second": "Second floor"}
box = lambda a: sg.box(*a)


def HE(h): return h.roof_zones[1][2]                              # great hall south eave


def wall_opening_rect(h, o, pad=0.02):
    c, w = o.c, o.w
    if o.wall == "S": return sg.box(c - w / 2, -h.tw - pad, c + w / 2, pad)
    if o.wall == "N": return sg.box(c - w / 2, h.D - pad, c + w / 2, h.D + h.tw + pad)
    x0 = h.p["plan"]["wing"] if o.wall == "CW" else h.hall_x[1]
    return sg.box(x0 - pad, c - w / 2, x0 + h.p["plan"]["cross_wall"] + pad, c + w / 2)


def stone_polys(h, zc):
    ss = unary_union([sg.box(*w[2:]) for w in h.stone_walls if w[1] == "sandstone"])
    gr = unary_union([sg.box(*w[2:]) for w in h.stone_walls if w[1] == "granite"])
    if zc > h.lv["rock"]: gr = gr.union(unary_union([sg.box(min(p[2], p[3]), min(p[4], p[5]), max(p[2], p[3]), max(p[4], p[5])) for p in h.piers]))
    cut = unary_union([wall_opening_rect(h, o) for o in h.openings if o.z0 < zc < o.z1] or [sg.Polygon()])
    return ss.difference(cut), gr.difference(cut).difference(ss)


def grid_lines(h, v, y0, y1, ybub, names=True):
    for i, g in enumerate(h.grid):
        v.line([(g, y0), (g, y1)], "center", lw=.35); v.bubble(g, ybub, str(i + 1))


def draw_walls(h, v, level, zc):
    ss, gr = stone_polys(h, zc)
    v.poly(gr, "granite", "cut", lw=1.0); v.poly(ss, "sandstone", "cut")
    f = h.fin; w = h.p["plan"]["wing"]; a, b = h.hall_x
    # interior finish line
    for r in ((0, 0, w, h.D), (a, 0, b, h.D), (b + 2, 0, h.L, h.D)):
        if level == "basement" and r[0] >= b: continue
        ring = box(r).difference(box((r[0] + f, r[1] + f, r[2] - f, r[3] - f)))
        ring = ring.difference(unary_union([wall_opening_rect(h, o, pad=1) for o in h.openings if o.z0 < zc < o.z1] or [sg.Polygon()]))
        if level == "basement" and r[0] == a: ring = ring.difference(box((56.25, -1, 80, 40)))
        v.poly(ring, "wood", "light")
    P = unary_union([sg.box(p.x0, p.y0, p.x1, p.y1) for p in h.partitions if p.level == level])
    cuts = []
    for d in h.doors:
        if d.level != level: continue
        cuts.append(sg.box(d.x - d.w / 2, d.y - .4, d.x + d.w / 2, d.y + .4) if d.axis == "x" else sg.box(d.x - .4, d.y - d.w / 2, d.x + .4, d.y + d.w / 2))
    v.poly(P.difference(unary_union(cuts)) if cuts else P, "grey", "edge")
    # steel columns in their chases
    for g in h.frames:
        for y in (-h.ts / 2, h.D + h.ts / 2):
            v.rect(g - .5, y - .5, g + .5, y + .5, "white", "light")
            for r in ((-.34, -.39, .34, -.32), (-.34, .32, .34, .39), (-.03, -.32, .03, .32)): v.rect(g + r[0], y + r[1], g + r[2], y + r[3], "steel", "steel", lw=.3)


def draw_doors(h, v, level):
    for d in h.doors:
        if d.level != level: continue
        s = 1
        if d.axis == "x":
            hx = d.x - d.w / 2; s = -1 if d.y < 25 else 1
            if d.id in ("1W-d", "1W-e", "1W-f"): s = -1
            v.line([(hx, d.y), (hx, d.y + s * d.w)], "edge"); v.arc((hx, d.y), d.w, 0, 90 * s)
            v.text(d.x + .1, d.y - s * .75, d.id, .07, color="#1f4e79")
        else:
            hy = d.y - d.w / 2; s = -1 if d.x < h.L / 2 else 1
            v.line([(d.x, hy), (d.x + s * d.w, hy)], "edge"); v.arc((d.x, hy), d.w, 90, 90 + (90 if s < 0 else -90))
            v.text(d.x - s * .75, d.y, d.id, .07, rot=90, color="#1f4e79")


def draw_openings(h, v, zc):
    for o in h.openings:
        if not o.z0 < zc < o.z1: continue
        if o.wall in "SN":
            y = 0 if o.wall == "S" else h.D; s = 1 if o.wall == "S" else -1
            if o.kind == "bigwindow":
                yg = h.glass["y"]; v.rect(o.c - o.w / 2, yg - .16, o.c + o.w / 2, yg + .18, "glass", "glass"); [v.rect(x - .1, yg - .2, x + .1, yg + .2, "steel", "steel", lw=.4) for x in (o.c - o.w / 2 + .1, o.c - o.w / 6, o.c + o.w / 6, o.c + o.w / 2 - .1)]
            elif o.kind == "door":
                dw = 3.0; c = o.c
                v.rect(o.c - o.w / 2, y, o.c + o.w / 2, y + s * .2, "glass", "glass")
                for hx, a in (((c - dw, 1), (c + dw, -1)) if o.w > 8 else ((c - 1.5, 1),)):
                    v.line([(hx, y), (hx, y + s * dw)], "edge"); v.arc((hx, y), dw, 0 if a > 0 else 180, (s * 90) if a > 0 else 180 - s * 90)
            else: v.rect(o.c - o.w / 2, y + s * .05, o.c + o.w / 2, y + s * .4, "glass", "glass")
            yt = y - s * (h.tw + 2.0); v.text(o.c, yt, o.id, .1, color="#1f4e79", bg=True)
        elif o.kind == "arch":
            x0 = h.hall_x[1]
            for x in (x0, x0 + 2): v.line([(x, o.c - o.w / 2), (x, o.c + o.w / 2)], "hidden")
            v.text(x0 + 1, o.c, f"{o.id}  STONE ARCH {ftin(o.w)} CLEAR", .08, rot=90, bg=True)
        else:
            x = h.p["plan"]["wing"] + 2 if o.wall == "CW" else h.hall_x[1]; s = 1 if o.wall == "CW" else -1
            hy = o.c - o.w / 2; v.line([(x, hy), (x + s * o.w, hy)], "edge"); v.arc((x, hy), o.w, 90, 0 if s > 0 else 180); v.text(x - s * 1, o.c, o.id, .065, rot=90, color="#1f4e79")


def draw_stair(h, v, level):
    s = h.stair; x0, x1 = s["x0"], s["x1"]
    st = s["steps"]; brk = 12.5
    if level == "main": seg = [t for t in st if t[0] < brk + 1]; up = "UP 24R"
    elif level == "second": seg = st; up = "DN 24R"
    else: seg = st; up = "UP 24R"
    for a, b, z in seg: v.rect(x0, a, x1, b, "white", "light")
    if level == "main":
        v.line([(x0 - .2, brk + 1.2), (x0 + 1.6, brk + 1.9), (x0 + 1.9, brk + .9), (x1 + .2, brk + 2)], "edge")
        for a, b, z in st:
            if a > brk + 1.8: v.rect(x0, a, x1, b, "none", "hidden")
        v.text((x0 + x1) / 2, 24, "BASEMENT\nSTAIR BELOW", .07, bg=True)
    v.line([((x0 + x1) / 2, seg[0][0] + .2), ((x0 + x1) / 2, (seg[-1][1] - .5) if level != "main" else 12)], "dim", lw=.8)
    v.text((x0 + x1) / 2, seg[0][0] + 1.2, up, .09, bg=True)
    if level != "basement": v.line([(x1, s["y0"]), (x1, s["y1"])], "cut", lw=1.2)


def draw_fixture(h, v, i):
    """Plan symbols for toilets, basins, baths and showers. The wall side is the edge nearest the room's wall."""
    r = next(r for r in h.rooms if r.level == i.level and any(b[0] - .01 <= i.x0 and b[1] - .01 <= i.y0 and b[2] + .01 >= i.x1 and b[3] + .01 >= i.y1 for b in r.rects)); X0, Y0, X1, Y1 = next(b for b in r.rects if b[0] - .01 <= i.x0 and b[2] + .01 >= i.x1)
    w, d = i.x1 - i.x0, i.y1 - i.y0; cx, cy = (i.x0 + i.x1) / 2, (i.y0 + i.y1) / 2; oval = lambda x, y, a, b: v.poly(sa.scale(sg.Point(x, y).buffer(1, 24), a, b), "white", "furn", z=2.2)
    if "wc" in i.name:
        if w > d: s = 1 if i.x0 - X0 < X1 - i.x1 else -1; b = i.x0 if s > 0 else i.x1; v.rect(b, i.y0, b + s * .62, i.y1, "white", "furn", z=2.1); oval(b + s * 1.50, cy, .90, .60)
        else: s = 1 if i.y0 - Y0 < Y1 - i.y1 else -1; b = i.y0 if s > 0 else i.y1; v.rect(i.x0, b, i.x1, b + s * .62, "white", "furn", z=2.1); oval(cx, b + s * 1.50, .60, .90)
    else:
        v.rect(i.x0, i.y0, i.x1, i.y1, "none", "furn", z=1.8)
        if "vanity" in i.name:
            n = 2 if w > 3.6 else 1
            for k in range(n): oval(i.x0 + (k + .5) * w / n, cy, min(.8, .4 * w / n), .55)
        elif "tub" in i.name: v.poly(sg.box(i.x0 + .5, i.y0 + .6, i.x1 - .5, i.y1 - .6).buffer(.3), "white", "furn", z=2.1); v.circle((cx, i.y1 - 1.2), .1, "furn")
        elif "shower" in i.name: v.line([(i.x0, i.y0), (i.x1, i.y1)], "furn"); v.line([(i.x0, i.y1), (i.x1, i.y0)], "furn"); v.circle((cx, cy), .12, "furn")


def draw_items(h, v, level):
    for i in h.items:
        if i.level != level: continue
        if i.mat == "fixture": draw_fixture(h, v, i); continue
        up = "upper" in i.name or "hood" in i.name
        m = {"counter": "counter", "sink": "white", "glass": "glass"}.get(i.mat, "none")
        v.rect(i.x0, i.y0, i.x1, i.y1, m, "hidden" if up else "furn", z=1.8 if not up else 2.5)
        if i.mat == "sink": v.circle(((i.x0 + i.x1) / 2, (i.y0 + i.y1) / 2), .12, "furn")
        if "range" in i.name and not up:
            for a in range(2):
                for b in range(4): v.circle((i.x0 + .6 + a * 1.0, i.y0 + .65 + b * 1.23), .33, "furn")


def plan(h, sh, level, at=(.55, 1.35), scale=S14, furniture=True, tags=True):
    win = (-6.2, -26.5); size = (125.3 * scale, 82 * scale)
    v = View(sh, f"{LV[level]} plan", at, size, win, scale, '1/4" = 1\'-0"')
    zc = h.lv[level] + 4.0
    draw_walls(h, v, level, zc)
    if furniture: draw_items(h, v, level)
    draw_openings(h, v, zc); draw_stair(h, v, level); draw_doors(h, v, level)
    if level == "second":
        a, b = h.hall_x; f = h.fin; x1 = h.stair["x1"]
        v.line([(a + f, f), (b - f, 26)], "hidden"); v.line([(a + f, 26), (b - f, f)], "hidden")
        v.text(58, 10, "GREAT HALL BELOW\n24'-0\" CEILING", .12, bold=True, bg=True)
        v.line([(x1 + .2, 26), (b - f, 26)], "cut", lw=2); v.line([(x1 + .2, 26), (x1 + .2, 31), ], "cut", lw=2)
        v.note((58, 26), (54, 22.4), "Bannister 3'-6\" high, stainless posts, oak rail", .1)
    if level == "main":
        v.line([(42.9, 26), (73.3, 26)], "hidden"); v.text(62, 25.2, "LINE OF BALCONY ABOVE", .085)
    if tags:
        for r in h.rooms:
            if r.level != level: continue
            R = max(r.rects, key=lambda q: (q[2] - q[0]) * (q[3] - q[1])); cx, cy = (R[0] + R[2]) / 2, (R[1] + R[3]) / 2
            small = min(R[2] - R[0], R[3] - R[1]) < 6.2 or r.area < 90
            cy += {"Great hall": 11, "Kitchen": 10.6, "Dining": 9.5, "Primary bedroom": -8.8, "Bedroom 2": -8.8, "Bedroom 3": -8.8, "Bedroom 4": -8.8, "Library / office": 8, "Den": 8, "Movie theater": 10.6, "Breakfast room": -3.2}.get(r.name, 0)
            cx += {"Kitchen": -5.2, "Balcony hallway": 4}.get(r.name, 0)
            ce = r.ceiling
            if small: v.text(cx, cy, f"{r.id} {r.name.upper()}\n{r.area:.0f} SF", .075, bg=True, rot=90 if R[2] - R[0] < 4.6 and (R[3] - R[1]) > 5 else 0)
            else: v.text(cx, cy, f"{r.name.upper()}\n{r.id}   {r.area:.0f} SF   CLG {ftin(ce)}", .115, bold=True, bg=True)
    # dims and grid
    grid_lines(h, v, -23.5, 51, 53)
    y = -18.6; v.chain([-h.tw, 0] + [36, 38, 74, 76, 112, 112 + h.tw], y, -h.tw - (12 if level != "basement" else 0), h=.095)
    v.dim((-h.tw, -h.tw), (h.L + h.tw, -h.tw), y - 2.6, h=.1)
    v.chain(h.grid, 49.2, 47, metric=False, h=.095)
    v.chain([-h.tw, 0, 36, 36 + h.tw], -4.7, -h.tw, "y", h=.085)
    v.dim((115.5, -h.tw), (115.5, h.D + h.tw), 117.6, "y", h=.09)
    if level != "basement": v.chain([-h.tw - h.p["pier"]["hall_depth"], -h.tw - 7, -h.tw], 117.6, 115.5, "y", metric=False, h=.09)
    return v


NORTH = "Plan north is up. The big window faces south."


def north(sh, x, y):
    sh.pline([(x, y), (x, y + .7)], 1.2); sh.pline([(x - .12, y + .45), (x, y + .7), (x + .12, y + .45)], 1.2); sh.ptext(x, y + .95, "N", .18, ha="center", bold=True)


def legend(sh, x, y):
    from matplotlib.patches import Rectangle
    from .engine import MATS
    sh.ptext(x, y, "LEGEND", .13, bold=True)
    for k, (m, t) in enumerate([("granite", "Granite: cladding and piers"), ("sandstone", "Sandstone: main structural wall"), ("wood", "Interior framing, insulation, drywall"), ("steel", "Duplex 2205 stainless steel")]):
        yy = y - .42 - k * .3; f, hp, *_ = MATS[m]
        sh.ax.add_patch(Rectangle((x, yy - .16), .4, .2, fc=f, ec="#777", hatch=hp, lw=.5)); sh.ptext(x + .55, yy + .02, t, .1)


def plans(h, proj):
    out = []
    notes = {
        "basement": ["1. Basement is cut into sound bedrock. Perimeter crushed-granite drain falls 1% to a rock-cut outlet that must daylight below 16'-6\" on the lot.",
                     "2. If the survey shows no point that low, the basement cannot drain by gravity. Raise it, or omit it. A pump is not a 10,000-year solution.",
                     "3. Theater and lobby are finished. All other areas are unfinished sandstone with granite flags.",
                     "4. Theater seats 15 on three levels. Screen is 17'-6\" wide on the west wall.", "5. Radon is common on Shield granite: vent the drain layer to the north recess."],
        "main": ["1. Enter from the north. Facing the big window, the kitchen is to the left (east) and open to the great hall through arch A01.",
                 "2. All windows sit at the inner face of the sandstone, where it meets interior framing. See A-501.",
                 "3. Kitchen: 5'-0\" x 14'-7\" granite island with integral sink, 5'-0\" range, 5'-0\" refrigerator, integral granite main sink, walk-in pantry. See A-401.",
                 "4. Interior framing, finishes and glazing are replaceable from inside without disturbing stone.", "5. " + NORTH],
        "second": ["1. Every bedroom is 407 sf net inside finishes, with a 12'-0\" ceiling, own bath and closet.",
                   "2. The balcony hallway overlooks the great hall and joins both wings.",
                   "3. Guards are 42 in high with openings under 4 in.", "4. Bedroom windows must include a casement meeting the egress opening size.", "5. " + NORTH]}
    for no, lv in (("A-101", "basement"), ("A-102", "main"), ("A-103", "second")):
        sh = Sheet(no, f"{LV[lv]} plan", proj); plan(h, sh, lv); north(sh, 30.9, 1.0); N = list(notes[lv])
        if lv == "basement":
            a = sum(r.area for r in h.rooms if r.level == lv and r.finish == "finished"); b = sum(r.area for r in h.rooms if r.level == lv and r.finish != "finished")
            N.append(f"6. Finished area {a:,.0f} sf. Unfinished area {b:,.0f} sf.")
        sh.side_notes(N, legend=legend); out.append(sh)
    return out


def roof_outline(h): return unary_union([sg.box(x0, ys, x1, yn) for x0, x1, ys, yn in h.roof_zones])


def roof_plan(h, proj):
    sh = Sheet("A-104", "Roof plan", proj); s = S316
    v = View(sh, "Roof plan", (2.6, 7.3), (139 * s, 84 * s), (-12, -27), s, '3/16" = 1\'-0"')
    R = roof_outline(h); v.poly(R, "roof", "cut")
    dy = h.p["roof"]["course"] * math.cos(h.pitch); J = h.p["stone_unit"]["roof"]; bw = J["width"] / 12
    for sgn, ye in ((1, HE(h)), (-1, 48.5)):
        k = 0; y = h.D / 2 - sgn * 1.2
        while (y - ye) * sgn > 0:
            v.line([(-5.5, y), (117.5, y)] if abs(y - 18) < 30.5 and not (sgn > 0 and y < -12.5) else [(34.5, y), (77.5, y)], "joint")
            x = -5.5 + (bw / 2 if k % 2 else 0)
            while x < 117.5:
                y2 = y - sgn * dy
                y2 = max(y2, ye) if sgn > 0 else min(y2, ye)
                if R.contains(sg.Point(x, (y + y2) / 2)): v.line([(x, y), (x, y2)], "joint", lw=.15)
                x += bw
            y -= sgn * dy; k += 1
    v.rect(-5.5, 16.8, 117.5, 19.2, "granite", "edge"); v.line([(-5.5, 18), (117.5, 18)], "cut")
    ss = sg.box(-h.tw, -h.tw, h.L + h.tw, h.D + h.tw); v.line(list(ss.exterior.coords), "hidden")
    for p in h.piers: v.line(list(sg.box(min(p[2], p[3]), min(p[4], p[5]), max(p[2], p[3]), max(p[4], p[5])).exterior.coords), "hidden")
    for x, y, d in ((20, 5, -1), (56, 5, -1), (95, 5, -1), (20, 31, 1), (56, 31, 1), (95, 31, 1)):
        v.line([(x, y), (x, y + d * 6)], "water", lw=1.6); v.line([(x - .7, y + d * 5), (x, y + d * 6), (x + .7, y + d * 5)], "water", lw=1.6); v.text(x + 2.6, y + d * 3, "50 deg", .1, bg=True, color="#1668c7")
    v.note((20, 18), (24, 22), "R4 granite ridge saddle, continuous"); v.note((36, -14), (12, -17.5), "Great hall eave runs lower on the same plane (no valley)")
    grid_lines(h, v, -24.5, 50.5, 52.5); v.dim((-5.5, HE(h)), (117.5, HE(h)), -22.5); v.dim((-5.5, -12.5), (-5.5, 48.5), -9, "y"); v.dim((117.5, HE(h)), (117.5, 48.5), 121.5, "y")
    from ..calcs.checks import quantities
    q = quantities(h)
    sh.ptext(1.1, 5.9, "NOTES", .13, bold=True)
    sh.ptext(1.1, 5.6, "\n".join(["1. One ridge, two planes. There are no valleys, dormers, chimneys, skylights, vents or any other roof penetration.",
        "2. The range hood, bath fans, plumbing vents and combustion flues leave through the north recess walls below the eave.",
        "3. Roof build-up, outside in: 18 in lapped granite, 1 in drained cavity, 14 in sandstone planks, steel rafters in twin-leaf stone ribs.",
        "4. No gutters. Water falls from the drip edge to a granite splash apron falling 5% away from the building.",
        "5. The attic stays unheated and vented to the recesses so snow melts evenly. Ice dams are the main way water could rise above the laps."]), .115, wrap=150)
    sh.ptext(1.1, 3.2, f"Roof area {q['roof_area']:,.0f} sf on slope.   Granite {q['roof_granite'] / 27:,.0f} cu yd ({q['roof_granite'] * 168.7 / 2000:,.0f} tons).   Sandstone planks {q['planks'] / 27:,.0f} cu yd.", .13, bold=True)
    return sh


# ------------------------------------------------------------ elevations
def courses(v, region, x0, x1, z0, z1, dz, bw, layer="joint"):
    """Running-bond joint pattern clipped to region."""
    L = []; k = 0; z = z0
    while z < z1:
        L.append(sg.LineString([(x0, z), (x1, z)])); x = x0 + (bw / 2 if k % 2 else 0)
        while x < x1: L.append(sg.LineString([(x, z), (x, min(z + dz, z1))])); x += bw
        z += dz; k += 1
    g = unary_union(L).intersection(region)
    for q in getattr(g, "geoms", [g]):
        if q.geom_type == "LineString" and not q.is_empty: v.line(list(q.coords), layer)


def elev_long(h, sh, side, at, s):
    """South or north elevation."""
    m = 1 if side == "S" else -1; X = (lambda x: x) if m > 0 else (lambda x: h.L - x)
    v = View(sh, f"{'South' if m > 0 else 'North'} elevation", at, (139 * s, 72 * s), (-12, -6), s, '3/16" = 1\'-0"'); g = h.lv["grade"]
    rz = [(min(X(a), X(b)), max(X(a), X(b)), (ys if m > 0 else h.D - yn)) for a, b, ys, yn in h.roof_zones]
    eave = h.eave_low
    Rf = unary_union([sg.box(a, eave(y), b, h.z_top(y)) for a, b, y in rz] + [sg.box(a, h.z_top(y) - .01, b, h.ridge) for a, b, y in rz])
    low = lambda c: min(eave(y) for a, b, y in rz if a <= c <= b)
    ring = sg.box(-h.tw, g, h.L + h.tw, 25).difference(Rf); v.poly(ring, "void", "edge")
    back = []
    for o in h.openings:
        if o.wall == side and o.z0 < 22:
            c = X(o.c); back.append(sg.box(c - o.w / 2, o.z0, c + o.w / 2, o.z1))
    for b_ in back: v.poly(b_.difference(Rf), "glass", "glass")
    for o in h.openings:
        if o.wall == side and o.z0 < 12:
            c = X(o.c); n = 3 if o.w > 8 else 2
            for k in range(1, n): v.line([(c - o.w / 2 + k * o.w / n, o.z0), (c - o.w / 2 + k * o.w / n, min(o.z1, low(c)))], "glass", lw=.5)
            v.text(c, max(o.z0 + 3.2, 3.5), o.id, .1, bg=True)
    P = []
    for p in h.piers:
        if p[1] != side: continue
        a, b = sorted((X(p[2]), X(p[3]))); top = h.z_plank(-(abs(p[5] - p[4]) + h.tw)); P.append(sg.box(a, g, b, top))
    P = unary_union(P).difference(Rf); v.poly(P, "roof", "cut", lw=1.0); courses(v, P, -h.tw, h.L + h.tw, g, 25, 2, 3.0)
    v.poly(Rf, "roof", "cut"); courses(v, Rf, -5.5, 117.5, h.ridge - 14 * 1.915 * 2, h.ridge, h.p["roof"]["course"] * math.sin(h.pitch), 4.5)
    for a, b, y in rz: v.line([(a, h.z_top(y)), (b, h.z_top(y))], "edge", lw=1.2)
    v.rect(-5.5, h.ridge - .75, 117.5, h.ridge_top, "granite", "cut")
    v.line([(-12, g), (127, g)], "cut", lw=2.2)
    for z, t in ((0, "MAIN FLOOR 0'-0\""), (14, "SECOND FLOOR " + ftin(14)), (h.ridge_top, "TOP OF RIDGE " + ftin(h.ridge_top)), (g, "GRADE " + ftin(g)), (eave(-12.5), "EAVE DRIP EDGE " + ftin(eave(-12.5)))): v.level(119.2, z, t)
    if m > 0:
        v.note((56, 8), (83, 29.5), "Two-storey window: three 9'-0\" x 22'-0\" panels set between stone piers. See A-501", .1); v.dim((39.5, 2), (48.5, 2), -3.4, metric=False); v.dim((51.5, 2), (60.5, 2), -3.4, metric=False); v.dim((63.5, 2), (72.5, 2), -3.4, metric=False)
    else: v.note((56, 6), (70, 27), "D01 front entry in recess", .1)
    return v


def elev_gable(h, sh, side, at, s):
    m = 1 if side == "E" else -1; Y = (lambda y: y) if m > 0 else (lambda y: h.D - y); g = h.lv["grade"]
    v = View(sh, f"{'East' if m > 0 else 'West'} elevation", at, (84 * s, 72 * s), (-24, -6), s, '3/16" = 1\'-0"')
    he = HE(h); E = lambda ye, n, q, so=True: (lambda t: (Y(t[0]), t[1]))(h.edge(ye, n, q, so)); far = [E(he, 0, 0), E(he, h.LEG, 0), E(he, h.LEG, 12), E(he, 0, 12)]
    hp = [p for p in h.piers if p[1] == "S" and p[0] in h.cross_lines][0]
    dh = h.p["pier"]["hall_depth"]; v.poly([(Y(-h.tw - 7), g), (Y(-h.tw - 7), h.z_plank(-h.tw - 7)), (Y(-h.tw - dh), h.z_plank(-h.tw - dh)), (Y(-h.tw - dh), g)], "grey", "light")
    v.poly(far, "roof", "light")
    ys = [-h.tw - 7, h.D + h.tw + 7]
    W = sg.Polygon([(Y(ys[0]), g), (Y(ys[0]), h.z_plank(ys[0])), (Y(18), h.z_plank(18)), (Y(ys[1]), h.z_plank(ys[1])), (Y(ys[1]), g)]); v.poly(W, "roof", "cut")
    courses(v, W, -20, 60, g, 58, 2, 4.5)
    e0, e1 = h.roof_zones[0][2], h.roof_zones[0][3]
    ed = sg.Polygon([E(e0, 0, 0), E(e0, h.LEG, 0), (Y(18), h.ridge - h.LEG / math.cos(h.pitch)), E(e1, h.LEG, 0, False), E(e1, 0, 0, False), (Y(18), h.ridge)]); v.poly(ed, "granite", "cut"); v.poly(saddle(h), "granite", "cut")
    v.line([(-24, g), (60, g)], "cut", lw=2.2)
    for z, t in ((0, "MAIN FLOOR 0'-0\""), (h.ridge_top, "TOP OF RIDGE " + ftin(h.ridge_top))): v.level(Y(18) + 24 if m > 0 else 42, z, t)
    v.dim((Y(ys[0]), 0), (Y(ys[1]), 0), -4.6); v.dim((50, g), (50, h.ridge_top), 55, "y") if m > 0 else v.dim((-14, g), (-14, h.ridge_top), -19, "y")
    v.text(18, 30, "NO OPENINGS IN GABLES:\nTHESE WALLS TAKE THE MOST RAIN", .1, bg=True)
    return v


def elevations(h, proj):
    a = Sheet("A-201", "South elevation", proj); elev_long(h, a, "S", (2.8, 5.0), S316)
    b = Sheet("A-202", "North elevation", proj); elev_long(h, b, "N", (2.8, 5.0), S316)
    c = Sheet("A-203", "East and west elevations", proj); elev_gable(h, c, "E", (.8, 5.0), S316); elev_gable(h, c, "W", (16.3, 5.0), S316)
    for s in (a, b): s.ptext(2.8, 4.1, "Outer faces are smooth, flush granite. Wall courses 24 in, roof courses 30 in on the slope, running bond. Darker areas are recesses behind the piers.", .12)
    c.ptext(1, 4.1, "Zoning: many Muskoka bylaws limit dwellings to about 35 ft. This ridge is " + ftin(h.ridge_top - h.lv["grade"]) + " above grade, so a variance or a lower scheme is likely to be needed. Confirm before anything else.", .12, wrap=170, bold=True)
    return [a, b, c]


# ------------------------------------------------------------ sections
def saddle(h):
    cs, sn = math.cos(h.pitch), math.sin(h.pitch); T, Lr = 11.25 / 12, 22 / 12; a = [(18 + q * cs + n * sn, h.ridge - q * sn + n * cs) for q, n in ((Lr, T), (Lr, .04))]
    return [(18, h.ridge_top)] + a + [(18, h.ridge + .05)] + [(36 - x, z) for x, z in reversed(a)]


def roof_section(h, v, line_g, ribs=True):
    """North-south cut through roof, walls and basement at a rib line (or between ribs)."""
    hall = line_g in h.hall_lines; dS = h.pier_depth("S", line_g); dN = 7.0; g = h.lv["grade"]; rk = h.lv["rock"]
    r = h.p["roof"]; cs = math.cos(h.pitch); pl = r["plank_in"] / 12 / cs; cav = r["cavity_in"] / 12 / cs
    eS, eN = -h.tw - dS - 2, h.D + h.tw + dN + 2
    z = h.z_plank
    if ribs:
        n = 48; rib = [(i * h.D / n, h.rib_intrados(i * h.D / n)) for i in range(n + 1)] + [(h.D, z(h.D)), (18, z(18)), (0, z(0))]
        v.poly(rib, "sandstone", "cut", lw=1.1)
    B = h.lv["basement"]; bt = B - 2
    so = [o for o in h.openings if o.wall == "S" and abs(o.c - line_g) < 4.6] if not ribs else []
    for side, d in (("S", dS), ("N", dN)):
        Y = (lambda y: y) if side == "S" else (lambda y: h.D - y); zt = lambda y: z(y)
        wall = [(Y(0), bt), (Y(0), z(0)), (Y(-h.ts), zt(-h.ts)), (Y(-h.ts), bt)]; gr = [(Y(-h.ts), B - .5), (Y(-h.ts), zt(-h.ts)), (Y(-h.tw), zt(-h.tw)), (Y(-h.tw), B - .5)]
        v.poly(wall, "sandstone", "cut"); v.poly(gr, "granite", "cut")
        v.poly([(Y(-h.tw), rk), (Y(-h.tw), zt(-h.tw)), (Y(-h.tw - d), zt(-h.tw - d)), (Y(-h.tw - d), rk)], "granite", "cut") if ribs else None
        v.poly([(Y(.5), bt), (Y(.5), bt - 2), (Y(-h.tw - 1), bt - 2), (Y(-h.tw - 1), bt)], "granite", "cut")
        if ribs: v.rect(Y(-h.tw + .0), rk, Y(-h.tw - d - 1), rk - 1.0, "granite", "cut")
        v.rect(Y(-1.65), -2.2, Y(-.85), h.p["steel_tie_z"], "steel", "steel", lw=.4) if ribs else None
        v.rect(Y(-1.65), B, Y(-.85), -2.2, "steel", "steel", lw=.4) if ribs else None
    # roof layers
    sn = math.sin(h.pitch); T, Lr = 11.25 / 12, 22 / 12; left = sg.box(-60, -40, 18, 90); right = sg.box(18, -40, 96, 90)
    for ye, sd, half in ((eS, 1, left), (h.D - eN, -1, right)):              # layers square to the slope; granite leg covers the plank end
        zt = h.z_top(ye); W = lambda n, q: ((ye + q * cs + n * sn) if sd > 0 else h.D - (ye + q * cs + n * sn), zt + q * sn - n * cs)
        for n0, n1, q0, mat in ((19 / 12, 33 / 12, .6, "sandstone"), (0, 1.5, 0, "granite")): v.poly(sg.Polygon([W(n0, q0), W(n1, q0), W(n1, 80), W(n0, 80)]).intersection(half), mat, "cut", lw=1.0)
        v.poly([W(1.5, 0), W(33.5 / 12, 0), W(33.5 / 12, .53), W(1.5, .53)], "granite", "cut", lw=1.0)
    v.poly(saddle(h), "granite", "cut")
    if ribs:
        tz = h.p["steel_tie_z"]; v.rect(-1.2, tz - .1, 37.2, tz + .1, "steel", "steel", lw=.4)
        for a, b in ((-1.25, 18), (37.25, 18)):
            v.line([(a, z(a if a < 18 else a) - .9), (b, z(18) - .9)], "steel", lw=2.4)
    # floors
    for lv, mat in (("main", "granite"), ("second", "wood"), ("attic", "wood")):
        zf = h.lv[lv]; bm = {"main": "B2", "second": "B1", "attic": "T1"}[lv]; dep = h.p["steel_sections"][bm]["d"] / 304.8
        y0 = 26 if (lv == "second" and hall) else 0
        v.rect(y0, zf - .17, 36, zf, mat, "edge")
        if ribs or True: v.rect(y0 if y0 else -1.2, zf - .17 - dep, 37.2, zf - .17, "steel", "steel", lw=.4)
        if lv != "main": v.rect(y0 + (.7 if not y0 else 0), zf - 2.05, 35.3, zf - 2.0, "white", "light")
    if hall: v.rect(.7, 24, 26, 24.05, "white", "edge"); v.line([(26, 24), (26, 26)], "edge"); v.rect(26, 12, 26.15, 17.5, "wood", "edge", lw=.8)
    v.rect(0, B - .35, 36, B, "granite", "edge"); v.rect(0, B - 1.2, 36, B - .35, "gravel", "light")
    for y in (0, 36 - .7): v.rect(y, B, y + .7, 28, "wood", "light")
    # ground
    gx0, gx1 = v.x0, v.x0 + v.size[0] / v.s
    for a, b in ((gx0, -h.tw), (h.D + h.tw, gx1)):
        v.poly(sg.box(a, B - 8, b, rk).difference(sg.box(-h.tw - 1, B - 4, h.D + h.tw + 1, B - 2)), "rock", "light", z=1); v.line([(a, g), (b, g)], "cut", lw=2); v.rect(a, rk, b, g, "gravel", "light", z=1)
    v.rect(gx0, B - 8, gx1, B - 4, "rock", "light", z=1); v.rect(.5, B - 4, 35.5, B - 1.2, "rock", "light", z=1)


def sections(h, proj):
    out = []
    a = Sheet("A-301", "Section through great hall", proj); s = S14
    v = View(a, "Section A, north-south through great hall at grid 6 (looking west)", (1.6, 1.5), (90 * s, 84 * s), (-27, -21), s, '1/4" = 1\'-0"'); roof_section(h, v, 50)
    v.rect(h.glass["y"] - .1, .5, h.glass["y"] + .1, 22.5, "glass", "glass")
    for z, t in ((-14, "BASEMENT " + ftin(-14)), (0, "MAIN 0'-0\""), (14, "SECOND " + ftin(14)), (28, "ATTIC " + ftin(28)), (h.ridge, "RIDGE " + ftin(h.ridge)), (h.lv["grade"], "GRADE " + ftin(h.lv["grade"]))): v.level(50.5, z, t)
    v.dim((10, 0), (10, 24), 10, "y"); v.dim((31, 0), (31, 12), 31, "y"); v.dim((31, 14), (31, 26), 31, "y"); v.dim((10, -14), (10, -2), 10, "y")
    v.text(14, 8, "GREAT HALL", .16, bold=True, bg=True); v.text(29, 22.5, "BALCONY\nHALLWAY", .11, bold=True, bg=True); v.text(28.4, 5, "ENTRY", .12, bold=True, bg=True); v.text(20, -8, "LOBBY", .12, bold=True, bg=True); v.text(18, 31, "ATTIC (UNHEATED, VENTED)", .1, bg=True)
    v.note((.2, 15), (-24, 33), "Window at inner sandstone face", .1); v.note((-9, 8), (-25.5, 24), "Stone porch pier, solid granite", .1); v.note((8, h.rib_intrados(8) + 2), (-24, 46), "Twin-leaf sandstone rib. Stands without the steel", .1)
    v.note((9, h.z_plank(9) - .9), (-24, 50), "Duplex steel rafter in slot between rib leaves", .1); v.note((4, h.z_top(4) - .8), (-24, 54), "18 in lapped granite over 1 in drained cavity", .1); v.note((18, 34.5), (24, 63), "Steel rafter tie, 2 bars", .1)
    zn = h.z_top(HE(h)); v.line([(HE(h), zn), (HE(h) + zn - h.lv["grade"], h.lv["grade"])], "water", ls="--"); v.text(-11.5, 4.5, "45 deg rain", .09, rot=-45, color="#1668c7", bg=True)
    a.ptext(24.6, 22.6, "SECTION NOTES", .14, bold=True)
    a.ptext(24.6, 22.25, "\n".join(["1. Gravity load path in service: granite, sandstone planks, steel rafters, steel columns, rock.", "2. Rafter shoes stand 10 mm proud of the stone rib. If the steel is ever lost, planks settle 10 mm onto the ribs, which then work as pointed arches. Piers resist their thrust.",
        "3. Rain falling at 45 degrees past the porch drip edge reaches the floor before it reaches the glass. Stronger wind-driven rain can wet the bottom of the glass. See the calculation report, section on rain reach.",
        "4. Steel floor beams would be lost with the steel. The roof and walls do not rely on them."]), .11, wrap=62); out.append(a)
    b = Sheet("A-302", "Section through wing", proj)
    v = View(b, "Section B, north-south through wing at grid 4 (looking west)", (1.6, 1.5), (90 * s, 84 * s), (-27, -21), s, '1/4" = 1\'-0"'); roof_section(h, v, 27)
    v.rect(24.6, 14, 25.1, 26, "grey", "edge"); v.rect(30.4, 14, 30.9, 26, "grey", "edge"); v.rect(24.6, 0, 25.1, 12, "grey", "edge"); v.rect(30.4, 0, 30.9, 12, "grey", "edge"); v.rect(24.6, -14, 25.1, -2, "grey", "edge")
    for z, t in ((-14, "BASEMENT " + ftin(-14)), (0, "MAIN 0'-0\""), (14, "SECOND " + ftin(14)), (28, "ATTIC " + ftin(28)), (h.ridge, "RIDGE " + ftin(h.ridge))): v.level(50.5, z, t)
    for z in (-14, 0, 14): v.dim((4, z), (4, z + 12), 4, "y")
    for y, z, t in ((13, 20, "BEDROOM 2"), (13, 6, "LIBRARY / OFFICE"), (13, -8, "MOVIE THEATER"), (33.1, 20, "CORR."), (33.1, 6, "CORR."), (27.7, 20, "CLOSET")): v.text(y, z, t, .11, bold=True, bg=True)
    v.dim((0, 37), (36, 37), 37.2); v.dim((-10.5, -5.5), (-3.5, -5.5), -6.6); v.dim((-3.5, -19), (0, -19), -20.2, metric=False)
    for x0, hh in ((8, 0), (14, 0)): pass
    b.ptext(24.6, 22.6, "SECTION NOTES", .14, bold=True); b.ptext(24.6, 22.25, "\n".join(["1. Section is cut at a pier line, so windows are beyond the cut.", "2. Outside wall, outside in: 12 in granite, drained joint, 30 in sandstone, 2 in vented air gap, 6 in insulated framing, drywall.",
        "3. Keep vapour-open insulation (mineral wool) and the 2 in gap so stone can dry. Energy model and dew-point study by others.", "4. Ledge between pier footing and basement cut must be sound, unfractured rock. Geotechnical engineer to confirm."]), .11, wrap=62); out.append(b)
    c = Sheet("A-303", "Longitudinal section", proj); s = S316
    v = View(c, "Section C, east-west through great hall at y = 13 ft (looking north)", (2.6, 4.2), (139 * s, 88 * s), (-12, -20), s, '3/16" = 1\'-0"'); yc = 13; zp = h.z_plank(yc); cs = math.cos(h.pitch); pl = 14 / 12 / cs
    B = h.lv["basement"]
    v.rect(-12, -20, 127, -16, "rock", "light", z=1); v.rect(-12, -20, -4.5, h.lv["rock"], "rock", "light", z=1); v.rect(116.5, -20, 127, h.lv["rock"], "rock", "light", z=1)
    for x0, x1 in ((-2.5, 0), (112, 114.5), (36, 38), (74, 76)):
        w = sg.box(x0, B - 2, x1, zp)
        if x0 == 74: w = w.difference(sg.box(73, 0, 77, 11.5))
        v.poly(w, "sandstone", "cut"); v.rect(x0 - 1, B - 4, x1 + 1, B - 2, "granite", "cut")
    for x0, x1 in ((-3.5, -2.5), (114.5, 115.5)): v.rect(x0, B - .5, x1, zp, "granite", "cut")
    v.rect(-5, zp, 117, zp + pl, "sandstone", "cut"); [v.rect(x, zp - .06, x + .44, zp + pl + .13, "granite", "cut") for x in (-5.5, 117.06)]; v.rect(-5.5, zp + pl + .13, 117.5, zp + h.roof_dz, "granite", "cut")
    for g in h.frames: v.rect(g - 1.5, h.rib_intrados(yc), g + 1.5, zp, "sandstone", "cut"); v.rect(g - .4, h.rib_intrados(yc) + .5, g + .4, zp, "steel", "steel", lw=.3)
    for x0, x1, hall in ((0, 36, 0), (38, 74, 1), (76, 112, 0)):
        for lv in ("main", "second", "attic"):
            if hall and lv == "second": continue
            z = h.lv[lv]; v.rect(x0, z - .17, x1, z, "granite" if lv == "main" else "wood", "edge"); bm = {"main": "B2", "second": "B1", "attic": "T1"}[lv]; st = h.p["steel_sections"][bm]
            for g in h.frames:
                if x0 < g < x1:
                    d, b_ = st["d"] / 304.8, st["b"] / 304.8
                    v.rect(g - b_ / 2, z - .25, g + b_ / 2, z - .17, "steel", "steel", lw=.4); v.rect(g - b_ / 2, z - .17 - d, g + b_ / 2, z - .09 - d, "steel", "steel", lw=.4); v.rect(g - .04, z - d, g + .04, z - .25, "steel", "steel", lw=.4)
            if lv != "main" and not hall: v.line([(x0, z - 2), (x1, z - 2)], "edge")
        v.rect(x0, B - .35, x1, B, "granite", "edge")
    v.line([(38, 24), (74, 24)], "edge"); v.line([(38, -2), (56, -2)], "light"); v.line([(0, -2), (36, -2)], "light")
    for x0, x1 in ((17.75, 18.25), (93.75, 94.25)): v.rect(x0, 14, x1, 26, "grey", "edge")
    v.rect(17.75, 0, 18.25, 12, "grey", "edge"); v.rect(55.75, -14, 56.25, -2, "grey", "edge")
    v.rect(42.9, 12, 73.3, 14, "wood", "edge"); v.rect(42.9, 14, 73.3, 17.5, "none", "light")
    for k in range(60): v.line([(43 + k * .5, 14), (43 + k * .5, 17.5)], "light", lw=.2)
    for x, z, t in ((9, 20, "PRIMARY BEDROOM"), (27, 20, "BEDROOM 2"), (85, 20, "BEDROOM 3"), (103, 20, "BEDROOM 4"), (9, 6, "DEN"), (27, 6, "LIBRARY"), (58, 8, "GREAT HALL"), (85, 6, "DINING"), (103, 6, "KITCHEN"), (18, -8, "MOVIE THEATER"), (48, -8, "LOBBY"), (65, -8, "UNFINISHED"), (94, -8, "MECHANICAL / UNFINISHED"), (58, 20, "BALCONY BEYOND")): v.text(x, z, t, .105, bold=True, bg=True)
    v.line([(-12, -1.5), (-3.5, -1.5)], "cut", lw=2); v.line([(115.5, -1.5), (127, -1.5)], "cut", lw=2); grid_lines(h, v, -18, 62, 64.5); v.dim((56, 0), (56, 24), 52, "y"); v.dim((30, 14), (30, 26), 33, "y"); v.chain([0, 36, 38, 74, 76, 112], 59.5, zp + 4, h=.075)
    c.ptext(2.6, 3.2, "The two cross walls and two gables are full-height stone from rock to roof. They brace the house north-south and carry the roof planks directly.", .12); out.append(c)
    return out
