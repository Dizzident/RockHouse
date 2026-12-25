"""Quarry waste and the two steels (owner, 2026-12-22): what may come from a rejected block, and which steel may be ordinary."""
import json
import math
import pytest
from rockhouse import cost
from rockhouse.bill import build
from rockhouse.model import ROOT, FT
from rockhouse.pieces import Shell
from rockhouse.stone import roof_bars
from rockhouse.model import House


@pytest.fixture(scope="module")
def bill(): return build()


def test_only_stone_in_compression_comes_from_rejects(bill):
    env = sorted(v / FT for v in cost.STONES["reject"]["block_m"]); R = [t for t in bill["pieces"] if t.get("reject")]; assert R
    for t in R:
        assert t["kind"] in ("footing", "sandstone_wall", "granite_pier", "granite_wall", "granite_head") and "lintel" not in t["name"].lower()
        assert all(a <= e for a, e in zip(sorted(t["dims"]), env)), t["id"]
    least = .55 if roof_bars(House()) == "bay" else .56      # bay-long roof bars are prime stone and weigh a little more
    v = lambda L: sum(t["ft3"] * t["count"] for t in L); assert least < v(R) / v([t for t in bill["pieces"] if t["kind"] != "steel"]) < .75       # .60 until the 96 in footing blocks (earthquake pressure on the rock, 2026-12-22): they bend, and no reject block is that long


def test_split_faces_leave_the_beds_sawn(bill):
    """A split area is at most the piece's sides: its top and bottom beds stay sawn."""
    for t in bill["pieces"]:
        if t.get("split_ft2"): bed = t["ft3"] / max(t["dims"]); assert 0 < t["split_ft2"] <= t["ft2"] - 2 * bed * .9, t["id"]


def test_floor_steel_is_the_floors_only(bill):
    t_ = lambda f: f * FT ** 3 * 7.8; assert t_(bill["steel_ft3"] - bill["steel_floor_ft3"]) < 1e-6          # none in the roof or the walls (2026-12-22)
    assert 55 < t_(bill["steel_floor_ft3"]) < 85


def test_floor_steel_keeps_an_inch_off_the_stone():
    """Rusting galvanized steel must not jack a stone: every floor member is 1 in clear, on duplex seats and shims (posts and pit ledge: base plates)."""
    import numpy as np
    S = Shell(House()); R = [p for p in S.P if p.kind != "steel"]; B = np.array([p.m.bounding_box() for p in R]); W = 1.5 / 12; bad = []
    for p in S.P:
        if p.kind != "steel" or p.key[0] != 1: continue
        b = np.array(p.m.bounding_box()); near = np.where((B[:, :3] < b[3:] + W).all(1) & (B[:, 3:] > b[:3] - W).all(1))[0]
        bad += [(p.key, R[i].code) for i in near if p.m.min_gap(R[i].m, W) < .95 / 12 and R[i].kind != "footing"]
    assert bad == []


def test_hall_beams_run_on_past_the_wells():
    h = House(); S = Shell(h)
    for g in h.hall_lines:
        T = [p for p in S.P if p.kind == "steel" and p.key[0] == 1 and p.key[1] == h.frames.index(g) and p.m.bounding_box()[2] > 20]; assert len(T) == 1 and len(T[0].m.decompose()) == 1
        b = T[0].m.bounding_box(); assert h.D - 3.5 < b[4] - b[1] < h.D                      # their ends sit in pockets of the solid ribs, which stand in from the walls at that height (2026-12-22)


def test_ring_curbs_are_sections_not_solid_rings():
    h = House(); S = [p for p in Shell(h).P if p.kind == "steel" and p.key[:2] in ((1, 93), (1, 94))]; assert len(S) == 6
    for p in S:
        b = p.m.bounding_box(); w, d = b[3] - b[0], b[5] - b[2]; solid = math.pi * ((w / 2) ** 2 - (w / 2 - .37) ** 2) * d      # the thinnest ring, solid
        assert p.m.volume() < .6 * solid


def test_v1_keeps_its_price_basis():
    """v1's frozen bill has no waste marks, so the comparison is with v1 as it was designed."""
    b = json.loads((ROOT / "out/v1/bill.json").read_text()); r = cost.price(b, "mid"); assert not any("reclaimed" in k for k in r["groups"]) and "galvanized floor steel" not in r["groups"]["steel"]


def test_no_stacked_perpends():
    """No vertical joint of a sandstone wall stands within 9 in of one in the course below (31 did before the 54 in block)."""
    assert Shell(House()).stacked == 0
