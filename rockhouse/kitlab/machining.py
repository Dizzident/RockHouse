"""How much sawing each piece needs: the v2 block against the kit bar, from the geometry of the solids.

Every planar face of a solid is put in one of three classes:
  rip    parallel to the long axis and running at least 80% of the piece's length: one through pass of a blade or a
         wire along a bar that can be many pieces long;
  cross  square to the axis at an end: a cross-cut, shared with the next piece off the bar;
  local  anything else. It stops inside the piece, so the tool has to be positioned on that one piece (plunge cut, milling).
`deficit` is the stone that through passes cannot remove (swept silhouette x length - volume): pockets, laps, slots.

Minutes = wall-clock factor x face area / sawing rate + positioning per local face + handling per set-up
          + the share of the deficit that has to be milled / milling rate.
The rates are the sourced ranges in docs/kit_research.md (machining section); the three planning values are ASSUMED within them.
The cost model's `features` line charges a flat rate per face beyond six; `model()` shows what that gives for the same
pieces, so the two can be compared."""
import numpy as np

M2 = 0.0254 ** 2                                  # in2 -> m2
# Planning values by cost scenario. Granite sawing: 1 m2/h is the typical single-blade step cut (Konstanty 2021) and
# the lower end of a single wire (0.9-1.5 m2/h); 3 m2/h assumes a multi-blade block cutter or multi-wire makes the bar.
# Milling: 230-370 cm3/min is a 20 mm finger bit at full depth in granite (maker's feed x section); the share of the
# deficit that is milled rather than sawn off in pieces is ASSUMED (keys and ribs are milled, half-laps are sawn).
RATES = dict(
    low=dict(saw_m2h=3.0, wall=1.3, position_min=1.0, setup_min=5.0, sandstone=4.0, shop=120.0, mill_cm3min=370.0, milled=0.20),
    mid=dict(saw_m2h=1.5, wall=1.5, position_min=2.0, setup_min=8.0, sandstone=2.5, shop=170.0, mill_cm3min=300.0, milled=0.35),
    high=dict(saw_m2h=1.0, wall=2.0, position_min=3.0, setup_min=12.0, sandstone=1.5, shop=250.0, mill_cm3min=230.0, milled=0.50))
FEATURE_RATE = dict(granite=(40, 80, 150), sandstone=(15, 30, 60))          # kit/costs.yaml: per face beyond six (low, mid, high)
SAWN_RATE = dict(granite=(90, 140, 220), sandstone=(35, 60, 100))           # kit/costs.yaml: per m2 of surface


def classify(m, axis=2, tol=0.02):
    """dict(rip, cross, local) -> (faces, area in2), plus length, volume and the deficit volume (in3)."""
    import trimesh
    from manifold3d import Manifold
    g = m.to_mesh(); t = trimesh.Trimesh(np.asarray(g.vert_properties)[:, :3], np.asarray(g.tri_verts), process=True)
    lo, hi = t.vertices[:, axis].min(), t.vertices[:, axis].max(); L = hi - lo
    groups = [list(f) for f in t.facets]; used = {i for f in groups for i in f}; groups += [[i] for i in range(len(t.faces)) if i not in used]
    out = dict(rip=[0, 0.0], cross=[0, 0.0], local=[0, 0.0])
    for f in groups:
        nrm = t.face_normals[f[0]]; a = float(t.area_faces[f].sum()); v = t.vertices[np.unique(t.faces[f])][:, axis]
        if abs(nrm[axis]) < tol and v.max() - v.min() > 0.8 * L: k = "rip"
        elif abs(nrm[axis]) > 1 - tol and (v.max() < lo + tol * L or v.min() > hi - tol * L): k = "cross"
        else: k = "local"
        out[k][0] += 1; out[k][1] += a
    R = np.eye(3)[[(axis + 1) % 3, (axis + 2) % 3, axis]]                      # turn the axis to z, then project
    T = np.hstack([R, np.zeros((3, 1))]); sil = Manifold(g).transform(T).project().area() if hasattr(Manifold, "project") else float("nan")
    out.update(length=float(L), volume=float(m.volume()), deficit=float(sil * L - m.volume()), faces=len(groups))
    return out


def minutes(c, scenario="mid", stone="granite", setups=2):
    """Machine minutes for one piece from its classification."""
    r = RATES[scenario]; rate = r["saw_m2h"] * (r["sandstone"] if stone == "sandstone" else 1.0)
    area = (c["rip"][1] + 0.5 * c["cross"][1] + c["local"][1]) * M2; mill = r["mill_cm3min"] * (r["sandstone"] if stone == "sandstone" else 1.0)
    return r["wall"] * 60 * area / rate + c["local"][0] * r["position_min"] + setups * r["setup_min"] + max(c["deficit"], 0) * 16.387 * r["milled"] / mill


def model(c, stone="granite"):
    """What kit/costs.yaml charges for the same piece: (sawing, features) each as (low, mid, high) CAD."""
    area = (c["rip"][1] + c["cross"][1] + c["local"][1]) * M2
    return tuple(area * s for s in SAWN_RATE[stone]), tuple(max(c["faces"] - 6, 0) * f for f in FEATURE_RATE[stone])


# MEASURED on the v2 checkout (rockhouse.stone.block with params.yaml of 2026-12-18) by classify(); axis = along the wall.
# Kept as numbers so this module runs in any tree. Regenerate with:  python -m rockhouse.kitlab --v2
V2 = dict(
    wall=dict(rip=[8, 2661.1], cross=[3, 265.5], local=[25, 1161.2], length=42.0, volume=9309.2, deficit=2655.0, faces=36),
    roof=dict(rip=[8, 4711.3], cross=[3, 588.7], local=[25, 1771.6], length=44.0, volume=20420.6, deficit=5937.1, faces=36),
    backing=dict(rip=[4, 2236.7], cross=[2, 567.0], local=[8, 436.2], length=36.0, volume=9483.9, deficit=722.1, faces=14))


# The v2 block taken apart (same measurement): what the side laps and the rear keys each add to the bare profile.
V2_PARTS = dict(
    wall={"laps, no keys": dict(rip=[8, 2822.0], cross=[3, 265.5], local=[15, 652.0], deficit=1696.0, faces=26),
          "keys, no laps": dict(rip=[8, 2687.0], cross=[3, 490.0], local=[11, 517.0], deficit=761.0, faces=22),
          "profile only": dict(rip=[8, 2848.0], cross=[3, 490.0], local=[1, 8.0], deficit=42.0, faces=12)},
    roof={"laps, no keys": dict(rip=[8, 4872.0], cross=[3, 589.0], local=[15, 1263.0], deficit=4898.0, faces=26),
          "keys, no laps": dict(rip=[8, 4762.0], cross=[3, 1118.0], local=[11, 520.0], deficit=784.0, faces=22),
          "profile only": dict(rip=[8, 4922.0], cross=[3, 1118.0], local=[1, 11.0], deficit=65.0, faces=12)})


def parts():
    """Rows (family, variant, faces, positioned faces, deficit in3, minutes low/mid/high) for the v2 block taken apart."""
    return [(k, name, c["faces"], c["local"][0], c["deficit"], tuple(minutes(c, sc, "granite", 2) for sc in ("low", "mid", "high")))
            for k, d in V2_PARTS.items() for name, c in d.items()]


def v2_blocks():
    """Classify the v2 wall and roof blocks; needs a tree whose rockhouse.stone has key_pos (v2)."""
    from ..model import House
    from .. import stone
    h = House(); out = {k: classify(stone.block(stone.Joint(h, k)), axis=0) for k in ("wall", "roof")}
    out["backing"] = classify(stone.backing(stone.Joint(h, "wall")), axis=0); return out


def compare():
    """Rows (piece, stone, classification, minutes low/mid/high, model sawing, model features)."""
    from . import profiles as F
    kit = dict(wall=classify(F.solid(F.wall_bar(F.WALL), 36, F.wall_kerf())), roof=classify(F.solid(F.roof_bar(F.ROOF), 36, F.roof_kerf())),
               sand=classify(F.solid(F.sand_bar_hooked(), 36)), plank=classify(F.solid(F.plank_bar(), 120)))
    rows = [("v2 wall block", "granite", V2["wall"], 3), ("kit wall bar", "granite", kit["wall"], 2), ("v2 roof block", "granite", V2["roof"], 3),
            ("kit roof bar", "granite", kit["roof"], 2), ("v2 sandstone block with key pockets", "sandstone", V2["backing"], 2),
            ("kit sandstone bar with nib", "sandstone", kit["sand"], 1), ("kit plank bar, 120 in (seats not modelled)", "sandstone", kit["plank"], 1)]
    return [(n, s, c, tuple(minutes(c, sc, s, k) for sc in ("low", "mid", "high")), *model(c, s)) for n, s, c, k in rows]


def skins(types, base):
    """Machine hours and shop cost of the two granite skins for the whole house, v2 against kit. Each family is counted
    as so many standard pieces of the same total volume (v2 has 136 cut variants of its two blocks, which this cannot
    measure one by one), so this is an estimate of scale, not a bill. Rows: (family, pieces-equivalent, hours, CAD)."""
    rows = compare(); mins = {r[0]: r[3] for r in rows}; FT3 = 1728.0; out = []
    v2 = lambda kind: sum(p["ft3"] * p["count"] for p in base["pieces"] if p["kind"] == kind)
    kit = lambda pre: sum(t.ft3 * t.count for t in types if t.code.startswith(pre))
    for name, vol, std, key in (("v2 wall blocks", v2("granite_wall"), V2["wall"]["volume"] / FT3, "v2 wall block"), ("kit wall bars", kit("GW"), None, "kit wall bar"),
                                ("v2 roof blocks", v2("granite_roof"), V2["roof"]["volume"] / FT3, "v2 roof block"), ("kit roof bars", kit("GR3") + kit("GR1"), None, "kit roof bar")):
        if std is None: std = next(t.ft3 for t in types if t.code == ("GW36" if "wall" in name else "GR36"))
        n = vol / std; h = tuple(n * m / 60 for m in mins[key]); out.append((name, n, h, tuple(x * RATES[sc]["shop"] for x, sc in zip(h, ("low", "mid", "high")))))
    return out
