"""The proposed kit as a catalogue: every piece type with its size, faces, count for the v2 plan, reject-block fit and yield.

"measured" types are built as solids here and measured exactly as rockhouse.bill measures the v2 pieces (volume, area,
planar faces). "assumed" types are trim pieces this study did not redesign: their size and faces come from the v2 bill or
from a nominal section, and they are labelled so in every table."""
import json
import math
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
import numpy as np
from . import plan as P, profiles as F, envelope as E, fill, rib

FT3, FT2 = 1728.0, 144.0
ENV_FT3 = P.ENVELOPE[0] * P.ENVELOPE[1] * P.ENVELOPE[2] / FT3
HERE = Path(__file__).parent
ROOT = HERE.parent.parent
RIB_UNIT = 26.0                      # soffit length of one rib wedge, inches: the longest that keeps every wedge inside the envelope
PRIME = ("SP108", "SP120", "SP162", "SPH144", "SPH156")   # declared exceptions to the envelope rule: roof planks span 9 to 13 ft


@dataclass
class Type:
    code: str
    name: str
    kind: str
    count: int
    dims: tuple                      # inches, as the piece lies in the wall: length, then the section
    ft3: float
    ft2: float
    faces: int
    chiral: bool = False
    basis: str = "measured"
    fits: bool = True
    margin: float = 0.0              # inches to spare inside the envelope (negative: how far it is out)
    per_block: int = 0               # pieces from one reject block of envelope size
    profile: str = ""                # pieces with the same profile are one bar cut to different lengths
    note: str = ""

    @property
    def stone(self): return "granite" if self.kind.startswith("granite") else "sandstone"

    @property
    def block_yield(self): return self.per_block * self.ft3 / ENV_FT3


def bars_per_block(poly, length, env=P.ENVELOPE, kerf=P.REJECT_KERF):
    """Most bars of one profile from a block of envelope size: sticks side by side (Z sections nested head to tail),
    each stick cross-cut into as many pieces as its length gives."""
    q = np.asarray(poly, float); best = 0
    try: pitch = E.nest_pitch(q)[0]
    except Exception: pitch = None
    for i in range(3):
        nl = int((env[i] + kerf) // (length + kerf))
        if not nl: continue
        a, b = [env[j] for j in range(3) if j != i]
        for A, B in ((a, b), (b, a)):
            for deg in np.arange(0, 180, 2.0):
                w, h = E.box_of(q, deg)
                if w > A or h > B: continue
                n = int((A + kerf) // (w + kerf)) * int((B + kerf) // (h + kerf))
                if deg == 0 and pitch: n = max(n, (1 + int((A - w) // pitch)) * int((B + kerf) // (h + kerf)))
                best = max(best, nl * n)
    return best


def from_solid(code, name, kind, m, count, poly, length, extra_faces=0, **kw):
    v, a, f, obb = F.measure(m); q = np.asarray(poly, float); ok, margin, how = E.fits(q - q.mean(0), length); w, h = np.ptp(q, 0)
    return Type(code, name, kind, int(count), (round(float(length), 1), round(float(w), 1), round(float(h), 1)), v / FT3, a / FT2, f + extra_faces,
                fits=bool(ok), margin=round(float(margin), 1), per_block=bars_per_block(q, length) if ok else 0, **kw)


def bar(code, name, kind, poly, length, count, kerf=None, **kw):
    return from_solid(code, name, kind, F.solid(poly, length, kerf), count, poly, length, **kw)


def cuboid(code, name, kind, dims, count, faces=6, ft3=None, ft2=None, **kw):
    d = tuple(float(x) for x in dims); ok = E.cuboid_fits(d, allow=2 * P.REJECT_KERF); n, share = E.per_block(d)
    return Type(code, name, kind, int(count), d, ft3 or d[0] * d[1] * d[2] / FT3, ft2 or 2 * (d[0] * d[1] + d[1] * d[2] + d[0] * d[2]) / FT2, faces,
                fits=ok, margin=round(min(e - x for x, e in zip(sorted(d), sorted(P.ENVELOPE))), 1), per_block=n if ok else 0, **kw)


def soffit_bar(clear=0.5):
    """Top course of the south and north skin: the wall bar (no tail) with everything above the plank underside sawn off."""
    from shapely.geometry import Polygon
    s0 = F.WALL["lap"] + F.G + P.COURSE - P.TG * P.TAN - clear; big = 60.0                 # plank underside in bar coordinates: s = s0 + TAN * n
    cut = Polygon(F.wall_bar(F.WALL, tail=False)).intersection(Polygon([(-big, -big), (big, -big), (big, s0 + P.TAN * big), (-big, s0 - P.TAN * big)]))
    return F.ccw([tuple(c) for c in list(cut.exterior.coords)[:-1]])


def section(poly):
    """Area, centroid n and second moment about the centroidal axis parallel to s (bending across the thickness n)."""
    q = np.asarray(F.ccw(poly), float); x, y = q[:, 0], q[:, 1]; x1, y1 = np.roll(x, -1), np.roll(y, -1); c = x * y1 - x1 * y
    A = c.sum() / 2; cx = ((x + x1) * c).sum() / (6 * A); I = ((x * x + x * x1 + x1 * x1) * c).sum() / 12 - A * cx * cx
    return float(A), float(cx), float(I)


def plank_bending():
    """Tension at the underside of the kit planks over the long-term limit, from the v2 check (which uses the plain 14 in
    section) scaled by the section modulus of the rebated bar. The roof load is taken as in v2."""
    c = F.ROOF["c"]; z0 = section(F.plain(P.PLANK_T, c))[2] / (P.PLANK_T / 2); out = {}
    for name, zone, t in (("wings, 14 in plank", "wing", P.PLANK_T), ("hall, 15 in plank", "hall", P.PLANK_T_HALL), ("hall, if it stayed 14 in", "hall", P.PLANK_T)):
        A, n, I = section(F.plank_bar(t=t)); out[name] = P.PLANK_MPA[zone] / P.PLANK_MPA["limit"] * z0 / (I / (t - n))
    return out


def build(shell=None):
    """(types, diagnostics). diagnostics = the filled walls, piers, roof counts and rib figures the checks read."""
    W, X = shell or fill.shell(); n = Counter()
    for w in W.values(): n.update(w.n)
    piers = fill.piers(); roof, lattice = fill.roof(); T = []
    wall, wk = F.wall_bar(F.WALL), F.wall_kerf(); top = soffit_bar(); rb, rk = F.roof_bar(F.ROOF), F.roof_kerf()
    # ---- granite wall skin
    for L in (36, 18): T.append(bar(f"GW{L}", "wall bar", "granite_wall", wall, L, n[("GW", L)], wk, profile="GW"))
    for L in (36, 18): T.append(bar(f"GWT{L}", "wall bar, top sawn to the soffit", "granite_wall", top, L, n[("GWT", L)], wk, profile="GW",
                                    note="the wall bar blank with one more rip cut and no tail"))
    k = P.HALF / P.COURSE; s0 = F.WALL["lap"] + F.G; nrm = np.array([0, -k, -1.0]); nl = np.linalg.norm(nrm)
    rake = F.solid(wall, 36, wk).trim_by_plane(tuple(nrm / nl), -(36 + s0 * k) / nl); apex = rake.trim_by_plane(tuple(np.array([0, -k, 1.0]) / nl), -(s0 * k) / nl)
    T.append(from_solid("GWR", "wall bar, one end sawn to the rake", "granite_wall", rake, n[("GW.rake", 36)], wall, 36, chiral=True, profile="GW", note="left and right ends of each gable course"))
    T.append(from_solid("GWA", "wall bar, gable apex", "granite_wall", apex, n[("GW.apex", 36)], wall, 36, profile="GW"))
    # ---- openings (not redesigned in detail: nominal sections)
    T.append(cuboid("GSL", "sill bar, through the wall, one course high", "granite_sill", (36, 46, 21), X[("GSL", 36)], faces=12, basis="assumed",
                    note="wash, drip, stooled ends (saddle joint); v2 has one-piece slabs up to 9 ft long"))
    T.append(cuboid("GHS", "flat-arch springer, through the wall", "granite_wall", (27, 36, 21), X[("GHS", 36)], faces=12, chiral=True, basis="assumed", note="v2 has no head pieces at all"))
    T.append(cuboid("GHV", "flat-arch voussoir", "granite_wall", (18, 36, 21), X[("GHV", 18)], faces=12, chiral=True, basis="assumed"))
    T.append(cuboid("GHK", "flat-arch key", "granite_wall", (18, 36, 21), X[("GHK", 36)], faces=12, basis="assumed"))
    # ---- granite piers: plain blocks
    pc = Counter()
    for run in piers.R:                                                        # the first block of a run is in the skin plane: one kerf per skin panel that ends on it
        for i, L in enumerate(run["r"]): pc[(tuple(sorted((int(run["f"][2:]), int(L)), reverse=True)), piers.kerfs[int(run["a"] // 10000)] if i == 0 else 0)] += 1
    for ((a, b), kf), c in sorted(pc.items(), reverse=True):
        T.append(cuboid(f"GC{a}x{b}" + (f"K{kf}" if kf else ""), "pier block" + (", baffle kerf in %s" % ("one side" if kf == 1 else "two sides") if kf else ""), "granite_pier", (a, b, P.COURSE), c,
                        faces=6 + 3 * kf, profile="GC", basis="assumed" if kf else "measured", note="kerf not modelled as a solid: 3 faces each" if kf else ""))
    # ---- granite roof
    for L in (36, 18): T.append(bar(f"GR{L}", "roof bar", "granite_roof", rb, L, roof[("GR", L)], rk, profile="GR"))
    T.append(cuboid("GRE", "eave block (v2 section in 18 in units)", "granite_eave", (18, 58.2, 35.6), roof[("GRE", 18)], faces=16, ft3=18.43 / 2, ft2=34.2, basis="assumed",
                    note="v2: 36 in units, 35.6 in thick, which no reject block holds"))
    T.append(cuboid("GRR", "ridge saddle (v2 section in 18 in units)", "granite_ridge", (18, 35.2, 34.7), roof[("GRR", 18)], faces=8, ft3=12.94 / 2, ft2=25.4, basis="assumed"))
    T.append(cuboid("GRV", "verge strip", "granite_verge", (29.6, 15.4, 6.0), roof[("GRV", 28)], faces=12, chiral=True, ft3=1.49, ft2=9.9, basis="assumed"))
    # ---- sandstone walls
    for L in sorted({l for (f, l) in n if f == "SH"}, reverse=True): T.append(bar(f"SH{L}", "wall bar with nib and groove", "sandstone_wall", F.sand_bar_hooked(), L, n[("SH", L)], profile="SH"))
    for L in sorted({l for (f, l) in n if f == "SW"}, reverse=True): T.append(cuboid(f"SW{L}", "plain wall bar", "sandstone_wall", (L, P.TS, P.COURSE), n[("SW", L)], profile="SW"))
    wedge = [(0, 0), (P.TS, 0), (P.TS, P.TS * P.TAN)]
    for L in sorted({l for (f, l) in n if f == "SWT"}, reverse=True): T.append(bar(f"SWT{L}", "wall-head wedge under the planks", "sandstone_wall", wedge, L, n[("SWT", L)], profile="SWT"))
    for L in sorted({l for (f, l) in X if f == "SL"}): T.append(cuboid(f"SL{L}", "door lintel", "sandstone_wall", (L, P.TS, P.COURSE), X[("SL", L)], profile="SW"))
    T.append(cuboid("SAV", "kitchen arch voussoir", "sandstone_wall", (16, P.TS, P.COURSE), X[("SAV", 16)], basis="assumed"))
    T.append(cuboid("SAS", "kitchen arch springer", "sandstone_wall", (24, P.TS, P.COURSE), X[("SAS", 24)], chiral=True, basis="assumed"))
    # ---- sandstone roof planks: the one family that cannot come from reject blocks
    pl = {"SP": F.plank_bar(), "SPH": F.plank_bar(t=P.PLANK_T_HALL), "SPE": F.plank_bar(t=P.PLANK_T_HALL)}
    names = {"SP": "roof plank, 14 in", "SPH": "roof plank over the hall, 15 in", "SPE": "plank on the pier at the side of the hall roof, 15 in"}
    for (f, L), c in sorted(roof.items()):
        if f in pl: T.append(bar(f"{f}{L}", names[f] + (", runs on to the verge" if L == 162 else ""), "sandstone_plank", pl[f], L, c, extra_faces=4, profile="SP" if f == "SP" else "SPH",
                                 note="10 faces measured, plus two sawn seats (4 faces) not modelled"))
    # ---- sandstone ribs: one ring of wedges on the v2 soffit, then a few level courses over the crown
    V = rib.KIT.voussoirs(RIB_UNIT); leaf = P.RIB["leaf"]; each = len(P.FRAMES) * 2 * 2
    for i, (poly, dep) in enumerate(V):
        cut = min(dep) < rib.KIT.d - 1e-6; inwall = poly[:, 0].min() < -1e-6       # its back end lies behind the inside face of the wall
        t = bar(f"SRV{i + 1:02d}", "rib springer, built into the wall" if inwall else "rib wedge" + (", top at the planks" if cut else ""), "sandstone_rib", poly - poly.min(0), leaf, each,
                extra_faces=2 if cut else 0, profile="SRV", basis="assumed" if inwall else "measured",
                note=("counted as a ring wedge; in the wall it becomes a level-bedded springer (tas-de-charge), not designed here" if inwall else "two joint cuts at set angles on a 13 in slab")
                + ("; one plank seat sawn in the top (2 faces, not modelled)" if cut else ""))
        t.dims = (leaf, round(max(dep) * 12, 1), round(float(max(np.linalg.norm(poly[1] - poly[0]), np.linalg.norm(poly[2] - poly[3]))), 1)); T.append(t)
    cap = Counter()
    for z, yo, ye, pcs, mitred in rib.fill_courses(rib.KIT): cap[max(18, math.ceil((ye - yo) * 12 / pcs / 6) * 6)] += pcs
    for L, c in sorted(cap.items(), reverse=True): T.append(cuboid(f"SRC{L}", "rib crown course bar", "sandstone_rib", (L, leaf, P.COURSE), c * each, profile="SRC"))
    # ---- footings: v2 strip footings re-tiled (not redesigned)
    for L, c in ((36, 414), (24, 30), (18, 24)): T.append(cuboid(f"FT{L}", "footing block", "footing", (L, 30, 24), c, basis="assumed", profile="FT", note="v2 volume re-tiled in stock lengths"))
    T = [t for t in T if t.count > 0]
    return T, dict(walls=W, extras=X, piers=piers, roof=roof, lattice=lattice, wedges=V)


# ---------- bills and the cost model ----------
def baseline():
    """The v2 bill as it was before the kit was built into the model: the copy kept beside this file.
    (out/v2/bill.json is now the bill of the kit itself.)"""
    return json.loads((HERE / "baseline_v2.json").read_text())


def bill(types, base=None):
    """The kit in the shape rockhouse.cost.price reads. Everything that is not stone is copied from the v2 bill."""
    b = {k: v for k, v in (base or baseline()).items() if k != "pieces"}
    b["pieces"] = [dict(id=t.code, kind=t.kind, count=t.count, ft3=round(t.ft3, 3), ft2=round(t.ft2, 2), faces=t.faces,
                        dims=[round(x / 12, 2) for x in sorted(t.dims)], chiral=t.chiral) for t in types]
    return b


def by_kind(b, fit=None):
    """{kind: dict(types, programs, pieces, ft3, ft2, extra faces, share of pieces that fit the envelope)}."""
    out = {}
    for t in b["pieces"]:
        if t["kind"] == "steel": continue
        k = out.setdefault(t["kind"], dict(types=0, programs=0, pieces=0, ft3=0.0, ft2=0.0, extra=0, fit=0)); n = t["count"]
        ok = fit[t["id"]] if fit else E.cuboid_fits([x * 12 for x in t["dims"]])
        k["types"] += 1; k["programs"] += 2 if t["chiral"] else 1; k["pieces"] += n; k["ft3"] += t["ft3"] * n; k["ft2"] += t["ft2"] * n
        k["extra"] += max(t["faces"] - 6, 0) * n; k["fit"] += n if ok else 0
    return out


def prices(b, choice=None):
    """{scenario: {line: $}} for the stone work only (the rest of the house is the same in both bills)."""
    from .. import cost
    out = {}
    for s in ("low", "mid", "high"):
        r = cost.price(b, s, choice); lines = Counter()
        for g, d in r["groups"].items():
            if g.startswith("stone"):
                for k, v in d.items(): lines[k] += v
        lines["stone work"] = sum(lines.values()); out[s] = dict(lines)
    return out


def reclaimed():
    """Stone choice for the reject-block case, when this tree's kit/stones.yaml has reclaimed stone (v2 has)."""
    from .. import cost
    S = cost.STONES["stones"]
    if "grey_granite_reclaimed" not in S: return None
    return dict(skin="grey_granite_reclaimed", backing="quartz_sandstone_reclaimed", sandstone_plank="quartz_sandstone")
