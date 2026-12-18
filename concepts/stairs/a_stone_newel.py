"""Concept A - "Stone newel": classic self-supporting stone newel stair.

Each tread is ONE piece of flamed granite: a 90 mm blade with a haunched soffit, cut integral with its own
drum of the 457 mm (18 in) newel.  The drums stack into the column; nothing but stone carries load.
22 risers (7.64 in) per storey at 14.67 per turn = 1.5 turns per storey: the floor-level tread faces the
gallery at the second floor and the entry side (180 deg round) at the main floor, attic and basement.
(2 turns per storey cannot give 1.98 m headroom measured from the pitch line with 14 ft storeys.)
Outer guard: 12 mm low-iron glass helix clamped to the tread ends, slim bronze cap rail; two bronze
anti-slip inlays along every nosing.

blender -b --python-exit-code 1 -P concepts/stairs/a_stone_newel.py -- [--quick] [--view hero|gallery] [--save]
"""
import sys
from math import cos, sin, pi, radians
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C

NAME = "A_stone_newel"
R = 5 * C.F                     # 10 ft diameter
RN = 9 * C.IN                   # newel radius (18 in drum)
R_OPEN = R + 0.11               # well radius in the slabs
PER_TURN = C.RISERS / 1.5       # 14.67 -> 1.5 turns per storey
TH = 2 * pi / PER_TURN
DA = radians(2.0)               # nosing overlap
CX, CY = 44.6, 34.6             # house coords (ft), west stair; east stair mirrored about x = 56
LAND = radians(-110)            # second-floor step-off direction (onto the gallery tip)


def blade_depth(r):
    """90 mm blade, haunched to ~200 mm where it springs from the drum (granite bending ~2-3 MPa)."""
    k = max(0.0, 1 - (r - RN) / 0.40)
    return min(C.RISE - 0.004, 0.090 + 0.110 * k * k)


def build_stair(steps, acc, r_out=R, r_open=R_OPEN, rn=RN, tread_mat="granite_tread", newel_mat=None, glass=True, depth=blade_depth, embed=0.03, post_h=0.92, ext_margin=0.0):
    base = C.LV["base"]
    for s in steps.L:
        z = s["z"]; a0 = s["a0"]; a1 = s["a1"] + DA
        ro = r_open - 0.027 if s["kind"] != "tread" and not ext_margin else r_out     # step-off treads reach the well lining
        acc.add("newel", newel_mat or tread_mat, C.cyl(0, 0, max(z - C.RISE, base + 0.001), z, rn, 64, chamfer=0.006))
        rl = sorted(set(r for r in [rn - embed, rn + 0.05, rn + 0.12, rn + 0.22, rn + 0.32, rn + 0.42, (rn + ro) / 2 + 0.2, ro] if r <= ro))
        acc.add("treads", tread_mat, C.sector(rl, a0, a1, lambda r, a, z=z: z, lambda r, a, z=z: z - depth(r), 2.0))
        C.inlays(acc, a0, z, rn + 0.06, ro - 0.07)
        if s["kind"] != "tread" and ext_margin:                            # extension through a doorway, clear of the jambs
            acc.add("treads", tread_mat, C.sector([r_out - 0.02, r_open - 0.027], a0 + ext_margin, s["a1"] - ext_margin,
                                                  lambda r, a, z=z: z, lambda r, a, z=z: z - depth(r), 2.0))
    top = steps.L[-1]["z"]                                                 # newel post above the top landing
    acc.add("newel", newel_mat or tread_mat, C.cyl(0, 0, top, top + post_h, rn, 64, chamfer=0.006))
    if post_h <= 0.95:
        acc.add("newel_cap", "bronze", C.lathe([(0, top + 0.92), (rn + 0.01, top + 0.92), (rn + 0.01, top + 0.95), (rn * 0.7, top + 1.0), (0, top + 1.02)], 48))
    if not glass: return
    nz = steps.nosing_z
    for a0, a1 in steps.guard_spans(pad=radians(3)):
        zb = lambda a: max(base + 0.003, nz(a) - 0.33)
        acc.add("guard_stair", "glass", C.ribbon(r_out + 0.012, r_out + 0.024, a0, a1, zb, lambda a: nz(a) + 0.90, 1.5))
        acc.add("rail", "bronze", C.tube(C.helix_pts(r_out + 0.018, a0, a1, lambda a: nz(a) + 0.90 + 0.021, 1.5), 0.021))
    for s in steps.L:                                                      # bronze glass clamps at each tread end
        if s["kind"] != "tread": continue
        a = (s["a0"] + s["a1"]) / 2; z = s["z"] - 0.06
        p0 = (r_out - 0.01) * cos(a), (r_out - 0.01) * sin(a); p1 = (r_out + 0.04) * cos(a), (r_out + 0.04) * sin(a)
        acc.add("clamps", "bronze", C.obox(p0, p1, 0.06, z - 0.03, z + 0.03))


SKIP = (("treads", "newel"), ("inlays", "treads"), ("clamps", "treads"), ("clamps", "guard_stair"), ("rail", "guard_stair"),
        ("inlays", "newel"), ("newel", "newel_cap"))


def main():
    C.reset(); C.materials()
    steps = C.uniform_steps(PER_TURN, LAND); S = C.Site(CX, CY, R_OPEN, C.gaps_for(steps, DA))
    acc = C.Acc(); build_stair(steps, acc); acc.build("stair")
    C.build_context(S)
    C.audit(NAME, steps, RN, R, RN, R - 0.01, dict(
        diameter_ft=10, newel_in=18, turns_per_storey=1.5,
        structure="stacked one-piece granite tread+drum units; stone only",
        stands_without_steel="yes - compression stack of drums, laterally held by the stone well rings at each floor",
        exit_same_direction="no - alternates 180 deg (gallery side at 2nd floor, entry side at main/attic)",
        pieces=dict(tread_units=3 * C.RISERS - 6, step_off_units=6, newel_post=1)), skip_pairs=SKIP)
    C.mirror_stair(S); C.setup_render()
    C.views(NAME, S)
    C.save(NAME)


if __name__ == "__main__":
    main()
