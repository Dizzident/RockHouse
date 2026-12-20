"""Walkway concept (H gallery, spirals in the front corners): every dimension the Blender build, the plan diagrams and the checks share.
Pure python, feet, house coordinates (x east, y north, z up; main floor z 0). Measured off out/rockhouse.blend (v2, 2026-12-20):
bare sandstone faces of the hall bay at x 38.0 and 74.0, north wall face y 50.0; the spiral wells (r 5.36) stand 1.24 ft off the cross walls."""
from math import cos, sin, radians, degrees, asin, sqrt, pi

WALL_W, WALL_E, WALL_N = 38.0, 74.0, 50.0        # stone faces of the hall bay (main and second floor; the basement's north face is drywall at 49.8)
WELL, CLEAR = 5.36, 1.24                          # well radius; today's gap from the west well rim to the cross wall's stone face
OLD = {"W": (44.6, 34.6), "E": (67.4, 34.6)}
NEW = {"W": (44.6, WALL_N - CLEAR - WELL), "E": (67.4, WALL_N - CLEAR - WELL)}     # (44.6, 43.4): same gap to the north wall as to the side wall
DY = NEW["W"][1] - OLD["W"][1]                    # the stairs, their rim guards and well linings move 8.8 ft north
STEP_OFF = {"W": (-153.5, -91.2), "E": (-88.8, -26.5)}   # model.stairs gaps at the second floor: the arc you step off onto the leg

# ---- second floor: the H (legs 6 ft from the bridge's inner edge to the cross wall; the bridge y 22-28 is unchanged)
LEG_X = {"W": (WALL_W, 44.7), "E": (67.3, WALL_E)}
BRIDGE = (44.7, 22.0, 67.3, 28.0)
TIP_BACK = 2.35                                   # each leg ends this far short of the well centre, as today's tips (34.6 - 32.25)
FASCIA = (5.36, 5.56)                             # oak band round the cut edge of the deck (today's gallery_well_fascia)
DECK = (12.1, 13.83, 14.0)                        # soffit, oak top, floor
OLD_TIP = 32.25


def arc(cx, cy, r, a0, a1, n=24):
    return [(cx + r * cos(radians(a0 + (a1 - a0) * i / n)), cy + r * sin(radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def ring_sector(cx, cy, r0, r1, a0, a1, n=24): return arc(cx, cy, r1, a0, a1, n) + arc(cx, cy, r0, a1, a0, n)


def circle(cx, cy, r, n=96): return arc(cx, cy, r, 0, 360, n)[:-1]


def rect(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def mirror(P): return [(112.0 - x, y) for x, y in P][::-1]


def leg_end(): return NEW["W"][1] - TIP_BACK


def leg_poly(side="W", n=40):
    """Plan of one new leg north of the bridge: from y 28 to the tip, its inner corner cut round the well (deck edge at FASCIA[1])."""
    cx, cy = NEW["W"]; r = FASCIA[1]; xi = LEG_X["W"][1]; ye = leg_end()
    a1, a2 = leg_angles()                         # where the inner edge meets the cut, where the tip meets it
    P = [(WALL_W, 28.0), (xi, 28.0)] + arc(cx, cy, r, a1, a2, n) + [(WALL_W, ye)]
    return P if side == "W" else mirror(P)


def leg_angles():
    cx, cy = NEW["W"]; r = FASCIA[1]; xi = LEG_X["W"][1]; ye = leg_end()
    return -degrees(pi / 2 - asin((xi - cx) / r)), -180 + degrees(asin((cy - ye) / r))


# ---- the north wall
WINDOWS = {"W71": (44.0, 1.75, 10.5), "W73": (68.0, 1.75, 10.5), "W61": (44.0, 15.75, 22.75), "W62": (56.0, 15.75, 22.75), "W63": (68.0, 15.75, 22.75)}
WIN_W, REVEAL = 9.0, (50.0, 52.0)                 # window width; the sandstone reveal, face to the stone's back (glass at 52.25)
FILLED = ("W71", "W73", "W61", "W63")             # option C
DOOR = (56.0, 9.0, 0.0, 10.5)                     # D01
COURSE = 1.75                                     # the hall's ashlar courses (21 in), from z 0
XDOORS = {"D16 (main, entry to breakfast)": ("E", 44.0, 47.0, 0.0), "D14 (basement, bar to plant room)": ("E", 45.0, 48.0, -14.0),
          "D21 (basement, wine cellar)": ("W", 26.5, 29.5, -14.0), "D10 (main, west corridor)": ("W", 21.5, 24.5, 0.0)}

# ---- the heater (rockhouse.heater as built in the blend)
HC = (56.0, 20.0); PIT_R = 10.1; COL_R = 1.6
PIERS = [(51.33, 11.9), (46.97, 17.58), (48.53, 25.63), (52.65, 28.73), (60.68, 11.9), (65.03, 17.58), (59.35, 28.73), (65.03, 22.42)]   # 2 ft square, r 9.35
HEARTH_PIER = (53.5, 17.5, 58.5, 22.5)
RING_BEAM = (7.5, 11.0, -4.75)                    # basement: ring beam under the pit (approx. radii), soffit z
# option D: a round sandstone wall on the pier ring, two arched openings
ROUND = dict(r0=8.35, r1=10.35, rm=9.35, z0=-14.0, z1=-4.75, open=((90.0, 4.0), (180.0, 4.0)), spring=-7.6, R=2.0, t=.6, n=9, key=(.25, .05))
TABLE = dict(r=5.4, z=-11.5, ped=4.3, stool_r=6.6, n_stools=10)

# ---- basement (the middle bay), footprints of the fixed pieces as built (feet)
B_FLOOR = -14.0; STORAGE_N = 25.25; BASE_N = 49.8
BAR = dict(back=(56.4, 47.9, 65.9, 49.9), body=(57.1, 43.3, 64.3, 45.3), pivot=(61.15, 49.9), to=(WALL_E, 31.5), rot=-90.0, region=(55.5, 40.3, 67.0, 50.2))
VAULT_N = dict(rect=(38.7, 47.9, 52.5, 49.9), dx=10.4)          # wine wall on the north wall: to the middle, between the stairs
VAULT_W = dict(rect=(38.7, 42.0, 40.4, 47.9), dy=-12.0)         # its return on the west wall: south, clear of D21
VAULT_S = dict(rect=(38.7, 18.7, 40.4, 25.6))                   # stays
TASTING = (42.3, 20.3, 47.2, 22.6)
LOUNGE = dict(region=(52.8, 29.5, 61.6, 41.5), dy_D=2.5)        # sofa, club chairs, coffee table, rug: stay (D: 2.5 ft north, off the round wall)


def bar_xf(p):
    """The bar group turned to stand along the east wall: plan point p -> p'."""
    a = radians(BAR["rot"]); dx, dy = p[0] - BAR["pivot"][0], p[1] - BAR["pivot"][1]
    return (BAR["to"][0] + dx * cos(a) - dy * sin(a), BAR["to"][1] + dx * sin(a) + dy * cos(a))


def rect_xf(r, f):
    P = [f((r[0], r[1])), f((r[2], r[3]))]; return (min(p[0] for p in P), min(p[1] for p in P), max(p[0] for p in P), max(p[1] for p in P))


def fixed_pieces(opt):
    """Fixed footprints in the basement bay (stairs excluded): name -> rect."""
    if opt == "A":
        return {"bar": BAR["body"], "back bar": BAR["back"], "wine wall N": VAULT_N["rect"], "wine wall W": VAULT_W["rect"], "wine wall S": VAULT_S["rect"], "tasting": TASTING}
    d = {"bar": rect_xf(BAR["body"], bar_xf), "back bar": rect_xf(BAR["back"], bar_xf),
         "wine wall N": (VAULT_N["rect"][0] + VAULT_N["dx"], VAULT_N["rect"][1], VAULT_N["rect"][2] + VAULT_N["dx"], VAULT_N["rect"][3]),
         "wine wall W": (VAULT_W["rect"][0], VAULT_W["rect"][1] + VAULT_W["dy"], VAULT_W["rect"][2], VAULT_W["rect"][3] + VAULT_W["dy"]), "wine wall S": VAULT_S["rect"]}
    if opt != "D": d["tasting"] = TASTING
    return d


def stairs(opt): return OLD if opt == "A" else NEW


# ---- cameras: eye, target (feet), lens (mm), shift_y, exposure; identical for every option
EYE = 5.5
CAMERAS = {
    "entry": ((56.0, 47.0, EYE), (56.0, 10.0, EYE), 18, .12, .55),
    "entry_wide": ((56.0, 47.0, EYE), (56.0, 10.0, EYE), 11, .10, .55),
    "bridge": ((56.0, 27.3, 14.0 + EYE), (56.0, 50.0, 14.0 + EYE), 13, -.10, .55),
    "gallery": ((41.4, 6.5, 14.0 + EYE), (41.4, 50.0, 14.0 + EYE), 15, .0, .55),
    "basement": ((56.0, 46.2, B_FLOOR + EYE), (56.0, 15.0, B_FLOOR + EYE), 15, .0, .9),
    "basement_stairs": ((62.0, 35.0, B_FLOOR + EYE), (44.6, 44.5, B_FLOOR + 3.6), 15, .0, .9),
}
OPTIONS = {"A": "Today", "B": "H walkway, corner stairs, north windows kept", "C": "As B, corner windows filled with stone",
           "D": "As B, round stone room under the pit"}
OUT = "/games/Projects/RockHouse/out/walkway_concepts"
