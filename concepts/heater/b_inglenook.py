"""Concept B - "Inglenook": a vaulted stone alcove built out from the west cross wall, a room within the hall.

Two sandstone cheek walls project 8 ft from the cross wall; between them a semicircular barrel vault of sandstone voussoirs, faced on the
hall side by a keystoned arch. At the back of the nook the heater's black-diabase face holds the fire door at seat height; a heated
bench runs along each cheek (the Finnish warm bench, lammitettava penkki), sandstone with soapstone seats, the flue gases passing
through them before the chimney. The nook sits in the middle bay of the wall (y 14.25-25.25) between the library and corridor
doors, under the gallery, which it leaves untouched: its coping stays 8 in below the gallery deck. The chimney rises behind the
gallery as a 3 x 1.5 ft breast, carries on up the rec room's wall, then rakes inside the cross wall to the stack on the ridge.

blender -b out/rockhouse.blend --python-exit-code 1 -P concepts/heater/b_inglenook.py -- [--quick] [--view hall|detail] [--save]
"""
import sys
from math import pi, sin
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C                                                         # noqa: E402

NAME = "B_inglenook"
YS0, YS1, CH = 14.25, 25.25, 1.75; YI0, YI1 = YS0 + CH, YS1 - CH; YC = (YI0 + YI1) / 2      # outer faces, cheek thickness, the nook between
XF, XH, ZS = 46.0, 41.5, 6.0; R = (YI1 - YI0) / 2; T = 1.0; ZT = 11.0                        # front, heater face, springing, vault, top of the stone
KEY = (ZT - ZS) / sin(pi / 2 + pi / 26) - R - T
FB = dict(w=2.0, d=1.83, h=3.5)


def main():
    C.materials(); acc = C.Acc(); W = C.W0
    C.clear([(37.9, YS0 - .3, -.2, XF + .4, YS1 + .3, 12.05), (37.9, 18.0, 11.0, 39.8, 21.5, 24.6)]); C.clear([(38.2, .5, -.2, 73.5, 32.3, 9.0)], colls=("furniture",))
    C.firebox(acc, XH, YC, 1.5, **FB, door=(1.5, 1.65), dz=.2)
    C.mass(acc, "black_honed", (W, YI0, 0, XH, YI1, ZS), d=.75, sides="", lens=(2.5, 2.5, 2.5), seed=1)             # the heater's face at the back of the nook
    C.mass(acc, "ashlar", (W, YI0, ZS, XH, YI1, ZT), d=1.0, sides="", seed=2)                                       # the tympanum wall under the vault
    for y0, y1, sd in ((YS0, YI0, "NS"), (YI1, YS1, "NS")): C.mass(acc, "ashlar", (W, y0, 0, XF, y1, ZS), d=CH / 2, sides=sd, seed=0)
    C.mass(acc, "ashlar", (W, YS0, ZS, XF - 1.0, YI0, ZT), d=CH / 2, sides="S", front=False, seed=1); C.mass(acc, "ashlar", (W, YI1, ZS, XF - 1.0, YS1, ZT), d=CH / 2, sides="N", front=False, seed=1)
    for i in range(3): C.arch(acc, "ashlar", XH + (i + 1) * (XF - 1.0 - XH) / 3, (XF - 1.0 - XH) / 3, YC, ZS, R, T, n=12 if i % 2 else 11, keystone=False)
    C.arch(acc, "ashlar", XF + .15, 1.15, YC, ZS, R, T, n=13, key=(KEY, .08), alt="black_honed")                             # ablaq: black diabase and sandstone voussoirs alternate
    C.spandrels(acc, "ashlar", XF, 1.0, YC, ZS, R + T, ZT, key=KEY, n=13, y_out=(YS0, YS1))
    C.slab_face(acc, "black_honed", (W, YS0 - .1, ZT, XF + .15, YS1 + .1, 11.4), cuts_y=(17.0, YC, 22.5))          # coping, 8 in under the gallery deck
    for y0, y1, sd in ((YI0, YI0 + 1.5, "N"), (YI1 - 1.5, YI1, "S")):                                                # heated benches with soapstone seats
        C.mass(acc, "ashlar", (XH, y0, 0, XF - .5, y1, 1.25), d=.75, sides=sd, seed=3, lens=(2.0, 1.75))
        for xa, xb in ((XH, 43.55), (43.55, XF - .4)): acc.box("soapstone", (xa, y0 - .02 if sd == "N" else y0 - .08, 1.25, xb, y1 + .08 if sd == "N" else y1 + .02, 1.5), j=.012)
        acc.box("leather", (XH + .6, y0 + .12, 1.5, XH + 2.3, y1 - .12, 1.6), j=.02, holes=[])
    C.slab_face(acc, "black_flamed", (XH, YI0 + 1.5, -.12, XF + .5, YI1 - 1.5, .012), cuts_y=(YC,))
    C.mass(acc, "ashlar", (W, 18.25, 11.4, 39.5, 21.25, C.CEIL), d=.75, sides="NS", seed=4)                          # the breast behind the gallery
    acc.box("mortar", (W, 18.25, C.CEIL, 39.5, 21.25, C.ATTIC), j=0, holes=[])
    C.chimney(acc, YC, (39.5, 18.25, 21.25), 36.0, rec_top=36.0)
    C.basement(acc, (W, YS0, 0, XF, YS1, 0), bar=(5.75, 13.75))
    C.seating(acc, (56.5, 14.75, 59.5, 24.75), [((51.5, 13.3, 54.1, 15.9), "S"), ((51.5, 23.6, 54.1, 26.2), "N")], (52.4, 17.75, 55.0, 21.75), (49.5, 13.0, 61.0, 26.5))
    C.spot("arch", (53.0, YC, 23.6), (XF, YC, 7.5), 380, 32)
    acc.build()
    ft3 = lambda *b: (b[3] - b[0]) * (b[4] - b[1]) * (b[5] - b[2])
    heater = ft3(W, YI0, 0, XH, YI1, ZT); cheeks = 2 * ft3(W, YS0, 0, XF, YI0, ZT); vault = pi * ((R + T) ** 2 - R ** 2) / 2 * (XF - XH) + ((YI1 - YI0) * (ZT - ZS) - pi * (R + T) ** 2 / 2) * (XF - XH) + .0
    benches = 2 * ft3(XH, 0, 0, XF - .5, 1.5, 1.25); breast = ft3(W, 18.25, 11.4, 39.5, 21.25, C.ATTIC + 8.0)
    black = .5 * (YI1 - YI0) * ZS + ft3(W, YS0 - .1, ZT, XF + .15, YS1 + .1, 11.4) + ft3(XH, 17.5, -.12, XF + .5, 22.0, 0); soap = 2 * 4.1 * 1.62 * .25 + 3.0
    fire = 8.0 + 12.0; voids = FB["w"] * FB["d"] * FB["h"] + 30.5 * .4; stack = 4 * 4 * 9.5 + 4 * 4 * 6.0
    spec = dict(concept=NAME, title="Inglenook", size_ft=dict(w=YS1 - YS0, d=XF - W, h=11.4, nook_w=YI1 - YI0, nook_d=XF - XH, bench_l=XF - .5 - XH, breast=(3.0, 1.5)), place="middle bay of the west cross wall, y 14.25-25.25, under the gallery",
                volumes=dict(sandstone=heater + cheeks + vault + benches + breast - black - fire - voids - soap, black_granite=black, firebrick=fire, soapstone=soap, granite=stack),
                heater=C.SZ.heater("B", (FB["w"], FB["d"], FB["h"]), 30.5, active_kg=(heater + benches - voids) * C.F ** 3 * 2350), stack=C.SZ.stack_check(), clearances=C.SZ.clearances(XH, 11.4),
                vault=dict(span_ft=2 * R, rise_ft=R, ring_ft=T, note="semicircular barrel; thrust taken by the 1.75 ft cheeks bonded to the cross wall, the benches against them"),
                moves=["basement: the lobby bar moves to y 5.75-13.75 (the pier takes y 14.25-25.25)"])
    C.report(NAME, spec); C.setup()
    C.render(NAME, "hall", (67.0, 9.0, 5.5), (40.0, YC, 5.5), 18, .1, .55)
    C.render(NAME, "detail", (50.5, 21.5, 4.6), (XH, YC, 4.0), 20, .0, .45, level=False)
    C.save(NAME)


if __name__ == "__main__":
    main()
