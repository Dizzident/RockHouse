"""Option 3 - "Island on the entry axis": a low see-through heater, 9.5 ft long and 4.5 ft high, standing across the hall's axis between the
stairs and the seating, so that from the front door you see the fire framed by the south glass and the landscape beyond it. A slender
round stone column rises from its west end, beside the bridge, through the ceiling to the ridge.

Coursed sandstone dressed on four faces, a black polished top that overhangs like a table, glass doors north and south on the axis. The
gases climb from the firebox, run east over it, drop at the east end, run back west under it and rise into the column: a short contraflow
path of 21.5 ft. The seating is on the view side: two sofas face each other across the axis, the fire at one end of the gap and the
landscape at the other.

blender -b out/rockhouse.blend --python-exit-code 1 -P concepts/heater2/opt3_axis_island.py -- [--quick] [--view entry|far|detail]
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common2 as K                                                         # noqa: E402
C, L = K.C, K.L

O = L.O3; NAME = L.NAMES[3]; (X0, X1), (Y0, Y1), TOP = O["x"], O["y"], O["top"]; CX, CY = O["col"]; FX = O["fire_x"]; YC = (Y0 + Y1) / 2


def seating(acc):
    x0, y0, x1, y1 = O["rug"]; C._bx(acc, "rug", (x0, y0, 0, x1, y1, .04))
    for b, back in O["sofas"]: C.sofa(acc, b, back)
    x0, y0, x1, y1 = O["table"]; C._bx(acc, "black_honed", (x0, y0, 1.05, x1, y1, 1.3), j=.01)
    for x in (x0 + .25, x1 - .4):
        for y in (y0 + .25, y1 - .4): C._bx(acc, "black_steel", (x, y, .04, x + .15, y + .15, 1.05))
    C._bx(acc, "book2", (x0 + .6, y0 + .6, 1.3, x0 + 1.6, y0 + 1.35, 1.4)); C._bx(acc, "book1", (x0 + .65, y0 + .65, 1.4, x0 + 1.5, y0 + 1.3, 1.48))


def main():
    K.setup_hall(); acc = C.Acc(); C.clear([(X0 - 1, Y0 - 1, -.2, X1 + 1, Y1 + 1, 30.0)])
    fb = O["fb"]
    K.firebox_y(acc, FX, YC, fb["zf"], fb["w"], fb["d"], fb["h"], {1: Y1, -1: Y0}, fb["door"], dz=.2, spill=30, glow=6, nlogs=4)
    w2 = fb["door"][0] / 2 + .6                                              # on each face a full-height black diabase stele, the door cut through it
    for s, y in ((1, Y1), (-1, Y0)): ya, yb = sorted((y, y - .5 * s)); acc.box("black_honed", (FX - w2, ya, 0, FX + w2, yb, TOP - .42), j=0)
    K.block(acc, "ashlar", (X0, Y0, 0, X1, Y1, TOP - .42), d=.67, c=(TOP - .42) / 3, gap=(FX - w2, FX + w2))
    acc.box("black_polished", (X0 - .12, Y0 - .12, TOP - .42, (X0 + X1) / 2 + .7, Y1 + .12, TOP), j=.012); acc.box("black_polished", ((X0 + X1) / 2 + .7, Y0 - .12, TOP - .42, X1 + .12, Y1 + .12, TOP), j=.012)
    r0, r1 = O["col_r"]; K.column(acc, "ashlar", (CX, CY), r0, r1, TOP, C.ATTIC, course=1.75, n=40)
    rr = lambda z: r0 + (r1 - r0) * (z - TOP) / (C.ATTIC - TOP)
    for za, zb in ((TOP, TOP + .35), (11.9, 14.02), (23.55, 24.0)): K.ring(acc, "black_honed", (CX, CY), rr(za) - .25, rr(za) + .06, za, zb, n=4, j=.01)
    seating(acc)
    C.spot("isl", (56.0, 10.0, 23.6), (56.0, YC, 2.5), 260, 22); C.spot("isn", (56.0, 30.0, 23.6), (56.0, YC, 2.5), 200, 22); C.spot("col", (60.0, 12.0, 23.6), (CX, CY, 14.0), 140, 16)
    acc.build(); C.setup()
    C.render(NAME, "entry", (56.0, 47.0, 5.5), (56.0, 10.0, 5.5), 18, .1, .55)
    C.render(NAME, "far", (56.0, 1.6, 5.2), (56.0, 30.0, 5.2), 17, .1, .55)
    C.render(NAME, "detail", (58.3, 12.6, 3.6), (56.0, Y0, 2.3), 24, .0, .45, level=False)
    C.save(NAME)


if __name__ == "__main__":
    main()
