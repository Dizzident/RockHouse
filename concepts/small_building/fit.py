"""What stands in and around the stones of each building: openings with their glass and door, lining, chimney, furniture. One list, used by the sheets (draw.py) and the pictures (scene.py).
Feet; x east from the middle, y north from the outer south face, z up from the floor."""
import numpy as np
import shell as SH
from shell import B, M_

LINE = .85                                                   # gap, insulation and finish inside an outer wall, ft
LOFT_Z = 7.6                                                 # top of C's loft deck


def openings(h):
    """face, from, to (ft along the face: x for S and N, y for the gables), sill, head."""
    O = h.open; top = lambda o: min(o[3], h.head); out = [(s, h.x0 + (1 + o[0]) * M_, h.x0 + (1 + o[1]) * M_, o[2], top(o)) for s in "SN" for o in O[s][0]]
    return out + [(f, o[0] * M_, o[1] * M_, o[2], top(o)) for i, f in ((0, "W"), (1, "E")) for o in O["walls"][i]]


def inner(h):
    """The room inside the stone (A) or inside the lining (B, C): x0, y0, x1, y1."""
    return (h.X[0] + M_ / 2, M_, h.X[1] - M_ / 2, h.D - M_)


def lined(h):
    x0, y0, x1, y1 = inner(h); return (x0 + LINE, y0 + LINE, x1 - LINE, y1 - LINE)


def furniture(name, h):
    return [(q[0], *map(float, q[1:7]), q[7]) for q in _furniture(name, h)]


def _furniture(name, h):
    """(what, x0, y0, z0, x1, y1, z1, material)"""
    if name.startswith("A"): return []
    x0, y0, x1, y1 = lined(h); ym = h.D / 2; F = [("hearth", x0, ym - 1.5, 0, x0 + 2.6, ym + 1.5, .12, "granite_in"), ("stove", x0 + .35, ym - .9, .15, x0 + 2.0, ym + .9, 2.7, "steel_dark"), ("flue", x0 + .85, ym - .25, 2.7, x0 + 1.35, ym + .25, h.head + (.8 if name == "B" else 2.0), "steel_dark")]
    if name == "B":
        F += [("daybed", x1 - 2.8, y1 - 6.6, .4, x1, y1, 1.5, "oak_x"), ("mattress", x1 - 2.7, y1 - 6.5, 1.5, x1 - .1, y1 - .1, 2.0, "wool"), ("desk", x0 + .2, y1 - 2.2, 2.3, x0 + 5.6, y1, 2.45, "oak_x"), ("chair", x0 + 2.2, y1 - 3.6, 0, x0 + 3.6, y1 - 2.4, 1.5, "oak_x"),
              *[("desk_leg", x, y, 0, x + .15, y + .15, 2.3, "brushed_steel") for x in (x0 + .3, x0 + 5.35) for y in (y1 - 2.1, y1 - .25)]]
    if name == "C":
        px, py = x0 + 8.0, 13.1
        F += [("bath_wall", x0, py, 0, px - 2.9, py + .3, LOFT_Z - .5, "oak_z"), ("bath_door", px - 2.9, py + .06, 0, px - .4, py + .2, 6.8, "oak_door"), ("bath_wall", px - .4, py, 0, px, py + .3, LOFT_Z - .5, "oak_z"), ("bath_side", px - .3, py + .3, 0, px, y1, LOFT_Z - .5, "oak_z"),
              ("shower", x0, py + .3, 0, x0 + 2.8, y1, .2, "granite_in"), ("toilet", x0 + 3.4, y1 - 2.2, 0, x0 + 4.8, y1, 1.4, "white_ceramic"), ("basin", x0 + 5.6, y1 - 1.4, 2.4, x0 + 7.4, y1, 2.9, "white_ceramic"),
              ("counter_base", px + .1, y1 - 2.0, .3, x1, y1, 2.85, "oak_z"), ("counter", px + .1, y1 - 2.1, 2.85, x1, y1, 3.0, "granite_in"), ("sink", x0 + 9.2, y1 - 1.7, 3.0, x0 + 10.8, y1 - .4, 3.05, "brushed_steel"), ("cooktop", x1 - 2.6, y1 - 1.7, 3.0, x1 - .8, y1 - .3, 3.04, "steel_dark"), ("fridge", x1 - 2.2, y1 - 2.05, 0, x1 - .2, y1 - .1, 2.8, "stainless"),
              ("loft", x0, 9.9, LOFT_Z - .5, x1, y1, LOFT_Z, "oak_y"), ("loft_rail", x0, 9.95, LOFT_Z + 3.0, x1 - 2.2, 10.07, LOFT_Z + 3.15, "brushed_steel"), *[("loft_post", x, 9.95, LOFT_Z, x + .1, 10.05, LOFT_Z + 3.0, "brushed_steel") for x in (x0 + .1, x0 + 2.8, x0 + 5.6, x0 + 8.4, x1 - 2.3)],
              ("loft_shoe", x0, 9.97, LOFT_Z, x1 - 2.2, 10.05, LOFT_Z + .12, "brushed_steel"), *[("loft_bar", x, 9.99, LOFT_Z + .1, x + .05, 10.03, LOFT_Z + 3.0, "brushed_steel") for x in np.arange(x0 + .36, x1 - 2.25, .35)],   # bars under 4 in apart
              ("mattress", x0 + 3.0, 11.0, LOFT_Z, x0 + 8.0, y1 - .2, LOFT_Z + .6, "wool"), ("pillow", x0 + 3.3, y1 - 1.6, LOFT_Z + .6, x0 + 7.7, y1 - .4, LOFT_Z + .95, "bed_linen"),
              *[("ladder", x, 9.55, 0, x + .14, 9.8, LOFT_Z + 1.6, "oak_z") for x in (x1 - 2.0, x1 - .7)], *[("rung", x1 - 2.0, 9.6, .9 * k, x1 - .56, 9.75, .9 * k + .12, "oak_x") for k in range(1, 9)],
              ("sofa", x1 - 2.9, y0 + 1.4, .4, x1 - .1, y0 + 7.2, 1.5, "sofa_v3"), ("sofa_back", x1 - .8, y0 + 1.4, 1.5, x1 - .1, y0 + 7.2, 2.9, "sofa_v3"), ("table", x1 - 6.0, y0 + 3.0, 1.2, x1 - 4.0, y0 + 5.6, 1.4, "oak_y"),
              *[("table_leg", x, y, 0, x + .12, y + .12, 1.2, "brushed_steel") for x in (x1 - 5.85, x1 - 4.3) for y in (y0 + 3.15, y0 + 5.3)]]
    return F


def chimney(name, h):
    """Boxes of granite: a stack on the west gable at the ridge."""
    if name.startswith("A"): return []
    y = h.D / 2; top = max(p["m"].bounding_box()[5] for p in h.S); w = .9; z = top - 2.6; out = []
    x0 = h.X[0] - SH.M_ / 2; x1 = x0 + 2.2; x = (x0 + x1) / 2; d = (x1 - x0) / 2      # 2.2 ft deep, flush with the gable's outer face: a 1.8 ft stack on the middle of the wall tipped outward at 275 km/h
    while z < top + 2.0: out.append((x0, y - w, z, x1, y + w, z + 1.17)); z += 1.18
    out.append((x0 - .3, y - w - .3, z + .5, x1 + .3, y + w + .3, z + .85)); out += [(x + a * (d - .35) - .15, y + b * .55 - .15, z, x + a * (d - .35) + .15, y + b * .55 + .15, z + .5) for a in (-1, 1) for b in (-1, 1)]
    return out
