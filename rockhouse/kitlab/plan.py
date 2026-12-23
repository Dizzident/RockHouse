"""Snapshot of the v2 shell (rockhouse.model.House with params.yaml of 2026-12-18) plus the kit rules and the few
dimension nudges the kit asks for. Inches; x east, y north, z up; origin at the inside south-west corner, main floor.

MEASURED = read from the v2 model. NUDGE = a change this study proposes so that runs land on the block lattice."""
from rockhouse.stonedata import GAMMA as GS
import math

BLOCK, HALF, COURSE, MODULE = 36, 18, 21, 6          # approved kit decisions: 36 in blocks, 21 in courses, 6 in planning module
TAN = COURSE / HALF                                  # roof pitch 21:18 = 49.40 deg, so a rake steps one half block per course
PITCH = math.atan(TAN)
ROOF_COURSE = math.hypot(HALF, COURSE)               # 27.66 in up the slope = one wall course of rise (v2 uses 30 in)
L, D = 1344, 600                                     # MEASURED inside length and depth (112 ft x 50 ft)
TS, TG, CAV = 24, 12, 0.5                            # MEASURED sandstone wythe, granite skin, wall cavity
LEVELS = dict(rock=-42, basement=-168, main=0, second=168, attic=336)   # MEASURED (grade is -18)
PLANK_Z0 = 427                                       # NUDGE: v2 has 426 (35 ft 6 in). 427 puts the gable rake on course joints
PLANK_T, ROOF_T, ROOF_CAV = 14, 18, 1.0              # MEASURED plank, roof granite, roof cavity
PLANK_T_HALL = 15                                    # NUDGE: planks over the 13 ft hall bays, see PLANK_MPA below
FRAMES = [108, 216, 324, 600, 744, 1020, 1128, 1236]         # MEASURED steel frame / stone rib lines (x)
CROSS = [444, 900]                                   # MEASURED centre lines of the 24 in cross walls
SUPPORTS = [-12, 108, 216, 324, 444, 600, 744, 900, 1020, 1128, 1236, 1356]   # plank supports: gables, ribs, cross walls
RIB = dict(leaf=13, slot=10, spring_z=240, apex_depth=144, control=(144, 648))   # MEASURED (v2 bezier intrados)
# Piers (x0, x1, depth beyond the granite face). MEASURED widths 36 (frames) and 54 (ends, cross lines); depth 84, hall south 168.
# NUDGE: cross-line piers 60 wide (34.5..39.5 ft) so the skin panel beside them is a whole 72 or 108 in; v2 leaves 3 in slivers.
PIER_X = [(-36, 18), (90, 126), (198, 234), (306, 342), (414, 474), (582, 618), (726, 762), (870, 930), (1002, 1038), (1110, 1146), (1218, 1254), (1326, 1380)]
PIER_X_V2 = [(-36, 18), (90, 126), (198, 234), (306, 342), (417, 471), (582, 618), (726, 762), (873, 927), (1002, 1038), (1110, 1146), (1218, 1254), (1326, 1380)]
PIER_DEPTH = dict(S=[84, 84, 84, 84, 168, 168, 168, 168, 84, 84, 84, 84], N=[84] * 12)
# Roof (plan). MEASURED: eaves at y -150 (wings) and -228 (hall south), 750 north; verges 24 beyond the granite face.
# NUDGE: verge 21 beyond the face (roof 1458 long = 40.5 blocks: every course is 40 bars and one half bar, the half at
# alternate ends, which is the running bond) and hall south eave at -222 (4 whole 18 in courses below the wings).
ROOF_X = (-57, 1401)
EAVE = dict(wing=-150, hall=-222, north=750)
HALL_ROOF_X = (411, 933)                             # NUDGE: 522 = 14.5 blocks, 3 in past the cross-line piers (v2: 417..927)
PLANK_END = 3                                        # planks stop this far inside the granite verge (v2: 6.7), behind the verge strip

# Openings (wall, centre, width, z0, z1). MEASURED from House.openings; S/N/W/E centres are inside coordinates along the wall.
_W6 = [54, 162, 270, 378, 966, 1074, 1182, 1290]     # wing window centres on the south and north walls
OPENINGS = (
    [("S", c, 72, 21, 126) for c in _W6[:6]] + [("S", c, 72, 42, 126) for c in _W6[6:]] +
    [("S", c, 72, 189, 294) for c in (54, 162, 1182, 1290)] + [("S", c, 72, 210, 294) for c in (270, 378, 966, 1074)] +
    [("S", c, 108, 0, 273) for c in (528, 672, 816)] +
    [("N", 54, 72, 0, 126)] + [("N", c, 72, 21, 126) for c in _W6[1:7]] + [("N", 1290, 72, 42, 126)] +
    [("N", c, 72, 189, 294) for c in (54, 162, 1182, 1290)] + [("N", c, 72, 210, 294) for c in (270, 378, 966, 1074)] +
    [("N", c, 108, 189, 294) for c in (528, 672, 816)] + [("N", c, 108, 21, 126) for c in (528, 816)] + [("N", 672, 108, 0, 126)] +
    [(w, c, 72, 189, 294) for w in "WE" for c in (156, 444)] + [(w, c, 72, 357, 441) for w in "WE" for c in (156, 300, 444)])
# Cross-wall openings. MEASURED centres 27.25, 12, 37.25, 16.55, 27, 25, 3, 31.75, 47 ft and heads at 7.5 or 8 ft.
# NUDGE: centres snapped to 6 in and heads to the next course joint (105 in above the floor) so the runs fill from stock lengths.
# The 4 ft library door becomes 3 ft 6 in so one lintel length (54 in) serves; 42 in doors sit 3 in off the grid so both jambs land on it.
XDOORS = ([("CW", 324, 36, 0, 105), ("CW", 147, 42, 0, 105), ("CE", 444, 36, 0, 105), ("CW", 198, 36, 168, 273), ("CW", 324, 36, 168, 273),
           ("CE", 198, 36, 168, 273), ("CE", 324, 36, 168, 273), ("CW", 303, 42, 336, 441), ("CE", 303, 42, 336, 441),
           ("CW", 45, 42, -168, -63), ("CW", 378, 36, -168, -63), ("CE", 558, 36, -168, -63), ("CE", 156, 240, 0, 147)])
XDOORS_V2 = [("CW", 327, 36), ("CW", 144, 48), ("CE", 447, 36), ("CW", 198.6, 36), ("CW", 324, 36), ("CE", 198.6, 36), ("CE", 324, 36),
             ("CW", 300, 42), ("CE", 300, 42), ("CW", 36, 42), ("CW", 381, 36), ("CE", 564, 36), ("CE", 156, 240)]

# Loads and criteria used by the checks (MEASURED from rockhouse.calcs.checks on v2).
GUST_HEAD_MM = 142.7                                 # gust stagnation head the bed-joint upstand must exceed
EROSION_MM = dict(design=87.0, upper=250.0, wall_upper=125.0)   # loss of the weather face in 10,000 years
COVER_V2_IN = dict(wall=5.125, roof=10.625)          # thinnest cover over the side-joint water stop in v2 (side_lip - rib - gap)
ROOF_KPA = dict(dead=32.124, snow=3.2)               # on plan
# MEASURED on v2 (rockhouse.calcs.checks): plank bending on the plain 14 in section, and the limit (20% of the modulus of rupture)
PLANK_MPA = dict(wing=0.5956, hall=1.0902, limit=1.2)
V2_POCKET_Z = 0.861                                  # MEASURED: tension-side section modulus of the v2 plank at a key pocket / plain section
GAMMA = dict(granite=26.5, sandstone=GS)           # kN/m3
ENVELOPE = (59.06, 39.37, 31.50)                     # reject-block envelope 1.5 x 1.0 x 0.8 m
REJECT_KERF = 0.4                                    # 10 mm wire or blade kerf when a reject block is broken down


def z_plank(y):
    """Underside of the roof planks above inside coordinate y (south half; mirror for the north)."""
    y = min(y, D - y)
    return PLANK_Z0 + TAN * y
