"""Concept C - "Glass lantern": a monumental sandstone column (800 mm / 31.5 in drums) carrying flamed-granite
treads, one full turn per storey (22 treads), inside a full-height 22-sided lantern of low-iron glass on slim
bronze mullions, from the basement floor to the attic ceiling.  Every floor has the same doorway (no door
leaf) facing the gallery tip, so the openings stack in one vertical line.  The lantern is the guard; a
bronze handrail on brackets from the mullions runs inside it.  Anti-slip: two bronze inlays per nosing.

Stone-only: the column is a stack of sandstone drums with the granite treads socketed in the bed joints;
the lantern is non-structural (it could be removed and the stair would stand).

blender -b --python-exit-code 1 -P concepts/stairs/c_glass_lantern.py -- [--quick] [--view hero|gallery] [--save]
"""
import sys
from math import cos, sin, pi, radians
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C
import a_stone_newel as A

NAME = "C_glass_lantern"
RS = 5.5 * C.F                  # stair radius (11 ft)
RN = 0.40                       # column radius (800 mm)
NF = C.RISERS                   # lantern facets = treads per turn, mullions on the tread joints
RL = RS + 0.10                  # mullion centre-line radius
R_OPEN = RL + 0.10
PER_TURN = C.RISERS             # one turn per storey
TH = 2 * pi / PER_TURN
CX, CY = 45.2, 34.6
LAND = radians(-110)
DOOR_H = 2.13                   # 7 ft clear doorway


def depth(r):
    k = max(0.0, 1 - (r - RN) / 0.45)
    return min(C.RISE - 0.004, 0.09 + 0.10 * k * k)


def lantern(acc, steps, gaps):
    base, attc = C.LV["base"], C.LV["attic_ceil"]
    floors = [(base, (gaps["main"][0] - 2 * pi, gaps["main"][1] - 2 * pi))] + [(C.LV[k], gaps[k]) for k in ("main", "second", "attic")]
    n0 = steps.L[0]["a0"]                                       # mullions on the tread joints
    mull = [n0 + k * TH for k in range(NF)]
    def in_door(a, lo, hi):                                      # angle a inside the (lo, hi) door span, any turn
        for k in range(-3, 4):
            if lo - 1e-4 <= a + 2 * pi * k <= hi + 1e-4: return True
        return False
    bands = sorted({base, base + DOOR_H, attc, C.LV["ceil"]} | {z for lv in ("main", "second", "attic") for z in (C.LV[lv] - C.SLAB - 0.02, C.LV[lv] + DOOR_H)})
    bands = [z for z in bands if base <= z <= attc]; npan = 0
    for k in range(NF):
        a0, a1 = mull[k], mull[k] + TH; am = (a0 + a1) / 2
        p0, p1 = (RL * cos(a0), RL * sin(a0)), (RL * cos(a1), RL * sin(a1))
        for zb, zt in zip(bands, bands[1:]):
            door = any(in_door(am, lo, hi) and fz - C.SLAB - 0.03 <= zb and zt <= fz + DOOR_H + 0.01 for fz, (lo, hi) in floors)
            if door: continue
            acc.add("lantern_glass", "glass", C.obox(p0, p1, 0.012, zb + 0.004, zt - 0.004)); npan += 1
        # mullion: full height, interrupted inside each doorway
        zs = [(base + 0.002, attc - 0.002)]
        for fz, (lo, hi) in floors:
            if in_door(a0, lo + radians(3), hi - A.DA - radians(3)):                 # keep the two jamb mullions
                new = []
                for q0, q1 in zs:
                    if q1 <= fz - C.SLAB - 0.03 or q0 >= fz + DOOR_H: new.append((q0, q1)); continue
                    if q0 < fz - C.SLAB - 0.03: new.append((q0, fz - C.SLAB - 0.03))
                    if q1 > fz + DOOR_H: new.append((fz + DOOR_H, q1))
                zs = new
        u = (cos(a0), sin(a0))
        for q0, q1 in zs:
            acc.add("mullions", "bronze", C.obox(((RL - 0.035) * u[0], (RL - 0.035) * u[1]), ((RL + 0.035) * u[0], (RL + 0.035) * u[1]), 0.035, q0, q1))
    # transom rings (polygonal), skipping doorway thresholds at slab level
    for zt in bands[1:-1] + [attc - 0.06]:
        for k in range(NF):
            a0, a1 = mull[k], mull[k] + TH; am = (a0 + a1) / 2
            if any(in_door(am, lo, hi) and fz - C.SLAB - 0.03 < zt < fz + DOOR_H - 0.01 for fz, (lo, hi) in floors): continue
            p0, p1 = (RL * cos(a0), RL * sin(a0)), (RL * cos(a1), RL * sin(a1))
            acc.add("transoms", "bronze", C.obox(p0, p1, 0.05, zt - 0.02, zt + 0.02))
    # crown under the oculus, base plinth
    acc.add("transoms", "bronze_dark", C.ribbon(RL - 0.07, RL + 0.07, 0, 2 * pi, lambda a: attc - 0.12, lambda a: attc - 0.002, 3, wrap=True))
    # handrail inside the glass on bronze brackets from the mullions
    nz = steps.nosing_z; rr = RL * cos(TH / 2) - 0.085
    for a0, a1 in steps.guard_spans(pad=radians(4)):
        acc.add("handrail", "bronze", C.tube(C.helix_pts(rr, a0, a1, lambda a: nz(a) + 0.90, 1.5), 0.021))
        for m in mull:
            for t in range(-4, 5):
                a = m + 2 * pi * t
                if a0 + radians(2) < a < a1 - radians(2):
                    z = nz(a) + 0.90; u = (cos(a), sin(a))
                    acc.add("brackets", "bronze", C.obox(((rr + 0.012) * u[0], (rr + 0.012) * u[1]), ((RL - 0.037) * u[0], (RL - 0.037) * u[1]), 0.014, z - 0.007, z + 0.007))
    return npan


SKIP = A.SKIP + (("handrail", "brackets"), ("mullions", "transoms"), ("lantern_glass", "transoms"), ("lantern_glass", "mullions"), ("brackets", "mullions"))


def main():
    C.reset(); C.materials()
    steps = C.uniform_steps(PER_TURN, LAND, approach=2); gaps = C.gaps_for(steps, A.DA)
    S = C.Site(CX, CY, R_OPEN, gaps)
    acc = C.Acc()
    A.build_stair(steps, acc, r_out=RS, r_open=R_OPEN, rn=RN, newel_mat="sandstone", glass=False, depth=depth, embed=0.08,
                  post_h=C.LV["attic_ceil"] - steps.L[-1]["z"] - 0.002, ext_margin=radians(1.8))
    npan = lantern(acc, steps, gaps); acc.build("stair")
    C.build_context(S, floor_guards=False)
    C.audit(NAME, steps, RN, RS, RN, RS - 0.02, dict(
        diameter_ft=round(2 * (RL + 0.035) / C.F, 1), stair_diameter_ft=11, column_in=31.5, turns_per_storey=1,
        structure="sandstone drum column with socketed granite blade treads; glass lantern on bronze mullions (non-structural)",
        stands_without_steel="yes - column + treads are stone; only the lantern is metal",
        exit_same_direction=True, pieces=dict(treads=3 * C.RISERS - 9, step_off_treads=9, column_drums=3 * C.RISERS, lantern_glass_panels=npan, mullions=NF)),
        skip_pairs=SKIP)
    C.mirror_stair(S); C.setup_render()
    C.views(NAME, S)
    C.save(NAME)


if __name__ == "__main__":
    main()
