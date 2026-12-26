"""The loose stones and steel of the build view: they must fit together without sharing space, and all find room in the yards."""
import itertools
import json
from collections import defaultdict
import numpy as np
import pytest
import yaml
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from rockhouse import rejects
from rockhouse.model import House, ROOT
from rockhouse.pieces import HEAD, PHASE, Shell, hits, lay, marks, schedule, stale
from rockhouse.scene import Scene
from rockhouse.stone import roof_bars, Kit, bay_layout, bay_rows
from rockhouse import heater as HT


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


def test_every_piece_comes_from_the_catalogue(shell):
    """Each stone of the build is a catalogue type turned and moved into place: never mirrored, stretched or cut to fit.
    The solids are made again from a fresh catalogue, so a piece trimmed after it was set would show."""
    K = Kit(House()); used = set(); site = {id(p) for p in shell.cut_on_site}
    assert len(site) <= 40 and all(p.part in ("sandstone_planks", "granite_roof_S", "granite_roof_N", "granite_ridge", "granite_struts") for p in shell.cut_on_site)
    for p in shell.P:
        if p.kind in ("steel", "granite_stack"): assert p.code is None; continue        # the heater's stack is bespoke granite (A-503), not a kit type
        if id(p) in site: continue                                                    # roof stones trimmed round the heater's stack on site: the kit's only field cuts (README)
        assert p.code in K.types, p.kind; t = K.types[p.code]; used.add(p.code); assert (t["kind"], t["mat"]) == (p.kind, p.mat)
        R = np.asarray(p.T)[:, :3] * 12; assert np.allclose(R @ R.T, np.eye(3), atol=1e-9) and np.linalg.det(R) > 0, p.code
        m = K.solid(p.code).transform(p.T); v = m.volume(); assert abs(p.m.volume() - v) < 1e-6 * v and (m ^ p.m).volume() > v * (1 - 1e-6), p.code
    assert len(used) <= (256 if roof_bars(House()) == "bay" else 238)       # bay-long roof bars: 253 when they came, a code for each length and end. Short bars: 238 on trial 2026-12-24: 30 in closers and the arch's legs in bonded halves (8 more shapes), window beams whole again; 200 since the top-course baffle BFc, 201 since the 96 in footing block (2026-12-22): on trial 233 with the beams in halves and 30 in closers, 227 with the four stone fixes (2026-12-23: ribs and kitchen arch in bonded halves, deep lintels, split arch fillers): the kit stays a kit: one kerfed pier block for both hands (2026-12-22)


def test_every_stone_rests_on_something(shell):
    """Lowered by a twentieth of an inch, a stone must cut into the piece under it: nothing is drawn hanging in the air.
    Footings stand on the rock. A baffle is a loose strip in its kerfs, drawn a tenth of an inch clear of the wash it stands on."""
    P = shell.P; B = [np.array(p.m.bounding_box()) for p in P]; cell = defaultdict(list); near = defaultdict(set)
    for i, b in enumerate(B):
        for k in itertools.product(*[range(int((b[a] - .1) // 5), int((b[a + 3] + .1) // 5) + 1) for a in range(3)]): cell[k].append(i)
    for L in cell.values():
        for a, b in itertools.combinations(L, 2):
            if all(B[a][i] - .02 < B[b][i + 3] and B[b][i] - .02 < B[a][i + 3] for i in range(3)): near[a].add(b); near[b].add(a)
    def held(i, d): m = P[i].m.translate((0, 0, -d / 12)); return sum((m ^ P[j].m).volume() for j in near[i] if B[j][2] < B[i][5]) * 1728 > .02
    # The loose ridge strips stand on the crest of the glass, a part of the scene; they carry nothing.
    z0 = HT.STACK["z0"]                                                              # the stack's first course bears on the heater's flue shell, a part of the scene
    assert [(p.code, p.key) for i, p in enumerate(P) if p.kind not in ("footing", "steel") and not p.code in ("RZ36", "RZ18") and not (p.kind == "granite_stack" and abs(B[i][2] - z0) < 1e-6) and not held(i, .25 if p.kind == "granite_baffle" else .05)] == []


def test_fingerprint_follows_the_house(tmp_path):
    """Pieces from an older house stood inside the new gables and flickered in ray traced mode: setup.sh remakes them when this changes."""
    from rockhouse.pieces import SOURCES, fingerprint
    for f in SOURCES: (tmp_path / f).parent.mkdir(parents=True, exist_ok=True); (tmp_path / f).write_text("a")
    a = fingerprint(tmp_path); (tmp_path / "out/model.json").write_text("b"); assert fingerprint(tmp_path) != a


def test_bay_bars_break_joint_and_end_near_a_support():
    """The roof of bay-long bars (params roof.bars: bay): no joint within 12 in of one in the row below, no stone over max_in, and every bar ends within 27 in of
    a rib's line or 39 of a cross wall's (a short stone's far end; a cross wall is 60 in thick), over a gable wall, at a gable's verge or on the stack. One
    short stone stands at the other end of its run, to keep its joint off the one below: its end is 45 in from a rib."""
    h = House(); R = bay_rows(h); bars, _ = bay_layout(h); ribs, cross = [12 * g for g in h.frames], [12 * g for g in h.cross_lines]; J = {(s, y): [q for _, js in runs for q in js] for s, y, c, runs in R}
    for s, y, c, _ in R:
        if (s, y + 18 * c) in J: assert min(abs(a - b) for a in J[s, y][1:-1] for b in J[s, y + 18 * c][1:-1] if a != b or a not in (411, 933)) >= 12, (s, y)
    ends = {v for q in bars for v in (q["x"], q["x"] + q["n"])}; free = {min(ends), max(ends), *(round(12 * v) for v in HT.STACK["x"])}
    gable = lambda v: -12 * h.tw <= v <= 0 or 0 <= v - 12 * h.L <= 12 * h.tw
    assert [v for v in ends - free if not (gable(v) or any(abs(v - q) <= 27 for q in ribs) or any(abs(v - q) <= 39 for q in cross))] == [555]
    assert max(q["n"] for q in bars) <= h.p["roof"]["bay"]["max_in"]


def test_one_granite_on_the_roof(shell):
    """The owner (2026-12-25): stone people can see has one colour. Every roof stone is its own island of the scene file with one tone, the walls' granite, all within 4% of one mean, one
    hue, no vein, knot or rust; no other piece is marked at all; and the game is told to give all of v2's granite one photo."""
    kinds = yaml.safe_load((ROOT / "kit/stones.yaml").read_text())["reject"]["colour"]["kinds"]; assert kinds == []
    S = Scene(House()); S._shell = shell; S.parts = {n: None for n in rejects.PARTS}; files = S.roof_stones(); tone = []
    for n, d in files.items():
        P = [p for p in shell.P if p.part == n]; v, f, rj = d["v"], d["f"], d["rj"]; e = np.c_[f[:, [0, 1]].T, f[:, [1, 2]].T]
        k, lab = connected_components(coo_matrix((np.ones(e.shape[1]), (e[0], e[1])), shape=(len(v), len(v))), directed=False); assert k == len(P), n
        for i, p in enumerate(P):
            q = rj[lab == i]; assert np.ptp(q, 0).max() == 0, (n, p.kind)
            assert np.ptp(q[0, 0]) == 0 and not q[0, 1:].any(), (n, p.kind); tone.append(float(q[0, 0, 0]))
    T = np.array(tone); assert len(T) == sum(p.part in rejects.PARTS for p in shell.P) and T.max() / T.min() < 1.04 / .96 + 1e-6 and np.ptp(T) > .05 * T.mean() and abs(T.mean() - 1) < .01
    D = marks(shell.P); w = D[:, 0::rejects.MARKS, 3].ravel()[:len(shell.P)]
    assert [i for i, p in enumerate(shell.P) if w[i] != (p.part in rejects.PARTS)] == []
    assert not D[:, 2::rejects.MARKS, 1].any() and not any(D[:, k::rejects.MARKS, 3].any() for k in (3, 4, 5))
    assert HEAD["one_granite"] == "granite_even"
    f = ROOT / "out/pieces/pieces.json"
    if f.exists() and not stale(): assert json.loads(f.read_text())["one_granite"] == "granite_even"
    stones = [(q[:, :3] * .3048, t) for q, t in ((np.asarray(m.vert_properties, float), np.asarray(m.tri_verts, int)) for m in (p.m.to_mesh() for p in shell.P if p.part in rejects.PARTS and p.kind != "granite_plank"))]
    assert {A["vein"][3] for A in rejects.lay(stones, "sorted")[2]} == {-1, 0, 1}          # v4's marks come from lay()
