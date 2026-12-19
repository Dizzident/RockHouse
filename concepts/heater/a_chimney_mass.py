"""Concept A - "Full-height chimney mass": a monumental sandstone breast rising the full 24 ft of the great hall on the west cross wall.

A black-diabase firebox band at the base holds the glass fire door; over it a great voussoir arch with a keystone frames a polished black
tympanum; the breast steps back at 10.5 ft under a black weathering stone, carries a black string course, and meets the ceiling under a
black cornice. It stands in the south bay of the wall (y 3.0-10.25), between the lining's corner return and the library door, so the
gallery's dead-end south leg (no door opens off it) is taken back to y 11.5: the breast rises clear, and the west bay of the big window
becomes two storeys of glass like the middle one. Above the ceiling it carries on into the rec room as a flue-warmed stone bench; the
flue rakes at 30 degrees inside the cross wall (a black band on the rec-room wall) to a stack astride the ridge.

blender -b out/rockhouse.blend --python-exit-code 1 -P concepts/heater/a_chimney_mass.py -- [--quick] [--view hall|detail] [--save]
"""
import sys
from math import pi
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C                                                         # noqa: E402

NAME = "A_chimney_mass"
Y0, Y1 = 3.0, 10.25; YC = (Y0 + Y1) / 2; XB, XU, ZB = 43.25, 41.5, 10.5      # base block face, breast face, top of the base block
ZS, R, T, KEY = 2.5, 2.1, 1.25, .34                                           # arch: springing on the black band, intrados radius, ring, keystone rise
FB = dict(w=2.0, d=1.83, h=3.5)                                             # firebox 24 x 22 x 42 in: about 32 kg of wood a firing


def main():
    C.materials(); acc = C.Acc(); W = C.W0
    C.trim_gallery(acc, 11.5)
    C.clear([(37.9, Y0 - .4, -.2, 46.8, Y1 + .4, 24.6)]); C.clear([(38.2, .5, -.2, 73.5, 32.3, 9.0)], colls=("furniture",))
    C.firebox(acc, XB, YC, 1.4, **FB, door=(1.5, 1.65), dz=.2)
    acc.holes.append((XB - 1.25, Y0 - .01, ZS, XB + 1, Y1 + .01, 7.0))
    C.mass(acc, "black_honed", (W, Y0, 0, XB, Y1, ZS), d=.75, sides="NS", lens=(3.6, 2.4, 3.0), seed=1)          # firebox band
    C.mass(acc, "ashlar", (W, Y0, ZS, XB, Y1, ZB), d=1.25, sides="NS", lens=(3.0, 2.25, 3.5), seed=0)
    C.arch(acc, "ashlar", XB, 1.25, YC, ZS, R, T, n=11, key=(KEY, .08))
    C.spandrels(acc, "ashlar", XB, 1.25, YC, ZS, R + T, 7.0, key=KEY, n=11, y_out=(Y0, Y1))
    C.tympanum(acc, "black_polished", XB - .45, XB - .08, YC, ZS, R, notch=(.77, 1.6 + 1.65 + .02))
    for a, b in ((Y0 - .1, Y0 + 2.4), (Y0 + 2.4, Y1 - 2.4), (Y1 - 2.4, Y1 + .1)):                                 # weathering: the base block's top slopes back to the breast
        acc.hexa("black_honed", [(XU, a, ZB), (XB + .2, a, ZB), (XB + .2, b, ZB), (XU, b, ZB), (XU, a, ZB + 1.15), (XB + .2, a, ZB + .32), (XB + .2, b, ZB + .32), (XU, b, ZB + 1.15)])
    C.mass(acc, "ashlar", (W, Y0, ZB, XU, Y1, 17.5), d=1.0, sides="NS", seed=2)
    C.slab_face(acc, "black_honed", (W, Y0 - .12, 17.5, XU + .15, Y1 + .12, 17.92), cuts_y=(Y0 + 2.4, Y1 - 2.4))   # string course at the gallery's old floor line
    C.mass(acc, "ashlar", (W, Y0, 17.92, XU, Y1, 23.25), d=1.0, sides="NS", seed=3)
    C.slab_face(acc, "black_honed", (W, Y0 - .2, 23.25, XU + .25, Y1 + .2, C.CEIL - .005), cuts_y=(Y0 + 2.4, Y1 - 2.4))   # cornice under the ceiling
    acc.box("mortar", (W, Y0, C.CEIL, XU, Y1, C.ATTIC), j=0, holes=[])
    C.slab_face(acc, "black_flamed", (XB, Y0, -.12, XB + 1.75, Y1, .012), cuts_y=(YC,))                         # hearth, 21 in
    C.chimney(acc, YC, (XU, Y0, Y1), C.ATTIC + 1.5)
    C.basement(acc, (W, Y0, 0, XB, Y1, 0))
    C.seating(acc, (55.0, 1.6, 58.0, 11.6), [((50.0, 1.0, 52.6, 3.6), "S"), ((50.0, 9.6, 52.6, 12.2), "N")], (51.4, 4.6, 54.0, 8.6), (47.0, .9, 59.5, 12.6))
    C.spot("graze_s", (44.6, YC - 2.2, 23.6), (XU, YC - 1.4, 6), 420, 38); C.spot("graze_n", (44.6, YC + 2.2, 23.6), (XU, YC + 1.4, 6), 420, 38)
    acc.build()
    ft3 = lambda *b: (b[3] - b[0]) * (b[4] - b[1]) * (b[5] - b[2])
    core = ft3(W, Y0, 0, XB, Y1, ZB) + ft3(W, Y0, ZB, XU, Y1, 14.0); shell = 14.0 * ((Y1 - Y0) * 1.0 + 2 * (XU - W - 1.0)) + 4.0 * ((Y1 - Y0) + 2 * 2.5) * 1.0   # above 14 ft: a 12 in shell round the flue
    black = .5 * (Y1 - Y0 + 2 * (XB - W)) * ZS + 3 * 2.2 * (Y1 - Y0) * .6 + (Y1 - Y0) * 1.75 * .12 + 2 * (Y1 - Y0 + .5) * 4.0 * .45 + 2.0 * pi * .5 * .45
    fire = 8.0 + 10.0; voids = FB["w"] * FB["d"] * FB["h"] + 25.2 * .4
    bench = 7.25 * 3.5 * 1.5; stack = 4 * 4 * 9.5 + 4 * 4 * 6.0
    spec = dict(concept=NAME, title="Full-height chimney mass", size_ft=dict(w=Y1 - Y0, d=XB - W, h=C.CEIL, breast_d=XU - W), place="south bay of the west cross wall, y 3.0-10.25",
                volumes=dict(sandstone=core + shell + bench - black - fire - voids, black_granite=black, firebrick=fire, soapstone=4.0, granite=stack),
                heater=C.SZ.heater("A", (FB["w"], FB["d"], FB["h"]), 25.2, active_kg=(core - voids) * C.F ** 3 * 2350), stack=C.SZ.stack_check(),
                clearances=C.SZ.clearances(XB, ZB), rocking_g=round(C.SZ.block_rocking([(W, XB, 0, ZB, (XB - W) * ZB), (W, XU, ZB, 24, (XU - W) * 13.5)], XB), 3),
                moves=["gallery south leg y 0.7-11.5 removed (dead end, no door); its edge girder starts at a trimmer pocketed into the cross wall at y 11.5",
                       "west big-window bay: the stainless spandrel band gives way to glass", "basement: lobby-to-theater door D12 (y 2.0-5.5) moves north to y 12 clear of the pier; the lobby bar to y 14.5-24"])
    C.report(NAME, spec); C.setup()
    C.render(NAME, "hall", (65.0, 15.5, 5.5), (40.0, YC - .6, 5.5), 18, .12, .55)
    C.render(NAME, "detail", (51.5, 11.0, 4.5), (XB, YC, 3.6), 24, .0, .45, level=False)
    C.save(NAME)


if __name__ == "__main__":
    main()
