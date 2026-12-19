"""Option 1 - "Central hearth column": a freestanding stone drum at the centre of the hall, the fire seen through glass from the north
(the front door) and the south (the view), and one slim stone column rising from it through the 24 ft void to the ridge.

The drum is 6 ft across and 8 ft high: coursed sandstone with two flat faces of black diabase, north and south, that carry the fire doors.
It stands where the hall's axis crosses the ridge line, under the middle of the bridge, so the chimney rises plumb to a stack astride the
ridge with no rake. The bridge parts around the column: it swells into a round landing 11 ft across, with the column passing up through a
ring in its middle, collared in black stone where the two meet. A curved stone bench on the view side faces the fire. Above the hall the
column becomes a 3.5 ft square stone shell through the rec room, braced at mid-height by a stone collar beam between the roof ribs.

blender -b out/rockhouse.blend --python-exit-code 1 -P concepts/heater2/opt1_hearth_column.py -- [--quick] [--view entry|far|detail]
"""
import sys
from math import asin, degrees, cos, radians
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common2 as K                                                         # noqa: E402
C, L = K.C, K.L

O = L.O1; CX, CY = O["c"]; R = O["r"]; NAME = L.NAMES[1]


def landing(acc):
    """The bridge's round landing: deck in two halves round the well, oak fascia on the curves, glass guards, a black collar at the well."""
    rr, wr = O["ring_r"], O["well_r"]; x0, x1 = CX - rr - .1, CX + rr + .1; a = degrees(asin(3.0 / rr)); xc = rr * cos(radians(a))
    print("carved", C.carve((x0, 21.5, 11.5, x1, 28.5, 18.2))); C.clear([(x0, 21.0, 11.0, x1, 29.0, 18.5)])
    for s in (1, -1):
        b0, b1 = (a, 180 - a) if s > 0 else (180 + a, 360 - a); ye = CY + 3 * s
        P = [(x0, CY), (x0, ye)] + L.arc(CX, CY, rr, b1, b0, 32)[::1] + [(x1, ye), (x1, CY), (CX + wr, CY)] + L.arc(CX, CY, wr, 0, 180 * s, 16)[1:-1] + [(CX - wr, CY)]
        if s < 0: P = [(x0, CY), (x0, ye)] + L.arc(CX, CY, rr, b0, b1, 32) + [(x1, ye), (x1, CY), (CX + wr, CY)] + L.arc(CX, CY, wr, 0, -180, 16)[1:-1] + [(CX - wr, CY)]
        acc.prism("drywall", P, 12.1, 13.83, "z", j=0); acc.prism("oak_x", P, 13.83, 14.0, "z", j=0)
        acc.prism("oak_x", L.ring_sector(CX, CY, rr - .06, rr + .04, b0, b1, 32), 11.9, 14.02, "z", j=0); K.guard_arc(acc, (CX, CY), rr - .02, b0, b1, n=10)
        for xa, xb in ((x0, CX - xc), (CX + xc, x1)):                       # the straight bridge edge between the old guard and the landing
            yo = ye - .1 * s; acc.box("oak_x", (xa, min(ye, yo), 11.9, xb, max(ye, yo) + .0, 14.02), j=0, holes=[])
            acc.box("glass", (xa, min(ye - .08 * s, ye - .13 * s), 14.03, xb, max(ye - .08 * s, ye - .13 * s), 17.43), j=0, holes=[])
            acc.box("brushed_steel", (xa, min(ye, ye - .16 * s), 17.4, xb, max(ye, ye - .16 * s), 17.5), j=0, holes=[])
    K.ring(acc, "black_honed", (CX, CY), wr, wr + .6, 13.98, 14.05, n=6, j=.01)
    K.ring(acc, "black_honed", (CX, CY), wr, wr + .12, 12.0, 13.98, n=6, j=.01)                  # the well's lining


def main():
    K.setup_hall(); acc = C.Acc()
    C.clear([(CX - 8.2, CY - 8.2, -.2, CX + 8.2, CY + 8.2, 30.0)])
    landing(acc)
    fb = O["fb"]; fy = O["flat"] + .13                                     # flat black faces stand a little proud of the curve
    K.firebox_y(acc, CX, CY, fb["zf"], fb["w"], fb["d"], fb["h"], {1: CY + fy, -1: CY - fy}, fb["door"])
    for s in (1, -1):                                                        # black diabase faces, north and south, with the doors
        ya, yb = sorted((CY + s * 2.2, CY + s * fy)); C.slab_face(acc, "black_honed", (CX - 1.42, ya, .02, CX + 1.42, yb, O["top"]), cuts_z=(1.5, 4.2))
    half = degrees(asin(1.42 / R))
    K.drum(acc, "ashlar", (CX, CY), R, .02, O["top"], course=1.25, n=8, depth=.75, gaps=lambda za, zb: [(90, half), (270, half)], ylim=(CY - 2.25, CY + 2.25))
    K.ring(acc, "black_honed", (CX, CY), 0, R + .15, O["top"], O["top"] + O["cap"], n=4, j=.012)                       # cap
    K.ring(acc, "black_flamed", (CX, CY), R + .02, O["hearth_r"], -.1, .016, n=10, j=.012)
    top = O["top"] + O["cap"]; r0, r1 = O["col_r"]
    K.column(acc, "ashlar", (CX, CY), r0, r1, top, C.ATTIC, course=1.75, n=40)
    rr = lambda z: r0 + (r1 - r0) * (z - top) / (C.ATTIC - top)
    for za, zb in ((11.85, 14.2), (23.55, 24.0)): K.ring(acc, "black_honed", (CX, CY), rr(za) - .2, rr(za) + .05, za, zb, n=4, j=.01)   # collars: at the bridge and the ceiling
    b = O["bench"]; n = 7; A = [b["a0"] + (b["a1"] - b["a0"]) * i / n for i in range(n + 1)]                   # curved bench on the view side
    T = [A[0]] + [(p + q) / 2 for p, q in zip(A, A[1:])] + [A[-1]]
    for i in range(n): acc.prism("ashlar", L.ring_sector(CX, CY, b["r0"] + .1, b["r1"] - .1, A[i], A[i + 1], 6), 0, b["z"] - .25, "z")
    for i in range(n + 1): acc.prism("black_honed", L.ring_sector(CX, CY, b["r0"], b["r1"], T[i], T[i + 1], 6), b["z"] - .25, b["z"], "z", j=.012)
    K.pads(acc, [L.ring_sector(CX, CY, b["r0"] + .12, b["r1"] - .12, A[i] + 2, A[i + 1] - 2, 6) for i in (1, 5)], b["z"])                       # pads kept 4 ft from the south door
    C.spot("drum_w", (47.0, 19.0, 23.6), (CX, CY, 4.5), 260, 26); C.spot("drum_e", (65.0, 31.0, 23.6), (CX, CY, 4.5), 200, 26)
    C.spot("col", (56.0, 12.0, 23.6), (CX, CY, 17.0), 160, 18)
    acc.build(); C.setup()
    C.render(NAME, "entry", (56.0, 47.0, 5.5), (56.0, 10.0, 5.5), 18, .12, .55)
    C.render(NAME, "far", (62.0, 4.0, 5.5), (56.0, 32.0, 5.5), 17, .12, .55)
    C.render(NAME, "detail", (58.2, 15.6, 4.2), (CX, CY, 3.4), 26, .0, .45, level=False)
    C.save(NAME)


if __name__ == "__main__":
    main()
