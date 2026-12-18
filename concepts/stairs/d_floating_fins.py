"""Concept D - "Floating fins": thick dark flamed-granite fins on a slim stainless newel (190 mm / 7.5 in),
each fin also hung at its outer corners from 16 mm stainless rods that rise in a 13-string "harp" to a
stainless ring under the attic ceiling.  13 treads per turn puts every joint on the same 13 vertical lines,
so each rod threads the overlapping corners of two fins per turn.  Rods stop short of each doorway, so the
step-off is clear.  Frameless 15 mm glass helix outside the harp; slim stainless handrail on pins.
Anti-slip: a 35 mm brushed-stainless nosing inlay with carborundum grit line on every fin.

Structure (honest): the fins hang from steel; if the rods and newel are gone, the fins fall.

blender -b --python-exit-code 1 -P concepts/stairs/d_floating_fins.py -- [--quick] [--view hero|gallery] [--save]
"""
import sys
from math import cos, sin, pi, radians
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C

NAME = "D_floating_fins"
R = 5 * C.F                     # 10 ft diameter
RN = 0.095                      # stainless newel radius (190 mm tube)
R0 = RN + 0.006                 # fin inner end
R_OPEN = R + 0.11
PER_TURN = 13
TH = 2 * pi / PER_TURN
DA = radians(3.0)               # nosing overlap (the rod passes through the overlap)
T = 0.12                        # fin thickness
RR = R - 0.075                  # rod radius position
CX, CY = 44.6, 34.6
LAND = radians(-110)            # second-floor step-off onto the gallery tip


def build_stair(steps, acc, gaps):
    base, attc = C.LV["base"], C.LV["attic_ceil"]; top = steps.L[-1]["z"]
    for s in steps.L:
        z = s["z"]; a0 = s["a0"]; a1 = s["a1"] + DA; ro = R if s["kind"] == "tread" else R_OPEN - 0.027
        rl = [R0, R0 + 0.1, R0 + 0.3, R0 + 0.6, R0 + 0.9, R0 + 1.2, ro]
        acc.add("treads", "granite_dark", C.sector(sorted(set(r for r in rl if r <= ro)), a0, a1, lambda r, a, z=z: z, lambda r, a, z=z: z - T, 2.0))
        acc.add("collars", "stainless", C.cyl(0, 0, z - T - 0.07, z - T - 0.001, RN + 0.035, 48))
        C.inlays(acc, a0, z, R0 + 0.08, ro - 0.12, offs=(0.032,), w=0.035, mat="stainless", depth=0.004, proud=0.0008)
        C.inlays(acc, a0, z, R0 + 0.08, ro - 0.12, offs=(0.032,), w=0.008, mat="carborundum", group="grit", depth=0.002, proud=0.0016)
    acc.add("newel", "stainless", C.cyl(0, 0, base + 0.001, top + 0.95, RN, 48))
    acc.add("newel_cap", "stainless", C.lathe([(0, top + 0.95), (RN + 0.01, top + 0.95), (RN + 0.01, top + 0.97), (0, top + 1.0)], 48))
    # harp: rods on the 13 joint lines, from the lowest fin they thread up to the ceiling ring, cut at doorways
    floors = [(C.LV[k], gaps[k]) for k in ("main", "second", "attic")]
    def blocked(a, z0, z1):
        for fz, (lo, hi) in floors:
            if any(lo - radians(4) <= a + 2 * pi * k <= hi + radians(4) for k in range(-4, 5)) and z0 < fz + 2.2 and z1 > fz - 0.01: return True
        return False
    n0 = steps.L[0]["a0"]; nrods = 0
    for j in range(PER_TURN):
        a = n0 + j * TH + DA / 2
        hits = sorted(s["z"] for s in steps.L if any(s["a0"] <= a + 2 * pi * k <= s["a1"] + DA for k in range(-6, 7)))
        stations = [(z - T, z) for z in hits] + [(attc - 0.08, attc - 0.08)]
        p = (RR * cos(a), RR * sin(a)); cur = stations[0][0]
        for (b0, b1), (c0, c1) in zip(stations, stations[1:]):
            if blocked(a, b1, c0):                                   # leave the doorway open
                if b1 - cur > 0.01: acc.add("rods", "stainless", C.cyl(p[0], p[1], cur, b1, 0.008, 12)); nrods += 1
                cur = c0
        if attc - 0.08 - cur > 0.01: acc.add("rods", "stainless", C.cyl(p[0], p[1], cur, attc - 0.08, 0.008, 12)); nrods += 1
    acc.add("ring", "stainless", C.ribbon(RR - 0.03, RR + 0.03, 0, 2 * pi, lambda a: attc - 0.10, lambda a: attc - 0.003, 2, wrap=True))
    # frameless glass helix, handrail on pins
    nz = steps.nosing_z
    for a0, a1 in steps.guard_spans(pad=DA + radians(2)):
        acc.add("guard_stair", "glass", C.ribbon(R + 0.012, R + 0.027, a0, a1, lambda a: max(base + 0.003, nz(a) - 0.40), lambda a: nz(a) + 0.95, 1.5))
        acc.add("rail", "stainless", C.tube(C.helix_pts(R - 0.03, a0, a1, lambda a: nz(a) + 0.90, 1.5), 0.02))
        k = 0; a = a0 + radians(6)
        while a < a1 - radians(3):
            z = nz(a) + 0.90; u = (cos(a), sin(a))
            acc.add("pins", "stainless", C.obox(((R - 0.012) * u[0], (R - 0.012) * u[1]), ((R + 0.012) * u[0], (R + 0.012) * u[1]), 0.012, z - 0.006, z + 0.006))
            a += TH
    for s in steps.L:                                                # point fixings glass-to-fin
        if s["kind"] != "tread": continue
        a = (s["a0"] + s["a1"]) / 2; z = s["z"] - T / 2; u = (cos(a), sin(a))
        acc.add("fixings", "stainless", C.obox(((R - 0.01) * u[0], (R - 0.01) * u[1]), ((R + 0.012) * u[0], (R + 0.012) * u[1]), 0.05, z - 0.025, z + 0.025))
    return nrods


SKIP = (("treads", "rods"), ("inlays", "treads"), ("grit", "treads"), ("grit", "inlays"), ("collars", "newel"), ("newel", "newel_cap"),
        ("rods", "ring"), ("rail", "pins"), ("fixings", "treads"), ("fixings", "guard_stair"), ("pins", "guard_stair"), ("inlays", "rods"), ("grit", "rods"),
        ("treads", "newel"))


def main():
    C.reset(); C.materials()
    steps = C.uniform_steps(PER_TURN, LAND); gaps = C.gaps_for(steps, DA)
    S = C.Site(CX, CY, R_OPEN, gaps)
    acc = C.Acc(); nrods = build_stair(steps, acc, gaps); acc.build("stair")
    C.build_context(S)
    C.audit(NAME, steps, R0, R, R0, R - 0.06, dict(
        diameter_ft=10, newel_in=7.5, turns_per_storey=round(C.RISERS / PER_TURN, 2),
        structure="120 mm granite fins clamped to a stainless newel and hung from 13 stainless rods to a ring under the attic ceiling",
        stands_without_steel="no - the fins hang on steel",
        exit_same_direction="no - rotates 249 deg per storey (main: east, second: gallery SSW, attic: NW)",
        pieces=dict(fins=3 * C.RISERS - 6, step_off_fins=6, rod_runs=nrods)), skip_pairs=SKIP)
    C.mirror_stair(S); C.setup_render()
    C.views(NAME, S)
    C.save(NAME)


if __name__ == "__main__":
    main()
