"""v3 house: its rooms, checked against the house rules and drawn. Everything in modules of 360 mm from the outer south-west corner, x east, y north; the stone openings come from blocks.openings.
python concepts/v3_house/plan.py   prints rooms, doors and rule checks and writes out/v3_house/plan.png"""
import math, sys
from collections import defaultdict
import numpy as np
from shapely.affinity import scale
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from blocks import BEST, DEEP, FRONT, M_, House, OUT as DIR, ROOT, SETBACK, openings
L = .72                                                          # lining inside an outer wall, modules (0.85 ft)
P = .34                                                          # partition, modules (4 3/4 in)
S0, N0, W0, E0 = 1 + L, 27 - L, 1 + L, 59 - L
FLOOR = {0: 0., 1: 10., 2: 18.}                                   # modules over the main floor
# name: level, boxes (x0, y0, x1, y1), use: hall = one passes through it
ROOMS = {
    "Kitchen": (0, [(W0, S0, 11, 14.8)], "open"), "Dining": (0, [(12, S0, 22, 14.8)], "open"), "Great hall": (0, [(23, 1.35, 37, 15)], "hall"), "Foyer": (0, [(23, 15, 37, 19), (27, 19, 37, N0)], "hall"),
    "West hall": (0, [(12, 14.8 + P, 22, 19)], "hall"), "Pantry": (0, [(W0, 14.8 + P, 11, 18.66)], ""), "Mudroom and laundry": (0, [(12, 19 + P, 22, N0)], ""), "Plant": (0, [(W0, 19, 11, N0)], ""), "Coats": (0, [(23, 19 + P, 27 - P, 21.2)], "closet"), "Powder": (0, [(23, 21.2 + P, 27 - P, N0)], "bath"),
    "Stair hall": (0, [(38, 14.8 + P, 48, N0)], "hall"), "Main bedroom": (0, [(38, S0, 48, 14.8), (49, S0, E0, 14.46)], "bed"), "Dressing": (0, [(49, 14.8, E0, 18.66)], "closet"), "Main bath": (0, [(49, 19, E0, N0)], "bath"),
    "Bedroom 2": (1, [(W0, S0, 11, 14.3)], "bed"), "Closet 2": (1, [(W0, 14.3 + P, 7.4, 18.6)], "closet"), "Bath 2": (1, [(W0, 18.6 + P, 7.4, N0)], "bath"), "Lobby 2": (1, [(7.4 + P, 14.3 + P, 11, N0)], "hall"),
    "Bedroom 3": (1, [(12, S0, 22, 13.8)], "bed"), "Bath 3": (1, [(12, 13.8 + P, 17.4, 21.5)], "bath"), "Lobby 3": (1, [(17.4 + P, 13.8 + P, 20.2, 21.5)], "hall"), "Closet 3": (1, [(20.2, 13.8 + P, 22, 21.5)], "closet"), "Gallery": (1, [(12, 21.5 + P, 22, N0)], "hall"),
    "Library landing": (1, [(23, 15, 37, N0)], "hall"), "Upper stair hall": (1, [(38, 13.8 + P, 48, 18.07)], "hall"), "Office": (1, [(38, S0, 48, 13.8)], ""), "Bedroom 4": (1, [(49, S0, E0, 13.8)], "bed"), "Dressing 4": (1, [(49, 13.8 + P, E0, 18.3)], "hall"), "Bath 4": (1, [(49, 18.3 + P, E0, N0)], "bath"),
    "Loft: games, screen, studio": (2, [(W0, 5, 11, 23), (12, 5, 22, 23), (23, 5, 37, 23)], ""), "Attic hall": (2, [(38, 11.7 + P, 48, 18.8)], "hall"), "Bath 5": (2, [(38, 5, 48, 11.7)], "bath"), "Bedroom 5": (2, [(49, 5, E0, 23)], "bed")}
# doors: (level, x, y, width, wall runs along: x or y, between)      in the partitions, and leaves in the stone openings
DOORS = [(0, 9.4, 14.97, 2.3, "x", "Pantry", "Kitchen"), (0, 11.5, 17, 2.4, "y", "West hall", "Pantry"), (0, 14.2, 19.17, 2.4, "x", "West hall", "Mudroom and laundry"), (0, 11.5, 23, 2.4, "y", "Mudroom and laundry", "Plant"), (0, 24.8, 19.17, 2.8, "x", "Foyer", "Coats"), (0, 27 - P / 2, 23, 2.2, "y", "Foyer", "Powder"),
         (0, 45.6, 14.97, 2.5, "x", "Stair hall", "Main bedroom"), (0, 50.7, 14.63, 2.3, "x", "Main bedroom", "Dressing"), (0, 56.7, 18.83, 2.3, "x", "Dressing", "Main bath"),
         (1, 11.5, 24, 2.5, "y", "Gallery", "Lobby 2"), (1, 9.67, 14.47, 2.4, "x", "Lobby 2", "Bedroom 2"), (1, 7.57, 16.4, 2.2, "y", "Lobby 2", "Closet 2"), (1, 7.57, 20.6, 2.2, "y", "Lobby 2", "Bath 2"), (1, 18.95, 21.67, 2.3, "x", "Gallery", "Lobby 3"), (1, 18.95, 13.97, 2.3, "x", "Lobby 3", "Bedroom 3"), (1, 17.57, 18.6, 2.2, "y", "Lobby 3", "Bath 3"),
         (1, 43, 13.97, 2.4, "x", "Upper stair hall", "Office"), (1, 48.5, 16, 2.5, "y", "Upper stair hall", "Dressing 4"), (1, 50.7, 13.97, 2.3, "x", "Dressing 4", "Bedroom 4"), (1, 56.7, 18.47, 2.3, "x", "Dressing 4", "Bath 4"),
         (2, 48.5, 14, 2.5, "y", "Attic hall", "Bedroom 5"), (2, 43, 11.87, 2.3, "x", "Attic hall", "Bath 5")]
if FRONT == "open":                                              # the front door set back between the two middle walls: the foyer, its cupboard and wash room, and the landing above end at the glass
    ROOMS |= {"Foyer": (0, [(23, 15, 37, 19), (27, 19, 37, SETBACK)], "hall"), "Coats": (0, [(23, 19 + P, 27 - P, 20.9)], "closet"), "Powder": (0, [(23, 20.9 + P, 27 - P, SETBACK - .4)], "bath"), "Library landing": (1, [(23, 15, 37, SETBACK)], "hall")}
if FRONT == "mirror":                                            # the foyer runs from wall to wall, oak wardrobe west and bench east; the wash room opens from the west hall beside the mudroom, where washer and dryer stand on each other; the walls beside the set-back glass are lined
    ROOMS |= {"Foyer": (0, [(23, 15, 37, SETBACK)], "hall"), "Library landing": (1, [(23, 15, 37, SETBACK)], "hall"), "Powder": (0, [(19 + P, 19 + P, 22, 23.7)], "bath"), "Mudroom and laundry": (0, [(12, 19 + P, 19, N0), (19, 23.7 + P, 22 - L, N0)], ""), "Gallery": (1, [(12, 21.5 + P, 22, SETBACK), (12, SETBACK, 22 - L, N0)], "hall"), "Stair hall": (0, [(38, 14.8 + P, 48, SETBACK), (38 + L, SETBACK, 48, N0)], "hall"),
              "Bath 2": (1, [(W0, 18.6 + P, 8., N0)], "bath"), "Closet 2": (1, [(W0, 14.3 + P, 8., 18.6)], "closet"), "Lobby 2": (1, [(8. + P, 14.3 + P, 11, N0)], "hall")}; del ROOMS["Coats"]
    DOORS = [q for q in DOORS if "Coats" not in q and "Powder" not in q]; DOORS = [(l, 8. + P / 2, *q) if x == 7.57 else (l, x, *q) for l, x, *q in DOORS] + [(0, 20.5, 19.17, 2.3, "x", "West hall", "Powder")]
OPENINGS = [("Kitchen", "Dining"), ("Dining", "Great hall"), ("West hall", "Foyer"), ("Foyer", "Great hall"), ("Foyer", "Stair hall"), ("Gallery", "Library landing"), ("Library landing", "Upper stair hall"), ("Loft: games, screen, studio", "Attic hall"), ("Lobby 3", "Closet 3"), ("Stair hall", "Upper stair hall"), ("Upper stair hall", "Attic hall")]
OUT = [(0, 30, "N", "Foyer"), (0, 17, "N", "Mudroom and laundry"), (0, 30, "S", "Great hall")]
T = .255 / .36                                                   # a tread, modules
# flights: level it leaves, x0, x1, y of its foot, +1 north or -1 south, treads, z of its foot and of its head in modules; and the landings between (level, box, z)
FLIGHTS = [(0, 45, 48, 23.74 - 8 * T, 1, 8, 0., 5.), (0, 38, 41, 23.74, -1, 8, 5., 10.), (1, 45, 48, 23.06 - 7 * T, 1, 7, 10., 10 + 8 * 8 / 15), (1, 38, 41, 23.06, -1, 6, 10 + 8 * 8 / 15, 18.)]; LAND = [(0, (38, 23.74, 48, N0), 5.), (1, (38, 23.06, 48, 25.7), 10 + 8 * 8 / 15)]


def area(n): return sum((c - a) * (d - b) for a, b, c, d in ROOMS[n][1]) * M_ * M_
def finished(): return sum(area(n) for n, r in ROOMS.items() if n != "Plant")
def level(l): return sum(area(n) for n, r in ROOMS.items() if r[0] == l and n != "Plant")


def rules():
    """The house rules, as far as a plan can show them. Returns the failures."""
    near = defaultdict(set); bad = []
    for d in DOORS: near[d[5]].add(d[6]); near[d[6]].add(d[5])
    for a, b in OPENINGS: near[a].add(b); near[b].add(a)
    use = {n: r[2] for n, r in ROOMS.items()}
    for n in ROOMS:                                                      # every room is reached from a hall; closets and baths may open from their own bedroom; the kitchen, dining and great hall are one open space; pantry from the hall, plant through the mudroom
        if use[n] == "hall" or any(use[m] == "hall" for m in near[n]): continue
        if use[n] in ("bath", "closet") and any(use[m] in ("bed", "closet") for m in near[n]): continue
        if n in ("Kitchen", "Plant"): continue                           # kitchen: open to the dining room and the great hall (owner's choice in v2); plant: through the mudroom
        bad.append(f"{n} is not off a hall")
    for l in range(3):
        R = [(n, box(*b)) for n, r in ROOMS.items() if r[0] == l for b in r[1]]; bad += [f"{a} overlaps {b}" for i, (a, p) in enumerate(R) for b, q in R[i + 1:] if a != b and p.intersection(q).area > 1e-6]
    seen, todo = {"Foyer"}, ["Foyer"]
    while todo:
        for m in near[todo.pop()]: seen.add(m) or todo.append(m) if m not in seen else None
    bad += [f"{n} cannot be reached" for n in ROOMS if n not in seen]
    O = openings(BEST["bays"], BEST["D"]); g = np.cumsum([0, *BEST["bays"]])
    for n, (l, B, u) in ROOMS.items():                                      # bedrooms: a window to escape by, sill at most 1 m over the floor and 7 m over the ground (the ground 0.3 m under the main floor)
        if u != "bed": continue
        ok = False
        for x0, y0, x1, y1 in B:
            W = [(o[2] / M_, o[3] / M_) for i, bay in enumerate(O["S"]) for o in bay if y0 < 2 and x0 - .01 <= g[i] + 1 + o[0] and g[i] + 1 + o[1] <= x1 + 1] + [(o[2] / M_, o[3] / M_) for i, x in ((0, W0), (5, E0)) for o in O["walls"][i] if min(abs(x0 - x), abs(x1 - x)) < .01 and y0 <= o[0] and o[1] <= y1]
            ok |= any((s - FLOOR[l]) * .36 <= 1. and s * .36 + .3 <= 7. and s >= FLOOR[l] - .01 and t > FLOOR[l] + 3 for s, t in W)
        if not ok: bad.append(f"{n} has no window to escape by")
    for l, x0, x1, y, s, n, z0, z1 in FLIGHTS:
        r = (z1 - z0) * 360 / (n + 1); bad += [f"flight at {x0}: riser {r:.0f} mm"] if not 125 <= r <= 200.1 else []; bad += ["flight too narrow"] if (x1 - x0) * .36 < .86 else []
    return bad + (toilets() if FRONT == "mirror" else [])


FURN = {0: [("r", W0, 1.9, 3.5, 10.2), ("r", W0, 10.3, 3.9, 12.9), ("r", W0, 12.9, 3.9, 14.8), ("r", 3.9, 13, 8.1, 14.8), ("r", 4.3, 13, 7.7, 14.7), ("r", 6, 3.2, 8.9, 9.9), ("r", 6.5, 5.4, 7.6, 7.5), *[("c", 9.6, 4.1 + 1.6 * i, .42) for i in range(4)], ("r", 15.6, 4.2, 18.4, 11.4), *[("r", x, 4.7 + 1.65 * i, x + 1.2, 5.9 + 1.65 * i) for x in (14.2, 18.6) for i in range(4)], ("r", 13.6, 13.4, 20.4, 14.7),
                ("c", 35.2, 7.5, 1.45), ("c", 35.2, 7.5, 1.1), ("r", 25.4, 12, 33, 14.4), ("r", 25.4, 14.4, 33, 14.95), ("r", 34.4, 2.2, 36.8, 4.4), ("r", 34.4, 10.8, 36.8, 13), ("r", 27.2, 6.3, 31.2, 8.9), ("r", 35.6, 20.4, 36.9, 25.2), ("r", 23.2, 24.9, 24.9, 26.1), ("c", 25.7, 25.4, .5),
                ("r", 20.3, 19.6, 22, 26.1), ("r", 15.9, 19.4, 18, 21.2), ("r", 18, 19.4, 20.1, 21.2), ("r", 1.75, 17.4, 8.5, 18.66), ("c", 3, 25, .95), ("c", 5.4, 25, .95), ("r", 6.8, 24.2, 10.4, 26), ("r", 2, 19.11, 6.5, 20.26),
                ("r", 52.6, 4.3, 58.2, 9.7), ("r", 57, 3, 58.2, 4.2), ("r", 57, 9.8, 58.2, 11), ("r", 38.2, 3.4, 40.6, 5.8), ("r", 38.2, 8.4, 40.6, 10.8), ("r", 38.3, 13.4, 43.6, 14.7), ("r", 49.2, 17.06, 55.2, 18.66), ("r", 49.2, 19, 54.9, 20.76), ("r", 49.05, 22.6, 51.5, 26.2), ("e", 54.1, 25, 4.6, 2.1)],
        1: [("r", 2.9, 8.5, 7.1, 14.2), ("r", 1.8, 13, 2.8, 14.2), ("r", 7.2, 13, 8.2, 14.2), ("r", 1.8, 14.7, 3.5, 18.55), ("e", 3.2, 25.1, 2.6, 1.8), ("r", 5.4, 23.6, 7.35, 26.2), ("r", 1.8, 19.1, 3.2, 21.8), ("e", 2.5, 22.9, 1.5, 1.2), ("r", 12.1, 4.4, 17.8, 8.8), ("r", 12.1, 3.2, 13.2, 4.3), ("r", 12.1, 8.9, 13.2, 10), ("r", 12.1, 14.3, 14.6, 17), ("r", 12.1, 17.4, 13.6, 21.4),
            ("r", 23.1, 15.4, 24.2, 21.4), ("r", 35.8, 18.7, 36.9, 25.9), ("r", 25.4, 22.8, 27.4, 24.9), ("r", 32.6, 22.8, 34.6, 24.9), ("c", 30, 23.8, .8), ("r", 45.9, 3.6, 47.9, 10.2), ("r", 38.1, 2.4, 39.2, 12.8), ("r", 40.6, 11.8, 41.8, 13.7), ("r", 52.9, 8, 57.1, 13.7), ("r", 51.8, 12.5, 52.8, 13.7), ("r", 57.2, 12.5, 58.2, 13.7), ("r", 52, 14.2, 58.2, 15.9), ("r", 49.2, 18.7, 54.6, 20.3), ("r", 49.05, 22.2, 51.6, 26.2), ("e", 54.6, 25, 4.4, 2)],
        2: [("r", 24.2, 6, 33, 8.2), ("c", 34.55, 7.5, .64), ("r", 26, 20.4, 34, 20.7), ("r", 14.2, 10.2, 19.8, 13.4), ("r", 1.9, 6.4, 3.7, 11.4), ("r", 6.4, 5.2, 10.8, 6.8), ("r", 52.2, 5.3, 56.4, 11), ("r", 49.2, 21, 57.4, 22.8), ("r", 38.3, 5.3, 43, 7.4), ("r", 46.2, 7.6, 47.9, 11.4)]}

def swap(l, gone, new): FURN[l] = [q for q in FURN[l] if q not in gone] + new
POCKET = {"Powder"} if FRONT == "mirror" else set()                # doors that slide into the wall
if FRONT in DEEP:                                                # clear of the set-back glass: bench and chairs along the bare walls
    swap(0, [("r", 35.6, 20.4, 36.9, 25.2)], [("r", 35.6, 20.4, 36.9, 24)]); swap(1, [("r", 35.8, 18.7, 36.9, 25.9), ("r", 25.4, 22.8, 27.4, 24.9), ("r", 32.6, 22.8, 34.6, 24.9), ("c", 30, 23.8, .8)], [("r", 34.4, 18.7, 36.7, 21.), ("r", 34.4, 22.3, 36.7, 24.6), ("c", 35.9, 21.65, .47)])
if FRONT == "mirror":
    swap(0, [("r", 23.2, 24.9, 24.9, 26.1), ("c", 25.7, 25.4, .5), ("r", 20.3, 19.6, 22, 26.1), ("r", 15.9, 19.4, 18, 21.2), ("r", 18, 19.4, 20.1, 21.2), ("e", 54.1, 25, 4.6, 2.1)], [("r", 23.05, 19.25, 24.8, 24.6), ("r", 21.15, 19.92, 22, 21.62), ("r", 19.1, 24.15, 21.2, 26.2), ("r", 15.6, 19.4, 18.9, 20.7), ("e", 54, 25, 4.6, 2.1)])
    swap(1, [("e", 3.2, 25.1, 2.6, 1.8), ("r", 5.4, 23.6, 7.35, 26.2), ("r", 1.8, 19.1, 3.2, 21.8), ("e", 2.5, 22.9, 1.5, 1.2), ("e", 54.6, 25, 4.4, 2)], [("r", 1.75, 23.2, 3.9, 26.25), ("r", 6.5, 21.9, 7.95, 25.2), ("e", 54, 25.05, 4.2, 1.9)])

# the toilets of the "mirror" front, the one that is built: level, the middle of its back on the wall (modules), the way it looks. rooms.py places them
# from here and the drawing shows them from here
WC = {"Powder": (0, 20.6, 23.7, "S"), "Main bath": (0, 58.28, 22.25, "W"), "Bath 2": (1, 4.88, 18.94, "N"), "Bath 3": (1, 15.8, 14.14, "N"), "Bath 4": (1, 58.28, 23.56, "W"), "Bath 5": (2, 45.0, 5.0, "N")}
AHEAD = {"N": (0, 1), "S": (0, -1), "E": (1, 0), "W": (-1, 0)}


def wc_box(n, half, v0, v1):
    """A box at a toilet: `half` to each side of its centre line, from v0 to v1 out from the wall (feet in, modules out)."""
    _, x, y, out = WC[n]; dx, dy = AHEAD[out]; h, a, b = half / M_, v0 / M_, v1 / M_
    X_, Y_ = (x + dx * a - dy * h, x + dx * b + dy * h), (y + dy * a - dx * h, y + dy * b + dx * h); return box(min(X_), min(Y_), max(X_), max(Y_))


if FRONT == "mirror":
    for n, (l, x, y, out) in WC.items(): b = wc_box(n, .65, 0, 2.4).bounds; FURN[l] = FURN[l] + [("e", (b[0] + b[2]) / 2, (b[1] + b[3]) / 2, b[2] - b[0], b[3] - b[1])]


HIGH = {(0, 11.5, 17), (1, 17.57, 18.6), (1, 48.5, 16)}          # leaves that hang on the north (or east) jamb, as rooms.DOORS has them; the others on the south (or west)


def leaf(l, x, y, w, q, b):
    """An open door's leaf as drawn: from its hinge, at a right angle to its wall, into the room b: the hinge, the leaf's end, the way from the hinge to the other jamb."""
    h = -1 if (l, x, y) in HIGH else 1
    if q == "x": sy = -1 if ROOMS[b][1][0][1] < y - .5 else 1; return (x - h * w / 2, y), (x - h * w / 2, y + sy * w), h
    sx = -1 if ROOMS[b][1][0][0] < x - .5 else 1; return (x, y - h * w / 2), (x + sx * w, y - h * w / 2), h


def toilet_room(n):
    """What stands near a toilet: its floor, the FURN shapes of its level but the toilets, and the open leaves."""
    l, x, y, out = WC[n]; own = [wc_box(m, .65, 0, 2.4).bounds for m in WC if WC[m][0] == l]; S = []
    floor = unary_union([box(*b) for b in ROOMS[n][1]])
    for q in FURN[l]:
        if q[0] == "r": S.append(("furniture", box(*q[1:])))
        elif q[0] == "c": S.append(("furniture", Point(q[1], q[2]).buffer(q[3], 64)))
        elif not any(abs(q[1] - (b[0] + b[2]) / 2) < 1e-6 and abs(q[2] - (b[1] + b[3]) / 2) < 1e-6 for b in own): S.append(("furniture", scale(Point(q[1], q[2]).buffer(1, 64), q[3] / 2, q[4] / 2)))
    S += [(f"the leaf of the door to {b}", LineString(leaf(l, x, y, w, q, b)[:2])) for k, x, y, w, q, a, b in DOORS if k == l and b not in POCKET]
    return floor, S


def toilets():
    """v2's rule (tests/test_design.py, test_toilets_have_room): 15 in from the centre line to anything beside a toilet, 21 in clear in front."""
    bad = []; tol = .02 / M_
    for n in WC:
        floor, S = toilet_room(n)
        for what, z in (("beside", wc_box(n, 1.25, 0, 2.4)), ("in front", wc_box(n, .65, 2.4, 4.15))):
            z = z.buffer(-tol, join_style=2)
            if not floor.contains(z): bad.append(f"{n}: the toilet has a wall {what}")
            bad += [f"{n}: {k} at {[round(v, 2) for v in s.bounds]} is too near the toilet, {what}" for k, s in S if z.intersects(s)]
    return bad


def draw(path):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    from matplotlib.patches import Circle, Ellipse, Polygon as MP, Rectangle
    h = House(); g = h.g; O = h.open; ink, soft, gran, sand, line = "#2f3336", "#8b9092", "#9ba0a3", "#d9cfbf", "#b9bdbd"; fig, ax = plt.subplots(2, 2, figsize=(25, 15.6)); fig.patch.set_facecolor("white"); inch = lambda m: round(m * M_ * 12); ft = lambda m: f"{inch(m) // 12} ft {inch(m) % 12} in"; short = lambda m: f"{inch(m) // 12}'{inch(m) % 12}\""
    def shape(A, p, **k): A.add_patch(MP(np.array(p.exterior.coords), closed=True, **k)) if p.geom_type == "Polygon" else [shape(A, q, **k) for q in p.geoms if q.geom_type == "Polygon"]
    for l, A, ttl in ((0, ax[0, 0], "Main floor"), (1, ax[0, 1], "Second floor"), (2, ax[1, 0], "Attic")):
        z = FLOOR[l]; cut = {0: 6, 1: 14, 2: 20}[l] * M_; inside = [o for o in ()]
        for i in range(6):                                                    # walls across the house
            H = [(o[0], o[1], o[2], len(o) == 5) for o in O["walls"][i] if o[2] < cut + .01 and (o[3] + (o[4] if len(o) == 5 else 0)) > cut - .01 and o[2] >= (z - .1) * M_]; y = 0 if l < 2 else 4.2; e = 28 - y
            for a, b, *_ in sorted(H) + [(e, e)]: A.add_patch(Rectangle((g[i], y), 1, a - y, fc=gran if i in (0, 5) else sand, ec=ink, lw=1.1)); y = b
            for a, b, s, arch in H:
                if s > z * M_ + .1: [A.plot([x, x], [a, b], color=ink, lw=.8) for x in (g[i], g[i] + .5, g[i] + 1)]
                elif arch: [A.plot([x, x], [a, b], color=soft, lw=.9, ls=(0, (5, 4))) for x in (g[i], g[i] + 1)]
        for s, y0 in (("S", 0), ("N", 27)):
            if l == 2: continue
            for i, B in enumerate(O[s]):
                x = g[i] + 1
                for o in sorted(o for o in B if o[2] < cut + .01 and o[3] > cut - .01) + [(h.g[i + 1] - g[i] - 1,) * 2]:
                    a, b = o[0], o[1]; A.add_patch(Rectangle((x, y0), g[i] + 1 + a - x, 1, fc=gran, ec=ink, lw=1.1)) if g[i] + 1 + a - x > .01 else None; x = g[i] + 1 + b
                    if b > a: [A.plot([g[i] + 1 + a, g[i] + 1 + b], [y, y], color=ink, lw=.8) for y in ((SETBACK + .05, SETBACK + .3, SETBACK + .55) if s == "N" and i == 2 and FRONT in DEEP else (y0 + .12, y0 + .5, y0 + .88))]
        if l == 2: [A.plot([x + d] * 2, [12, 16], color=ink, lw=.8) for x in (0, 59) for d in (.12, .5, .88)]; A.text(-.6, 14, "window", rotation=90, ha="center", va="center", fontsize=9, color=soft); A.text(60.6, 14, "window", rotation=90, ha="center", va="center", fontsize=9, color=soft)
        if l == 2:                                                            # the attic: walls seen where they rise through its floor; the slope begins at 5 ft of headroom
            for y in (5, 23): A.plot([1, 59], [y, y], color=soft, lw=1, ls=(0, (6, 4)))
            for y in (0, 28): A.plot([-.7, 60.7], [y + (-.9 if y == 0 else .9)] * 2, color=soft, lw=1)
        R = [box(*b) for r in ROOMS.values() if r[0] == l for b in r[1]]; clear = unary_union([box(a + 1, 1, b, SETBACK if a == g[2] and FRONT in DEEP else 27) for a, b in zip(g, g[1:])]) if l < 2 else unary_union([box(a + 1, 5, b, 23) for a, b in zip(g, g[1:])]); void = [box(23, 1.2, 37, 15)] if l == 1 else []; well = [box(38, 18.07, 48, N0)] if l == 1 else [box(38, 18.8, 48, 23)] if l == 2 else []
        D = [box(x - w / 2, y - .6, x + w / 2, y + .6) if q == "x" else box(x - .6, y - w / 2, x + .6, y + w / 2) for k, x, y, w, q, *_ in DOORS if k == l]; W = clear.difference(unary_union([r.buffer(.001, join_style=2) for r in R + void + well] + [box(20.19, 14, 20.21, 21.6)])); glazed = [box(g[i] + 1 + o[0], y, g[i] + 1 + o[1], y + 2) for s, y in (("S", 0), ("N", 26)) for i, B in enumerate(O[s]) for o in B if o[2] < cut + .01 and o[3] > cut - .01] + [box(x, o[0], x + 2, o[1]) for i, x in ((0, 0), (5, 58)) for o in O["walls"][i] if o[2] < cut + .01 and o[3] > cut - .01] if l < 2 else [box(0, 12, 2, 16), box(58, 12, 60, 16)]
        shape(A, W.difference(unary_union(D + glazed)), fc="#eceae5", ec=soft, lw=.7)
        for k, x, y, w, q, a, b in DOORS:
            if k != l: continue
            t = np.linspace(0, math.pi / 2, 20)
            if b in POCKET: A.add_patch(Rectangle((x - w / 2, y - .17), w, .34, fc="white", ec="none", zorder=3)); A.plot([x - w / 2 - .7, x + w / 2 - .7], [y, y], color=ink, lw=1.6, zorder=4); continue
            (qx, qy), (ex, ey), sg = leaf(l, x, y, w, q, b); A.plot([qx, ex], [qy, ey], color=ink, lw=1.2)                  # the leaf and the arc it sweeps
            A.plot(*((qx + sg * w * np.sin(t), qy + (ey - qy) * np.cos(t)) if q == "x" else (qx + (ex - qx) * np.cos(t), qy + sg * w * np.sin(t))), color=soft, lw=.7)
        for q in FURN[l]: A.add_patch(Rectangle(q[1:3], q[3] - q[1], q[4] - q[2], fc="none", ec=line, lw=1) if q[0] == "r" else Circle(q[1:3], q[3], fc="none", ec=line, lw=1) if q[0] == "c" else Ellipse(q[1:3], q[3], q[4], fc="none", ec=line, lw=1))
        for k, x0, x1, y, s, n, z0, z1 in FLIGHTS:
            if k == l or k == l - 1: [A.plot([x0, x1], [y + s * T * i] * 2, color=ink if k == l else soft, lw=.8) for i in range(n + 1)]; A.add_patch(Rectangle((x0, min(y, y + s * n * T)), x1 - x0, n * T, fc="none", ec=ink, lw=.9)); (A.annotate("", ((x0 + x1) / 2, y + s * (n * T - .3)), ((x0 + x1) / 2, y + s * .3), arrowprops=dict(arrowstyle="->", color=ink, lw=1)) if k == l else None)
        for k, b, _ in LAND: A.add_patch(Rectangle(b[:2], b[2] - b[0], b[3] - b[1], fc="none", ec=ink, lw=.9)) if k == l or k == l - 1 else None
        if l == 1: A.plot([23, 37], [15, 15], color=ink, lw=2); A.text(30, 8, "open to the great hall below", ha="center", va="center", color=soft, fontsize=11, style="italic"); A.plot([41, 45], [18.07, 18.07], color=ink, lw=2)
        for n, (k, B, u) in ROOMS.items():
            if k != l: continue
            b = B[-1] if n == "Foyer" else max(B, key=lambda q: (q[2] - q[0]) * (q[3] - q[1])); x, y = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2; w, d = b[2] - b[0], b[3] - b[1]; x, y = {"Kitchen": (7.5, 11.4), "Dining": (17, 2.9), "Great hall": (29.2, 10.6), "Main bedroom": (44.3, 7.5), "Stair hall": (43, 16.6), "Bedroom 2": (6, 5.4), "Bedroom 3": (17.2, 2.8), "Bath 3": (15.5, 20.7), "Lobby 2": (9.3, 22.6), "Lobby 3": (19, 17.6), "Bedroom 4": (54, 5.2), "Office": (42.8, 7), "Library landing": (30, 19.6), "Main bath": (54.4, 22.3), "Mudroom and laundry": (16.6, 23.4), "Plant": (6.2, 22.2), "Foyer": (31.6, 21.6), "Pantry": (5.4, 16.2), "Dressing": (54, 16.2), "Bath 2": (4.6, 22), "Bedroom 5": (54.6, 16.4), "Bath 5": (43.4, 8.5), "Dressing 4": (54.6, 17.1), "Loft: games, screen, studio": (30, 14.4), "Bath 4": (54.2, 22), **({"Foyer": (30, 20.4), "Library landing": (29.4, 18.6), "Mudroom and laundry": (15.7, 22.9), "Powder": (20.1, 20.75), "Bath 2": (4.7, 22.4), "Lobby 2": (9.7, 18.2)} if FRONT == "mirror" else {})}.get(n, (x, y)); small = area(n) < 88 or n in ("Pantry", "West hall", "Dressing", "Dressing 4", "Closet 2")
            size = "" if u == "closet" or area(n) < 88 or n.startswith("Loft") else f"\n{short(sum(q[2] - q[0] for q in B)) if n == 'Main bedroom' else short(w)} x {short(d)}"; A.text(x, y, n.replace(" and ", "\nand " if n.startswith("Mud") else " ") + ("" if small else size), ha="center", va="center", fontsize=8.5 if small else 10.5, color=ink, linespacing=1.25, rotation=90 if n in ("Closet 3", "Lobby 3", "Lobby 2") + (("Powder",) if FRONT == "mirror" else ()) else 0)
        A.set_title(f"{ttl}   {level(l):,.0f} sq ft", fontsize=17, color=ink, loc="left"); A.set_xlim(-2.8, 62); A.set_ylim(-3.6, 30); A.set_aspect("equal"); A.axis("off")
        if l == 0 and FRONT == "mirror":                                    # the doors to the lake terrace, open: the two middle lights of the great hall's window (export.lake_door)
            t = np.linspace(0, math.pi / 2, 20); w, yd = 2.56 / M_, .62 / M_
            for s in (-1, 1): A.plot([30 + s * w] * 2, [yd, yd - w], color=ink, lw=1.2); A.plot(30 + s * w - s * w * np.sin(t), yd - w * np.cos(t), color=soft, lw=.7)
        if l == 0:
            A.text(35.2, 5.3, "heater", ha="center", va="center", fontsize=8.5, color=ink)
            for a, b, t in ((0, 60, ft(60)),): A.annotate("", (a, -1.9), (b, -1.9), arrowprops=dict(arrowstyle="<->", color=soft)); A.text(30, -2.9, t + "   (lake side)", ha="center", color=ink, fontsize=11)
            A.annotate("", (-1.3, 0), (-1.3, 28), arrowprops=dict(arrowstyle="<->", color=soft)); A.text(-2.1, 14, ft(28), rotation=90, va="center", ha="center", color=ink, fontsize=11); [A.text(x, 28.6, t, ha="center", fontsize=10, color=ink) for x, t in ((30, "front door"), (17, "side door"))]; FRONT == "now" and [A.add_patch(Rectangle((27, 28), 6, 3.2, fc="none", ec=soft, lw=1)), *[A.add_patch(Rectangle((x, 30.3), .8, .8, fc=gran, ec=ink, lw=.8)) for x in (27, 32.2)]]; FRONT in DEEP and [A.plot([28.43, 28.43], [SETBACK, SETBACK - 3.14], color=ink, lw=1.2), A.plot(28.43 + 3.14 * np.sin(np.linspace(0, math.pi / 2, 30)), SETBACK - 3.14 * np.cos(np.linspace(0, math.pi / 2, 30)), color=soft, lw=.7), A.plot([23, 37], [28, 28], color=soft, lw=.8)]
    A = ax[1, 1]; cutx = 0.                                                 # section through the great hall, looking west: every stone of the wall behind, the outer walls and slabs cut
    for p in h.S:
        if p["part"] == "W2": shape(A, p["poly"], fc=sand if p["mat"] == "sandstone" else gran, ec="white", lw=1)
        elif p["kind"] in ("slab", "ridge") or p["part"] in "SN":
            m = p["m"].split_by_plane((1, 0, 0), cutx)[0]; b = p["m"].bounding_box()
            if b[0] < cutx < b[3]: C = p["m"].rotate((0, 90, 0)).slice(-cutx - .001) if False else None; q = p["m"].transform(np.array([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0]], float)).slice(cutx).to_polygons(); [A.add_patch(MP(r, closed=True, fc="#6f7477", ec="white", lw=.8)) for r in q]
    k = M_; [A.add_patch(Rectangle(((a) * k, z * k - .95), (b - a) * k, .95, fc="#c9b79c", ec=ink, lw=.7)) for a, b, z in ((1, SETBACK if FRONT in DEEP else 27, 0), (15, SETBACK if FRONT in DEEP else 27, 10), (1.7, 26.3, 18))]; [A.plot([a * k, b * k], [y0, y1], color="#5d8296", lw=2.4) for a, b, y0, y1 in ((.5, .5, 0, 18 * k), *(((SETBACK + .3, SETBACK + .3, 0, 17.2 * k),) if FRONT in DEEP else ()))]
    A.plot([15 * k] * 2, [10 * k, 10 * k + 3.5], color=ink, lw=1.6); [A.text(x * k, z * k, t, ha="center", fontsize=11, color=ink) for x, z, t in ((7.6, 13.6, "great hall, 21 ft high"), (20.8, 12.4, "library landing"), (22.6, 6.8, "foyer"), (14, 20.2, "loft"))]
    for z, t in ((-2, "sound rock, cleaned"), (0, "main floor"), (10, ft(10)), (18, ft(18)), ((h.P0 + 0)[1] / k * 0 + max(p["m"].bounding_box()[5] for p in h.S) / k, "ridge " + ft(max(p["m"].bounding_box()[5] for p in h.S) / k))): A.plot([-3.4 * k, -1.6 * k], [z * k] * 2, color=soft, lw=1); A.text(-3.6 * k, z * k, t, ha="right", va="bottom" if z == -2 else "center", fontsize=10, color=ink)
    A.plot([-6, 28 * k + 6], [-2 * k] * 2, color=ink, lw=2); A.set_title("Section through the great hall, looking west: each stone as modelled", fontsize=17, color=ink, loc="left"); A.set_xlim(-12, 28 * k + 8); A.set_ylim(-4, 41); A.set_aspect("equal"); A.axis("off")
    fig.suptitle(f"RockHouse v3 study: {finished():,.0f} sq ft of rooms, five bedrooms, {len(h.S)} stones, no steel in walls or roof", x=.03, ha="left", fontsize=22, color=ink); fig.tight_layout(rect=(0, 0, 1, .965)); fig.savefig(path, dpi=130); print(path)


if __name__ == "__main__":
    for n, (l, B, u) in ROOMS.items(): print(f"{l} {n:28s} {area(n):5.0f} ft2  " + " + ".join(f"{(c - a) * M_:.1f} x {(d - b) * M_:.1f}" for a, b, c, d in B))
    print("finished", round(finished()), "ft2:", [round(level(l)) for l in range(3)], "| rules broken:", rules() or "none")
    if "nodraw" not in sys.argv: draw(DIR / "plan.png")
