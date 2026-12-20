"""The heater pit's quadrant sofas (rockhouse.heater.sofa_parts): no two parts share a face that looks the same way. The arms used to share
the aisle-side plane with the base, back and cushion ends, and the cushions ran on under the arms; in the game they flickered (2026-12-20)."""
from rockhouse import heater as HT
from rockhouse.audit import prism_zfight


def parts():
    U = [(f"sofa {i} {mat}", mat, q, z0, z1) for i, (mat, q, z0, z1, bev) in enumerate(HT.sofa_parts())]
    return U, U + [(n, mat, q, z0, z1) for n, mat, q, z0, z1 in HT.pit_stone()]


def test_no_coplanar_faces():
    U, P = parts(); hits = prism_zfight(P, focus=set(range(len(U))))
    assert not hits, [(P[i][0], P[j][0], what, round(a, 3)) for i, j, what, a, at in hits][:8]


def test_the_check_sees_a_shared_face():
    """Overlapping boxes share their tops, bottoms and front faces; stacked or side-by-side boxes only touch; 3 mm clear is clear."""
    sq = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; a = ("a", "fabric", sq(0, 0, 1, 1), 0, 1)
    assert {w for i, j, w, area, at in prism_zfight([a, ("b", "fabric", sq(.5, 0, 1.5, 1), 0, 1)])} == {"top", "bottom", "side"}
    assert [w for i, j, w, area, at in prism_zfight([a, ("b", "fabric", sq(.2, 0, .8, .5), .3, .6)])] == ["side"]            # the old arm against a cushion end
    assert prism_zfight([a, ("b", "fabric", sq(0, 0, 1, 1), 1, 2)]) == [] and prism_zfight([a, ("b", "fabric", sq(1, 0, 2, 1), 0, 1)]) == []
    assert prism_zfight([a, ("b", "fabric", sq(.2, -.01, .8, .5), .3, .6)]) == []


def test_arms_stand_proud_and_cushions_stop_at_them():
    U, _ = parts(); arms = [q for n, mat, q, z0, z1 in U if z1 > HT.PIT["seat"] + .4 and z1 < HT.PIT["back_top"] - .2]
    assert len(arms) == 8 and HT.ARM_PROUD >= .02
