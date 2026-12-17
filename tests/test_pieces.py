"""The loose stones and steel of the build view: they must fit together without sharing space, and all find room in the yards."""
import itertools
from collections import defaultdict
import numpy as np
import pytest
from rockhouse.model import House
from rockhouse.pieces import PHASE, Shell, hits, lay, schedule


@pytest.fixture(scope="module")
def shell(): return Shell(House())


def test_no_two_pieces_share_space(shell):
    P = shell.P; B = [p.m.bounding_box() for p in P]; cell = defaultdict(list)
    for i, b in enumerate(B):
        for k in itertools.product(*[range(int(b[a] // 5), int(b[a + 3] // 5) + 1) for a in range(3)]): cell[k].append(i)
    pairs = {(a, b) for L in cell.values() for a, b in itertools.combinations(L, 2) if hits(B[a], B[b])}
    assert [(P[a].kind, P[b].kind) for a, b in pairs if (P[a].m ^ P[b].m).volume() > .003] == []


def test_order_and_piles(shell):
    P = shell.P; t0, dur, c = schedule(P); assert t0.min() >= 0 and (t0 + dur).max() <= 1
    pos, R, full, _ = lay(P, t0, c, lambda x, y: -1.6); assert full == 0; assert np.allclose(np.linalg.det(R), 1)


def test_backing_is_set_before_the_granite_it_carries(shell):
    P = shell.P; t0, dur, _ = schedule(P); last, first = {}, {}
    for p, t, d in zip(P, t0, dur):
        if p.kind == "sandstone_wall" and p.key[2] in "SNWE": k = (p.key[2], p.key[0]); last[k] = max(last.get(k, 0), t)
        if p.kind == "granite_wall": k = (p.key[2], p.key[0]); first[k] = min(first.get(k, 9), t)
    assert all(last[k] < first[k] for k in first if k in last)
