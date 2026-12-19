"""Option 4 - "Sunken hearth under the ring": a round conversation pit, 11.5 ft across and 21 in deep, sunk into the hall floor in front of the
south glass under the ring chandelier, with a small stone drum at its centre that holds the fire behind glass north and south. Nothing
rises into the hall: the stone is a ring you step down into, and the room's height stays empty above it.

The heater works downdraft and sideways, as a Korean ondol or a Chinese kang does: the gases climb in the drum, drop into channels under
the pit floor, run round under the stone bench ring (which they warm: you sit on the heater), and leave to the west through a stone duct
in the basement ceiling to a flue hidden in the solid west cross wall, which rakes to a stack on the ridge. The bench seat is soapstone;
the pit wall behind it is the backrest; a 12 in stone curb stands round the rim; a flush black stone square frames the pit in the floor.

blender -b out/rockhouse.blend --python-exit-code 1 -P concepts/heater2/opt4_sunken_hearth.py -- [--quick] [--view entry|far|detail]
"""
import sys
from math import asin, degrees
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common2 as K                                                         # noqa: E402
C, L = K.C, K.L

O = L.O4; NAME = L.NAMES[4]; CX, CY = O["c"]; RO, RC = O["r_out"], O["r_curb"]; RB = O["bench"][0]; FL, SEAT, CT = O["floor"], O["seat"], O["curb_top"]
EA, EH = O["entry"]; GAP = [(EA, EH)]; SQ = (CX - 5.9, CY - 5.9, CX + 5.9, CY + 5.9)


def pit(acc):
    print("carved", C.carve((SQ[0], SQ[1], -2.6, SQ[2], SQ[3], .05)))
    x0, y0, x1, y1 = SQ                                                      # the flush black square that frames the pit: four corner pieces
    for (px, py, a0) in ((x1, y1, 0), (x0, y1, 90), (x0, y0, 180), (x1, y0, 270)):
        P = [(CX + RO * K.cos(K.radians(a0)), CY + RO * K.sin(K.radians(a0)))] + ([(px, CY), (px, py), (CX, py)] if a0 in (0, 180) else [(CX, py), (px, py), (px, CY)]) + L.arc(CX, CY, RO, a0 + 90, a0, 12)[:-1]
        acc.prism("black_flamed", P, -.25, .012, "z", j=.012)
    for k, (za, zb) in enumerate(((-2.5, SEAT), (SEAT, .75))):                # pit wall: the lower course hidden behind the bench, the upper one the backrest
        K.ring(acc, "ashlar", (CX, CY), RC, RO, za, zb, n=12, rot=15 * k, gaps=GAP)
    K.ring(acc, "ashlar", (CX, CY), RC - .08, RO + .06, .75, CT, n=12, rot=7.5, gaps=GAP)                                     # curb cap, a lip each side
    K.ring(acc, "ashlar", (CX, CY), RB, RC, -2.5, SEAT - .25, n=12, rot=0, gaps=GAP)                                       # bench ring
    K.ring(acc, "soapstone", (CX, CY), RB - .06, RC + .005, SEAT - .25, SEAT, n=12, rot=15, gaps=GAP, j=.012)
    for a in (0, 180):                                                       # leather pads, kept 4 ft from the doors (N and S)
        acc.prism("leather", L.ring_sector(CX, CY, RB + .1, RC - .1, a - 22, a + 22, 8), SEAT, SEAT + .18, "z", j=.05)
    K.ring(acc, "black_flamed", (CX, CY), O["drum_r"] - .3, RB + .005, FL - .25, FL, n=8, rot=11.25, j=.012)             # pit floor
    ra = 4.5; a0, a1 = EA - EH, EA + EH                                       # the way in from the north: one tread half way down
    acc.prism("ashlar", L.ring_sector(CX, CY, ra, RO, a0, a1, 8), -2.5, -.875 - .2, "z"); acc.prism("black_flamed", L.ring_sector(CX, CY, ra, RO, a0, a1, 8), -.875 - .2, -.875, "z", j=.012)
    acc.prism("black_flamed", L.ring_sector(CX, CY, RB, ra, a0, a1, 6), FL - .25, FL, "z", j=.012)


def drum(acc):
    r = O["drum_r"]; fb = O["fb"]; fy = O["flat"]; hw = .72; half = degrees(asin(hw / r))
    K.firebox_y(acc, CX, CY, fb["zf"], fb["w"], fb["d"], fb["h"], {1: CY + fy, -1: CY - fy}, fb["door"], dz=.2, spill=26, glow=5, nlogs=4)
    for s in (1, -1): ya, yb = sorted((CY + s * 1.0, CY + s * fy)); acc.box("black_honed", (CX - hw, ya, FL, CX + hw, yb, O["drum_top"]), j=0)
    K.drum(acc, "ashlar", (CX, CY), r, FL, O["drum_top"], course=(O["drum_top"] - FL) / 4, n=6, depth=.6, gaps=lambda za, zb: [(90, half), (270, half)], ylim=(CY - 1.0, CY + 1.0), base=FL)
    K.ring(acc, "black_honed", (CX, CY), 0, r + .12, O["drum_top"], O["drum_top"] + .4, n=4, j=.012)


def main():
    K.setup_hall(); acc = C.Acc(); C.clear([(SQ[0], SQ[1], -4, SQ[2], SQ[3], 9.0)])
    pit(acc); drum(acc)
    C.spot("pit", (56.0, 2.5, 23.6), (CX, CY, 0.0), 300, 30); C.spot("pit2", (63.0, 20.0, 23.6), (CX, CY, -.5), 220, 30)
    acc.build(); C.setup()
    C.render(NAME, "entry", (56.0, 47.0, 5.5), (56.0, 10.0, 5.5), 18, .1, .55)
    C.render(NAME, "far", (62.0, 1.8, 6.0), (54.5, 17.0, 0.0), 19, .0, .55, level=False)
    C.render(NAME, "detail", (57.3, 7.7, 1.9), (CX, CY - 1.4, 0.7), 22, .0, .45, level=False)
    C.save(NAME)


if __name__ == "__main__":
    main()
