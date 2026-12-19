"""Concept C - "Black granite monolith": one dark, polished block of quartz-free black diabase against the warm bare sandstone.

The heater is a single black mass 6 ft wide, 4 ft deep and 11 ft 5 in tall: a book-matched pair of polished slabs over a full-width
lower slab with the fire door in it, honed sides, a thin black cap. Through its base runs one stone: a 10 ft 6 in black granite beam,
12 in thick and flamed, that is the hearth bench. It passes under the heater mass, which clamps its middle 6 ft, and cantilevers 2 ft 3 in
out of each side on a 6 in shadow gap, so it seems to float; no steel, no corbels. The heater is a contraflow core with a final riser at its
back, so the flue leaves at the top into a sandstone breast that climbs behind the gallery to the ceiling and on through the rec room.

blender -b out/rockhouse.blend --python-exit-code 1 -P concepts/heater/c_monolith.py -- [--quick] [--view hall|detail] [--save]
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C                                                         # noqa: E402

NAME = "C_monolith"
MY0, MY1, XM, ZT = 16.75, 22.75, 42.0, 11.1; YC = (MY0 + MY1) / 2; F_ = .33          # monolith plan, face, top; facing thickness
BY0, BY1, XBN, BZ0, BZ1 = 14.5, 25.0, 40.25, .5, 1.5                              # the bench beam
FB = dict(w=2.0, d=1.83, h=3.25)


def main():
    C.materials(); acc = C.Acc(); W = C.W0
    C.clear([(37.9, BY0 - .3, -.2, XM + .5, BY1 + .3, 12.05), (37.9, 18.0, 11.0, 39.8, 21.5, 24.6)]); C.clear([(38.2, .5, -.2, 73.5, 32.3, 9.0)], colls=("furniture",))
    acc.box("black_flamed", (W + .01, BY0, BZ0, XBN, BY1, BZ1), j=.012, holes=[])                                  # one stone, 10 ft 6 in, flamed: it reads apart from the polished face
    acc.holes.append((W, BY0, BZ0, XBN, BY1, BZ1))
    C.firebox(acc, XM, YC, 1.75, **FB, door=(1.5, 1.65), dz=.2, frame_mat="brushed_steel")
    C.slab_face(acc, "black_polished", (XM - F_, MY0, 0, XM, MY1, 4.75), j=0)                                      # one slab round the door
    C.slab_face(acc, "black_polished", (XM - F_, MY0, 4.75, XM, MY1, ZT), cuts_y=(YC,))
    for y0, y1 in ((MY0, MY0 + F_), (MY1 - F_, MY1)):
        for xa, xb in ((W, 40.0), (40.0, XM - F_)):
            for za, zb in ((0, 4.75), (4.75, ZT)): acc.box("black_honed", (xa, y0, za, xb, y1, zb), j=.012)
    acc.box("mortar", (W, MY0 + F_, 0, XM - F_, MY1 - F_, ZT), j=0)
    C.slab_face(acc, "black_honed", (W - .01, MY0 - .06, ZT, XM + .06, MY1 + .06, 11.4), cuts_y=(YC,))
    C.slab_face(acc, "black_flamed", (XM, 17.25, -.12, XM + 1.75, 22.25, .012), cuts_y=(YC,))
    for a, b in ((BY0 + .2, BY0 + 1.9), (BY1 - 1.9, BY1 - .2)): acc.box("leather", (W + .25, a, BZ1, XBN - .15, b, BZ1 + .25), j=0, holes=[])
    C.mass(acc, "ashlar", (W, 18.25, 11.4, 39.5, 21.25, C.CEIL), d=.75, sides="NS", seed=4)
    acc.box("mortar", (W, 18.25, C.CEIL, 39.5, 21.25, C.ATTIC), j=0, holes=[])
    C.chimney(acc, YC, (39.5, 18.25, 21.25), 36.0, rec_top=36.0)
    C.basement(acc, (W, MY0, 0, XM, MY1, 0), bar=(5.75, 13.75))
    C.seating(acc, (54.5, 14.75, 57.5, 24.75), [((49.5, 13.0, 52.1, 15.6), "S"), ((49.5, 23.6, 52.1, 26.2), "N")], (50.6, 17.75, 53.2, 21.75), (47.0, 13.0, 59.0, 26.5))
    C.spot("bench_s", (44.0, 14.4, 11.9), (40.0, 16.5, 1.6), 140, 50); C.spot("bench_n", (44.0, 25.1, 11.9), (40.0, 23.0, 1.6), 140, 50)
    acc.build()
    ft3 = lambda *b: (b[3] - b[0]) * (b[4] - b[1]) * (b[5] - b[2])
    mono = ft3(W, MY0, 0, XM, MY1, ZT); face = F_ * ((MY1 - MY0) + 2 * (XM - W)) * ZT; bench = ft3(W, BY0, BZ0, XBN, BY1, BZ1); cap = ft3(W, MY0, ZT, XM, MY1, 11.4)
    breast = ft3(W, 18.25, 11.4, 39.5, 21.25, C.ATTIC + 8.0); fire = 8.0 + 10.0; voids = FB["w"] * FB["d"] * FB["h"] + 23.0 * .4; stack = 4 * 4 * 9.5 + 4 * 4 * 6.0
    inside = ft3(W, MY0, BZ0, XBN, MY1, BZ1)                                                                       # the bench where it passes through
    E = (XBN - W) * C.F; Hh = (BZ1 - BZ0) * C.F; L = (MY0 - BY0) * C.F; w_ = E * Hh * 29.0; M = w_ * L ** 2 / 2 + 3.0 * L; sig = M / (E * Hh ** 2 / 6) / 1000
    spec = dict(concept=NAME, title="Black granite monolith", size_ft=dict(w=MY1 - MY0, d=XM - W, h=11.4, bench=(BY1 - BY0, XBN - W, BZ1 - BZ0)), place="middle bay of the west cross wall, y 14.5-25.0, under the gallery",
                volumes=dict(sandstone=mono - face - inside - fire - voids + breast, black_granite=face + bench + cap + 1.05, firebrick=fire, soapstone=3.0, granite=stack),
                heater=C.SZ.heater("C", (FB["w"], FB["d"], FB["h"]), 23.0, active_kg=(mono - inside - voids) * C.F ** 3 * 2500), stack=C.SZ.stack_check(), clearances=C.SZ.clearances(XM, 11.4),
                bench=dict(cantilever_ft=MY0 - BY0, clamped_ft=MY1 - MY0, stress_MPa=round(sig, 2), limit_MPa=round(.2 * 10.3, 2), note="self weight + 3 kN (two people) on the tip; limit 20 % of the granite MOR (params long_term_stress_ratio)"),
                moves=["basement: the lobby bar moves to y 5.75-13.75 (the pier takes y 16.75-22.75)"])
    C.report(NAME, spec); C.setup()
    C.render(NAME, "hall", (66.0, 9.0, 5.5), (40.0, YC, 5.5), 18, .1, .55)
    C.render(NAME, "detail", (49.5, 15.2, 3.8), (40.8, 18.6, 2.7), 26, .0, .45, level=False)
    C.save(NAME)


if __name__ == "__main__":
    main()
