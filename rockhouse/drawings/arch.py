"""Plans, elevations and building sections. Every size comes from the model (rockhouse.model.House)."""
import math
import shapely.geometry as sg
import shapely.affinity as sa
from shapely.ops import unary_union
from .engine import Sheet, View, ftin, LAYERS
from . import kitdraw as KD
from . import heater as HD

S18, S316, S14, S38, S12 = 1 / 8, 3 / 16, 1 / 4, 3 / 8, 1 / 2
LEVELS = ("basement", "main", "second", "attic")
LV = {"basement": "Basement", "main": "Main floor", "second": "Second floor", "attic": "Attic"}
box = lambda a: sg.box(*a)
PW, PS = (-6.2, -22.0), (125.3, 86.0)          # plan window (model ft) and size (model ft) at 1/4" = 1'-0"


def HE(h): return h.roof_zones[1][2]                              # great hall south eave


def zones(h):
    """x positions: west wing (0, W), cross walls (W, a) and (b, b2), hall (a, b), east wing (b2, L)."""
    W = h.p["plan"]["wing"]; a, b = h.hall_x; return W, a, b, b + h.p["plan"]["cross_wall"]


def frame_posts(h, level):
    """Mid-depth C1 posts standing on this level: wing frames on the main and second floors, every frame in the basement."""
    a, b = h.hall_x
    if level == "basement": return [g for g in h.frames if not HD.HT.under_ring(g, h.D / 2)]       # none under the heater's pit: the hall beams stop on its ring beam
    if level in ("main", "second"): return [g for g in h.frames if not a < g < b]
    return []


def gallery(h):
    """The H over the great hall: (hx0, hx1, gallery width, bridge y0, bridge y1, tip y)."""
    br = next(r for r in h.rooms if r.name == "Bridge").rects[0]; gw = next(r for r in h.rooms if r.name == "Gallery west").rects[0]
    return gw[0], next(r for r in h.rooms if r.name == "Gallery east").rects[0][2], gw[2] - gw[0], br[1], br[3], gw[3]


def guard_edges(h, level="second"):
    """Open floor edges with glass guards (plan polylines), as in scene.interior: House.floor_guards."""
    return h.floor_guards.get(level, [])


def spirals(h, level=None): return [s for s in h.stairs if s.get("style") == "fins" and (level is None or level in s["levels"])]


def wells(h, level):
    """Floor openings of the spiral stairs on a level (not their bottom level)."""
    return [sg.Point(s["c"]).buffer(s["well"], 64) for s in spirals(h, level) if s["levels"][0] != level]


def open_to_below(h):
    hx0, hx1, g, by0, by1, tip = gallery(h); f = h.fin
    L = HD.HT.LANDING; disc = lambda r: sg.Point(HD.HT.C).buffer(r, 96); land = disc(L["r"]).intersection(sg.box(0, 0, h.L, by0))       # the heater's round landing; its oculus is open
    WL = [sg.box(*l["rect"]) for l in h.window_landings]                                                                                  # the window landings at the south ends of the legs
    return sg.box(hx0, f, hx1, h.D - f).difference(unary_union([sg.box(hx0, f, hx0 + g, tip), sg.box(hx1 - g, f, hx1, tip), sg.box(hx0 + g, by0, hx1 - g, by1), land] + WL + wells(h, "second"))).union(disc(L["well"]))


def wall_opening_rect(h, o, pad=0.02):
    c, w = o.c, o.w
    if o.wall == "S": return sg.box(c - w / 2, -h.tw - pad, c + w / 2, pad)
    if o.wall == "N": return sg.box(c - w / 2, h.D - pad, c + w / 2, h.D + h.tw + pad)
    if o.wall == "W": return sg.box(-h.tw - pad, c - w / 2, pad, c + w / 2)
    if o.wall == "E": return sg.box(h.L - pad, c - w / 2, h.L + h.tw + pad, c + w / 2)
    W, a, b, b2 = zones(h); x0 = W if o.wall == "CW" else b
    return sg.box(x0 - pad, c - w / 2, x0 + h.p["plan"]["cross_wall"] + pad, c + w / 2)


def pier_poly(h, p, zc=None):
    """Plan of a pier, cut at height zc (the top follows the roof underside, so the outer end of a deep pier is below a high cut)."""
    y0, y1 = sorted((p[4], p[5]))
    if zc is not None:
        reach = (zc - h.p["roof"]["plank_z0"]) / h.tan                     # z_plank(y) > zc for y > reach (south), mirrored north
        if p[1] == "S": y0 = max(y0, reach)
        else: y1 = min(y1, h.D - reach)
        if y1 - y0 < .05: return sg.Polygon()
    return sg.box(p[2], y0, p[3], y1)


def stone_polys(h, zc, ins=False):
    """Sandstone and granite cut at zc; ins: also the cellular glass between them (concept A), which runs on behind the piers' backs."""
    ss = unary_union([sg.box(*w[2:]) for w in h.stone_walls if w[1] == "sandstone"])
    gl = unary_union([sg.box(*w[2:]) for w in h.stone_walls if w[1] == "insulation"])
    gr = unary_union([sg.box(*w[2:]) for w in h.stone_walls if w[1] == "granite"]).difference(gl)
    if zc > h.lv["rock"]:
        pb = h.pier_back; PB = [sg.box(p[2], -pb, p[3], p[4]) if p[1] == "S" else sg.box(p[2], p[4], p[3], h.D + pb) for p in h.piers]       # the pier's back, in front of the glass
        gr = gr.union(unary_union([pier_poly(h, p, zc) for p in h.piers] + PB)); gl = gl.difference(unary_union(PB))
    cut = unary_union([wall_opening_rect(h, o) for o in h.openings if o.z0 < zc < o.z1] or [sg.Polygon()])
    ss, gr = ss.difference(cut), gr.difference(cut).difference(ss)
    return (ss, gr, gl.difference(cut)) if ins else (ss, gr)


def grid_lines(h, v, y0, y1, ybub):
    for i, g in enumerate(h.grid):
        v.line([(g, y0), (g, y1)], "center", lw=.35); v.bubble(g, ybub, str(i + 1))


def isec(v, x, y, d=.79, b=.69, along="y", z=None):
    """Plan of an I section (flanges across `along`)."""
    rs = ((-b / 2, -d / 2, b / 2, -d / 2 + .07), (-b / 2, d / 2 - .07, b / 2, d / 2), (-.03, -d / 2, .03, d / 2))
    for r in rs:
        if along == "y": v.rect(x + r[0], y + r[1], x + r[2], y + r[3], "steel", "steel", lw=.3)
        else: v.rect(x + r[1], y + r[0], x + r[3], y + r[2], "steel", "steel", lw=.3)


def draw_walls(h, v, level, zc):
    ss, gr, gl = stone_polys(h, zc, ins=True)
    v.poly(gr, "granite", "cut", lw=1.0); v.poly(ss, "sandstone", "cut"); v.poly(gl, "insul", "edge", lw=.4)
    f = h.fin; W, a, b, b2 = zones(h)
    unf = next((r.rects[0] for r in h.rooms if r.level == level and r.finish != "finished" and a <= r.rects[0][0] < b), None)
    for r in ((0, 0, W, h.D), (a, 0, b, h.D), (b2, 0, h.L, h.D)):
        if level == "basement" and r[0] >= b: continue
        if r[0] == a and level != "basement": continue                       # hall, entry, rec room: bare sandstone on every wall (owner, 2026-12-18; the glass is outside it)
        ring = box(r).difference(box((r[0] + f, r[1] + f, r[2] - f, r[3] - f)))
        ring = ring.difference(unary_union([wall_opening_rect(h, o, pad=1) for o in h.openings if o.z0 < zc < o.z1] or [sg.Polygon()]))
        if level == "basement" and r[0] == a and unf: ring = ring.difference(box((unf[0], -1, b + 1, h.D + 1)))
        v.poly(ring, "wood", "light")
    P = unary_union([sg.box(p.x0, p.y0, p.x1, p.y1) for p in h.partitions if p.level == level] or [sg.Polygon()])
    cuts = [sg.box(d.x - d.w / 2, d.y - .4, d.x + d.w / 2, d.y + .4) if d.axis == "x" else sg.box(d.x - .4, d.y - d.w / 2, d.x + .4, d.y + d.w / 2) for d in h.doors if d.level == level]
    v.poly(P.difference(unary_union(cuts)) if cuts else P, "grey", "edge")
    # C1 columns in their chases in the long walls, and the mid-depth posts
    for g in h.frames:
        for y, c0, c1 in ((-1.29, -2.05, .2), (h.D + 1.29, h.D - .2, h.D + 2.05)):     # chase as cut in pieces.Shell.steel
            v.rect(g - .46, c0, g + .46, c1, "white", "light"); isec(v, g, y)
    for g in frame_posts(h, level): isec(v, g, h.D / 2)
    if level == "attic":                                                    # the attic showers' built-in walls (model.attic_baths): stud piers and wet wall, granite lining
        for b in h.attic_baths:
            v.poly(unary_union([sg.box(q[0], q[1], q[3], q[4]) for q in b["backing"]]), "grey", "edge"); v.poly(unary_union([sg.box(q[0], q[1], q[3], q[4]) for q in b["lining"]]), "counter", "edge", lw=.4)
    if zc > h.p["rib"]["spring_z"]:                                         # rib haunches standing in the attic, cut
        lo, hi = 0.0, h.D / 2
        for _ in range(40): mid = (lo + hi) / 2; lo, hi = (mid, hi) if h.rib_intrados(mid) < zc else (lo, mid)
        for g in h.frames:
            for y0, y1 in ((0, lo), (h.D - lo, h.D)):
                v.poly(sg.box(g - 1.5, y0, g + 1.5, y1).difference(sg.box(g - 5 / 12, -1, g + 5 / 12, h.D + 1)), "sandstone", "cut", lw=1.0)
                v.rect(g - .35, y0, g + .35, y1, "steel", "steel", lw=.3)


def draw_doors(h, v, level):
    for d in h.doors:
        if d.level != level: continue
        if d.cased:                                                          # a cased opening: the head line, no leaf
            v.line([(d.x - d.w / 2, d.y), (d.x + d.w / 2, d.y)] if d.axis == "x" else [(d.x, d.y - d.w / 2), (d.x, d.y + d.w / 2)], "hidden"); continue
        if d.axis == "x":
            hx = d.x - d.w / 2; s = -1 if d.y < h.D / 2 else 1
            v.line([(hx, d.y), (hx, d.y + s * d.w)], "edge"); v.arc((hx, d.y), d.w, 0, 90 * s)
        else:
            hy = d.y - d.w / 2; s = -1 if d.x < h.L / 2 else 1
            v.line([(d.x, hy), (d.x + s * d.w, hy)], "edge"); v.arc((d.x, hy), d.w, 90, 90 + (90 if s < 0 else -90))


def draw_openings(h, v, zc, tags=True):
    W, a, b, b2 = zones(h)
    for o in h.openings:
        if not o.z0 < zc < o.z1: continue
        if o.wall in "SN":
            s = 1 if o.wall == "S" else -1; y = (0 if o.wall == "S" else h.D) - s * h.win_d               # frames in the plane of the cellular glass
            if o.kind == "bigwindow":
                yg = h.glass["y"]; v.rect(o.c - o.w / 2, yg - .16, o.c + o.w / 2, yg + .18, "glass", "glass")
                for x in (o.c - o.w / 2 + .1, o.c - o.w / 6, o.c + o.w / 6, o.c + o.w / 2 - .1): v.rect(x - .1, yg - .2, x + .1, yg + .2, "steel", "steel", lw=.4)
            elif o.kind == "door":
                dw = 3.0; c = o.c
                v.rect(o.c - o.w / 2, y - .1, o.c + o.w / 2, y + .1, "glass", "glass")
                for hx, a_ in (((c - dw, 1), (c + dw, -1)) if o.w > 8 else ((c - o.w / 2 + .25, 1),)):
                    v.line([(hx, y), (hx, y + s * dw)], "edge"); v.arc((hx, y), dw, 0 if a_ > 0 else 180, (s * 90) if a_ > 0 else 180 - s * 90)
            else: v.rect(o.c - o.w / 2, y - .175, o.c + o.w / 2, y + .175, "glass", "glass")
            if tags: v.text(o.c, y + s * h.win_d - s * (h.tw + 1.6), o.id, .1, color="#1f4e79", bg=True)
        elif o.wall == "W" and o.kind == "door":                             # the mudroom door: one leaf between sidelights, opening in
            xg = -h.win_d; v.rect(xg - .1, o.c - o.w / 2, xg + .1, o.c + o.w / 2, "glass", "glass"); v.line([(xg, o.c - 1.5), (xg + 3, o.c - 1.5)], "edge"); v.arc((xg, o.c - 1.5), 3.0, 0, 90)
            if tags: v.text(-h.tw - 1.6, o.c, o.id, .1, rot=90, color="#1f4e79", bg=True)
        elif o.wall in "WE" and o.kind == "door":                            # the areaway door (D22): an insulated pair, opening out onto the landing
            x = 0 if o.wall == "W" else h.L; s = 1 if o.wall == "W" else -1; xg = x - s * h.win_d; dw = o.w / 2
            v.rect(xg - .1, o.c - o.w / 2, xg + .1, o.c + o.w / 2, "steel", "steel", lw=.4)
            for hy, a_ in ((o.c - o.w / 2, 1), (o.c + o.w / 2, -1)):
                v.line([(xg, hy), (xg - s * dw, hy)], "edge"); v.arc((xg, hy), dw, 0 if s < 0 else 180, (90 * a_) if s < 0 else 180 - 90 * a_)
            if tags: v.text(x - s * (h.tw + 1.6), o.c, o.id, .1, rot=90, color="#1f4e79", bg=True)
        elif o.wall in "WE":
            x = 0 if o.wall == "W" else h.L; s = 1 if o.wall == "W" else -1; xg = x - s * h.win_d
            v.rect(xg - .175, o.c - o.w / 2, xg + .175, o.c + o.w / 2, "glass", "glass")
            if tags: v.text(x - s * (h.tw + 1.6), o.c, o.id, .1, rot=90, color="#1f4e79", bg=True)
        elif o.kind == "arch":
            x0 = b
            for x in (x0, b2): v.line([(x, o.c - o.w / 2), (x, o.c + o.w / 2)], "hidden")
            if tags: v.text((x0 + b2) / 2, o.c, f"{o.id}  STONE ARCH {ftin(o.w)} CLEAR", .08, rot=90, bg=True)
        else:
            x = a if o.wall == "CW" else b; s = 1 if o.wall == "CW" else -1
            hy = o.c - o.w / 2; v.line([(x, hy), (x + s * o.w, hy)], "edge"); v.arc((x, hy), o.w, 90, 0 if s > 0 else 180)
            if tags: v.text(x - s * 1, o.c, o.id, .065, rot=90, color="#1f4e79")


# ------------------------------------------------------------ stairs
def sector(c, r0, r1, a, b, n=None):
    n = n or max(3, int(abs(b - a) / 3) + 2); t = [a + (b - a) * i / (n - 1) for i in range(n)]
    P = [(c[0] + r1 * math.cos(math.radians(q)), c[1] + r1 * math.sin(math.radians(q))) for q in t]
    P += [(c[0] + r0 * math.cos(math.radians(q)), c[1] + r0 * math.sin(math.radians(q))) for q in reversed(t)]
    return sg.Polygon(P)


def stair_treads(s):
    """[(plan polygon, top z, mid point, nosing segment)] for every tread, bottom first (as built in scene.stair). Spirals: every fin, the top one included."""
    n, rise, z0 = s["n"], s["rise"], s["z0"]; out = []
    if s.get("style") == "fins":
        from ..model import spiral_fins
        c = s["c"]; r0 = s["post"]; rm = (s["post"] + s["r"]) / 2
        for F in spiral_fins(s):
            a, b = F["a0"], F["a1"] + math.copysign(s["lap"], F["a1"] - F["a0"]); r1 = s["r"] if F["kind"] == "tread" else s["well"] - .09; m = math.radians(F["am"]); q = math.radians(a)
            nos = ((c[0] + r0 * math.cos(q), c[1] + r0 * math.sin(q)), (c[0] + r1 * math.cos(q), c[1] + r1 * math.sin(q)))
            out.append((sector(c, r0, r1, min(a, b), max(a, b)), F["z"], (c[0] + rm * math.cos(m), c[1] + rm * math.sin(m)), nos))
    else:
        x0, y0, x1, y1 = s["rect"]; run = s["run"]; d = s["down"]; ax = d[1] == "y"; lo, hi = (y0, y1) if ax else (x0, x1)
        bottom = hi if d[0] == "+" else lo; sg_ = -1 if d[0] == "+" else 1
        for i in range(n - 1):
            u0, u1 = bottom + sg_ * i * run, bottom + sg_ * (i + 1) * run; um = (u0 + u1) / 2
            poly = sg.box(x0, min(u0, u1), x1, max(u0, u1)) if ax else sg.box(min(u0, u1), y0, max(u0, u1), y1)
            mid = ((x0 + x1) / 2, um) if ax else (um, (y0 + y1) / 2); nos = ((x0, u0), (x1, u0)) if ax else ((u0, y0), (u0, y1))
            out.append((poly, z0 + (i + 1) * rise, mid, nos))
    return out


def arrow(v, pts, h=.6):
    v.line(pts, "dim", lw=.9); (x0, y0), (x1, y1) = pts[-2], pts[-1]; a = math.atan2(y1 - y0, x1 - x0)
    v.line([(x1 - h * math.cos(a - .4), y1 - h * math.sin(a - .4)), (x1, y1), (x1 - h * math.cos(a + .4), y1 - h * math.sin(a + .4))], "dim", lw=.9)
    v.circle(pts[0], .18, "dim", "white")


def stair_polys(h, level):
    return [t[0] for s in h.stairs if level in s["levels"] for t in stair_treads(s)]


def rod_angles(s):
    """Plan angles (deg) of the hanger rods: one on each fin joint line, through the lapped corners."""
    t = 1 if s["turn"] == "ccw" else -1; th = 360 / s["per_turn"]; return [s["a1st"] + t * ((j + .5) * th + s["lap"] / 2) for j in range(s["per_turn"])]


def draw_spiral(h, v, s, level, labels=True, rods=True):
    """Plan of a fins spiral at a level: the fin you see in each of the turn's slots (the highest under the 4 ft cut, else the lowest above it, dashed),
    newel, rods, glass helix, the well at upper levels, break line, UP / DN arrows along the walking line."""
    zl = h.lv[level]; zc = zl + 4.0; T = stair_treads(s); pt = s["per_turn"]; c = s["c"]; i0 = s["levels"].index(level); kf = i0 * s["per_storey"] - 1   # index of the fin flush with this floor
    if i0: v.circle(c, s["well"], "edge")
    v.circle(c, s["glass_r"], "glass")
    shown = []
    for j in range(pt):
        slot = [i for i in range(len(T)) if i % pt == j]; below = [i for i in slot if T[i][1] <= zc + 1e-6]
        if below: shown.append((max(below), True))
        else: shown.append((min(slot), False))
    for i, solid in sorted(shown, key=lambda q: T[q[0]][1]): v.poly(T[i][0], "white" if solid else "none", "light" if solid else "hidden", z=2.6)
    top = max(i for i, sd in shown if sd) if any(sd for _, sd in shown) else None
    if top is not None and top + 1 < len(T):                               # break line on the first fin above the cut
        (p0, p1) = T[top + 1][3]; v.line([p0, ((p0[0] + p1[0]) / 2 + .25, (p0[1] + p1[1]) / 2 - .25), ((p0[0] + p1[0]) / 2 - .25, (p0[1] + p1[1]) / 2 + .25), p1], "cut", lw=1.0)
    if rods:
        for a in rod_angles(s):
            a = math.radians(a); v.circle((c[0] + s["rod_r"] * math.cos(a), c[1] + s["rod_r"] * math.sin(a)), .08, "steel", "steel")
    v.circle(c, s["post"], "edge", "steel")
    st0 = [(c[0] + (s["post"] + s["r"]) / 2 * math.cos(math.radians(s["exits"]["basement"])), c[1] + (s["post"] + s["r"]) / 2 * math.sin(math.radians(s["exits"]["basement"])))] if kf < 0 else [T[kf][2]]
    if i0 < len(s["levels"]) - 1:
        path = st0 + [T[k][2] for k in range(kf + 1, min(kf + 5, len(T)))]; arrow(v, path); e = path[-1]
        v.text(e[0], e[1], f"UP {s['per_storey']}R", .075, bold=True, bg=True, color="#1f4e79")
    if i0:
        path = st0 + [T[k][2] for k in range(kf - 1, max(kf - 5, -1), -1)]; arrow(v, path); e = path[-1]
        v.text(e[0], e[1], f"DN {s['per_storey']}R", .075, bold=True, bg=True, color="#1f4e79")
    if labels: v.text(c[0], c[1] + s["well"] + .9, "SPIRAL STAIR " + s["name"].split()[-1][0].upper(), .075, bold=True, bg=True, color="#1f4e79")


def draw_stairs(h, v, level, labels=True):
    zc = h.lv[level] + 4.0
    for s in h.stairs:
        if level not in s["levels"]: continue
        if s.get("style") == "fins": draw_spiral(h, v, s, level, labels); continue
        T = stair_treads(s); lower = level == s["levels"][0]; k = next((i for i, t in enumerate(T) if t[1] > zc), len(T)) if lower else len(T)
        if s["kind"] == "spiral":
            v.circle(s["c"], s["r"], "light", "white")
        for i, (poly, zt, mid, nos) in enumerate(T):
            if i < k: v.poly(poly, "white", "light", z=2.6)
            else: v.poly(poly, "none", "hidden", z=2.6)
        if s["kind"] == "spiral": v.circle(s["c"], s["post"], "edge", "steel")
        if s["kind"] == "straight":                                         # stringers
            x0, y0, x1, y1 = s["rect"]; ax = s["down"][1] == "y"
            for e in ((((x0, y0), (x0, y1)), ((x1, y0), (x1, y1))) if ax else (((x0, y0), (x1, y0)), ((x0, y1), (x1, y1)))): v.line(list(e), "edge")
        if lower and k < len(T):                                            # break line across the first tread above the cut
            (p0, p1), (q0, q1) = T[k][3], T[min(k + 1, len(T) - 1)][3]; m0 = ((p0[0] + q1[0]) / 2, (p0[1] + q1[1]) / 2)
            v.line([p0, ((p0[0] * 2 + p1[0]) / 3, (p0[1] * 2 + p1[1]) / 3), ((p0[0] + 2 * q1[0]) / 3 + (q1[0] - p1[0]) * .3, (p0[1] + 2 * q1[1]) / 3 + (q1[1] - p1[1]) * .3), q1], "cut", lw=1.0)
        path = [t[2] for t in T[:k]] if lower else [t[2] for t in reversed(T)][:(s.get("per_turn", 99) - 1)]
        if len(path) >= 2:
            arrow(v, path)
            v.text(path[0][0], path[0][1], ("UP " if lower else "DN ") + f"{s['n']}R", .08, bold=True, bg=True, color="#1f4e79")
        if labels and not any(r.name == s["name"] for r in h.rooms if r.level == level):
            m = T[len(T) // 2][2] if s["kind"] != "spiral" else (s["c"][0], s["c"][1] - s["r"] - 1.0)
            if s["kind"] == "straight":
                x0, y0, x1, y1 = s["rect"]; m = (x0 - 1.0, (y0 + y1) / 2)
                v.text(*m, s["name"].upper(), .075, rot=90, bg=True, color="#1f4e79")
            else: v.text(*m, s["name"].upper(), .075, bg=True, color="#1f4e79")
        if not lower:                                                       # floor opening at the upper level
            if s["kind"] == "spiral": v.circle(s["c"], s["r"] + .25, "edge")
            elif s["kind"] == "straight": x0, y0, x1, y1 = s["rect"]; v.rect(x0 - .05, y0 - .05, x1 + .05, y1 + .05, "none", "edge")


def draw_guards(h, v, E, layer="cut", lw=1.3):
    """Glass guards along plan polylines: the base shoe outline with the glass pane on its centre line (a plain line when hidden)."""
    for P in E:
        P = [tuple(p) for p in P]
        if layer == "hidden": v.line(P, layer, lw=lw); continue
        v.poly(sg.LineString(P).buffer(.09, cap_style=2, join_style=2), "glass", "edge", lw=.35); v.line(P, "glass", lw=lw * .8)


# ------------------------------------------------------------ fixtures and furniture
def draw_fixture(h, v, i):
    """Plan symbols for toilets, basins, baths and showers. The wall side is the edge nearest the room's wall."""
    R = [b for r in h.rooms if r.level == i.level for b in r.rects if b[0] - .01 <= i.x0 and b[1] - .01 <= i.y0 and b[2] + .01 >= i.x1 and b[3] + .01 >= i.y1]
    X0, Y0, X1, Y1 = R[0] if R else (i.x0 - 1, i.y0 - 1, i.x1 + 1, i.y1 + 1)
    w, d = i.x1 - i.x0, i.y1 - i.y0; cx, cy = (i.x0 + i.x1) / 2, (i.y0 + i.y1) / 2; oval = lambda x, y, a, b: v.poly(sa.scale(sg.Point(x, y).buffer(1, 24), a, b), "white", "furn", z=2.2)
    if "wc" in i.name:
        if w > d: s = 1 if i.x0 - X0 < X1 - i.x1 else -1; b = i.x0 if s > 0 else i.x1; v.rect(b, i.y0, b + s * .62, i.y1, "white", "furn", z=2.1); oval(b + s * 1.50, cy, .90, .60)
        else: s = 1 if i.y0 - Y0 < Y1 - i.y1 else -1; b = i.y0 if s > 0 else i.y1; v.rect(i.x0, b, i.x1, b + s * .62, "white", "furn", z=2.1); oval(cx, b + s * 1.50, .60, .90)
    else:
        v.rect(i.x0, i.y0, i.x1, i.y1, "none", "furn", z=1.8)
        if "vanity" in i.name:
            n = 2 if max(w, d) > 3.6 else 1
            for k in range(n):
                if w >= d: oval(i.x0 + (k + .5) * w / n, cy, min(.8, .4 * w / n), min(.55, d * .35))
                else: oval(cx, i.y0 + (k + .5) * d / n, min(.55, w * .35), min(.8, .4 * d / n))
        elif "tub" in i.name: v.poly(sg.box(i.x0 + .5, i.y0 + .6, i.x1 - .5, i.y1 - .6).buffer(.3), "white", "furn", z=2.1); v.circle((cx, cy), .1, "furn")
        elif "shower" in i.name and any(b["name"] == i.name for b in h.attic_baths):          # walk-in: linear drain at the back, one glass panel
            b = next(b for b in h.attic_baths if b["name"] == i.name); v.rect(*b["drain"], "steel", "furn", z=2.1); v.line([(b["glass"][0], b["glass"][2]), (b["glass"][1], b["glass"][2])], "glass", lw=1.6)
        elif "shower" in i.name: v.line([(i.x0, i.y0), (i.x1, i.y1)], "furn"); v.line([(i.x0, i.y1), (i.x1, i.y0)], "furn"); v.circle((cx, cy), .12, "furn")


def draw_items(h, v, level):
    for i in h.items:
        if i.level != level: continue
        if i.mat == "fixture": draw_fixture(h, v, i); continue
        up = "upper" in i.name or "hood" in i.name
        m = {"counter": "counter", "sink": "white", "glass": "glass", "screen": "void"}.get(i.mat, "none")
        v.rect(i.x0, i.y0, i.x1, i.y1, m, "hidden" if up else "furn", z=1.8 if not up else 2.5)
        if i.mat == "sink": v.circle(((i.x0 + i.x1) / 2, (i.y0 + i.y1) / 2), .12, "furn")
        if i.mat == "wine":                                                   # rack cells
            long_x = i.x1 - i.x0 > i.y1 - i.y0; a0, a1 = (i.x0, i.x1) if long_x else (i.y0, i.y1); q = a0 + 1.0
            while q < a1 - .2: v.line([(q, i.y0), (q, i.y1)] if long_x else [(i.x0, q), (i.x1, q)], "furn"); q += 1.0
        if "range" in i.name and not up:
            for a in range(2):
                for b in range(4): v.circle((i.x0 + .6 + a * 1.0, i.y0 + .65 + b * 1.23), .33, "furn")


def obstacles(h, level):
    """Footprints a room tag should not cover."""
    O = [sg.box(i.x0, i.y0, i.x1, i.y1) for i in h.items if i.level == level and i.mat not in ("rug",) and "upper" not in i.name and "hood" not in i.name]
    O += stair_polys(h, level) + [sg.Point(s["c"]).buffer(s["r"]) for s in h.stairs if s["kind"] == "spiral" and level in s["levels"]]
    for d in h.doors:
        if d.level == level: O.append(sg.Point(d.x, d.y).buffer(d.w))
    if level == "main": O.append(sg.Point(HD.HT.C).buffer(HD.HT.BASIN["ledge"][1] + .5))                                # the heater's pit
    if level == "basement": O.append(HD.HT.ring_plan(h.lv["basement"] + 4.0).buffer(.4).union(sg.box(*HD.HT.HEARTH_PIER).buffer(.3)))     # its round wall and hearth pier below
    return unary_union(O) if O else sg.Polygon()


def place_tag(rect, w, ht, obst, prefer=None):
    """Point near the middle of rect (or `prefer`) where a w x ht tag clears the obstacles."""
    x0, y0, x1, y1 = rect; cx, cy = prefer or ((x0 + x1) / 2, (y0 + y1) / 2); best = None
    for i in range(41):
        for j in range(41):
            x = x0 + w / 2 + .3 + (x1 - x0 - w - .6) * i / 40; y = y0 + ht / 2 + .3 + (y1 - y0 - ht - .6) * j / 40
            if x1 - x0 < w + .6: x = (x0 + x1) / 2
            if y1 - y0 < ht + .6: y = (y0 + y1) / 2
            b = sg.box(x - w / 2, y - ht / 2, x + w / 2, y + ht / 2); bad = b.intersection(obst).area
            k = (bad > 1e-6, bad, math.hypot(x - cx, y - cy))
            if best is None or k < best[0]: best = (k, (x, y))
    return best[1]


def room_tags(h, v, level, prefer=None):
    obst = obstacles(h, level); prefer = prefer or {}
    if level == "second": obst = obst.union(open_to_below(h))
    for r in h.rooms:
        if r.level != level: continue
        R = max(r.rects, key=lambda q: (q[2] - q[0]) * (q[3] - q[1])); rw, rh = R[2] - R[0], R[3] - R[1]
        small = min(rw, rh) < 6.2 or r.area < 90; ce = ftin(r.ceiling) + (" MIN" if level == "attic" else "")
        if small:
            t = f"{r.name.upper()}\n{r.id}  {r.area:.0f} SF"; hh = .072; rot = 90 if rw < 5 and rh > rw else 0
        else:
            t = f"{r.name.upper()}\n{r.id}   {r.area:.0f} SF   CLG {ce}"; hh = .11; rot = 0
        lines = t.split("\n"); w = max(len(l) for l in lines) * hh * .62 / v.s; ht = len(lines) * hh * 1.25 / v.s
        if rot: w, ht = ht, w
        x, y = place_tag(R, w, ht, obst, prefer.get(r.name))
        v.text(x, y, t, hh, bold=not small, bg=True, rot=rot)


# ------------------------------------------------------------ plans
def plan_view(h, sh, title, label='1/4" = 1\'-0"', at=(.55, 1.3)):
    return View(sh, title, at, (PS[0] * S14, PS[1] * S14), PW, S14, label)


def plan_dims(h, v, level):
    W, a, b, b2 = zones(h); t = h.tw; D = h.D
    grid_lines(h, v, -19.8, D + 11.2, D + 13.0)
    v.chain([-t, 0, W, a, b, b2, h.L, h.L + t], -18.7, -17.3, h=.095)
    v.dim((-t, -t), (h.L + t, -t), -21.0, h=.1)
    v.chain(h.grid, D + 10.7, D + 10.2, metric=False, h=.095)
    v.chain([-t, 0, D, D + t], -4.8, -t, "y", h=.085)
    v.dim((h.L + 1.0, -t), (h.L + 1.0, D + t), h.L + 4.6, "y", h=.09)
    hd, dp = h.p["pier"]["hall_depth"], h.p["pier"]["depth"]
    if level in ("main", "second"): v.chain([-t - hd, -t - dp, -t], h.L + 4.6, h.L + 1.0, "y", metric=False, h=.09); v.chain([D + t, D + t + dp], h.L + 4.6, h.L + 1.0, "y", metric=False, h=.09)


def plan(h, sh, level, furniture=True, tags=True):
    v = plan_view(h, sh, f"{LV[level]} plan")
    zc = h.lv[level] + 4.0
    draw_walls(h, v, level, zc)
    if level == "second":
        v.poly(open_to_below(h), "open", "light", hatch=True)
    if furniture: draw_items(h, v, level)
    HD.plan(h, v, level, labels=tags)
    if level == "basement":
        for x, y in h.relief: v.rect(x - .5, y - .5, x + .5, y + .5, "none", "edge", lw=.5); v.line([(x - .5, y - .5), (x + .5, y + .5)], "edge"); v.text(x + 1.4, y, "FR", .07, bg=True)
    draw_openings(h, v, zc); draw_doors(h, v, level)
    hx0, hx1, g, by0, by1, tip = gallery(h); D = h.D
    if level == "second":
        draw_guards(h, v, guard_edges(h))
        O = open_to_below(h); s_ = O.intersection(sg.box(0, 0, h.L, by0)); n_ = O.intersection(sg.box(0, by1, h.L, D))
        v.text((hx0 + hx1) / 2, (h.fin + by0) / 2, f"OPEN TO GREAT HALL BELOW\n{ftin(h.lv['hall_ceiling'])} CEILING", .12, bold=True, bg=True)
        obst = unary_union(stair_polys(h, level)); p_ = place_tag((hx0 + g, by1, hx1 - g, D - h.fin), 9.5, 2.2, obst, (hx0 + g + 5, by1 + 3))
        v.text(*p_, "OPEN TO\nENTRY BELOW", .1, bold=True, bg=True)
        v.note((hx0 + g, 12), (hx0 + g + 3.0, 15.5), "Glass guard 3'-6\" high", .085)
        for l in h.window_landings:                                           # the window landings: depth, and the open edge on the rib pier's face
            s_ = 1 if l["side"] == 0 else -1; v.dim((l["rib"], 0), (l["rib"], l["depth"]), l["rib"] + s_ * 1.3, "y", metric=False, h=.08)
            v.note((l["rib"], l["depth"] * .6), (l["rib"] + s_ * 2.2, l["depth"] + 2.6), "WINDOW LANDING: EDGE ON\nTHE RIB PIER'S FACE", .075, ha="left" if s_ > 0 else "right")
    if level == "main":
        draw_guards(h, v, guard_edges(h, "second"), "hidden", .6); draw_guards(h, v, guard_edges(h, "main")); v.text(hx0 + g + 3.0, by1 + .6, "LINE OF BRIDGE ABOVE", .075, bg=True)      # clear of the heater's pit
        v.text(hx0 + g + .4, 8, "LINE OF GALLERY ABOVE", .075, rot=90, bg=True); v.text(hx1 - g - .4, 8, "LINE OF GALLERY ABOVE", .075, rot=90, bg=True)
    if level == "attic":
        draw_guards(h, v, guard_edges(h, "attic"))
        for g_ in h.frames: v.line([(g_, 5), (g_, D - 5)], "hidden", lw=.4)
        v.text(h.frames[0] + .6, D * .72, f"TR TIE BARS AT {ftin(h.p['steel_tie_z'])}, TYP.", .07, rot=90, bg=True)
    draw_stairs(h, v, level); draw_areaway(h, v, level)
    if tags: room_tags(h, v, level)
    plan_dims(h, v, level)
    return v


def draw_areaway(h, v, level, tags=True):
    """The areaway at the east gable (model.House.areaway): its granite lining walls, the landing and the stair up to grade (basement), or the walls'
    tops with the glass guard and the line of the landing (main floor)."""
    if level not in ("basement", "main"): return
    A = h.areaway; S = A["stair"]; x0, y0, x1, y1 = S["rect"]
    for w in A["walls"].values(): v.rect(*w["box"], "granite", "cut" if level == "basement" else "edge", lw=.8 if level == "basement" else .5)
    if level == "basement":
        for y in [q[0] for q in S["treads"]] + [y1]: v.line([(x0, y), (x1, y)], "edge", lw=.4)
        v.line([((x0 + x1) / 2, y0 + .5), ((x0 + x1) / 2, y1 - .5)], "edge", lw=.6); v.line([((x0 + x1) / 2 - .4, y1 - 1.3), ((x0 + x1) / 2, y1 - .5), ((x0 + x1) / 2 + .4, y1 - 1.3)], "edge", lw=.6)
        d = A["drain"]; v.rect(*d, "steel", "steel", lw=.3)
        if tags: v.text(A["landing"][0] + 2.2, (A["landing"][1] + A["landing"][3]) / 2, f"AREAWAY (A-402)\nEQUIPMENT, 2ND EXIT", .07, rot=90, bg=True)
    else:
        v.rect(*A["landing"], "none", "hidden"); v.rect(x0, y0, x1, y1, "none", "hidden")


NORTH = "Plan north is up. The big window faces south."


def north(sh, x, y):
    sh.pline([(x, y), (x, y + .7)], 1.2); sh.pline([(x - .12, y + .45), (x, y + .7), (x + .12, y + .45)], 1.2); sh.ptext(x, y + .95, "N", .18, ha="center", bold=True)


def legend(sh, x, y):
    from matplotlib.patches import Rectangle
    from .engine import MATS
    sh.ptext(x, y, "LEGEND", .13, bold=True)
    for k, (m, t) in enumerate([("granite", "Granite: cladding and piers"), ("sandstone", "Sandstone: main structural wall"), ("wood", "Service layer and drywall"), ("insul", "Cellular glass between skin and sandstone (A-502)"), ("steel", "Steel: duplex 2205 frame, galvanized floors")]):
        yy = y - .42 - k * .26; f, hp, *_ = MATS[m]
        sh.ax.add_patch(Rectangle((x, yy - .16), .4, .2, fc=f, ec="#777", hatch=hp, lw=.5)); sh.ptext(x + .55, yy + .02, t, .1)


def area(h, level, fin=True): return sum(r.area for r in h.rooms if r.level == level and (r.finish == "finished") == fin)


def plans(h, proj):
    out = []; bed = next(r for r in h.rooms if r.name == "Primary bedroom"); en = next(r for r in h.rooms if r.name == "Ensuite" and r.level == "second")
    wic = next(r for r in h.rooms if r.name == "Walk-in closet"); sw = spirals(h)[0]; A = h.areaway
    hx0, hx1, g, by0, by1, tip = gallery(h)
    notes = {
        "basement": ["1. Basement is cut into sound bedrock. Perimeter crushed-granite drain falls 1% to a rock-cut outlet that must daylight below " + ftin(-(h.lv["basement"] - h.p["footing"]["thickness"] - .5)) + " on the lot.",
                     "2. If the survey shows no point that low, the basement cannot drain by gravity. Raise it, or omit it. A pump is not a 10,000-year solution. Build two separate drains, each able to take all the water, in stone-filled rock-cut trenches with outlets apart from each other (G-002), so that ice, silt or a root in one does not flood the house.",
                     "3. Theater, lobby, lounge (bar and wine walls) and wine cellar are finished. AV / storage, the storage room and the mechanical room are sandstone with granite flags.",
                     f"4. Theater seats 15 on three tiers, screen on the west wall. The wine cellar (the 13 C reserve, racks on three walls) opens to the theater and, by a glass door (D21), to the lounge.",
                     f"5. Three ways up: the two spiral stairs ({ftin(2 * sw['r'])} diameter), which land in the north corners of the lounge, one open floor with the theater lobby, and, as the second way out (a spiral may not be the only exit from a theater), the plant room: lounge, door D14 (past the bar's south end), the plant aisle, door D22 and the areaway stair to grade ({A['stair']['n']} risers). D14: solid-core, self-closing, smoke-sealed; the plant room holds no fuel-burning appliance (battery and generator outdoors). Exit and separation to confirm with the building official.",
                     f"6. C1 posts at mid-depth (y = {ftin(h.D / 2)}) under every floor beam, on granite pads.", f"7. Radon is common on Shield granite: vent the drain layer to a north recess. FLOOD: in a long enough time the drains will fail. {len(h.relief)} relief shafts, 10 in square, run from the gravel to loose {h.p['thermal']['base']['lid_in']:g} in granite lids on gaskets, flush with the floor (marked FR). Leave one footing perpend in three open 1 in, packed with washed stone, in the outer walls, the cross walls and the ring under the tasting room, so that the outside gravel and the gravel under the floor stay at one level. Do not fix or cover the lids; keep machine wheels off them. The main electrical panel is outdoors, above grade.",
                     "8. Under the great hall's heater pit (owner 2026-12-20): the stone ring beam stands on a round sandstone wall, rock to beam, round the tasting room 0H5 and its round table about the hearth pier. Two 4 ft voussoir arches: north into the lounge, west into the theater lobby (A-503).",
                     "9. Owner, 2026-12-20 (H walkway): the north half is one lounge: glass wine walls at 13 C on the north wall (between the stairs) and the west wall, a fluted soapstone bar with a backlit onyx back bar on the east wall, a seating group between the stairs; a popcorn cart and four arcade cabinets in the lobby. 3 ft clear paths to the plant room door and the round room. See A-403."],
        "main": ["1. Enter from the north between the two spiral stairs, which stand off to the sides in the front corners of the entry: the heater is straight ahead, the H gallery overhead. Facing the big window, the kitchen, dining and family rooms are to the left (east) and open to the great hall through arch A01.",
                 f"2. Great hall and entry: {ftin(h.lv['hall_ceiling'])} ceiling. The spiral stairs ({ftin(2 * sw['r'])} diameter, {sw['per_storey']} risers a storey) stand free in the hall and run from the basement to the attic; glass guards ring the floor openings. See A-402.",
                 "3. West wing: den, library, mudroom, powder, storage, and a study with the laundry behind full-height oak doors on its south wall (the old laundry and music room, one room since 2026-12-20). East wing: kitchen, dining, breakfast / family room, and the open walk-in pantry with the walk-in cooler and freezer (A-401). The plant room is reached from the basement lounge (D14).",
                 "4. All windows and outer doors sit in the plane of the cellular glass, with deep sandstone reveals inside. Jambs are on the half-block grid, sills and heads on course joints. See A-501, A-502 and ST-104.",
                 "5. Interior framing, finishes and glazing are replaceable from inside without disturbing stone.",
                 "5a. WINTER: the mudroom door (D02) is in the west gable, which sheds no snow. The front door and the areaway stair face north, where one slide off the roof can land about 5 ft deep, up to about 20 ft out from the wall. Use D02 in a thaw: its own walk runs 16 ft west of the gable, then north to the side drive, clear of the slides.",
                 "6. The masonry heater stands in a sunken pit in the middle of the great hall: a fluted soapstone column, four quadrant sofas, 3 ft aisles on the axes (A-503).", "7. " + NORTH],
        "second": [f"1. Four corner suites, each a bedroom of {bed.area:.0f} sf, ensuite {en.area:.0f} sf, walk-in closet {wic.area:.0f} sf and a vestibule. {ftin(bed.ceiling)} ceilings.",
                   "2. North suites: the vestibule sits next to the middle wall and the ensuite opens off the bedroom.",
                   f"3. The H gallery: two {ftin(g)} side galleries along the cross walls, from the south glass to the spiral stairs at the north, and a {ftin(by1 - by0)} bridge across the middle. At the south end each gallery widens across its glass bay to the face of the rib pier: a {ftin(h.WINDOW_LANDING)} deep window landing whose floor runs on through the reveal to the glass. All other hall area is open to below.",
                   f"4. The spiral stairs stand at the north ends of the galleries, in front of W61 / W63 and W71 / W73 (owner-accepted): you step off south onto a stair landing that widens the gallery to the rib plane, cut round the well (S-103). They go on up to the attic rec room.",
                   "5. Guards are frameless laminated glass: 42 in high at floor edges, 36 in on stairs (ASSUMED, to confirm).", "6. Bedroom windows must include a casement meeting the egress opening size.", "7. " + NORTH],
        "attic": ["1. Finished attic under the sandstone roof planks. Clear height at the side walls is " + ftin(h.lv["attic_knee"]) + " and rises with the roof.",
                  "2. West: gym, attic bath and storage. Middle: rec room over the great hall. East: studio and office.",
                  "3. Attic floor over the hall: T1 beams spanning the full depth. Wings: B1 beams on mid-depth posts.",
                  "4. Gable windows in each wing. No roof windows. The roof's one penetration is the heater's flue: a stone shell rises through the rec room to a granite stack on the ridge (A-503).",
                  f"5. Steel rafter ties (TR) cross the rooms at {ftin(h.p['steel_tie_z'])}, {ftin(h.p['steel_tie_z'] - h.lv['attic'])} above the floor.",
                  f"6. The spiral stairs arrive in the rec room inside 42 in glass guards, open at the step-off (south-west, south-east); their rods rise to a crown ring at {ftin(sw['ring_z'])}, under the hall ribs' leaves.", "7. " + NORTH]}
    for no, lv in (("A-101", "basement"), ("A-102", "main"), ("A-103", "second"), ("A-104", "attic")):
        sh = Sheet(no, f"{LV[lv]} plan", proj); plan(h, sh, lv); north(sh, 31.2, 1.05); N = list(notes[lv])
        N.append(f"{len(N) + 1}. Finished area {area(h, lv):,.0f} sf" + (f". Unfinished area {area(h, lv, False):,.0f} sf." if area(h, lv, False) else "."))
        sh.side_notes(N, legend=legend); out.append(sh)
    return out


def roof_outline(h): return unary_union([sg.box(x0, ys, x1, yn) for x0, x1, ys, yn in h.roof_zones])


def roof_plan(h, proj):
    sh = Sheet("A-105", "Roof plan", proj); s = S316; D = h.D
    v = View(sh, "Roof plan", (2.6, 5.6), (139 * s, 92 * s), (-12, -24), s, '3/16" = 1\'-0"')
    R = roof_outline(h); x0r, x1r = min(z[0] for z in h.roof_zones), max(z[1] for z in h.roof_zones)
    top = lambda p: KD.GROUP.get(p.kind, 0) >= 4                                   # roof bars, eave and verge bars, saddles: what is seen from above
    order = lambda q: (KD.GROUP[q[0].kind] == 5, q[0].part, q[0].key[0], q[0].key[1])  # each course from the right, as laid, so every lip covers its neighbour
    KD.draw(v, sorted(KD.seen(h, KD.view(h, "z"), top), key=order), "roof", "joint", lw=.25, hatch=False)
    v.line(list(R.exterior.coords) if R.geom_type == "Polygon" else [], "cut", lw=1.2)
    ss = sg.box(-h.tw, -h.tw, h.L + h.tw, D + h.tw); v.line(list(ss.exterior.coords), "hidden")
    for p in h.piers: v.line(list(pier_poly(h, p).exterior.coords), "hidden")
    for x in (h.grid[1] + 4.5, h.L / 2, h.grid[-2] - 4.5):
        for y, d in ((D / 2 - 6, -1), (D / 2 + 6, 1)):
            v.line([(x, y), (x, y + d * 7)], "water", lw=1.6); v.line([(x - .9, y + d * 5.8), (x, y + d * 7), (x + .9, y + d * 5.8)], "water", lw=1.6); v.text(x + 3.2, y + d * 3.5, f"{math.degrees(h.pitch):.1f} deg", .1, bg=True, color="#1668c7")
    v.note((22, D / 2), (26, D / 2 + 3.2), "Granite ridge saddles SD, 36 in"); v.note((h.hall_x[0] - 1, -15), (8, -18.5), "Great hall eave runs lower on the same plane (no valley)")
    HD.roof(h, v); grid_lines(h, v, -22.5, D + 13.5, D + 15.5)
    zs = h.roof_zones; v.dim((x0r, HE(h)), (x1r, HE(h)), -21.0); v.dim((x0r, zs[0][2]), (x0r, zs[0][3]), x0r - 3.5, "y"); v.dim((x1r, HE(h)), (x1r, zs[1][3]), x1r + 4, "y")
    v.chain([zs[0][2], 0, D / 2, D, zs[0][3]], x0r - 1.5, x0r, "y", metric=False, h=.08)
    from ..calcs.checks import quantities
    q = quantities(h); J = h.p["stone_unit"]["roof"]; r = h.p["roof"]
    sh.ptext(1.1, 4.75, "NOTES", .13, bold=True)
    sh.ptext(1.1, 4.45, "\n".join(["1. One ridge, two planes. No valleys, dormers, skylights or vents. One penetration: the heater's granite stack astride the ridge (A-503), no flashing, a skirt course lapping the roof bars. Pitch " + f"{math.degrees(h.pitch):.1f} deg (21 in rise in 18 in run).",
        "2. The range hood, bath fans, plumbing vents and combustion flues leave through the north recess walls below the eave.",
        f"3. Roof build-up, outside in: {r['granite_in']:.0f} in lapped granite bars, {r['cavity_in']:.0f} in drained cavity, {r.get('cg_in', 0):g} in cellular glass, {r['plank_in']:.0f} in sandstone planks ({r.get('plank_hall_in', r['plank_in']):.0f} in over the hall) on level seats, steel rafters between the twin leaves of the stone ribs.",
        f"4. Roof granite bars {J['width']:.0f} in long, {J['course']:.2f} in courses up the slope ({h.course * 12 * 18 / 21:.0f} in on plan, one wall course of rise), running bond with an {J['width'] / 2:.0f} in half bar at alternate verges. Every bar drawn is placed by the model.",
        "5. No gutters. Water falls from the drip edge to a granite splash apron falling 5% away from the building.",
        "6. The attic is finished: the sandstone planks are its ceiling. Ice dams are the main way water could rise above the laps; keep the attic side of the planks dry and the cavity vented."]), .115, wrap=150)
    sh.ptext(1.1, 1.55, f"Roof area {q['roof_area']:,.0f} sf on slope.   Granite {q['roof_granite'] / 27:,.0f} cu yd ({q['roof_granite'] * 168.7 / 2000:,.0f} tons).   Sandstone planks {q['planks'] / 27:,.0f} cu yd.", .13, bold=True)
    return sh


# ------------------------------------------------------------ elevations
def draw_window_elev(v, x0, x1, z0, z1, kind, hide=None, low=None, panel=None):
    """A window in elevation; panel (z0, z1): the stainless spandrel panel where a window landing meets a bay of the big window (model.spandrels)."""
    g = sg.box(x0, z0, x1, z1)
    if hide is not None: g = g.difference(hide)
    if g.is_empty: return
    v.poly(g, "glass", "glass")
    if panel: v.poly(sg.box(x0, panel[0], x1, panel[1]).intersection(g), "steel", "edge", lw=.4)
    n = 3 if x1 - x0 > 8 else 2; L = []
    for k in range(1, n): x = x0 + k * (x1 - x0) / n; L.append(sg.LineString([(x, z0), (x, z1)]))
    if kind == "bigwindow": L += [sg.LineString([(x0, z), (x1, z)]) for z in ((8,) if panel else (8, 15.25))]
    if kind == "door": L.append(sg.LineString([(x0, z0 + 7.5), (x1, z0 + 7.5)]))
    q = unary_union(L).intersection(g.buffer(-.02))
    for e in getattr(q, "geoms", [q]):
        if e.geom_type == "LineString" and not e.is_empty: v.line(list(e.coords), "glass", lw=.6)


def level_marks(h, v, x, extra=(), side=1):
    L = [(h.lv["main"], "MAIN FLOOR 0'-0\""), (h.lv["second"], "SECOND FLOOR " + ftin(h.lv["second"])), (h.lv["attic"], "ATTIC FLOOR " + ftin(h.lv["attic"])), (h.ridge_top, "TOP OF RIDGE " + ftin(h.ridge_top)), (h.lv["grade"], "GRADE " + ftin(h.lv["grade"]))] + list(extra)
    for z, t in L: v.level(x, z, t, side)


def face_stones(h, side, near=4.0):
    """Stones seen on one outer face, from the model, in painting order. S, N: the skin, piers and sills of that wall and its
    roof slope. W, E: the gable skin, every pier seen from the side, and the roof stones within `near` ft of the verge."""
    M = KD.view(h, side)
    def sel(p):
        k = KD.GROUP.get(p.kind, 0)
        if k == 0: return False
        if side in "SN": return p.part in ("granite_roof_" + side, "granite_ridge") if k >= 3 else p.key[2] == side
        return k >= 2 or p.key[2] == side
    items = KD.seen(h, M, sel)
    if side in "WE":
        run = lambda p: (KD.GROUP[p.kind], p.part, p.key[0] if KD.GROUP[p.kind] in (3, 4) else None); best = {}       # the stones nearest the verge in each roof course
        for q in items: best[run(q[0])] = max(best.get(run(q[0]), -1e9), q[2][5])
        items = [q for q in items if KD.GROUP[q[0].kind] < 3 or q[2][5] > best[run(q[0])] - near]
        return sorted(items, key=lambda q: (KD.GROUP[q[0].kind] if KD.GROUP[q[0].kind] < 3 else 3, round(q[2][5], 1), q[2][1]))
    return sorted(items, key=KD.elevation_key)


def draw_face(h, v, side, lw=.3, skin="recess"):
    """Paint every stone of a face from the model: skin bars, flat-arch heads, sills, pier blocks, roof bars and saddles."""
    g = h.lv["grade"]; fill = lambda p: "pier" if p.kind == "granite_pier" else skin if KD.GROUP[p.kind] < 3 else "roof"
    items = face_stones(h, side); KD.draw(v, items, fill, "joint", lw=lw, hatch=False, clip=sg.box(-1e3, g, 1e3, 1e3))
    return unary_union([q[1] for q in items])


def elev_long(h, sh, side, at, s, label='3/16" = 1\'-0"'):
    """South or north elevation: every stone as the model sets it."""
    m = 1 if side == "S" else -1; X = (lambda x: x) if m > 0 else (lambda x: h.L - x)
    v = View(sh, f"{'South' if m > 0 else 'North'} elevation", at, (139 * s, 80 * s), (-12, -6), s, label); g = h.lv["grade"]
    rz = [(min(X(a), X(b)), max(X(a), X(b)), (ys if m > 0 else h.D - yn)) for a, b, ys, yn in h.roof_zones]; eave = h.eave_low
    ops = [o for o in h.openings if o.wall == side]
    U = draw_face(h, v, side)
    SPo = {q[0]: q[3:] for q in h.spandrels}
    for o in ops: c = X(o.c); draw_window_elev(v, c - o.w / 2, c + o.w / 2, o.z0, o.z1, o.kind, hide=U, panel=SPo.get(o.id))
    for o in ops:
        c = X(o.c); zt = o.z0 + 2.0 if o.kind != "door" else 4.0; v.text(c, zt, o.id, .095, bg=True)
    v.line([(-12, g), (127, g)], "cut", lw=2.2)
    level_marks(h, v, 119.2, [(eave(rz[0][2]), "WING EAVE DRIP " + ftin(eave(rz[0][2])))])
    if m > 0:
        v.note((h.L / 2, 8), (83, h.lv["attic"] + 3), f"Two-storey window: three {ftin(h.glass_bays[0][1] - h.glass_bays[0][0])} x {ftin(h.glass['z1'] - h.glass['z0'])} panels set between stone piers. See A-501", .1)
        for a, b in h.glass_bays: v.dim((X(a), 2), (X(b), 2), -2.6, metric=False)
    else:
        d = next(o for o in ops if o.id == "D01"); v.note((X(d.c), 5), (X(d.c) + 14, h.lv["attic"] + 3), "D01 front entry in recess; two spiral stairs inside", .1)
    return v


def saddle(h, mid=None):
    m = h.D / 2 if mid is None else mid
    cs, sn = math.cos(h.pitch), math.sin(h.pitch); T, Lr = 11.25 / 12, 22 / 12; a = [(m + q * cs + n * sn, h.ridge - q * sn + n * cs) for q, n in ((Lr, T), (Lr, .04))]
    return [(m, h.ridge_top)] + a + [(m, h.ridge + .05)] + [(2 * m - x, z) for x, z in reversed(a)]


def elev_gable(h, sh, side, at, s):
    m = 1 if side == "E" else -1; Y = (lambda y: y) if m > 0 else (lambda y: h.D - y); g = h.lv["grade"]; D = h.D
    v = View(sh, f"{'East' if m > 0 else 'West'} elevation", at, (100 * s, 78 * s), (-25, -6), s, '1/4" = 1\'-0"')
    end = [p for p in h.piers if p[0] == (0 if m < 0 else h.L)]
    ys = [-h.tw - abs(end[0][5] - end[0][4]), D + h.tw + abs(end[1][5] - end[1][4])]
    ops = [o for o in h.openings if o.wall == side]
    U = draw_face(h, v, side, skin="pier")
    for o in ops: c = Y(o.c); draw_window_elev(v, c - o.w / 2, c + o.w / 2, o.z0, o.z1, o.kind, hide=U)
    for o in ops: v.text(Y(o.c), o.z0 + 1.2, o.id, .09, bg=True)
    v.line([(-25, g), (75, g)], "cut", lw=2.2)
    for z, t in ((h.lv["main"], "MAIN 0'-0\""), (h.lv["second"], "SECOND " + ftin(h.lv["second"])), (h.lv["attic"], "ATTIC " + ftin(h.lv["attic"])), (h.ridge_top, "TOP OF RIDGE " + ftin(h.ridge_top))):
        v.level(Y(ys[1]) + 3 if m > 0 else Y(ys[0]) + 3, z, t)
    v.dim((Y(ys[0]), g), (Y(ys[1]), g), -5.2)
    xd = min(Y(-h.tw - h.p["pier"]["hall_depth"]), Y(D + h.tw + h.p["pier"]["depth"])) - 2.0; v.dim((xd, g), (xd, h.ridge_top), xd - 1.2, "y")
    return v


def elevations(h, proj):
    a = Sheet("A-201", "South elevation", proj); elev_long(h, a, "S", (2.8, 4.6), S316)
    b = Sheet("A-202", "North elevation", proj); elev_long(h, b, "N", (2.8, 4.6), S316)
    c = Sheet("A-203", "East elevation", proj); elev_gable(h, c, "E", (3.0, 3.1), S14)
    d = Sheet("A-204", "West elevation", proj); elev_gable(h, d, "W", (3.0, 3.1), S14)
    wj, rj = h.p["stone_unit"]["wall"], h.p["stone_unit"]["roof"]
    txt = (f"Every stone is drawn where the model sets it. Outer faces are smooth granite: sawn wall bars {wj['width']:.0f} and {wj['width'] / 2:.0f} in long in {wj['course']:.0f} in courses ({round(14 / h.course)} to a storey), "
           f"running bond on an {wj['width'] / 2:.0f} in lattice from the inner face of the west gable; every floor level is a course joint. Piers are plain granite blocks outside the cellular glass, on stone struts to the sandstone (A-502). "
           f"Each opening has a one-piece sill and a flat-arch head whose end stones sit in skewbacks in the piers; the second-floor wing windows (5 ft, owner 2026-12-20) stand 6 in in from the piers on granite jamb stubs, under the same 6 ft arch, so the rib casings inside stand beside them. Roof bars {rj['width']:.0f} in wide in {rj['course']:.2f} in courses on the slope ({h.course * 12:.0f} in of rise). Darker areas are the skin panels between the piers. See ST-102 to ST-105.")
    for s in (a, b): s.ptext(2.8, 3.4, txt, .12, wrap=190)
    for s in (c, d): s.ptext(3.0, 2.0, txt, .11, wrap=210)
    for s in (c, d): s.ptext(3.0, 1.2, "Zoning: many Muskoka bylaws limit dwellings to about 35 ft. This ridge is " + ftin(h.ridge_top - h.lv["grade"]) + " above grade, so a variance is needed. Confirm before anything else.", .12, wrap=170, bold=True)
    return [a, b, c, d]


# ------------------------------------------------------------ sections
def steel_d(h, sec): s = h.p["steel_sections"][sec]; return s["d"] / 304.8, s["b"] / 304.8


def beam_elev(v, u0, u1, zc, h, sec, beyond=False):
    d, b = steel_d(h, sec); v.rect(u0, zc - d / 2, u1, zc + d / 2, "beyond" if beyond else "steel", "steel", lw=.4)


def beam_cut(v, u, zc, h, sec):
    d, b = steel_d(h, sec); tf = h.p["steel_sections"][sec]["tf"] / 304.8
    for r in ((u - b / 2, zc + d / 2 - tf, u + b / 2, zc + d / 2), (u - b / 2, zc - d / 2, u + b / 2, zc - d / 2 + tf), (u - .03, zc - d / 2, u + .03, zc + d / 2)): v.rect(*r, "steel", "steel", lw=.3)


def merge(iv, gap=.6):
    out = []
    for a, b in sorted(iv):
        if out and a <= out[-1][1] + gap: out[-1][1] = max(out[-1][1], b)
        else: out.append([a, b])
    return out


def well_split(h, lv, plane, at, u0, u1):
    """A floor run (u0, u1) along a section line, less the spiral wells it crosses on level lv."""
    segs = [(u0, u1)]
    for s in spirals(h, lv):
        if s["levels"][0] == lv: continue
        c = s["c"]; d = at - (c[0] if plane == "x" else c[1])
        if abs(d) >= s["well"]: continue
        m = c[1] if plane == "x" else c[0]; hw = math.sqrt(s["well"] ** 2 - d * d); segs = [q for p0, p1 in segs for q in ((p0, min(p1, m - hw)), (max(p0, m + hw), p1)) if q[1] - q[0] > .05]
    return segs


def space_key(h, level, x, y):
    W, a, b, b2 = zones(h)
    if a < x < b: return "HALL"
    r = room_at(h, level, x, y); return r.id if r else None


def stair_visible(h, s, plane, at):
    """A stair shows in a section if the cut passes through it or through the same room (the hall counts as one space)."""
    T = stair_treads(s); U = unary_union([t[0] for t in T]); c = U.centroid; lv = s["levels"][0]
    if U.intersects(sg.LineString([(at, -1e3), (at, 1e3)]) if plane == "x" else sg.LineString([(-1e3, at), (1e3, at)])): return True
    k = space_key(h, lv, c.x, c.y); return k is not None and k == (space_key(h, lv, at, c.y) if plane == "x" else space_key(h, lv, c.x, at))


def stair_profile(h, v, plane, at, look, U):
    """Treads of every stair seen in a section: cut treads solid, treads beyond drawn light. plane 'x': cut at x = at, looking
    toward -x (look < 0) or +x; plane 'y': cut at y = at, looking toward +y (look > 0) or -y. U maps the other coordinate to the drawing."""
    big = 1e3
    if plane == "x": half = sg.box(-big, -big, at, big) if look < 0 else sg.box(at, -big, big, big); ln = sg.LineString([(at, -big), (at, big)]); k = 1
    else: half = sg.box(-big, at, big, big) if look > 0 else sg.box(-big, -big, big, at); ln = sg.LineString([(-big, at), (big, at)]); k = 0
    for s in h.stairs:
        if not stair_visible(h, s, plane, at): continue
        T = stair_treads(s)
        for poly, zt, mid, nos in T:
            vis = poly.intersection(half)
            if vis.is_empty or vis.area < 1e-4: continue
            b = vis.bounds; lo, hi = (b[1], b[3]) if k else (b[0], b[2]); cut = poly.intersects(ln)
            th = s.get("fin", .17); v.rect(U(lo), zt - th, U(hi), zt, ("granite" if s.get("style") else "wood") if cut else "white", "cut" if cut else "light", lw=.6 if cut else None)
        if s.get("style") == "fins" and not sg.Point(s["c"]).buffer(s["well"]).intersection(half).is_empty: spiral_elev(v, s, k, U)


def spiral_elev(v, s, k, U):
    """A fins spiral seen in a section: newel, crown ring on its spokes, rods, and the top and bottom edges of the glass helix (open at the step-offs)."""
    from ..model import spiral_fins
    c = s["c"]; u = c[1] if k else c[0]; t = 1 if s["turn"] == "ccw" else -1; th = 360 / s["per_turn"]; F = spiral_fins(s)
    v.rect(U(u - s["post"]), s["z0"], U(u + s["post"]), s["ring_z"] + .4, "steel", "light", lw=.4)
    v.rect(U(u - s["rod_r"] - .06), s["ring_z"] - .1, U(u + s["rod_r"] + .06), s["ring_z"] + .1, "steel", "steel", lw=.3)
    for a in rod_angles(s): q = u + s["rod_r"] * (math.sin(math.radians(a)) if k else math.cos(math.radians(a))); v.line([(U(q), s["z0"] + s["rise"] - s["fin"]), (U(q), s["ring_z"])], "light", lw=.25)
    a0 = F[0]["a0"] - t * th; nz = lambda a: s["z0"] + s["rise"] * (1 + t * (a - F[0]["a0"]) / th)
    zl = {lv: s["z0"] + i * s["per_storey"] * s["rise"] for i, lv in enumerate(s["levels"])}
    def open_(a): return any(((a - g[0]) % 360) <= g[1] - g[0] and abs(nz(a) - zl[lv]) < 1.6 for lv, g in s["gaps"].items())
    A = [a0 + t * i * 2.0 for i in range(int(abs(F[-1]["a0"] - a0) / 2.0) + 1)]; runs, cur = [], []
    for a in A:
        if open_(a):
            if len(cur) > 1: runs.append(cur)
            cur = []
        else: cur.append(a)
    if len(cur) > 1: runs.append(cur)
    for R in runs:
        P = [U(u + s["glass_r"] * (math.sin(math.radians(a)) if k else math.cos(math.radians(a)))) for a in R]
        v.line(list(zip(P, [nz(a) + s["guard"] for a in R])), "glass", lw=.5); v.line(list(zip(P, [max(s["z0"], nz(a) - 1.3) for a in R])), "glass", lw=.3)


def room_at(h, level, x, y):
    return next((r for r in h.rooms if r.level == level for q in r.rects if q[0] - .01 <= x <= q[2] + .01 and q[1] - .01 <= y <= q[3] + .01), None)


def model_section(h, v, plane, at, depth=0.0, lw=.4):
    """Stones of the model at a section: those wholly within `depth` ft beyond the plane in elevation (light), then the
    stones the plane cuts, each outlined, so every joint is where the model has it."""
    M = KD.view(h, plane, at + .05)                                     # half an inch off the nominal line, which may be a joint of the lattice
    if depth > 0: KD.draw(v, KD.seen(h, M, lambda p: p.kind in ("sandstone_rib", "granite_pier"), near=0.0, far=-depth), "beyond", "light", lw=.3, z=1.5)
    KD.draw(v, KD.cut(h, M), None, "edge", lw=lw)


def ns_section(h, v, x, look=-1, labels=True):
    """North-south section at x, looking west (look = -1). Horizontal axis = y."""
    D, B, g, rk = h.D, h.lv["basement"], h.lv["grade"], h.lv["rock"]; z = h.z_plank; t, s_ = h.tw, h.ts; cs = math.cos(h.pitch); sn = math.sin(h.pitch)
    W, a, b, b2 = zones(h); hall = a < x < b
    frame = next((f for f in h.frames if abs(f - x) <= 1.5), None)
    beyond = max([f for f in h.frames if (f < x - 1.5 if look < 0 else False)] or [None], key=lambda q: q if q is not None else -1e9) if look < 0 else min([f for f in h.frames if f > x + 1.5] or [None])
    zone = next(q for q in h.roof_zones if q[0] <= x <= q[1])
    gx0, gx1 = v.x0, v.x0 + v.size[0] / v.s
    # ground and rock
    v.poly(sg.box(gx0, B - 9, gx1, rk).difference(sg.box(-t - 1.0, B - 4.6, D + t + 1.0, rk + 1)), "rock", "light", z=1)
    for a_, b_ in ((gx0, -t), (D + t, gx1)): v.rect(a_, rk, b_, g, "gravel", "light", z=1); v.line([(a_, g), (b_, g)], "cut", lw=2)
    v.rect(-t - 1.0, B - 4.6, D + t + 1.0, B - 2.0, "rock", "light", z=1)
    BS = h.p["thermal"].get("base")
    if BS: zg_ = B - 2 + BS["gravel_in"] / 12; v.rect(0, zg_, D, zg_ + BS["slab_cg_in"] / 12, "insul", "edge", lw=.3, z=1.2)      # the glass under the basement floor, on drained gravel
    # stones from the model: the rib leaf and piers beyond (to the far leaf of the nearest frame), then every stone the plane cuts
    model_section(h, v, "x", x, (x - (frame - 1.6)) if frame is not None else (x - (beyond - 1.6)) if beyond is not None else 0)
    # walls cut (sandstone inner, granite outer) with openings at x
    for side in "SN":
        Y = (lambda y: y) if side == "S" else (lambda y: D - y)
        for o in h.openings:
            if o.wall == side and o.c - o.w / 2 <= x <= o.c + o.w / 2:
                yg = Y(h.glass["y"]) if o.kind == "bigwindow" else Y(-h.win_d)
                v.rect(yg - .1, o.z0, yg + .1, o.z1, "glass", "glass")
        if h.hall_x[0] < x < h.hall_x[1]: v.rect(Y(0), B, Y(h.fin), h.lv["main"], "wood", "light")            # hall and rec room: bare sandstone (owner, 2026-12-18)
        else: v.rect(Y(0), B, Y(h.fin), z(h.fin) - .05, "wood", "light")
        i0, i1 = h.ins; ops = sorted((o.z0, o.z1) for o in h.openings if o.wall == side and o.c - o.w / 2 <= x <= o.c + o.w / 2); z0_ = B - h.course
        for oa, ob in ops + [(z(-i1), z(-i1))]:                                                       # the cellular glass, footing to wall head, round the openings
            if min(oa, z(-i1)) > z0_ + .05: v.rect(Y(-i1), z0_, Y(-i0), min(oa, z(-i1)), "insul", "edge", lw=.3)
            z0_ = max(z0_, ob)
        BS = h.p["thermal"].get("base")
        if BS:                                                                                         # 2026-12-19: thicker below the rock bench, on the footing's toe and down its face
            it = i0 + BS["wall_cg_in"] / 12; fo = t + .5; ft = BS["wall_cg_in"] / 12; v.rect(Y(-it), B - h.course, Y(-i1), BS["thick_below"], "insul", "edge", lw=.3)
            if BS.get("foot_wrap"): v.rect(Y(-fo), B - h.course, Y(-it), B - h.course + ft, "insul", "edge", lw=.3); v.rect(Y(-fo - ft), B - 4.0, Y(-fo), B - h.course + ft, "insul", "edge", lw=.3)
        y0_, y1_ = zone[2] + h.LEG, D / 2; c0, c1 = h.p["roof"]["plank_in"] / 12 / cs, (h.p["roof"]["plank_in"] + h.p["roof"]["cg_in"]) / 12 / cs   # and on the planks, eave to ridge
        if side == "N": y0_ = zone[3] - h.LEG
        a_, b_ = (y0_, D / 2) if side == "S" else (D / 2, y0_)
        v.poly(sg.Polygon([(a_, z(a_) + c0), (b_, z(b_) + c0), (b_, z(b_) + c1), (a_, z(a_) + c1)]), "insul", "edge", lw=.3)
        if frame is not None:
            y0, y1 = sorted((Y(-1.29 - .39), Y(-1.29 + .39))); v.rect(y0, -16, y1, z(-1.29) - 1.4, "steel", "steel", lw=.4)
    # basement slab
    v.rect(0, B - .35, D, B, "granite", "edge"); v.rect(0, B - 1.2, D, B - .35, "gravel", "light")
    # steel frame (cut at a frame line)
    if frame is not None:
        R = "R2" if hall else "R1"; rd = steel_d(h, R)[0] / 2 + .04
        for sd in (1, -1):
            Y = (lambda y: y) if sd > 0 else (lambda y: D - y)
            v.line([(Y(-1.89), z(-1.89) - rd / cs), (Y(D / 2 - .03), z(D / 2 - .03) - rd / cs)], "steel", lw=2.6)
        tz = h.p["steel_tie_z"]; v.rect(-.8, tz - .08, D + .8, tz + .08, "steel", "steel", lw=.4)
        beam_elev(v, -.9, D + .9, -1.15, h, "B2"); v.rect(D / 2 - .39, B, D / 2 + .39, -1.6, "steel", "steel", lw=.4)
        if hall: beam_elev(v, -.9, D + .9, h.lv["attic"] - .9, h, "T1")
        else:
            beam_elev(v, -.9, D + .9, 12.75, h, "B1"); beam_elev(v, -.9, D + .9, h.lv["attic"] - 1.25, h, "B1")
            for z0_, z1_ in ((0, 12.3), (14, h.lv["attic"] - 1.7)): v.rect(D / 2 - .39, z0_, D / 2 + .39, z1_, "steel", "steel", lw=.4)
    # floors, ceilings and partitions from the rooms that the cut passes through
    for lv in ("main", "second", "attic"):
        zf = h.lv[lv]; iv = merge([(q[1], q[3]) for r in h.rooms if r.level == lv for q in r.rects if q[0] <= x <= q[2]])
        for y0, y1 in iv:
            y0 = 0 if y0 < 1 else y0; y1 = D if y1 > D - 1 else y1
            segs = well_split(h, lv, "x", x, y0, y1)
            for p0, p1 in segs:
                if p1 - p0 > .1: v.rect(p0, zf - .17, p1, zf, "granite" if lv == "main" else "wood", "edge")
            if lv != "main" and not (hall and lv == "second"): v.rect(max(y0, h.fin), zf - 2.05, min(y1, D - h.fin), zf - 2.0, "white", "light")
    if hall:
        v.rect(h.fin, h.lv["hall_ceiling"], D - h.fin, h.lv["hall_ceiling"] + .05, "white", "edge")
        hx0, hx1, gw, by0, by1, tip = gallery(h)
        if hx0 + gw < x < hx1 - gw:
            for yb in (D / 2 - 2.75, D / 2 + 2.75): beam_cut(v, yb, 12.75, h, "G1")      # as pieces.Shell.steel
            for yb in (by0, by1): v.rect(yb - .05, 14, yb + .05, 17.5, "steel", "steel", lw=.3)
            for k in range(1, 12): v.line([(by0 + k * (by1 - by0) / 12, 14), (by0 + k * (by1 - by0) / 12, 17.5)], "light", lw=.2)
        if look < 0:                                                         # gallery beyond, along the west cross wall
            v.rect(h.fin, 12.0, tip, 14.0, "beyond", "light"); v.line([(h.fin, 17.5), (tip, 17.5)], "light"); v.line([(tip, 14), (tip, 17.5)], "light")
            for l in h.window_landings:                                         # its window landing, floor through the reveal to the glass
                if l["rect"][2] <= x: v.rect(l["reveal"][1], 12.1, 0, 14.0, "beyond", "light"); v.line([(l["depth"], 14), (l["depth"], 17.5)], "light")
            for o in h.openings:
                if o.wall == "CW" and o.kind == "xdoor": v.rect(o.c - o.w / 2, o.z0, o.c + o.w / 2, o.z1, "white", "light")
    for p in h.partitions:
        if p.x0 < x < p.x1 and p.y1 - p.y0 < 1:
            zf = h.lv[p.level]; zt = zf + (12 if p.level != "attic" else min(z(p.y0), 40) - zf - .2)
            v.rect(p.y0, zf, p.y1, zt, "grey", "edge")
    stair_profile(h, v, "x", x, look, lambda u: u)
    if labels:
        for lv in LEVELS:
            zf = h.lv[lv]
            seen = {}
            for y in [i * .5 for i in range(1, int(D * 2))]:
                r = room_at(h, lv, x, y)
                if r is not None: seen.setdefault(r.id, r)
            for r in seen.values():
                q = next(q for q in r.rects if q[0] - .01 <= x <= q[2] + .01); w = q[3] - q[1]
                if w < 3: continue
                ztx = zf + (min(r.ceiling, 12) / 2 if lv != "second" or not hall else 3.5) + (0 if lv != "attic" else -.5)
                v.text((q[1] + q[3]) / 2, ztx, r.name.upper() if w > 9 else r.name.upper().replace(" ", "\n"), .085 if w > 7 else .07, bold=True, bg=True)
    HD.section(h, v, "x", x)
    return v


def ew_section(h, v, yc, look=1):
    """East-west section at y = yc, looking north. Horizontal axis = x."""
    D, L, B, g, rk = h.D, h.L, h.lv["basement"], h.lv["grade"], h.lv["rock"]; zp = h.z_plank(yc); t, s_ = h.tw, h.ts; W, a, b, b2 = zones(h)
    pl = h.p["roof"]["plank_in"] / 12 / math.cos(h.pitch)
    gx0, gx1 = v.x0, v.x0 + v.size[0] / v.s
    v.rect(gx0, B - 9, gx1, B - 4.6, "rock", "light", z=1); v.rect(gx0, B - 4.6, -t - 1, rk, "rock", "light", z=1); v.rect(L + t + 1, B - 4.6, gx1, rk, "rock", "light", z=1)
    for a_, b_ in ((gx0, -t), (L + t, gx1)): v.rect(a_, rk, b_, g, "gravel", "light", z=1); v.line([(a_, g), (b_, g)], "cut", lw=2)
    v.rect(-t - 1, B - 4.6, L + t + 1, B - 2, "rock", "light", z=1)
    model_section(h, v, "y", yc)
    for gl in h.frames:
        d, bf = steel_d(h, "R2" if gl in h.hall_lines else "R1"); v.rect(gl - bf / 2, zp - .1 - d, gl + bf / 2, zp - .1, "steel", "steel", lw=.4)
        tz = h.p["steel_tie_z"]
        if tz < zp: v.circle((gl - .2, tz), .1, "steel", "steel"); v.circle((gl + .2, tz), .1, "steel", "steel")
    for lv in ("main", "second", "attic"):
        zf = h.lv[lv]; iv = merge([(q[0], q[2]) for r in h.rooms if r.level == lv for q in r.rects if q[1] <= yc <= q[3]])
        for x0, x1 in iv:
            x0 = {0.7: 0, 38.7: a, 76.7: b2}.get(round(x0, 1), x0); x1 = {35.3: W, 73.3: b, 111.3: L}.get(round(x1, 1), x1)
            for p0, p1 in well_split(h, lv, "y", yc, x0, x1): v.rect(p0, zf - .17, p1, zf, "granite" if lv == "main" else "wood", "edge")
            if lv != "main" and not (lv == "second" and a <= x0 < b): v.rect(x0 + h.fin, zf - 2.05, x1 - h.fin, zf - 2.0, "white", "light")
        for gl in h.frames:
            hall = gl in h.hall_lines
            if lv == "main": beam_cut(v, gl, -1.15, h, "B2")
            elif lv == "second" and not hall: beam_cut(v, gl, 12.75, h, "B1")
            elif lv == "attic": beam_cut(v, gl, (h.lv["attic"] - .9) if hall else (h.lv["attic"] - 1.25), h, "T1" if hall else "B1")
    v.rect(0, B - .35, W, B, "granite", "edge"); v.rect(a, B - .35, b, B, "granite", "edge"); v.rect(b2, B - .35, L, B, "granite", "edge")
    hx0, hx1, gw, by0, by1, tip = gallery(h)
    v.rect(a + h.fin, h.lv["hall_ceiling"], b - h.fin, h.lv["hall_ceiling"] + .05, "white", "edge")
    if yc < tip:
        for xg in (hx0 + gw, hx1 - gw): beam_cut(v, xg, 12.75, h, "G1"); v.rect(xg - .05, 14, xg + .05, 17.5, "steel", "steel", lw=.3)
    if yc < by0:                                                              # the bridge beyond
        v.rect(hx0 + gw, 12.0, hx1 - gw, 14.0, "beyond", "light")
        v.line([(hx0 + gw, 17.5), (hx1 - gw, 17.5)], "light")
        for k in range(1, 46): xx = hx0 + gw + k * (hx1 - hx0 - 2 * gw) / 46; v.line([(xx, 14), (xx, 17.5)], "light", lw=.2)
    for p in h.partitions:
        if p.y0 < yc < p.y1 and p.x1 - p.x0 < 1:
            zf = h.lv[p.level]; zt = zf + (12 if p.level != "attic" else zp - zf - .3); v.rect(p.x0, zf, p.x1, zt, "grey", "edge")
    stair_profile(h, v, "y", yc, look, lambda u: u)
    for lv in LEVELS:
        zf = h.lv[lv]; seen = set()
        for xx in [i * .5 for i in range(1, int(L * 2))]:
            r = room_at(h, lv, xx, yc)
            if r is None or r.id in seen: continue
            seen.add(r.id); q = next(q for q in r.rects if q[1] - .01 <= yc <= q[3] + .01); w = q[2] - q[0]
            if w < 4: continue
            zt = zf + (min(r.ceiling, 12) / 2 if not (lv == "main" and a < q[0] < b) else 8)
            v.text((q[0] + q[2]) / 2, zt if lv != "second" or not a < q[0] < b else zf + 6, r.name.upper() if w > 10 else r.name.upper().replace(" ", "\n"), .08 if w > 8 else .07, bold=True, bg=True)
    HD.section(h, v, "y", yc)
    return v


def section_levels(h, v, x, extra=()):
    for z, t_ in ((h.lv["basement"], "BASEMENT " + ftin(h.lv["basement"])), (h.lv["main"], "MAIN 0'-0\""), (h.lv["second"], "SECOND " + ftin(h.lv["second"])), (h.lv["attic"], "ATTIC " + ftin(h.lv["attic"])), (h.ridge, "RIDGE " + ftin(h.ridge)), (h.lv["grade"], "GRADE " + ftin(h.lv["grade"]))) + tuple(extra):
        v.level(x, z, t_)


def sections(h, proj):
    out = []; s = S316; D = h.D; W, a, b, b2 = zones(h); hx0, hx1, gw, by0, by1, tip = gallery(h)
    xm = h.L / 2 + 1.0                                     # just east of the basement partition on the centre line
    gi = lambda x: h.grid.index(x) + 1
    win = (-24, -21); size = (100 * s, 98 * s); s2 = S18; size2 = (92 * s2, 98 * s2); win2 = (-20, -21)
    A = Sheet("A-301", "Sections through great hall", proj)
    v = View(A, f"Section A, north-south through the great hall at x = {ftin(xm)} (looking west)", (1.0, 2.2), size, win, s, '3/16" = 1\'-0"'); ns_section(h, v, xm)
    section_levels(h, v, D + 12.5)
    v.dim((6, 0), (6, h.lv["hall_ceiling"]), 6, "y", h=.09); v.dim((D - 4, h.lv["basement"]), (D - 4, h.lv["basement"] + 12), D - 4, "y", h=.09)
    v.dim((0, -20), (D, -20), -19.4, h=.09)
    v.note((2, 15), (-22, 30), "Two-storey window in the plane of the cellular glass", .09); v.note((-12, 8), (-22, 24), "Hall pier beyond, solid granite", .09)
    v.note((7, h.rib_intrados(7) + 1.5), (-22, 46), "Twin-leaf sandstone rib beyond (grid " + str(gi(max(f for f in h.frames if f < xm))) + ")", .09)
    v.note((5, h.z_top(5) - .8), (-22, 54), "18 in lapped granite over 1 in drained cavity", .09)
    v.note((D / 2, 13.2), (D / 2 - 9, 19.5), "Bridge on two G1 girders, wall to wall", .09)
    g6 = h.hall_lines[0]
    v2 = View(A, f"Section A2 at grid {gi(g6)}, the hall frame (looking west)", (20.1, 2.2), size2, win2, s2, '1/8" = 1\'-0"'); ns_section(h, v2, g6, labels=False)
    v2.note((D / 2, h.lv["attic"] - .9), (D / 2 + 3, h.lv["attic"] + 4), "T1 attic floor beam, full depth", .085); v2.note((D / 2 - 2.75, 12.75), (6, 6), "G1 bridge girders", .085)
    v2.note((-1.3, 6), (-18, 2), "C1 column in wall chase", .085); v2.note((D / 2, -8), (D / 2 + 4, -10), "C1 post, basement", .085)
    A.ptext(19.3, 22.6, "SECTION NOTES", .14, bold=True)
    from ..calcs.envelope import envelope; _xs = envelope(h)
    A.ptext(19.3, 22.25, "\n".join([
        "1. Gravity load path in service: granite, sandstone planks, steel rafters, C1 columns in the wall chases, footings on rock.",
        "2. Rafter shoes stand 10 mm proud of the stone rib. If the steel is ever lost, planks settle 10 mm onto the ribs, which then work as pointed arches springing at " + ftin(h.p["rib"]["spring_z"]) + ". Piers resist their thrust.",
        f"3. The great hall rises {ftin(h.lv['hall_ceiling'])} to a flat ceiling under the attic floor. The attic floor spans the full {ftin(D)} depth on T1 beams at grids {gi(h.hall_lines[0])} and {gi(h.hall_lines[1])}.",
        f"4. The bridge of the H gallery ({ftin(by1 - by0)} wide) crosses the hall at mid-depth on two G1 girders. The two spiral stairs pass the gallery tips over the entry, basement to attic.",
        "5. Rain falling at 45 degrees past the porch drip edge reaches the floor before it reaches the glass. Stronger wind-driven rain can wet the bottom of the glass. See the calculation report.",
        "6. Steel floor beams would be lost with the steel. The roof and walls do not rely on them.",
        "7. EXPOSED SANDSTONE (owner, 2026-12-18): the cross walls of the great hall and entry and of the attic rec room, and the basement cross walls beside the spiral stairs, are dressed sandstone left bare, "
        "floor to ceiling, joints raked in lime mortar; services move to the frame chases, floor boxes and ceilings (M-101). Their outer walls are bare too: "
        f"{_xs['wall']['cg_in']:g} in of cellular glass lies outside the sandstone, behind the granite skin (A-502), wall U {_xs['wall']['U']:.2f} W/m2K, the stone's face {_xs['wall']['t_si']:.0f} C at {_xs['t_out']} C. "
        f"The roof planks carry {h.p['roof']['cg_in']:g} in of it under the granite (U {_xs['roof']['U']:.3f}), and the basement floor {h.p['thermal']['base']['slab_cg_in']:g} in. Accepted risk: the glass has an 84-year record, not 10,000 years (A-502 note 1)."]), .11, wrap=110)
    out.append(A)
    gw_ = 27 if 27 in h.frames else h.frames[2]
    B_ = Sheet("A-302", "Sections through wing", proj)
    v = View(B_, f"Section B, north-south through the west wing at grid {gi(gw_)}, a frame line (looking west)", (1.0, 2.2), size, win, s, '3/16" = 1\'-0"'); ns_section(h, v, gw_)
    section_levels(h, v, D + 12.5)
    for z0 in (h.lv["basement"], h.lv["main"], h.lv["second"]): v.dim((3, z0), (3, z0 + 12), 3, "y", h=.085)
    v.dim((0, -20), (D / 2, -20), -19.4, h=.09); v.dim((D / 2, -20), (D, -20), -19.4, h=.09)
    v.note((D / 2, 6), (D / 2 + 4, 9.5), "C1 post at mid-depth", .085); v.note((D / 2, 20), (D / 2 + 4, 22.5), "C1 post in the suite party wall", .085)
    v.note((-8, 12), (-22, 26), "Wing pier, solid granite", .085)
    xw = (h.frames[0] + h.frames[1]) / 2
    v2 = View(B_, f"Section B2 through the west wing at x = {ftin(xw)}, between frames (looking west)", (20.1, 2.2), size2, win2, s2, '1/8" = 1\'-0"'); ns_section(h, v2, xw, labels=False)
    v2.note((-1.5, 6), (-18, 3), "Window cut", .085)
    B_.ptext(19.3, 22.6, "SECTION NOTES", .14, bold=True)
    B_.ptext(19.3, 22.25, "\n".join([
        "1. Section B is cut on a frame line, through the rib, the steel frame and the piers. Section B2 is cut between frames, through the windows.",
        f"2. Outside wall, outside in: {h.p['stone_unit']['wall']['t']:g} in granite skin, {h.p['stone_unit']['wall']['drain']:g} in drained gap, {h.p['stone_unit']['wall']['cavity'] - h.p['stone_unit']['wall']['drain']:g} in cellular glass, {h.ts * 12:.0f} in sandstone, then a service layer and drywall ({h.fin * 12:.1f} in) in the finished rooms; bare sandstone in the hall, entry and rec room (A-502).",
        f"3. Floors in the wings: B2 (main), B1 (second and attic) span to C1 posts at mid-depth, {ftin(D / 2)} from each wall. The posts stand inside the party wall between the north and south suites and on granite pads in the basement.",
        "4. The rib haunches stand in the attic rooms between the floor and the roof planks, finished as exposed sandstone.",
        "5. The insulation is the cellular glass outside the sandstone, so the stone stays warm and dries to the room; the service layer needs no insulation or vapour barrier. Accepted risk: see A-502 note 1. Energy model by others.",
        "6. The ledge between pier footing and basement cut must be sound, unfractured rock. Geotechnical engineer to confirm."]), .11, wrap=110)
    out.append(B_)
    C = Sheet("A-303", "Longitudinal section", proj); yc = 20.0 if 20.0 < by0 else by0 - 2
    v = View(C, f"Section C, east-west at y = {ftin(yc)} (looking north)", (2.0, 2.6), (139 * s, 98 * s), (-12, -22), s, '3/16" = 1\'-0"'); ew_section(h, v, yc)
    for z_, t_ in ((h.lv["basement"], "BASEMENT " + ftin(h.lv["basement"])), (h.lv["main"], "MAIN 0'-0\""), (h.lv["second"], "SECOND " + ftin(h.lv["second"])), (h.lv["attic"], "ATTIC " + ftin(h.lv["attic"]))): v.level(118.5, z_, t_)
    zt_ = h.z_top(yc); grid_lines(h, v, -19, zt_ + 4.2, zt_ + 6.0)
    v.dim((xm + 4, 0), (xm + 4, h.lv["hall_ceiling"]), xm + 4, "y"); v.chain([0, W, a, b, b2, h.L], zt_ + 2.6, zt_ + 1.0, h=.075)
    C.ptext(2.0, 1.9, f"The two cross walls and the two gables are full-height stone from rock to roof. They brace the house north-south and carry the roof planks directly. The cut passes through the H gallery legs; the bridge (y = {ftin(by0)} to {ftin(by1)}) and the two spiral stairs are beyond.", .12, wrap=200)
    out.append(C)
    return out
