"""The pre-delivery audit (rockhouse.audit): it runs, it still catches what the owner found by walking the house, and the house passes it."""
import copy
from pathlib import Path
import pytest
import yaml
from rockhouse import audit as au
from rockhouse.model import House, Item


@pytest.fixture(scope="module")
def A():
    a = au.Audit(); a.run(); return a


def fresh():
    h, s = au.scene(); return au.Audit(h, s)


def test_report_written(A, tmp_path):
    summ = au.report(A, tmp_path / "audit.md", tmp_path / "audit.json", secs=0.0)
    assert set(summ) == set(au.RATIONALE) and (tmp_path / "audit.md").read_text().startswith("# RockHouse pre-delivery audit")
    assert all(f.key.startswith(f.check + ":") and f.sev in ("error", "warning", "info") for f in A.f)


def test_allowlist_has_reasons():
    allow = yaml.safe_load(au.ALLOW.read_text()) or []
    assert all(set(a) >= {"key", "reason"} and len(a["reason"]) > 10 for a in allow)


def test_audit_fast(A):
    assert sum(A.t.values()) < 60


# ---- the audit catches what the owner found: each case is put into the house and must come back as an error
def test_catches_floating_light_in_a_well():
    a = fresh(); s = next(x for x in a.stairs if x["st"]["kind"] == "spiral"); st = s["st"]; r = st["glass_r"]; x, y = st["c"][0] - r, st["c"][1]
    z = next(st["z1"] - d for d in [2.02 + .25 * k for k in range(16)] if not a.hits(au.box(x - .12, y - .12, st["z1"] - d - .03, x + .12, y + .12, st["z1"] - d + .37)))   # clear of the glass helix (H walkway re-clocking)     # in the well over the flight, west of the newel, clear of the fins and the lining (the straight stair it used came out)
    a.lights = lambda: [dict(x=st["c"][0] - r, y=st["c"][1], z=z, top=z + .02, mount=z + .02, kind="downlight")]; a.c_lights()
    assert any(f.check == "c" and f.sev == "error" and ("well" in f.msg or "headroom" in f.msg) for f in a.f)
    assert any(f.check == "c" and f.sev == "error" and "floats" in f.msg for f in a.f)


def test_catches_floating_desk_and_tall_cabinet_across_a_window():
    h, s = au.scene(); h2 = copy.copy(h); r = next(r for r in h.rooms if r.level == "second" and "bedroom" in r.name.lower()); q = r.rects[0]; cx, cy = (q[0] + q[2]) / 2, (q[1] + q[3]) / 2; z = h.lv["second"]
    w = next(o for o in h.openings if o.level == "second" and o.wall == "S" and o.kind == "window" and q[0] + 1 < o.c < q[2] - 1)
    h2.__dict__["items"] = [Item("test desk", "second", cx - 2, cy - 1, cx + 2, cy + 1, z + 2.3, z + 2.5), Item("test tall cabinet", "second", w.c - 1, h.fin, w.c + 1, h.fin + 1.5, z, z + 7, "cabinet")]
    a = au.Audit(h2, s); a.d_items(); msgs = [f.msg for f in a.f if f.check == "d" and f.sev == "error"]
    assert any("test desk floats" in m for m in msgs) and any("test tall cabinet" in m and w.id in m for m in msgs)


def test_catches_stone_in_a_room():
    a = fresh(); r = next(r for r in a.h.rooms if r.name == "Library / office"); q = r.rects[0]; a.S = a.S + au.box(q[0] - 1, q[1] + 5, 9, q[0] + 1, q[1] + 6, 13)
    a.a_clash(); assert any(f.check == "a" and f.sev == "error" and f.room == r.name and "protrudes" in f.msg for f in a.f)


def test_rib_casings_hide_the_stone_they_box_in(A):
    """Ribs boxed in drywall casings (second-floor rooms) are not stone in the room; the hall's bare ribs, south and (since the owner bared the
    entry's north wall, 2026-12-18) north, still are, each allowed by name."""
    rooms = {r.name for r in A.h.rooms if r.level == "second"}
    assert not [f for f in A.f if f.check == "a" and f.room in rooms and "sandstone_ribs" in f.msg]
    hall = [f for f in A.f if f.check == "a" and f.room == "Great hall" and "protrudes" in f.msg]
    assert {f.key.split("@")[1].split(",")[0] for f in hall} == {"50", "62"} and all(f.allowed and f.key.endswith((",1", ",0")) for f in hall)     # the bare ribs, as their voussoirs
    entry = [f for f in A.f if f.check == "a" and f.room == "Entry" and "protrudes" in f.msg]
    assert {f.key.split("@")[1].split(",")[0] for f in entry} == {"50", "62"} and all(f.allowed.startswith("owner: exposed sandstone") and f.key.endswith((",49", ",50")) for f in entry)


def test_a_finish_cutting_an_allowed_rib_is_still_an_error():
    a = fresh()
    a.parts.append(("test ceiling", "ceiling", au.box(48, .7, 23, 52, 3, 23.2), (48, .7, 23, 52, 3, 23.2))); a.a_clash(); a.apply_allow()
    cut = [f for f in a.f if f.check == "a" and f.room == "Great hall" and "test ceiling" in f.msg]
    assert cut and all("stone in room cut" in f.key and not f.allowed for f in cut)


def test_catches_glass_into_a_ceiling_floor_or_partition():
    a = fresh(); w = next(o for o in a.h.openings if o.id == "W02"); z = (w.z0 + w.z1) / 2
    for n, mat, m in (("test ceiling", "ceiling", au.box(w.c - 4, 0, z, w.c + 4, 3, z + .1)), ("partitions_test", "drywall", au.box(w.c - .25, a.h.fin + .1, w.z0, w.c + .25, 6, w.z1))):
        a.parts.append((n, mat, m, m.bounding_box()))
    a.h_openings(); msgs = [f.msg for f in a.f if f.check == "h" and f.sev == "error" and "W02" in f.msg]
    assert any("test ceiling" in m and "runs into the ceiling" in m for m in msgs) and any("partitions_test" in m for m in msgs)


def test_guard_glass_in_its_own_shoe_is_one_assembly(A):
    s = A.s.parts; assert A.assembly("bannister_glass") == A.assembly("bannister_metal") == "bannister"
    assert len({A.assembly(n) for n in s if n.startswith("spiral_stair_west_")}) == 1 and A.assembly("areaway_guard_glass") == A.assembly("areaway_guard_metal")
    assert au.vol(s["bannister_glass"][1] ^ s["bannister_metal"][1]) > 0                   # the glass stands in its shoe ...
    own = [f for f in A.f if f.check == "h" and any(f"{x}_glass" in f.msg and f"{x}_" in f.msg.split("runs into", 1)[-1] for x in ("bannister", *(S["nm"] for S in A.stairs)))]
    assert not own                                                                        # ... and that is not a clash


def test_stairs_have_treads_and_walking_line(A):
    for s in A.stairs:
        assert len(s["T"]) == s["st"]["n"] - 1, s["st"]["name"]
        assert s["entry"] and s["exit"] and not s["fp"].is_empty


def test_no_errors(A):
    """Delivery gate: no error-level finding that is not in rockhouse/audit_allow.yaml."""
    E = [f"{f.key}: {f.msg}" for f in A.f if f.sev == "error" and not f.allowed]
    assert E == [], f"{len(E)} audit errors:\n" + "\n".join(E[:40])


def test_spiral_bottom_landings_clear(A):
    """The spirals land in the north corners of the lounge (H walkway, 2026-12-20): an 860 mm square outside the glass at the step-on, and round the
    first step, stays clear of furniture; a stool set down on it is an error."""
    sp = [S["st"] for S in A.stairs if S["st"]["kind"] == "spiral"]; assert len(sp) == 2
    for st, room in zip(sp, (House.LOUNGE, House.LOUNGE)):
        lv, z, P = A.spiral_landing(st); assert lv == "basement" and P.area > .9 * au.LANDING ** 2        # the square, less the stair's own first tread
        r = A.room_at(*P.centroid.coords[0], lv); assert r is not None and r.name == room, (st["name"], r and r.name)
        assert not [i.name for i in A.h.items if i.level == lv and "rug" not in i.name and au.sg.box(i.x0, i.y0, i.x1, i.y1).intersects(P)]
    assert not [f for f in A.f if f.check == "f" and "bottom landing" in f.msg]
    a = fresh(); a.h = copy.copy(a.h); lv, z, P = a.spiral_landing(sp[0]); x, y = P.centroid.coords[0]
    a.h.__dict__["items"] = list(a.h.items) + [Item("test stool", "basement", x - .6, y - .6, x + .6, y + .6, z, z + 2.5, "leather")]
    a.f_stairs(); assert any("test stool" in f.msg and "bottom landing" in f.msg for f in a.f if f.check == "f" and f.sev == "error")


def test_second_materials_reach_the_models():
    """A mesh with two materials keeps both on its way to the viewer and the game: the theater's side of the basement partition is dark, the attic baths' tiles have joints (2026-12-26: the exporter gave every face the first)."""
    import json, struct
    f = open(Path(__file__).resolve().parent.parent / "out/rockhouse.glb", "rb"); head = f.read(20)
    if head[:4] != b"glTF": pytest.skip("out/rockhouse.glb is a Git LFS pointer here")
    J = json.loads(f.read(struct.unpack("<I", head[12:16])[0])); S = {m["name"]: {J["materials"][p["material"]]["name"] for p in m["primitives"]} for m in J["meshes"]}
    for mesh, slots in {"H_partitions_basement": {"V_drywall", "V_theater_wall"}, "H_attic_shower_lining": {"V_porc_wall", "V_porc_wall_grout"}, "H_floor_porc": {"V_porc_floor", "V_porc_floor_grout"}}.items(): assert S[mesh] == slots, mesh


def test_bottles_are_not_inside_out():
    """Every bottle's faces look outward: the game draws only a face's front, and the reserve cellar's bottles showed their hollow inner sides (2026-12-26)."""
    import json, struct
    import numpy as np
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    f = open(Path(__file__).resolve().parent.parent / "out/rockhouse.glb", "rb"); head = f.read(20)
    if head[:4] != b"glTF": pytest.skip("out/rockhouse.glb is a Git LFS pointer here")
    J = json.loads(f.read(struct.unpack("<I", head[12:16])[0])); f.read(8); D = f.read(); n = 0
    def read(i, w, t): a = J["accessors"][i]; v = J["bufferViews"][a["bufferView"]]; return np.frombuffer(D, t, a["count"] * w, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, w)
    for m in J["meshes"]:
        for p in m["primitives"]:
            if J["materials"][p["material"]]["name"] not in ("V_wine", "V_amber", "V_bottle_clear"): continue
            P = read(p["attributes"]["POSITION"], 3, "<f4").astype(float); T = read(p["indices"], 1, {5123: "<u2", 5125: "<u4"}[J["accessors"][p["indices"]]["componentType"]]).reshape(-1, 3).astype(int)
            g = connected_components(coo_matrix((np.ones(2 * len(T)), (np.r_[T[:, 0], T[:, 1]], np.r_[T[:, 1], T[:, 2]])), (len(P), len(P))), False)[1][T[:, 0]]
            k = np.maximum(np.bincount(g), 1); c = np.stack([np.bincount(g, P[T].mean(1)[:, i]) / k for i in range(3)], 1); N = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
            out = np.bincount(g, ((P[T[:, 0]] - c[g]) * N).sum(1)); n += len(T); assert out.min() > -1e-9, (m["name"], J["materials"][p["material"]]["name"], int((out < -1e-9).sum()))
    assert n > 50000
