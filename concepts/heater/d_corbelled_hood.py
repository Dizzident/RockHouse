"""Concept D - "Corbelled hood": the great-hall hood of a medieval hall, in stone only.

Two sandstone cheeks stand 5 ft out from the cross wall; on each, three carved corbel courses step out a foot apiece to 8 ft; across
them a joggled flat arch of black diabase wedges is the lintel. From it the hood rises and leans back, narrowing in coursed sandstone
from 10.75 ft to 6 ft, into a breast that runs on to the 24 ft ceiling under a black cornice. Beneath the hood the heater's black face
holds the fire door, with a heated bench along each cheek (soapstone seats) and a flamed black hearth between them. The hood is
wider than the south bay, so the library door D15 moves 3.75 ft north (y 14.25-17.75); the gallery's dead-end south leg is taken
back to y 14.5, in front of the primary-suite door, so the hood rises clear and the west big-window bay becomes full-height glass.

blender -b out/rockhouse.blend --python-exit-code 1 -P concepts/heater/d_corbelled_hood.py -- [--quick] [--view hall|detail] [--save]
"""
import math
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C                                                         # noqa: E402

NAME = "D_corbelled_hood"
YS0, YS1, CH = 3.0, 13.75, 1.5; YI0, YI1 = YS0 + CH, YS1 - CH; YC = (YS0 + YS1) / 2       # cheeks and the bay between them
XC, XH, ZC = 43.0, 41.5, 7.0                                                             # cheek face, heater face, corbels start
CORB = [(7.0, 8.0, 44.0), (8.0, 9.0, 45.0), (9.0, 10.0, 46.0)]                           # corbel courses: z0, z1, face
ZL0, ZL1, XL = 10.0, 11.75, 46.0; ZH1, XHT, HW1 = 19.25, 41.75, 3.0                      # lintel; top of the hood, its face and half width there
FB = dict(w=2.0, d=1.83, h=3.25)


def hood_x(z): return XL - (z - ZL1) * (XL - XHT) / (ZH1 - ZL1)
def hood_hw(z): return (YS1 - YS0) / 2 - (z - ZL1) * ((YS1 - YS0) / 2 - HW1) / (ZH1 - ZL1)


def corbel(acc, ya, yb, z0, z1, xf, back):
    """One corbel stone: a quarter-round soffit sweeping out to its face (a carved ovolo), tail built back into the cheek."""
    r = .55; P = [(back, z0), (xf - r, z0)] + [(xf - r + r * math.sin(math.pi / 2 * k / 8), z0 + r - r * math.cos(math.pi / 2 * k / 8)) for k in range(1, 9)] + [(xf, z1), (back, z1)]
    acc.prism("ashlar", P, ya, yb, "y")


def main():
    C.materials(); acc = C.Acc(); W = C.W0
    C.trim_gallery(acc, 14.5)
    C.carve((35.25, 14.25, -.05, W + .05, 17.75, 8.75), only=("sandstone_ashlar", "sandstone_joints", "sandstone_walls", "drywall_shell", "partitions_main", "thresholds"))   # D15 moves north
    C.clear([(W - .1, 14.0, 0, W + .6, 23.0, 10.0)], colls=("furniture",))                                                 # the picture there comes down, its hanging wires too
    C.clear([(34.0, 14.0, -.2, W + .6, 18.0, 9.0)], colls=("furniture",)); acc.box("flags", (35.3, 14.25, -.12, W + .7, 17.75, .015), j=0, holes=[])
    C.mass(acc, "ashlar", (36.0, 10.5, 0, W, 14.0, 8.75), d=.6, sides="", seed=6)                                          # the old opening walled up, dressed both faces
    for k, (za, zb) in enumerate(C.courses(0, 8.75)): [acc.box("ashlar", (36.0, a, za, 36.6, e, zb)) for a, e in C.runs(10.5, 14.0, k, seed=2)]
    C.clear([(37.9, YS0 - .4, -.2, XL + .6, YS1 + .4, 24.6)]); C.clear([(38.2, .5, -.2, 73.5, 32.3, 9.0)], colls=("furniture",))
    C.firebox(acc, XH, YC, 1.5, **FB, door=(1.5, 1.65), dz=.2)
    C.mass(acc, "black_honed", (W, YI0, 0, XH, YI1, ZC), d=.75, sides="", lens=(2.6, 2.6), seed=1)
    C.mass(acc, "ashlar", (W, YI0, ZC, XH, YI1, 9.5), d=1.0, sides="", seed=2)                                             # back wall under the hood
    for xa, xb in ((XH, 42.7), (42.7, 43.85), (43.85, 45.0)): acc.box("ashlar", (xa, YI0 - .02, 9.5, xb, YI1 + .02, ZL0))     # soffit slabs, corbel to corbel
    acc.box("mortar", (W, YI0, ZL0 - .01, XL - 1.0, YI1, ZL1), j=0, holes=[])
    for y0, y1, sd in ((YS0, YI0, "NS"), (YI1, YS1, "NS")):
        C.mass(acc, "ashlar", (W, y0, 0, XC, y1, ZC), d=CH / 2, sides=sd, seed=0)
        for z0, z1, xf in CORB: C.mass(acc, "ashlar", (W, y0, z0, xf - 2.0, y1, z1), d=CH / 2, sides=sd, front=False, seed=int(z0)); corbel(acc, y0, y1, z0, z1, xf, xf - 2.0)
    C.flat_arch(acc, "black_honed", XL, 1.0, YS0, YS1, ZL0, ZL1, n=7, splay=.3)
    for k, (za, zb) in enumerate(C.courses(ZL1, ZH1, 1.5, ZL1)):                                                          # the hood: coursed, leaning back, narrowing
        cuts = [YC - 1.9, YC + 1.9] if k % 2 == 0 else [YC]; hb, ht = hood_hw(za), hood_hw(zb); xb_, xt_ = hood_x(za), hood_x(zb); g = .015
        Y = [None] + cuts + [None]
        for i in range(len(Y) - 1):
            a_b = YC - hb if Y[i] is None else Y[i]; a_t = YC - ht if Y[i] is None else Y[i]; e_b = YC + hb if Y[i + 1] is None else Y[i + 1]; e_t = YC + ht if Y[i + 1] is None else Y[i + 1]
            acc.hexa("ashlar", [(W, a_b + g, za + g), (xb_, a_b + g, za + g), (xb_, e_b - g, za + g), (W, e_b - g, za + g), (W, a_t + g, zb - g), (xt_, a_t + g, zb - g), (xt_, e_t - g, zb - g), (W, e_t - g, zb - g)])
        acc.hexa("mortar", [(W, YC - hb + .05, za), (xb_ - .05, YC - hb + .05, za), (xb_ - .05, YC + hb - .05, za), (W, YC + hb - .05, za), (W, YC - ht + .05, zb), (xt_ - .05, YC - ht + .05, zb), (xt_ - .05, YC + ht - .05, zb), (W, YC + ht - .05, zb)])
    C.mass(acc, "ashlar", (W, YC - HW1, ZH1, XHT, YC + HW1, 23.25), d=1.0, sides="NS", seed=3)
    C.slab_face(acc, "black_honed", (W, YC - HW1 - .2, 23.25, XHT + .25, YC + HW1 + .2, C.CEIL - .005), cuts_y=(YC - 1.0, YC + 1.0))
    acc.box("mortar", (W, YC - HW1, C.CEIL, XHT, YC + HW1, C.ATTIC), j=0, holes=[])
    for y0, y1, sd in ((YI0, YI0 + 1.5, "N"), (YI1 - 1.5, YI1, "S")):                                                    # heated benches, soapstone seats
        C.mass(acc, "ashlar", (XH, y0, 0, XC + 2.25, y1, 1.25), d=.75, sides=sd, seed=3, lens=(2.0, 1.75))
        for xa, xb in ((XH, 43.4), (43.4, XC + 2.35)): acc.box("soapstone", (xa, y0 - .02 if sd == "N" else y0 - .08, 1.25, xb, y1 + .08 if sd == "N" else y1 + .02, 1.5), j=.012)
        acc.box("leather", (XH + .7, y0 + .12, 1.5, XH + 2.4, y1 - .12, 1.6), j=.02, holes=[])
    C.slab_face(acc, "black_flamed", (XH, YI0 + 1.5, -.12, XL + .5, YI1 - 1.5, .012), cuts_y=(YC,))
    C.chimney(acc, YC, (XHT, YC - HW1, YC + HW1), C.ATTIC + 1.5)
    C.basement(acc, (W, YS0, 0, XL, YS1, 0), bar=(18.25, 24.0))
    C.seating(acc, (56.0, 3.4, 59.0, 13.4), [((50.5, 1.0, 53.1, 3.6), "S"), ((50.5, 13.1, 53.1, 15.7), "N")], (51.8, 6.4, 54.4, 10.4), (47.5, .9, 60.5, 15.2))
    C.spot("hood", (50.0, YC, 23.6), (XL - 1.0, YC, 13.0), 420, 34)
    C.spot("graze_s", (43.6, YC - 2.4, 23.6), (XHT, YC - 1.8, 13.0), 300, 34); C.spot("graze_n", (43.6, YC + 2.4, 23.6), (XHT, YC + 1.8, 13.0), 300, 34)
    acc.build()
    ft3 = lambda *b: (b[3] - b[0]) * (b[4] - b[1]) * (b[5] - b[2])
    heater = ft3(W, YI0, 0, XH, YI1, 9.5); cheeks = 2 * (ft3(W, 0, 0, XC, CH, ZC) + sum(ft3(W, 0, z0, xf, CH, z1) for z0, z1, xf in CORB))
    A = lambda z: (hood_x(z) - W) * 2 * hood_hw(z); Ai = lambda z: max(hood_x(z) - W - 1, 0) * max(2 * hood_hw(z) - 2, 0)
    hood = (ZH1 - ZL1) / 6 * (A(ZL1) + 4 * A((ZL1 + ZH1) / 2) + A(ZH1)) - (ZH1 - ZL1) / 6 * (Ai(ZL1) + 4 * Ai((ZL1 + ZH1) / 2) + Ai(ZH1))     # a 12 in shell round the flue
    under = ft3(XH, YI0, 9.5, XL - 1.0, YI1, ZL1); breast = (XHT - W) * 2 * HW1 * (C.ATTIC - ZH1 + 1.5)
    benches = 2 * ft3(XH, 0, 0, XC + 2.25, 1.5, 1.25); lint = ft3(XL - 1, YS0, ZL0, XL, YS1, ZL1); corn = ft3(W, 0, 23.25, XHT + .25, 2 * HW1 + .4, 24.0)
    black = .5 * (YI1 - YI0) * ZC + lint + corn + ft3(XH, 0, -.12, XL + .5, YI1 - YI0 - 3, 0); soap = 2 * 3.9 * 1.62 * .25 + 3.0
    fire = 8.0 + 10.0; voids = FB["w"] * FB["d"] * FB["h"] + 23.5 * .4; stack = 4 * 4 * 9.5 + 4 * 4 * 6.0
    Wh = hood * .0283 * 23.0; arm = (XL - XC) / 2                                                                         # the hood's weight on the corbels, its lever past the cheek faces
    spec = dict(concept=NAME, title="Corbelled hood", size_ft=dict(w=YS1 - YS0, d=XL - W, h=C.CEIL, cheek_d=XC - W, hood_top_w=2 * HW1), place="south bay of the west cross wall widened to y 3.0-13.75 (library door moved north)",
                volumes=dict(sandstone=heater + cheeks + hood + under + breast + benches - black - fire - voids - soap, black_granite=black, firebrick=fire, soapstone=soap, granite=stack),
                heater=C.SZ.heater("D", (FB["w"], FB["d"], FB["h"]), 23.5, active_kg=(heater + benches - voids) * C.F ** 3 * 2350), stack=C.SZ.stack_check(), clearances=C.SZ.clearances(XH, 9.5),
                hood=dict(weight_kN=round(Wh, 0), corbel_reach_ft=XL - XC, note="the hood leans back as it rises: its centre of mass stands about 1.3 ft inside the corbel faces, over cheek tails bonded 2 ft into the mass; the lintel is a flat arch whose thrust the cheeks and the hood's weight hold"),
                moves=["library door D15 moves 3.75 ft north, to y 14.25-17.75 (the library's north shelves shorten to y 18.25-23)", "gallery south leg y 0.7-14.5 removed (dead end; the primary-suite door D11 at y 15-18 keeps its landing)",
                       "west big-window bay: the spandrel band gives way to glass", "basement: D12 moves north of the pier (to about y 15.5); the lobby bar to y 18.25-24"])
    C.report(NAME, spec); C.setup()
    C.render(NAME, "hall", (65.0, 17.0, 5.5), (40.0, YC - .6, 5.5), 18, .12, .55)
    C.render(NAME, "detail", (54.0, 12.5, 4.5), (43.0, YC, 5.2), 20, .0, .45, level=False)
    C.save(NAME)


if __name__ == "__main__":
    main()
