"""Option 2 - "Low view-wall hearth": a long, low heated stone bench along the foot of the south glass, wall to wall, seat high (18 in), with
a fire block in the middle bay (33 in) that holds a ribbon of fire behind glass. Sitting in the hall you see the fire at the foot of the
landscape; above 3 ft the view stays open.

The bench is the heater: the fire's gases run east in an upper channel inside the bench, turn, run back west in a lower channel the full
length of the hall (39 ft of path), and leave at the west end into a flue hidden in the solid west cross wall, which rakes to a stack on
the ridge. Soapstone seat tops over the channels; sandstone faces; black diabase round the fire. A sofa faces the fire and the view.

blender -b out/rockhouse.blend --python-exit-code 1 -P concepts/heater2/opt2_view_hearth.py -- [--quick] [--view entry|far|detail]
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common2 as K                                                         # noqa: E402
C, L = K.C, K.L

O = L.O2; NAME = L.NAMES[2]; X0, X1 = 38.0, 74.0; Y0, Y1 = O["y"]; SEAT = O["seat"]; BX0, BX1 = O["block"]; TOP = O["block_top"]


def bench(acc):
    """Wall to wall: a course of sandstone under a soapstone seat that overhangs an inch; the east end steps back clear of the kitchen arch."""
    yE = 3.0
    for i, (a, b) in enumerate(C.runs(X0, BX0, 1, (3.5, 2.75, 4.0, 3.25), 2) + C.runs(BX1, X1, 2, (3.5, 2.75, 4.0, 3.25), 5)):
        y1 = yE if b > X1 - .9 else Y1
        if a < X1 - .9 < b: acc.box("ashlar", (a, Y0, 0, X1 - .9, Y1, SEAT - .3)); acc.box("ashlar", (X1 - .9, Y0, 0, b, yE, SEAT - .3)); continue
        acc.box("ashlar", (a, Y0, 0, b, y1, SEAT - .3))
    for a, b in C.runs(X0, BX0, 3, (4.5, 3.75, 5.0), 1, 2.0) + C.runs(BX1, X1, 4, (4.5, 3.75, 5.0), 3, 2.0):
        if a < X1 - .9 < b: acc.box("soapstone", (a, Y0, SEAT - .3, X1 - .9, Y1 + .08, SEAT), j=.012); acc.box("soapstone", (X1 - .9, Y0, SEAT - .3, b, yE + .08, SEAT), j=.012); continue
        acc.box("soapstone", (a, Y0, SEAT - .3, b, (yE if b > X1 - .9 else Y1) + .08, SEAT), j=.012)
    acc.box("mortar", (X0, Y0, 0, X1 - 1.0, Y1 - .02, SEAT - .32), j=0)
    for a, b in ((40.5, 46.5), (65.5, 71.5)): acc.prism("leather", [(a, Y0 + .4), (b, Y0 + .4), (b, Y1 - .12), (a, Y1 - .12)], SEAT, SEAT + .2, "z", j=.05)


def fire_block(acc):
    fb = O["fb"]; yc = Y1 - .45 - fb["d"] / 2 - .21; gw, gh = fb["glass"]; xc = (BX0 + BX1) / 2
    K.firebox_y(acc, xc, yc, fb["zf"], fb["w"], fb["d"], fb["h"], {1: Y1}, (gw, gh), dz=.2, spill=34, glow=5, nlogs=2, fh=.8)
    zb, zt = fb["zf"] + .2, fb["zf"] + .2 + gh
    acc.box("black_honed", (BX0 + 1.2, Y0, 0, BX1 - 1.2, Y1, zb - .05), j=.012)                                       # sill stone
    acc.box("black_honed", (BX0 + 1.2, Y0, zb - .05, xc - gw / 2, Y1, zt + .15), j=.012); acc.box("black_honed", (xc + gw / 2, Y0, zb - .05, BX1 - 1.2, Y1, zt + .15), j=.012)
    acc.box("black_honed", (BX0 + 1.2, Y0, zt + .15, BX1 - 1.2, Y1, TOP - .4), j=.012)
    for a, b in ((BX0, BX0 + 1.2), (BX1 - 1.2, BX1)):                                                                  # sandstone ends, two courses
        acc.box("ashlar", (a, Y0, 0, b, Y1, 1.2)); acc.box("ashlar", (a, Y0, 1.2, b, Y1, TOP - .4))
    acc.box("black_polished", (BX0 - .15, Y0, TOP - .4, BX1 + .15, Y1 + .12, TOP), j=.012)                              # one long lintel-cap
    acc.box("mortar_dark", (BX0 + 1.2, Y0, 0, BX1 - 1.2, Y1 - .02, TOP - .42), j=0)


def seating(acc):
    (x0, y0, x1, y1) = O["rug"]; C._bx(acc, "rug", (x0, y0, 0, x1, y1, .04)); C.sofa(acc, O["sofa"][0], O["sofa"][1])
    for b, back in O["chairs"]: C.chair(acc, b, back)
    x0, y0, x1, y1 = O["table"]; C._bx(acc, "black_honed", (x0, y0, 1.05, x1, y1, 1.3), j=.01)
    for x in (x0 + .25, x1 - .4):
        for y in (y0 + .25, y1 - .4): C._bx(acc, "black_steel", (x, y, .04, x + .15, y + .15, 1.05))
    C._bx(acc, "book2", (x0 + .6, y0 + .6, 1.3, x0 + 1.6, y0 + 1.35, 1.4))


def main():
    K.setup_hall(); acc = C.Acc(); C.clear([(X0, .3, -.2, X1, 4.0, 6.0)])
    fire_block(acc); bench(acc); seating(acc)
    C.spot("blk", (56.0, 12.0, 23.6), (56.0, 2.5, 1.5), 300, 22); C.spot("bw", (44.0, 10.0, 23.6), (44.0, 2.0, 1.0), 120, 30); C.spot("be", (68.0, 10.0, 23.6), (68.0, 2.0, 1.0), 120, 30)
    acc.build(); C.setup()
    C.render(NAME, "entry", (56.0, 47.0, 5.5), (56.0, 10.0, 5.5), 18, .1, .55)
    C.render(NAME, "far", (56.0, 15.6, 3.7), (56.0, 0.0, 3.7), 20, .12, .5)
    C.render(NAME, "detail", (59.5, 9.0, 3.2), (55.0, 2.5, 1.4), 24, .0, .45, level=False)
    C.save(NAME)


if __name__ == "__main__":
    main()
