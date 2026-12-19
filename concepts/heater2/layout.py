"""Second round of heater concepts: the hall's fixed geometry and each option's plan, in feet (x east, y north, main floor z = 0).
Pure Python: read by the Blender scripts, the plan diagrams and the sizing, so all three draw the same thing."""
from math import cos, sin, pi, radians, asin

# ---------------------------------------------------------------- the hall as built (rockhouse.model, v2)
X0, X1, Y0, Y1 = 38.0, 74.0, 0.7, 49.3          # bare cross-wall faces, inner faces of the south and north walls
AX = 56.0                                          # the axis: front door D01 to the middle bay of the south glass
RIDGE_Y = 25.0
BAYS = [(39.5, 48.5), (51.5, 60.5), (63.5, 72.5)]  # two-storey glass, y -0.22, z 0-22.75
DOOR = (51.5, 60.5)                                # front entry D01 in the north wall
XDOORS = {"D15 library": ("W", 10.5, 14.0), "D10 west corridor": ("W", 25.5, 28.5), "D16 breakfast": ("E", 35.5, 38.5), "A01 kitchen arch": ("E", 3.0, 23.0)}
SPIRALS = [((44.6, 34.6), 5.36, "W"), ((67.4, 34.6), 5.36, "E")]     # well radius; the main-floor exits step off toward the axis
GALLERY = [(38.7, 0.7, 44.7, 32.25), (67.3, 0.7, 73.3, 32.25)]       # second floor, deck soffit z 12.1, floor 14
BRIDGE = (44.7, 22.0, 67.3, 28.0)
BEAMS_X = (50.0, 62.0)                             # main-floor beams and roof frames (twin stone rib leaves 48.5-51.5 and 60.5-63.5 above)
CHANDELIER = ((56.0, 11.35), 3.2)                  # rings of light at z 17 and 18.6
CEIL, ATTIC = 24.0, 28.0
ROUTE_MIN = 4.0                                    # clear walking width the brief asks for

# routes from the front door to every exit (polylines, ft): drawn on the plans and checked for clear width
ROUTES = {"to D15 library": [(56, 47), (51, 30), (46.5, 24), (41, 13.5), (38.4, 12.25)], "to D10 corridor": [(56, 47), (52.5, 33), (46, 28.5), (38.4, 27)],
          "to D16 breakfast": [(56, 47), (66, 44.6), (72.4, 41.6), (73.6, 38.0)], "to A01 kitchen": [(56, 47), (61, 30), (66.5, 24), (67.5, 18), (73.6, 13)],
          "to west spiral": [(56, 47), (52.5, 38), (50.5, 34.6)], "to east spiral": [(56, 47), (59.5, 38), (61.5, 34.6)],
          "to the south glass": [(56, 47), (61, 30), (66.5, 24), (66.5, 12), (64, 3)]}


def arc(cx, cy, r, a0, a1, n=24):
    return [(cx + r * cos(radians(a0 + (a1 - a0) * i / n)), cy + r * sin(radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def ring_sector(cx, cy, r0, r1, a0, a1, n=24):
    return arc(cx, cy, r1, a0, a1, n) + arc(cx, cy, r0, a1, a0, n)


def circle(cx, cy, r, n=48): return arc(cx, cy, r, 0, 360, n)[:-1]


def rect(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


# ---------------------------------------------------------------- 1: central hearth column
O1 = dict(c=(AX, RIDGE_Y), r=3.0, top=7.5, cap=.5, flat=2.72, hearth_r=5.0,            # drum 6 ft across, flat black faces N and S with the fire doors
          fb=dict(w=1.75, d=3.0, h=3.0, zf=1.5, door=(1.5, 1.75)), col_r=(1.3, 1.05), well_r=1.32, ring_r=5.5,
          bench=dict(r0=6.5, r1=8.0, a0=200, a1=340, z=1.5), chairs=[],
          rec=dict(side=3.5, wall=.67), path_ft=22.0, fuel=25)

# ---------------------------------------------------------------- 2: low view-wall hearth
O2 = dict(x=(38.0, 73.3), y=(0.7, 3.45), seat=1.5, block=(51.5, 60.5), block_top=2.75,
          fb=dict(w=5.0, d=1.5, h=1.4, zf=.75, glass=(4.5, .95)), sofa=((51.0, 14.0, 61.0, 17.0), "N"),
          chairs=[((46.4, 8.6, 49.0, 11.2), "W"), ((63.0, 8.6, 65.6, 11.2), "E")], table=(53.5, 9.5, 58.5, 12.0), rug=(45.5, 6.0, 66.5, 18.2),
          flue=dict(y_in=2.0, z_rake=10.0), path_ft=39.0, fuel=24)

# ---------------------------------------------------------------- 3: island on the entry axis
O3 = dict(x=(51.25, 60.75), y=(17.5, 21.0), top=4.5, col=(53.5, 19.25), col_r=(1.15, 1.0), fire_x=56.0,
          fb=dict(w=2.25, d=2.0, h=2.4, zf=1.2, door=(1.75, 1.45)), rec=dict(side=3.5, wall=.67),
          sofas=[((47.0, 6.5, 50.0, 15.5), "W"), ((62.0, 6.5, 65.0, 15.5), "E")], table=(53.0, 9.0, 59.0, 12.5), rug=(46.0, 5.0, 66.0, 16.5),
          path_ft=21.5, fuel=22)

# ---------------------------------------------------------------- 4: sunken hearth under the ring
O4 = dict(c=(AX, 12.0), r_out=5.75, r_curb=5.25, curb_top=1.0, bench=(3.9, 5.25), seat=-.42, floor=-1.75, drum_r=1.6, drum_top=3.0, flat=1.4,
          fb=dict(w=1.5, d=1.75, h=2.25, zf=0.0, door=(1.1, 1.3)), entry=(90.0, 20.0),
          flue=dict(y_in=6.0, z_rake=10.0), path_ft=46.0, fuel=17)


def footprints(k):
    """Plan shapes of option k: list of (kind, polygon) with kind in heater, bench, column, seat, table, rug, hearth, deck, pit."""
    S = []
    if k == 1:
        o = O1; cx, cy = o["c"]; b = o["bench"]
        S += [("deck", circle(cx, cy, o["ring_r"])), ("hearth", circle(cx, cy, o["hearth_r"])), ("heater", circle(cx, cy, o["r"])), ("column", circle(cx, cy, o["col_r"][0]))]
        S += [("bench", ring_sector(cx, cy, b["r0"], b["r1"], b["a0"], b["a1"]))] + [("seat", rect(*q)) for q, _ in o["chairs"]]
    if k == 2:
        o = O2; S += [("bench", rect(o["x"][0], o["y"][0], o["x"][1], o["y"][1])), ("heater", rect(o["block"][0], o["y"][0], o["block"][1], o["y"][1])), ("rug", rect(*o["rug"])),
                      ("seat", rect(*o["sofa"][0])), ("table", rect(*o["table"]))] + [("seat", rect(*q)) for q, _ in o["chairs"]]
    if k == 3:
        o = O3; S += [("rug", rect(*o["rug"])), ("heater", rect(o["x"][0], o["y"][0], o["x"][1], o["y"][1])), ("column", circle(*o["col"], o["col_r"][0])), ("table", rect(*o["table"]))]
        S += [("seat", rect(*q)) for q, _ in o["sofas"]]
    if k == 4:
        o = O4; cx, cy = o["c"]; a, h = o["entry"]
        S += [("pit", circle(cx, cy, o["r_out"])), ("bench", ring_sector(cx, cy, o["bench"][0], o["r_curb"], a + h, a + 360 - h)), ("heater", circle(cx, cy, o["drum_r"]))]
    return S


NAMES = {1: "1_hearth_column", 2: "2_view_hearth", 3: "3_axis_island", 4: "4_sunken_hearth"}
TITLES = {1: "Central hearth column", 2: "Low view-wall hearth", 3: "Island on the entry axis", 4: "Sunken hearth under the ring"}
