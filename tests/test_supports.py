"""Spiral stair supports, the bridge round the oculus, and the stone after a fire (2026-12-23)."""
import pytest
from rockhouse.model import House
from rockhouse.calcs import grillage as GR, stairs as ST


@pytest.fixture(scope="module")
def h(): return House()


def test_stair_load_adds_up(h):
    m = ST.model(h); tips = sum(p["dead"] for p in m["per"]); got = sum(r[0] for r in m["ring"]) + sum(s[0] for s in m["seat"].values()); assert got == pytest.approx(tips)


def test_old_spokes_yielded(h):
    s = ST.run(h)["spoke"]; Fy = h.p["materials"]["steel"]["Fy"] * 1e3; old = .9 * .0518 * .0762 ** 2 / 4 * Fy; assert s["M"] < s["Mr"] and s["share_dead"] * 1.31 > old


def test_grillage_against_a_plain_beam():
    N = {i: (i * 1.0, 0.0) for i in range(11)}; EI = 1e5; d, m, R = GR.solve(N, [(i, i + 1, EI, 1e3) for i in range(10)], [0, 10], {5: 10.0}, ()); assert d[5] == pytest.approx(10 * 1000 / 48 / EI, rel=1e-3) and max(q[0] for q in m) == pytest.approx(25, rel=1e-3)


def test_bridge_needs_its_ties(h):
    a = GR.bridge(h, 5.0, ties=2, box_t=12.0); b = GR.bridge(h, 5.0, ties=0, box_t=12.0); assert sum(a["reactions"].values()) == pytest.approx(a["total"], rel=1e-3) and b["sag"] > 100 * a["sag"]
