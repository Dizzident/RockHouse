"""Concept B - "Open-eye helix": no central column.  Haunched flamed-granite treads cantilever from a
helical sandstone stringer that winds round a 3 ft open eye, so daylight from an oculus in the attic
ceiling falls through all four floors.  One full turn per storey (21 treads + a 40 deg landing), so
every landing faces the same way.  Inner guard: glass set in a bronze shoe on top of the stringer;
outer guard: glass helix clamped to the tread ends; both with bronze cap rails.  Anti-slip: three
carborundum inlay strips along each nosing.

Structure (honest): a free helix has no stone-only load path - the stringer must be a stainless or
steel box helix (or post-tensioned) clad in sandstone voussoirs.  If the steel is gone it falls.

blender -b --python-exit-code 1 -P concepts/stairs/b_open_eye_helix.py -- [--quick] [--view hero|gallery] [--save]
"""
import sys
from math import cos, sin, pi, radians
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C

NAME = "B_open_eye_helix"
R = 6 * C.F                     # 12 ft diameter
RE = 1.5 * C.F                  # eye radius (3 ft eye)
RS = RE + 0.25                  # stringer outer face
R_OPEN = R + 0.11
LAND_W = radians(40)            # landing sector at every floor
TH = (2 * pi - LAND_W) / (C.RISERS - 1)      # 21 treads + landing = 1 turn per storey
DA = radians(1.5)
CX, CY = 45.6, 33.7
LAND = radians(-120)            # all landings face the west gallery tip


def depth(r):
    k = max(0.0, 1 - (r - RS) / 0.45)
    return min(C.RISE - 0.004, 0.09 + 0.10 * k * k)


def build_steps():
    st = C.Steps(); base = C.LV["base"]
    st.add(LAND - LAND_W / 2, LAND + LAND_W / 2, base, "base")
    for s in range(3):
        a = LAND + LAND_W / 2 + 2 * pi * s
        for j in range(1, C.RISERS):
            st.add(a + (j - 1) * TH, a + j * TH, base + s * C.STOREY + j * C.RISE)
        a1 = a + (C.RISERS - 1) * TH
        st.add(a1, a1 + LAND_W, base + (s + 1) * C.STOREY, "top" if s == 2 else "landing")
    return st


def build_stair(steps, acc):
    base = C.LV["base"]; nz = steps.nosing_z; sz = steps.smooth_z(radians(14))
    for s in steps.L:
        if s["kind"] == "base": continue
        z = s["z"]; a0 = s["a0"]; a1 = s["a1"] + DA; ro = R if s["kind"] == "tread" else R_OPEN - 0.027
        rl = [RS - 0.06, RS + 0.05, RS + 0.15, RS + 0.25, RS + 0.35, RS + 0.45, (RS + ro) / 2 + 0.25, ro]
        acc.add("treads", "granite_tread", C.sector(rl, a0, a1, lambda r, a, z=z: z, lambda r, a, z=z: z - depth(r), 1.5))
        if s["kind"] == "tread":
            C.inlays(acc, a0, z, RS + 0.05, ro - 0.06, offs=(0.025, 0.045, 0.065), w=0.010, mat="carborundum", depth=0.004, proud=0.0006)
            a = (s["a0"] + s["a1"]) / 2; zc = z - 0.06
            acc.add("clamps", "bronze", C.obox(((R - 0.01) * cos(a), (R - 0.01) * sin(a)), ((R + 0.04) * cos(a), (R + 0.04) * sin(a)), 0.06, zc - 0.03, zc + 0.03))
    # helical stringer: sandstone voussoirs (one per two treads), top 150 mm above the pitch line
    a_start, a_end = steps.L[0]["a0"], steps.L[-1]["a1"] + DA
    top = lambda a: sz(a) + 0.15; bot = lambda a: max(base + 0.002, sz(a) - 0.60)
    blk = 2 * TH; a = a_start; gap = 0.003 / ((RE + RS) / 2); nb = 0
    while a < a_end - 1e-6:
        b = min(a + blk, a_end); acc.add("stringer", "sandstone", C.ribbon(RE, RS, a + gap / 2, b - gap / 2, bot, top, 1.5)); a = b; nb += 1
    # inner guard on the stringer (whole height, continuous), outer guard broken at each landing
    rg = (RE + RS) / 2
    acc.add("shoe", "bronze", C.ribbon(rg - 0.022, rg + 0.022, a_start, a_end, lambda a: top(a) + 0.006, lambda a: top(a) + 0.05, 1.5))
    acc.add("shoe", "glass", C.ribbon(rg - 0.006, rg + 0.006, a_start, a_end, lambda a: top(a) + 0.02, lambda a: sz(a) + 0.95, 1.5))
    acc.add("rail_in", "bronze", C.tube(C.helix_pts(rg, a_start, a_end, lambda a: sz(a) + 0.95 + 0.021, 1.5), 0.021))
    for a0, a1 in steps.guard_spans(pad=radians(2.5)):
        acc.add("guard_stair", "glass", C.ribbon(R + 0.012, R + 0.024, a0, a1, lambda a: max(base + 0.003, nz(a) - 0.36), lambda a: nz(a) + 0.90, 1.5))
        acc.add("rail", "bronze", C.tube(C.helix_pts(R + 0.018, a0, a1, lambda a: nz(a) + 0.90 + 0.021, 1.5), 0.021))
    return nb


SKIP = (("treads", "stringer"), ("inlays", "treads"), ("clamps", "treads"), ("clamps", "guard_stair"), ("rail", "guard_stair"),
        ("shoe", "rail_in"))


def main():
    C.reset(); C.materials()
    steps = build_steps()
    gaps = {lv: (s["a0"] - radians(2), s["a1"] + DA + radians(2)) for lv, s in zip(("main", "second", "attic"), [s for s in steps.L if s["kind"] in ("landing", "top")])}
    S = C.Site(CX, CY, R_OPEN, gaps)
    for lv, (g0, g1) in gaps.items():                                   # landing must land on the gallery deck
        if lv == "second":
            ok = all(S.in_gallery((R_OPEN + 0.1) * cos(a), (R_OPEN + 0.1) * sin(a)) for a in (g0 + radians(3), (g0 + g1) / 2, g1 - radians(3)))
            print("second-floor landing on gallery deck:", ok)
    acc = C.Acc(); nb = build_stair(steps, acc); acc.build("stair")
    C.build_context(S)
    C.audit(NAME, steps, RS, R, RS, R - 0.01, dict(
        diameter_ft=12, eye_ft=3, turns_per_storey=1, landing_deg=40,
        structure="haunched granite treads cantilevered from a helical stringer (steel box core, sandstone voussoir cladding)",
        stands_without_steel="no - the free helix needs the steel core (or post-tensioning)",
        exit_same_direction=True, pieces=dict(treads=63, landings=3, stringer_voussoirs=nb)), skip_pairs=SKIP)
    C.mirror_stair(S); C.setup_render()
    C.views(NAME, S)
    C.save(NAME)


if __name__ == "__main__":
    main()
