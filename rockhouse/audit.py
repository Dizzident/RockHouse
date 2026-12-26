"""Pre-delivery clash and quality audit: catches what the owner keeps finding by walking the house, before he walks it.
uv run python -m rockhouse.audit  ->  out/audit.md (by severity and room) and out/audit.json.  Feet: x east, y north, z up.
Checks (each finding: check, severity error/warning/info, level, room, at = [x0, y0, z0, x1, y1, z1], key, msg):
  a  clash    interior part in stone, or stone in a room, where it shows (overlaps buried in the wall finish or a floor are ignored)
  b  void     a stair well that opens into the hollow between a ceiling and the floor above; a ceiling top you can step onto from a stair
  c  light    ceiling lights in a stair well, not hung from anything, inside a wall, or lower than the door heads in a hall
  d  item     furniture and fixtures outside their room, in a partition, a doorway, a stair, stone, in front of a window, or floating mid-room
  e  plan     every room has a door, opens off a hall (or belongs to the room it opens from), and can be reached from the front door
  f  stair    a 0.8 ft body column and 6 ft 8 in headroom over every tread, the stair starts and ends on the floors of its levels, and a straight
               stair has a clear landing (its width x 860 mm, OBC 9.8.6.3) past each end: no chase, partition or furniture on it; a spiral keeps an
               860 mm square clear outside its glass and round its first step on the floor it stands on (the basement wine room and bar)
  g  zfight   two parts with coplanar faces facing the same way over the same area
  h  opening  a window or door opening, or a pane of guard glass, that runs into a ceiling, floor slab, partition or stair
  i  heater   the masonry heater (parts heater_*, rockhouse.heater): it shares space with nothing; the bridge never touches the column;
              guards and headroom on the landing; the fire doors' clear zones and the pit's aisles; clearances to combustibles; the stack's
              height; headroom under the basin; the round wall off the basement doors and its arches' paths; room round the pool table; the spirals clear of the pit
Generic: stairs are read from model.stairs fields (kind, c, r, rect, levels, z0, z1, n, rise) and their tread solids, not their names.
Assemblies: a stair's parts (<stair>_*) and a glass guard's glass with its bronze shoe, cap, fittings and rail (<x>_glass, <x>_bronze, <x>_rail)
are one assembly; parts of one assembly never clash with each other (glass seated in its shoe is how it is built).
Drywall rib casings (Scene.rib_casings, part "rib_casings") hide the stone they box in: the volume each casing encloses is not room air."""
import fnmatch, json, math, re, sys, time
from collections import defaultdict
from dataclasses import dataclass, asdict
from functools import lru_cache
import numpy as np
import shapely
import shapely.geometry as sg
import yaml
from manifold3d import Manifold, CrossSection, OpType
from .model import House, ROOT
from . import heater as HT, services as SV

OUT = ROOT / "out"; ALLOW = ROOT / "rockhouse" / "audit_allow.yaml"
LEVELS = ("basement", "main", "second", "attic")
STONE = {"sandstone", "granite", "granite_roof", "granite_hidden", "ashlar", "mortar", "insulation"}  # ashlar, mortar: dressed faces and joints of the bare sandstone; insulation: the cellular glass
LINING = ("cavity_insulation", "roof_insulation", "granite_ties", "granite_struts", "roof_keys")   # the envelope (Scene.envelope): cellular glass, and the stone that crosses it
INTERIOR = {"drywall", "ceiling", "oak", "oak_floor", "flags", "theater_wall", "dark_panel", "carpet", "black_steel", "glass", "stainless", "lumber", "brushed_steel", "granite_tread", "carborundum", "porc_wall", "porc_floor"}
FLOORS = {"flags", "oak_floor", "carpet", "porc_floor"}
CIRC = ("Great hall", "Entry", "Corridor", "Gallery", "Bridge", "Vestibule", "Theater lobby", "Rec room")      # halls every room should open onto
OWNED = {"Ensuite": ("bedroom",), "Walk-in closet": ("bedroom",), "Closet": ("bedroom",), "Pantry": ("kitchen",), "AV": ("theater",),
         "Wine cellar": ("lounge",)}   # the reserve cellar belongs to the lounge's wine wall (owner 2026-12-20; H walkway)   # child: parents it may open off
OWNED["Tasting room"] = ("wine", "bar", "lounge")    # the round room under the heater's pit (2026-12-20): off the lobby by its west arch, part of the lounge by its north arch
MAY_FLOAT = ("rug", "island", "dining table", "breakfast table", "coffee table", "pool table", "tasting table", "bar counter", "sofa", "chair", "stool", "recliner", "riser", "mat")
MUST_BACK = re.compile(r"\b(table|desk|bed|vanity|tub|wc|cabinet|shelv\w*|counter|range|refrigerator|washer|racks?|bar|screen|dresser|piano)\b")
TALL = {"shower": 6.8}                                              # fixtures drawn taller than their model box: shower glass and walls
HEADROOM, BODY_R, BODY = 6 + 8 / 12, .8, (.3, 6.4)
LANDING = 860 / 304.8                                                  # OBC 9.8.6.3: landings in a dwelling unit at least 860 mm long, as wide as the stair
EXPOSED_LEVELS = {"attic"}                                         # the attic shows its sandstone planks and ribs where it has no flat ceiling
RATIONALE = {
    "a": "Stone ribs poked through bathroom drywall and ceilings, and a partition ran through a rib. Interior solids must not share space with stone where it shows.",
    "b": "Stair wells exposed the hollow between a ceiling and the floor above: you could see and walk between floors. Well sides must be lined, ceiling tops out of reach.",
    "c": "Ceiling lights were left floating in a stair well. Every light hangs from a ceiling, clear of walls, wells and head height in halls.",
    "d": "Tables floated mid-room and a shower glass crossed a window. Furniture stays in its room, off doors, stairs, stone and windows, backed to a wall unless it is meant to float.",
    "e": "Rooms were strung one after another. Every room opens off a hall, gallery, corridor or vestibule, or belongs to the room it opens from.",
    "f": "A stale ceiling blocked a spiral stair. Every tread needs a clear body column and headroom, and the stair must land on the floors it serves. A chase stood on the service stair's top landing: a straight stair keeps a clear landing its width by 860 mm past each end.",
    "g": "Coplanar faces of two parts flicker (z-fighting) in the game.",
    "h": "The entry's gallery windows ran up past the hall ceiling: glass disappeared into the ceiling. Openings and glass stay clear of ceilings, floors, partitions and stairs.",
    "i": "The heater is 100 t of stone through four floors: it may touch nothing it does not bear on, the bridge must never touch it, and the fire needs its clearances.",
    "j": "Services last 25-50 years in a 10,000-year house: never in the stone but through designed sleeves, never on bare stone, clear of the heater, reachable from inside, with headroom, working space and the site separations.",
}
GUARD_SUFFIX = re.compile(r"_(glass|bronze|metal|rail)$")
SLABS = FLOORS | {"ceiling", "dark_panel"}                               # floors and ceilings by material; plus the gallery deck and its fascia by name
SLAB_NAMES = ("gallery_deck_under", "gallery_fascia")


def box(x0, y0, z0, x1, y1, z1): return Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))
def prism(poly, z0, z1):
    """Shapely polygon(s) extruded from z0 to z1."""
    P = [sg.polygon.orient(p, 1.0) for p in getattr(poly, "geoms", [poly]) if p.geom_type == "Polygon" and p.area > 1e-6]
    if not P or z1 <= z0: return Manifold()
    return Manifold.extrude(CrossSection([np.asarray(r.coords)[:-1] for p in P for r in (p.exterior, *p.interiors)]), z1 - z0).translate((0, 0, z0))
def union(L): L = [m for m in L if not m.is_empty()]; return Manifold.batch_boolean(L, OpType.Add) if L else Manifold()
def vol(m): return 0.0 if m.is_empty() else m.volume()


def split(m, min_vol=0.0):
    """The connected pieces of m, like Manifold.decompose(), but in numpy: decompose() here can take many GB on a mesh of a few thousand vertices
    with hundreds of sliver pieces (the air between lapped stair fins). Pieces under min_vol cu ft are dropped before any Manifold is made."""
    if m.is_empty(): return []
    g = m.to_mesh(); V = np.asarray(g.vert_properties)[:, :3]; T = np.asarray(g.tri_verts).reshape(-1, 3)
    par = np.arange(len(V)); mf, mt = np.asarray(g.merge_from_vert, dtype=np.int64), np.asarray(g.merge_to_vert, dtype=np.int64)
    if len(mf): T = np.where(np.isin(T, mf), np.vectorize(dict(zip(mf.tolist(), mt.tolist())).get, otypes=[np.int64])(T, T), T)   # seam copies of a vertex are one vertex
    def root(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for a, b, c in T:
        ra, rb, rc = root(a), root(b), root(c); par[rb] = ra; par[rc] = ra
    lab = np.array([root(i) for i in range(len(V))]); tl = lab[T[:, 0]]; out = []
    for r in np.unique(tl):
        t = T[tl == r]; p0, p1, p2 = V[t[:, 0]], V[t[:, 1]], V[t[:, 2]]
        if abs(np.einsum("ij,ij->i", p0, np.cross(p1, p2)).sum() / 6) < max(min_vol, 1e-9): continue
        u, inv = np.unique(t, return_inverse=True); out.append(Manifold(__import__("manifold3d").Mesh(vert_properties=np.ascontiguousarray(V[u], dtype=np.float32), tri_verts=np.ascontiguousarray(inv.reshape(-1, 3), dtype=np.uint32))))
    return out
def bb(m): return [round(float(v), 2) for v in m.bounding_box()]
def bhit(a, b, g=0.0): return all(a[i] < b[i + 3] + g and b[i] < a[i + 3] + g for i in range(3))
def poly2d(cs):
    """CrossSection -> shapely: counter-clockwise contours are solid, clockwise ones holes."""
    if cs.is_empty(): return sg.Polygon()
    P = [sg.Polygon(p) for p in cs.to_polygons() if len(p) > 2]; ccw = [p.exterior.is_ccw for p in P]
    return shapely.union_all([p for p, c in zip(P, ccw) if c]).buffer(0).difference(shapely.union_all([p for p, c in zip(P, ccw) if not c]).buffer(0))
def rect(q): return sg.box(*q[:4])


@dataclass
class F:
    check: str; sev: str; level: str; room: str; msg: str; at: list; key: str; allowed: str = ""


def prism_zfight(P, tol=.003, min_area=.01, focus=None):
    """Coplanar faces that look the same way in a set of plan prisms [(name, material, plan, z0, z1)] (the pit sofas and their stone, which
    Blender extrudes from rockhouse.heater): tops or bottoms at one height over a shared plan area, and sides on one line with the same
    outward side over a shared length and height. focus: only pairs with one of these indices. Returns [(i, j, what, sq ft, (x, y, z))]."""
    def ccw(q): q = list(q); return q if sum(q[k][0] * q[(k + 1) % len(q)][1] - q[(k + 1) % len(q)][0] * q[k][1] for k in range(len(q))) > 0 else q[::-1]
    Q = [(n, mat, ccw(q), z0, z1, sg.Polygon(q).buffer(0)) for n, mat, q, z0, z1 in P]; out = []
    for i in range(len(Q)):
        for j in range(i + 1, len(Q)):
            if focus is not None and i not in focus and j not in focus: continue
            a, b = Q[i], Q[j]
            for za, zb, what in ((a[3], b[3], "bottom"), (a[4], b[4], "top")):
                if abs(za - zb) < tol and a[5].intersection(b[5]).area > min_area: c = a[5].intersection(b[5]).representative_point(); out.append((i, j, what, a[5].intersection(b[5]).area, (c.x, c.y, za)))
            h = min(a[4], b[4]) - max(a[3], b[3])
            if h <= tol: continue
            for k in range(len(a[2])):
                p0, p1 = np.array(a[2][k], float), np.array(a[2][(k + 1) % len(a[2])], float); L = np.linalg.norm(p1 - p0)
                if L < tol: continue
                u = (p1 - p0) / L; n_ = np.array([u[1], -u[0]])                                     # outward normal of a ccw ring
                for m in range(len(b[2])):
                    q0, q1 = np.array(b[2][m], float), np.array(b[2][(m + 1) % len(b[2])], float); M = np.linalg.norm(q1 - q0)
                    if M < tol or abs(abs(np.dot(u, (q1 - q0) / M)) - 1) > 1e-4 or np.dot(n_, np.array([(q1 - q0)[1], -(q1 - q0)[0]]) / M) < .9999: continue
                    if abs(np.dot(q0 - p0, n_)) > tol or abs(np.dot(q1 - p0, n_)) > tol: continue
                    s0, s1 = sorted((np.dot(q0 - p0, u), np.dot(q1 - p0, u))); ov = min(L, s1) - max(0, s0)
                    if ov * h > min_area: c = p0 + u * (max(0, s0) + ov / 2); out.append((i, j, "side", ov * h, (c[0], c[1], max(a[3], b[3]) + h / 2)))
    return out


@lru_cache(maxsize=1)
def scene():
    from .scene import Scene
    h = House(); s = Scene(h); s.stone(); s.envelope(); s.interior(); s.windows(); s.expose(); s.services(); return h, s


class Audit:
    def __init__(self, h=None, s=None):
        if h is None: h, s = scene()
        self.h, self.s = h, s; self.Z = {k: h.lv[k] for k in LEVELS}; self.f = []; self.t = {}
        self.parts = [(n, mat, m, m.bounding_box()) for n, (mat, m) in s.parts.items()]
        self.S = union([m for n, mat, m, _ in self.parts if mat in STONE and n not in LINING and not n.startswith("heater_")]); self.S.volume()     # the envelope stays out: it lies outside every room (checked on its own in a_clash); the heater is checked on its own (i)
        sh = getattr(s, "_shell", None); self.SP = [(p.m, p.m.bounding_box(), p.part) for p in sh.P if p.part and p.mat in STONE] if sh else [(self.S, self.S.bounding_box(), "stone")]
        self.SP += [(m, pb, n) for n, mat, m, pb in self.parts if n.startswith("heater_") and (mat in STONE or mat == "soapstone")]    # heater stone: items, lights and stairs see it
        self.cell = defaultdict(list)                                                # the loose stones on a 6 ft grid, for quick local probes
        for i, (m, b, _) in enumerate(self.SP):
            for k in self._cells(b): self.cell[k].append(i)
        self.ceil_parts = union([m for n, mat, m, _ in self.parts if mat in ("ceiling", "dark_panel")])
        self.floors = union([m for n, mat, m, _ in self.parts if mat in FLOORS or n.startswith("thresholds")])
        rc = s.parts.get("rib_casings", (None, Manifold()))[1]                      # each casing with the hollow it encloses filled: hidden, not room air
        self.casing_fill = union([c.hull() for c in split(rc)]) if not rc.is_empty() else Manifold()
        self.stairs = [self._stair(st) for st in h.stairs]; self.rooms = self._room_vols()

    # ------------------------------------------------------------ helpers
    def add(self, check, sev, level, room, msg, at, subject):
        at = [round(float(v), 2) for v in at]; c = at[:2] if len(at) < 6 else [(at[0] + at[3]) / 2, (at[1] + at[4]) / 2]
        self.f.append(F(check, sev, level or "-", room or "-", msg, at, f"{check}:{level or '-'}:{room or '-'}:{subject}@{round(c[0])},{round(c[1])}"))

    def assembly(self, n):
        """The assembly a part belongs to: a stair (all its parts), a glass guard (its glass, bronze shoe/cap/fittings and rail), else the part."""
        st = next((S["nm"] for S in getattr(self, "stairs", ()) if n.startswith(S["nm"] + "_")), None)
        return st or GUARD_SUFFIX.sub("", n)

    def level_at(self, z): return max((k for k in LEVELS if self.Z[k] <= z + .3), key=self.Z.get, default="basement")

    def locate(self, x, y, z, tol=1.0):
        """(level, room name) of a point: the room whose open volume holds it (the highest floor wins), else the nearest room on the level below it."""
        p = sg.Point(x, y); R = [rv for rv in self.rooms if rv["z0"] - .25 <= z <= rv["z1"] + .3 and rv["P"].buffer(.05).contains(p)]
        if R: rv = max(R, key=lambda rv: rv["z0"]); return rv["r"].level, rv["r"].name
        lv = self.level_at(z); r = self.room_at(x, y, lv, tol); return lv, r.name if r else None

    def locb(self, b, tol=1.0): return self.locate((b[0] + b[3]) / 2, (b[1] + b[4]) / 2, (b[2] + b[5]) / 2, tol)

    def room_at(self, x, y, level, tol=.05):
        best = None
        for r in self.h.rooms:
            if r.level != level: continue
            for q in r.rects:
                d = rect(q).distance(sg.Point(x, y))
                if d <= tol and (best is None or d < best[1]): best = (r, d)
        return best[0] if best else None

    def room_of_box(self, b, level):
        """Room on `level` holding most of the plan box b."""
        P = sg.box(*b); best = max(((r, sum(rect(q).intersection(P).area for q in r.rects)) for r in self.h.rooms if r.level == level), key=lambda t: t[1], default=(None, 0))
        return best[0] if best[1] > 1e-4 else None

    def _room_vols(self):
        """(room, open volume, z0, z1, stone shows by design) per room: its rectangles from the floor to its ceiling (attic: to the roof planks)."""
        R = []
        for r in self.h.rooms:
            z0 = self.Z[r.level]; P = shapely.union_all([rect(q) for q in r.rects]); col = prism(P, z0 + 1, z0 + (60 if r.level == "attic" else r.ceiling + 1.5))
            cz = bb(self.ceil_parts ^ col)[2] if not (self.ceil_parts ^ col).is_empty() else None
            up = min((self.Z[k] for k in LEVELS if self.Z[k] > z0 + 2), default=z0 + r.ceiling + 2) - .17         # no ceiling: open to the floor above
            top = cz if cz is not None else (z0 + 60 if r.level == "attic" else max(z0 + r.ceiling, up))
            V = prism(P, z0, top)
            if r.level == "attic": V = V ^ self.s.under
            if not self.casing_fill.is_empty() and bhit(V.bounding_box(), self.casing_fill.bounding_box()): V = V - self.casing_fill
            R.append(dict(r=r, V=V, z0=z0, z1=top, P=P, exposed=(r.level in EXPOSED_LEVELS and cz is None) or r.finish != "finished"))
        return R

    def _stair(self, st):
        """Tread outlines (sliced from the stair's tread solid, else from its fields), walking points, footprint."""
        nm = st["name"].lower().replace(" ", "_"); T = self.s.parts.get(f"{nm}_treads", (None, None))[1]; n, rise, z0 = st["n"], st["rise"], st["z0"]; out = []
        for i in range(n - 1):
            zt = z0 + (i + 1) * rise; P = poly2d(T.slice(zt - .03)) if T is not None else sg.Polygon()
            if P.is_empty: continue
            if "c" in st:
                c = st["c"]; d = [math.hypot(x - c[0], y - c[1]) for x, y in np.asarray(P.exterior.coords if P.geom_type == "Polygon" else P.convex_hull.exterior.coords)]
                rw = (min(d) + max(d)) / 2; a = math.atan2(P.centroid.y - c[1], P.centroid.x - c[0]); w = (c[0] + rw * math.cos(a), c[1] + rw * math.sin(a))
            else: w = (P.centroid.x, P.centroid.y)
            out.append(dict(P=P, zt=zt, w=w))
        fp = shapely.union_all([t["P"] for t in out]) if out else sg.Polygon()
        if st["kind"] == "spiral": fp = fp.union(sg.Point(*st["c"]).buffer(st.get("r", 1) * .2))
        step = lambda a, b: (b[0] - a[0], b[1] - a[1])
        if len(out) >= 2:
            v0, v1 = step(out[0]["w"], out[1]["w"]), step(out[-2]["w"], out[-1]["w"])
            entry = (out[0]["w"][0] - v0[0], out[0]["w"][1] - v0[1]); exit_ = (out[-1]["w"][0] + v1[0], out[-1]["w"][1] + v1[1])
        else: entry = exit_ = None
        return dict(st=st, nm=nm, T=out, fp=fp, entry=entry, exit=exit_, own={f"{nm}_treads", f"{nm}_structure", f"{nm}_antislip", f"{nm}_grit"})

    @staticmethod
    def _cells(b, g=6.0):
        import itertools; return itertools.product(*[range(int(b[a] // g), int(b[a + 3] // g) + 1) for a in range(3)])

    def stones(self, b, named=False):
        """Loose stones whose boxes meet box b (with their part names)."""
        I = {i for k in self._cells(b) for i in self.cell.get(k, ())}; return [self.SP[i][::2] if named else self.SP[i][0] for i in sorted(I) if bhit(b, self.SP[i][1])]

    def stone_names(self, C):
        b = C.bounding_box(); return ", ".join(sorted({n for m, n in self.stones(b, True) if vol(m ^ C) > .005})) or "stone"

    def hits(self, M, skip=(), mats=None, asm=None):
        """(name, material, piece) of every part (stone as one) that M overlaps; asm: leave out the parts of that assembly."""
        b = M.bounding_box(); out = []
        for n, mat, m, pb in self.parts:
            if n in skip or (asm and self.assembly(n) == asm) or mat in STONE or (mats and mat not in mats) or not bhit(b, pb): continue
            X = M ^ m
            if vol(X) > 1e-4: out.append((n, mat, X))
        if not mats or STONE & set(mats):
            X = union([M ^ m for m in self.stones(b)])
            if vol(X) > 1e-4: out.append(("stone", "stone", X))
        return out

    # ------------------------------------------------------------ a: clashes
    def a_clash(self):
        shown = []                                                                  # stone that shows inside a finished room: (finding, room, plan box)
        for rv in self.rooms:
            X = rv["V"] ^ self.S
            if X.is_empty(): continue
            C = [c for c in split(X, .05) if vol(c) > .05]
            if rv["exposed"]:
                if C: self.add("a", "info", rv["r"].level, rv["r"].name, f"{len(C)} pieces of exposed stone in the room (by design: no flat ceiling)", [f(round(float(c.bounding_box()[i]), 2) for c in C) for f, i in ((min, 0), (min, 1), (min, 2), (max, 3), (max, 4), (max, 5))], "exposed")   # box of the boxes: the bare rec room's union is slow
                continue
            for c in C:
                self.add("a", "error", rv["r"].level, rv["r"].name, f"{self.stone_names(c)} protrudes {self._depth(c, rv):.2f} ft into the room ({vol(c):.2f} cu ft)", bb(c), "stone in room"); b = c.bounding_box()
                shown.append((self.f[-1], rv, sg.box(b[0], b[1], b[3], b[4])))
        for n, mat, m, pb in self.parts:                                            # interior parts in stone
            stair = next((s for s in self.stairs if n.startswith(s["nm"] + "_")), None)
            if mat in STONE or not (mat in INTERIOR or stair): continue
            X = m ^ self.S
            if X.is_empty(): continue
            for C in split(X, .005):
                if vol(C) < .005: continue
                b = C.bounding_box(); lv, rn = self.locb(b); q = sg.box(b[0], b[1], b[3], b[4])
                seen = [rv for rv in self.rooms if rv["z0"] - .05 < b[5] and b[2] < rv["z1"] + .05 and rv["P"].intersects(q)
                        and vol(C ^ prism(rv["P"], rv["z0"] - .05, rv["z1"] + .05)) > 1e-3]
                lit = [rv for rv in seen if not rv["exposed"]]
                if lit or stair or mat == "glass":
                    same = next((f for f, rv, p in shown if lit and rv is lit[0] and p.buffer(.1).intersects(q)), None)
                    if same:                                                           # the same stone, already reported in the room: a finish cuts it,
                        same.msg += f"; it cuts {n}"; same.key = same.key.replace(":stone in room@", ":stone in room cut@"); continue   # so no allowlist entry for bare stone covers it
                    rn = lit[0]["r"].name if lit else rn; self.add("a", "error", lv, rn, f"{n} ({mat}) runs into stone where it shows ({vol(C):.2f} cu ft)", bb(C), n)
                elif seen and mat in FLOORS | {"ceiling"}:
                    self.add("a", "info", lv, seen[0]["r"].name, f"{n} meets the exposed stone it passes round (by design)", bb(C), n)
                elif n.startswith("partitions_") or seen:
                    ps = [p for p in self.h.partitions if p.level == lv and sg.box(p.x0, p.y0, p.x1, p.y1).intersects(q.buffer(-.01))]
                    thru = any((b[0] <= p.x0 + .02 and b[3] >= p.x1 - .02) if p.x1 - p.x0 < p.y1 - p.y0 else (b[1] <= p.y0 + .02 and b[4] >= p.y1 - .02) for p in ps)
                    rn = seen[0]["r"].name if seen else rn
                    if thru: self.add("a", "warning", lv, rn, f"stone passes through {n}: case or notch the wall round it", bb(C), n)
                    else: self.add("a", "error", lv, rn, f"a face of {n} stands inside stone: the wall runs through the stone", bb(C), n)
        LN = union([m for n, mat, m, _ in self.parts if n in LINING[:2]])          # nothing but stone passes through the cellular glass: frames, glass, doors, decks, floors
        for n, mat, m, pb in [] if LN.is_empty() else self.parts:
            if n in LINING or mat in STONE or not bhit(pb, LN.bounding_box()): continue      # stone (ribs, planks, the wall itself) may pass through it
            for C in split(m ^ LN, 1e-3):
                if vol(C) > 1e-3: b = C.bounding_box(); lv, rn = self.locb(b); self.add("a", "error", lv, rn, f"{n} ({mat}) runs into the cellular glass ({vol(C):.3f} cu ft)", bb(C), f"{n} insulation")
        for d in self.h.doors:                                                       # door openings blocked by stone
            z = self.Z[d.level]; O = box(d.x - d.w / 2, d.y - .3, z, d.x + d.w / 2, d.y + .3, z + d.h) if d.axis == "x" else box(d.x - .3, d.y - d.w / 2, z, d.x + .3, d.y + d.w / 2, z + d.h)
            X = union([O ^ m for m in self.stones(O.bounding_box())])
            if vol(X) > .01: self.add("a", "error", d.level, self.locate(d.x, d.y, z + 1)[1], f"door {d.id} opening is blocked by stone", bb(X), f"door {d.id}")

    def _depth(self, c, rv):
        """How far a piece of stone reaches into the room from its walls."""
        P = poly2d(c.project()).intersection(rv["P"]); B = rv["P"].boundary
        return max((B.distance(sg.Point(x, y)) for g in getattr(P, "geoms", [P]) if g.geom_type == "Polygon" for x, y in g.exterior.coords), default=0.0)

    # ------------------------------------------------------------ b: voids at stair wells
    def b_void(self):
        RV = union([rv["V"] for rv in self.rooms])
        for S in self.stairs:
            st, fp = S["st"], S["fp"]
            if fp.is_empty: continue
            z0, z1 = st["z0"], st["z1"]; x0, y0, x1, y1 = fp.bounds; G = 3.0; Lb = box(x0 - G, y0 - G, z0 - .1, x1 + G, y1 + G, z1 + 8)
            solid = union([m ^ Lb for n, mat, m, pb in self.parts if bhit(Lb.bounding_box(), pb)] + [self.S ^ Lb, RV ^ Lb])
            free = Lb - solid - prism(fp, z0 - .2, z1 + 8.1); col = prism(fp.buffer(.3), z0, z1 + 8); wide = prism(fp.buffer(.9), z0 - 1, z1 + 9); voids = []     # the stair's own footprint filled: the slivers between its lapped fins are no part of a hollow
            for C in split(free, .1):                                               # air outside every room that the well opens into
                if vol(C) < .1 or vol(C ^ col) < .02: continue
                out = C - wide
                if vol(out) > .3:
                    b = out.bounding_box(); lv, rn = self.locate((b[0] + b[3]) / 2, (b[1] + b[4]) / 2, b[5] + .5, 4); voids.append(b)
                    self.add("b", "error", lv, rn, f"{st['name']}: the well opens into the hollow between floors, {vol(out):.0f} cu ft at z {b[2]:.2f} to {b[5]:.2f}: line the well", bb(out), f"{S['nm']} well")
            ring = prism(fp.buffer(2.0).difference(fp), z0, z1 + 1); rails = [m for n, mat, m, pb in self.parts if n.startswith(S["nm"] + "_") or n.startswith("bannister")]
            for n, mat, m, pb in self.parts:                                         # a ceiling top you could step onto from a tread
                if mat not in ("ceiling", "dark_panel", "drywall") or not bhit(ring.bounding_box(), pb): continue
                for C in split(m ^ ring, .01):
                    if vol(C) < .01: continue
                    b = C.bounding_box(); top = b[5]; q = poly2d(C.slice((b[2] + b[5]) / 2))
                    near = sorted((t for t in S["T"] if abs(t["zt"] - top) < 2.0 and t["P"].distance(q) < 1.5), key=lambda t: t["P"].distance(q))
                    if not near or any(abs(top - lz) < .05 for lz in self.Z.values()): continue
                    over = box(b[0] + .05, b[1] + .05, top + .05, b[3] - .05, b[4] - .05, top + 2.5); ob = over.bounding_box()
                    if over.is_empty() or vol(union([over ^ m_ for m_ in [RV] + self.stones(ob) + [mm for nn, mt, mm, bq in self.parts if bhit(ob, bq)]])) > .1 * vol(over): continue   # no room to stand on it (each cropped first: the whole parts are big)
                    t = near[0]; path = prism(shapely.shortest_line(sg.Point(*t["w"]), q).buffer(.15), t["zt"] + .3, t["zt"] + 3); pb_ = path.bounding_box()
                    if vol(union([path ^ mm for nn, mt, mm, bq in self.parts if nn != n and mt in ("drywall", "theater_wall") and bhit(pb_, bq)] + [path ^ x for x in self.stones(pb_)])) > 1e-3: continue   # walled off
                    guarded = vol(union([path ^ x for x in rails])) > 1e-3; lv, rn = self.locate(*t["w"], t["zt"] + 1, 4); inside = any(bhit(b, v, .1) for v in voids)
                    self.add("b", "warning" if guarded else "error", lv, rn, f"{st['name']}: the top of {n} at z {top:.2f} lies open beside the tread at z {t['zt']:.2f}"
                             + (" behind its rail" if guarded else "; you can step onto it") + (" (in the open well hollow)" if inside else ""), bb(C), f"{S['nm']} walkable {n}")

    def landings(self, st):
        """(level, floor z, plan box) of the clear landing past each end of a straight stair: its width across, LANDING along the travel (a dwelling unit)."""
        x0, y0, x1, y1 = st["rect"]; sgn, ax = st["down"][0], st["down"][1]; L, e = LANDING, .03
        lo, hi = (y0, y1) if ax == "y" else (x0, x1); top, bot = ((lo - L, lo), (hi, hi + L)) if sgn == "+" else ((hi, hi + L), (lo - L, lo))
        box_ = lambda a, b: (x0 + e, a, x1 - e, b) if ax == "y" else (a, y0 + e, b, y1 - e)
        return [(st["levels"][-1], st["z1"], box_(*top)), (st["levels"][0], st["z0"], box_(*bot))]

    def spiral_landing(self, st):
        """(level, floor z, plan polygon) kept clear where a spiral stair meets its bottom floor (the basement): a LANDING square radially outside the
        guard glass at the step-on angle, and a LANDING square round the walking point you step on and off from. The owner set the spirals down in the
        middle of rooms (2026-12-20), so furniture must stay off this."""
        c, a = st["c"], math.radians(st["exits"][st["levels"][0]]); u, v = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a)); L = LANDING
        m = (c[0] + (st["glass_r"] + L / 2) * u[0], c[1] + (st["glass_r"] + L / 2) * u[1])
        sq = sg.Polygon([(m[0] + i * L / 2 * u[0] + j * L / 2 * v[0], m[1] + i * L / 2 * u[1] + j * L / 2 * v[1]) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        S = next(x for x in self.stairs if x["st"] is st); w = S["entry"]
        P = sq.union(sg.Point(*w).buffer(L / 2, cap_style=3)).difference(S["fp"]) if w else sq
        return st["levels"][0], st["z0"], P

    def _near_room(self, S, lv):
        c = S["fp"].centroid; r = self.room_at(c.x, c.y, lv, 3.0); return r.name if r else None

    # ------------------------------------------------------------ c: lights
    def lights(self):
        """Ceiling lights: the exported ones (out/viewer/layout.json) when that is newer than the model and the Blender scene, else the
        positions blender/build_scene.py lighting() gives them. (x, y, z of the lamp, mount z, kind)."""
        lay = OUT / "viewer" / "layout.json"; src = [ROOT / "rockhouse" / "model.py", ROOT / "blender" / "build_scene.py", ROOT / "params.yaml"]
        if lay.exists() and all(lay.stat().st_mtime > p.stat().st_mtime for p in src if p.exists()):
            L = [l for l in json.loads(lay.read_text())["lights"] if l.get("size", 1) < .6 and 0 < l["p"][0] < self.h.L and 0 < l["p"][1] < self.h.D]     # ceiling lights indoors
            P = predicted_lights(self.h); self.light_src = "out/viewer/layout.json"; out = []
            for l in L:                                                                    # where the prediction has the same lamp, take its mount (cords on pendants and cage lights)
                x, y, z = l["p"]; q = min(P, key=lambda q: (q["x"] - x) ** 2 + (q["y"] - y) ** 2 + (q["z"] - z) ** 2, default=None)
                near = q is not None and abs(q["x"] - x) < .5 and abs(q["y"] - y) < .5 and abs(q["z"] - z) < 1
                out.append(dict(x=x, y=y, z=z, top=q["top"] if near else z + .1, mount=q["mount"] if near else z + .15, kind=q["kind"] if near else "exported"))
            return out
        self.light_src = "predicted from blender/build_scene.py lighting()"; return predicted_lights(self.h)

    def c_lights(self):
        L = self.lights(); self.n_lights = len(L)
        door_head = {lv: max([d.h + .3 for d in self.h.doors if d.level == lv] + [o.z1 - self.Z[lv] for o in self.h.openings if o.level == lv and o.kind in ("xdoor", "arch", "door")] + [7.0]) for lv in LEVELS}
        bare = defaultdict(list)
        for l in L:
            x, y, z = l["x"], l["y"], l["z"]; lv, rn = self.locate(x, y, z); bot = z - .1; at = [x, y, z]; seen = l["kind"] != "area"
            for S in self.stairs:                                                                         # in a stair well or over a stair
                st = S["st"]
                if not (st["z0"] - .1 < z < st["z1"] + 9) or not S["fp"].buffer(.5).contains(sg.Point(x, y)): continue
                under = [t["zt"] for t in S["T"] if t["P"].buffer(.6).contains(sg.Point(x, y)) and t["zt"] < z]
                if under and bot - max(under) < HEADROOM: self.add("c", "error", lv, rn, f"light {bot - max(under):.1f} ft over a tread of {st['name']}: in its headroom", at, f"light {S['nm']}")
                elif z > st["z1"] - 6 or not under: self.add("c", "error", lv, rn, f"light hangs in the well of {st['name']}", at, f"light well {S['nm']}")
            up = box(x - .12, y - .12, l["mount"] - .05, x + .12, y + .12, l["mount"] + .35)                 # something to hang from
            pend = l["kind"] == "exported" and any(rv["exposed"] and rv["r"].level == "attic" and rv["r"].name == rn for rv in self.rooms)   # exported attic pendant: cord to the planks
            fit = any(re.match(r"upper .*cabinet|range hood", i.name) and i.level == lv and i.x0 - .05 < x < i.x1 + .05 and i.y0 - .05 < y < i.y1 + .05 and i.z0 - .05 < l["mount"] + .35 and i.z0 > z - .05 for i in self.h.items)      # under a wall cabinet or the hood (2026-12-24)
            if not pend and not fit and not self.hits(up):
                if seen: self.add("c", "error", lv, rn, f"light floats: nothing within 0.35 ft above its mount at z {l['mount']:.2f}", at, "light floating")
                else: bare[(lv, rn)].append(at)
            body = box(x - .2, y - .2, bot, x + .2, y + .2, min(l["top"], l["mount"] - .05))
            H = [n for n, mat, X in self.hits(body) if mat not in ("ceiling", "dark_panel") and not n.startswith("gallery_deck")] if l["top"] > bot else []
            if H: self.add("c", "error", lv, rn, f"light fixture inside {', '.join(sorted(set(H)))}", at, "light in solid")
            if rn is None: self.add("c", "warning", lv, None, "light outside every room", at, "light no room")
            elif rn.startswith(CIRC) and bot < self.Z[lv] + door_head[lv]: self.add("c", "error", lv, rn, f"light hangs to {bot - self.Z[lv]:.1f} ft above the floor, below the door heads ({door_head[lv]:.1f} ft) of a hall", at, "light low")
        for (lv, rn), P in bare.items():                                     # lamps with no fixture drawn (unfinished rooms): light only, one line per room
            P = np.array(P); self.add("c", "warning", lv, rn, f"{len(P)} bare area light(s) with nothing above them (no fixture is drawn; give the room a ceiling or hang them from the joists)", [*P.min(0), *P.max(0)], "bare lights")

    # ------------------------------------------------------------ d: furniture and fixtures
    def d_items(self):
        h = self.h; f = h.fin
        for i in h.items:
            lv, z0 = i.level, self.Z[i.level]; P = sg.box(i.x0, i.y0, i.x1, i.y1); kind = next((k for k in TALL if k in i.name), None); z1 = max(i.z1, i.z0 + TALL[kind]) if kind else i.z1
            r = self.room_of_box((i.x0, i.y0, i.x1, i.y1), lv); rn = r.name if r else None; at = [i.x0, i.y0, i.z0, i.x1, i.y1, z1]; solid = z1 - i.z0 > .1 and "rug" not in i.name and "mat" not in i.name.split()
            if r is None: self.add("d", "error", lv, None, f"{i.name} stands outside every room of its level", at, i.name); continue
            RP = shapely.union_all([rect(q) for q in r.rects]); out = P.difference(RP.buffer(.05)).area
            if out > .05: self.add("d", "error", lv, rn, f"{i.name} sticks {out:.1f} sq ft out of its room", at, i.name)
            if not (z0 - .05 <= i.z0 <= z0 + 12): self.add("d", "error", lv, rn, f"{i.name} at z {i.z0} is not on its level ({lv} {z0})", at, i.name)
            if not solid: continue
            for p in h.partitions:
                if p.level == lv and P.intersection(sg.box(p.x0, p.y0, p.x1, p.y1)).area > .01: self.add("d", "error", lv, rn, f"{i.name} overlaps a partition", at, i.name + " partition")
            for n, c in self._clear_zones(lv):
                if P.intersection(c).area > .05: self.add("d", "error", lv, rn, f"{i.name} stands in the clear path of {n}", at, f"{i.name} door {n}")
            for S in self.stairs:
                if lv in S["st"]["levels"] and abs(S["st"]["z0"] - z0) < .1 and P.intersection(S["fp"]).area > .05: self.add("d", "error", lv, rn, f"{i.name} stands on {S['st']['name']}", at, f"{i.name} stair")
            for o in h.openings:                                                                         # in front of a window or outside door
                if o.kind == "xdoor" or o.kind == "arch" or not (o.z0 - .05 < z1 and i.z0 < o.z1): continue
                if o.kind != "door" and z1 <= o.z0 + .05: continue
                span = {"S": sg.box(o.c - o.w / 2, -1, o.c + o.w / 2, f + .6), "N": sg.box(o.c - o.w / 2, h.D - f - .6, o.c + o.w / 2, h.D + 1),
                        "W": sg.box(-1, o.c - o.w / 2, f + .6, o.c + o.w / 2), "E": sg.box(h.L - f - .6, o.c - o.w / 2, h.L + 1, o.c + o.w / 2)}.get(o.wall)
                if span is not None and P.intersection(span).area > .02:
                    self.add("d", "error" if i.mat in ("fixture", "cabinet", "steel") or kind else "warning", lv, rn, f"{i.name} (top z {z1:.1f}) stands across {o.kind} {o.id} (sill z {o.z0:.1f})", at, f"{i.name} {o.id}")
            Bx = box(i.x0, i.y0, i.z0 + .02, i.x1, i.y1, z1); X = union([Bx ^ m for m in self.stones(Bx.bounding_box())])
            if vol(X) > .01: self.add("d", "error", lv, rn, f"{i.name} runs into stone ({vol(X):.2f} cu ft)", bb(X), f"{i.name} stone")
            if MUST_BACK.search(i.name) and not any(k in i.name for k in MAY_FLOAT):
                walls = self._walls(lv); dist = P.distance(walls)
                if dist > .5: self.add("d", "error", lv, rn, f"{i.name} floats {dist:.1f} ft from the nearest wall: put its back to a wall", at, i.name + " floating")

    @lru_cache(maxsize=8)
    def _walls(self, lv):
        """Everything on a level that is not a room: stone, wall finish and partitions."""
        h = self.h; return sg.box(-5, -5, h.L + 5, h.D + 5).difference(shapely.union_all([rect(q) for r in h.rooms if r.level == lv for q in r.rects]))

    @lru_cache(maxsize=8)
    def _clear_zones(self, lv):
        """(name, plan box) kept clear each side of every doorway on a level: 2.5 ft deep, the door's width."""
        h = self.h; f, W, b, Dp = h.fin, h.p["plan"]["wing"], h.hall_x[1], 2.5; out = []
        for d in h.doors:
            if d.level != lv: continue
            for s in (-1, 1):
                a, c = d.y + s * .3, d.y + s * (.3 + Dp)
                out.append((d.id, sg.box(d.x - d.w / 2, min(a, c), d.x + d.w / 2, max(a, c)) if d.axis == "x" else sg.box(min(d.x + s * .3, d.x + s * (.3 + Dp)), d.y - d.w / 2, max(d.x + s * .3, d.x + s * (.3 + Dp)), d.y + d.w / 2)))
        if lv == "basement": out += [(f"round room arch {a:g}", sg.Polygon(P)) for a in HT.ROUND["arches"] for P in HT.arch_zone(a)]     # rockhouse.heater: both sides of each arch
        for o in h.openings:
            if o.level != lv: continue
            if o.kind in ("xdoor", "arch"): x0 = W if o.wall == "CW" else b; out += [(o.id, sg.box(x0 - f - Dp, o.c - o.w / 2, x0 - f, o.c + o.w / 2)), (o.id, sg.box(x0 + 2 + f, o.c - o.w / 2, x0 + 2 + f + Dp, o.c + o.w / 2))]
            elif o.kind == "door": out.append((o.id, {"N": sg.box(o.c - o.w / 2, h.D - f - Dp, o.c + o.w / 2, h.D - f), "S": sg.box(o.c - o.w / 2, f, o.c + o.w / 2, f + Dp),
                                                      "W": sg.box(f, o.c - o.w / 2, f + Dp, o.c + o.w / 2), "E": sg.box(h.L - f - Dp, o.c - o.w / 2, h.L - f, o.c + o.w / 2)}.get(o.wall, sg.Polygon())))
        return tuple(out)

    # ------------------------------------------------------------ e: plan logic
    def graph(self):
        """Room connections: doors, cross-wall openings, outside doors, open edges between rooms, stairs."""
        h = self.h; f = h.fin; W, b = h.p["plan"]["wing"], h.hall_x[1]; E = defaultdict(set); via = {}
        def link(a, c, how):
            if a is not None and c is not None and a is not c: E[a.id].add(c.id); E[c.id].add(a.id); via[(a.id, c.id)] = via[(c.id, a.id)] = how
        for d in h.doors:
            p = [(d.x, d.y - .55), (d.x, d.y + .55)] if d.axis == "x" else [(d.x - .55, d.y), (d.x + .55, d.y)]; link(self.room_at(*p[0], d.level, .3), self.room_at(*p[1], d.level, .3), f"door {d.id}")
        for o in h.openings:
            if o.kind in ("xdoor", "arch") and o.wall in ("CW", "CE"):
                x0 = W if o.wall == "CW" else b; link(self.room_at(x0 - f - .3, o.c, o.level, .4), self.room_at(x0 + 2 + f + .3, o.c, o.level, .4), f"{o.kind} {o.id}")
            elif o.kind == "door":
                p = {"N": (o.c, h.D - f - .3), "S": (o.c, f + .3), "W": (f + .3, o.c), "E": (h.L - f - .3, o.c)}[o.wall]; r = self.room_at(*p, o.level, .4)
                if r: E[r.id].add("outside"); E["outside"].add(r.id); via[(r.id, "outside")] = f"outside door {o.id}"
        for a in HT.ROUND["arches"]:                                                                     # the round room's arches (rockhouse.heater), through 2 ft of stone
            p_in, p_out = HT.arch_points(a); link(self.room_at(*p_in, "basement", .6), self.room_at(*p_out, "basement", .6), f"arch {a:g} deg")
        for lv in LEVELS:                                                                                # open edges: rooms that meet with no partition between
            R = [r for r in h.rooms if r.level == lv]; parts = shapely.union_all([sg.box(p.x0, p.y0, p.x1, p.y1) for p in h.partitions if p.level == lv])
            for i, a in enumerate(R):
                for c in R[i + 1:]:
                    gap = shapely.union_all([rect(q) for q in a.rects]).buffer(.3, join_style=2).intersection(shapely.union_all([rect(q) for q in c.rects]).buffer(.3, join_style=2))
                    gap = gap.difference(parts.buffer(.01, join_style=2)) if not parts.is_empty else gap
                    if any(max(g.bounds[2] - g.bounds[0], g.bounds[3] - g.bounds[1]) > 2.5 for g in getattr(gap, "geoms", [gap]) if not g.is_empty): link(a, c, "open")
        for S in self.stairs:
            st = S["st"]; mid = lambda lv: next((t["w"] for t in S["T"] if abs(t["zt"] - self.Z[lv]) < .05), S["fp"].centroid.coords[0])   # a tread flush with the floor, else the middle
            ends = [(st["levels"][0], S["entry"])] + [(lv, mid(lv)) for lv in st["levels"][1:-1]] + [(st["levels"][-1], S["exit"])]
            rs = [self.room_at(*p, lv, 2.0) if p else None for lv, p in ends]
            for k in range(len(rs) - 1): link(rs[k], rs[k + 1], f"stair {st['name']}")
        return E, via

    def e_plan(self):
        h = self.h; E, via = self.graph(); byid = {r.id: r for r in h.rooms}; circ = lambda r: r.name.startswith(CIRC)
        def owned(c, p): return any(c.name.startswith(k) and any(t in p.name.lower() for t in v) for k, v in OWNED.items())
        for r in h.rooms:
            N = [byid[i] for i in E[r.id] if i in byid]; at = list(r.rects[0][:2]) + [self.Z[r.level]] + list(r.rects[0][2:]) + [self.Z[r.level] + r.ceiling]
            if not E[r.id]: self.add("e", "error", r.level, r.name, "room has no door or opening", at, "no door"); continue
            if circ(r): continue
            if not any(circ(n) or owned(r, n) for n in N):
                self.add("e", "error", r.level, r.name, "reached only through " + ", ".join(f"{n.name} ({via[(r.id, n.id)]})" for n in N) + ": open it off a hall, corridor, gallery or vestibule", at, "enfilade")
            other = [n for n in N if not circ(n) and not owned(r, n) and not owned(n, r)]
            if any(circ(n) for n in N) and len(N) >= 2:                                  # one finding per neighbour, so each can be accepted on its own
                for n in other: self.add("e", "warning", r.level, r.name, f"also opens straight into {n.name} ({via[(r.id, n.id)]}): rooms of different use in a row", at, f"pass-through {n.name}")
        seen, todo = {"outside"}, ["outside"]
        while todo:
            for k in E[todo.pop()]:
                if k not in seen: seen.add(k); todo.append(k)
        for r in h.rooms:
            if r.id not in seen: self.add("e", "error", r.level, r.name, "cannot be reached from an outside door", list(r.rects[0][:2]) + [self.Z[r.level]], "unreachable")

    # ------------------------------------------------------------ f: stairs
    def f_stairs(self):
        for S in self.stairs:
            st = S["st"]; T = S["T"]; nm = st["name"]; rise = st["rise"]
            if not T: self.add("f", "error", st["levels"][0], None, f"{nm}: no treads found", [st["z0"]], S["nm"]); continue
            pts = [(t["w"], t["zt"], k) for k, t in enumerate(T)] + [(S["entry"], st["z0"], "bottom"), (S["exit"], st["z1"], "top")]
            bad = defaultdict(list)
            for w, zt, k in pts:
                if w is None: continue
                last = k in (len(T) - 1, "top")
                cyl = Manifold.cylinder(BODY[1] - BODY[0], BODY_R, quality=20).translate((w[0], w[1], zt + BODY[0]))
                for n, mat, X in self.hits(cyl, skip=S["own"]):
                    xb = X.bounding_box()
                    if last and xb[5] <= st["z1"] + .06: continue                                    # the landing it steps onto: floor, its edge and fascia
                    bad[n].append((k, zt, xb))
                hr = [hh.distance for n_, mat_, m_, pb in self.parts if not n_.startswith(S["nm"] + "_tr") and bhit((w[0] - .1, w[1] - .1, zt, w[0] + .1, w[1] + .1, zt + HEADROOM), pb)
                      for hh in m_.ray_cast((w[0], w[1], zt + .05), (w[0], w[1], zt + HEADROOM))] + [hh.distance for m_ in self.stones((w[0], w[1], zt, w[0], w[1], zt + HEADROOM)) for hh in m_.ray_cast((w[0], w[1], zt + .05), (w[0], w[1], zt + HEADROOM))]
                if hr: bad["headroom"].append((k, zt, (w[0], w[1], zt + .05 + min(hr), w[0], w[1], zt + .05 + min(hr))))
            for n, L in bad.items():
                lv = self.locate(*S["fp"].centroid.coords[0], L[0][1] + 1)[0]; xs = np.array([x[2] for x in L]); at = [*xs[:, :3].min(0), *xs[:, 3:].max(0)]
                what = "headroom under 6 ft 8 in" if n == "headroom" else f"{n} in the walking body column"
                self.add("f", "error", lv, self._near_room(S, lv), f"{nm}: {what} at {len(L)} step(s) ({', '.join(str(k) for k, _, _ in L[:6])}{'...' if len(L) > 6 else ''})", at, f"{S['nm']} {n}")
            if "rect" in st and st.get("down"):                                     # landings: a clear stair width x LANDING past the top and bottom nosings (OBC 9.8.6.3)
                for lv, zt_k, Q in self.landings(st):
                    at = [Q[0], Q[1], zt_k, Q[2], Q[3], zt_k + HEADROOM]; M = box(Q[0], Q[1], zt_k + .05, Q[2], Q[3], zt_k + HEADROOM); P = sg.box(*Q)
                    H = sorted({n for n, mat, X in self.hits(M, skip=S["own"])} | {i.name for i in self.h.items if i.level == lv and "rug" not in i.name and "mat" not in i.name.split() and i.z1 - i.z0 > .1 and P.intersection(sg.box(i.x0, i.y0, i.x1, i.y1)).area > .01})
                    if H: self.add("f", "error", lv, self._near_room(S, lv), f"{nm}: {', '.join(H)} on the {'top' if zt_k == st['z1'] else 'bottom'} landing (clear {Q[2] - Q[0]:.2f} x {Q[3] - Q[1]:.2f} ft needed)", at, f"{S['nm']} landing {lv}")
            if st["kind"] == "spiral" and "exits" in st:                           # the bottom landing of a spiral that stands in a furnished room
                lv, zt_k, P = self.spiral_landing(st); Q = P.bounds; M = prism(P, zt_k + .05, zt_k + HEADROOM)
                H = sorted({n for n, mat, X in self.hits(M, skip=S["own"]) if mat not in FLOORS and not n.startswith(S["nm"])} | {i.name for i in self.h.items if i.level == lv and "rug" not in i.name and "mat" not in i.name.split() and i.z1 - i.z0 > .1 and P.intersection(sg.box(i.x0, i.y0, i.x1, i.y1)).area > .01})
                if H: self.add("f", "error", lv, self._near_room(S, lv), f"{nm}: {', '.join(H)} on the bottom landing (clear {LANDING:.2f} ft square outside the glass and round the first step needed)", [Q[0], Q[1], zt_k, Q[2], Q[3], zt_k + HEADROOM], f"{S['nm']} landing {lv}")
            # starts and ends on the floors of its levels, and every level it passes has a landing on a riser
            fl = self.floors + union([m for n, mat, m, pb in self.parts if n == S["nm"] + "_treads"]) if st["kind"] == "spiral" else self.floors   # a spiral's top fin is flush with the floor
            for lv, zt_k, P, w in [(st["levels"][0], st["z0"], T[0]["P"], S["entry"]), (st["levels"][-1], st["z1"], T[-1]["P"], S["exit"])]:
                if vol(fl ^ prism(P.buffer(1.0), zt_k - .1, zt_k + .03)) < 1e-3: self.add("f", "error", lv, self._near_room(S, lv), f"{nm}: no {lv} floor within 1 ft of its {'first' if zt_k == st['z0'] else 'last'} tread", [*P.bounds[:2], zt_k], f"{S['nm']} end {lv}")
                elif w and vol(fl ^ box(w[0] - .3, w[1] - .3, zt_k - .1, w[0] + .3, w[1] + .3, zt_k + .03)) < 1e-3:
                    self.add("f", "warning", lv, self._near_room(S, lv), f"{nm}: no floor straight ahead of the {'first' if zt_k == st['z0'] else 'last'} tread on the walking line; you step sideways {'onto' if zt_k == st['z0'] else 'off'} it", [w[0], w[1], zt_k], f"{S['nm']} ahead {lv}")
            if abs(T[0]["zt"] - st["z0"] - rise) > .05 or abs(st["z1"] - T[-1]["zt"] - rise) > .05: self.add("f", "error", st["levels"][0], None, f"{nm}: first or last riser is not {rise * 12:.2f} in", [st["z0"], st["z1"]], f"{S['nm']} riser")
            for lv in [k for k in LEVELS if st["z0"] + .1 < self.Z[k] < st["z1"] - .1]:
                zl = self.Z[lv]; k = next((t for t in T if abs(t["zt"] + rise - zl) < .05), None)
                if k is None: self.add("f", "error", lv, None, f"{nm} passes {lv} (z {zl}) without a riser landing on it", [*S["fp"].centroid.coords[0], zl], f"{S['nm']} pass {lv}")
                elif lv not in st["levels"] or vol(self.floors ^ prism(k["P"].buffer(1.0), zl - .1, zl + .03)) < 1e-3:
                    self.add("f", "error", lv, self._near_room(S, lv), f"{nm}: no {lv} floor beside the tread that reaches it", [*k["w"], zl], f"{S['nm']} landing {lv}")

    # ------------------------------------------------------------ g: z-fighting
    def g_zfight(self):
        planes = defaultdict(dict)
        for n, mat, m, pb in self.parts:
            if mat in STONE: continue
            q = m.to_mesh(); V = np.asarray(q.vert_properties)[:, :3].astype(float); T = np.asarray(q.tri_verts)
            if not len(T): continue
            A, B, C = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]; N = np.cross(B - A, C - A); L = np.linalg.norm(N, axis=1); ok = L > 1e-9; N[ok] /= L[ok, None]
            for ax in range(3):
                sel = ok & (np.abs(N[:, ax]) > .9999)
                if not sel.any(): continue
                off = np.round(A[sel, ax], 2); sgn = np.sign(N[sel, ax]).astype(int); o2 = [k for k in range(3) if k != ax]; tri = np.stack([A[sel][:, o2], B[sel][:, o2], C[sel][:, o2]], 1)
                for key in set(zip(off.tolist(), sgn.tolist())): planes[(ax, *key)][n] = tri[(off == key[0]) & (sgn == key[1])]
        stone_tris = None
        for key, D in planes.items():
            if len(D) < 2: continue
            names = sorted(D); polys = {n: shapely.union_all(shapely.polygons(D[n])).buffer(0) for n in names}
            for i, a in enumerate(names):
                for c in names[i + 1:]:
                    X = polys[a].intersection(polys[c])
                    if X.area < .05: continue
                    ax, off, sgn = key; o2 = [k for k in range(3) if k != ax]
                    G = sorted([g for g in getattr(X, "geoms", [X]) if g.geom_type == "Polygon"], key=lambda g: -g.area)[:8]; vis = None
                    for g in G:                                                      # seen only if there is room air just in front of most of the face
                        rp = g.representative_point(); Q = [(rp.x, rp.y)] + [(x + (rp.x - x) * .1, y + (rp.y - y) * .1) for x, y in list(g.exterior.coords)[:-1][:8]]; ok = []
                        for u, v in Q:
                            p = [0, 0, 0]; p[ax] = off + sgn * .008; p[o2[0]], p[o2[1]] = u, v
                            if not self.solid_at(p) and self.in_room(p): ok.append(p)
                        if len(ok) >= max(2, len(Q) / 2): vis = ok[0]; break
                    if vis is None: continue
                    bx = g.bounds; lo = [0, 0, 0]; hi = [0, 0, 0]; lo[ax] = hi[ax] = off; lo[o2[0]], lo[o2[1]], hi[o2[0]], hi[o2[1]] = bx[0], bx[1], bx[2], bx[3]
                    lv, rn = self.locate(*vis)
                    ma, mc = self.s.parts[a][0], self.s.parts[c][0]
                    self.add("g", "warning" if ma == mc or {ma, mc} & {"bronze", "granite_smooth"} else "error", lv, rn,
                             f"{a} and {c} share a {'xyz'[ax]}={off:+.2f} face ({'+-'[sgn < 0]}{'xyz'[ax]}) over {X.area:.2f} sq ft in {len(getattr(X, 'geoms', [X]))} place(s); seen here", lo + hi, f"{a}|{c}|{'xyz'[ax]}{off}")

        # the pit sofas and their stone are drawn by Blender from plan prisms (rockhouse.heater), not in the scene's parts
        U = [(f"pit sofa {i} {mat}", mat, q, z0, z1) for i, (mat, q, z0, z1, bev) in enumerate(HT.sofa_parts())]; P = U + [(n, mat, q, z0, z1) for n, mat, q, z0, z1 in HT.pit_stone()]
        for i, j, what, area, at in prism_zfight(P, focus=set(range(len(U)))):                # the stone's own faces are solids, checked above
            a, c = P[i], P[j]; self.add("g", "error", "main", "Great hall", f"{a[0]} and {c[0]} share a {what} face over {area:.2f} sq ft", [*at], f"{a[0]}|{c[0]}|{what}")

    # ------------------------------------------------------------ h: openings and glass
    def _blockers(self):
        """(name, kind, material, solid, box) of what an opening or a pane of glass must stay clear of: ceilings, floor slabs (with the gallery
        deck and its fascia), partitions and stairs."""
        out = []
        for n, mat, m, pb in self.parts:
            if n == "thresholds" or mat in STONE: continue
            kind = ("ceiling" if mat in ("ceiling", "dark_panel") else "floor slab") if mat in SLABS or n in SLAB_NAMES else "partition" if n.startswith("partitions_") \
                else "stair" if any(n.startswith(S["nm"] + "_") for S in self.stairs) else None
            if kind: out.append((n, kind, mat, m, pb))
        return out

    def opening_box(self, o, inward=.3):
        """The clear opening of a model opening: through the wall from outside to inward ft inside the room face, sill to head."""
        h = self.h; f, t, e = h.fin, h.tw, .01; a, b = o.c - o.w / 2 + e, o.c + o.w / 2 - e; z0, z1 = o.z0 + .02, o.z1
        if o.wall == "S": return box(a, -t, z0, b, f + inward, z1)
        if o.wall == "N": return box(a, h.D - f - inward, z0, b, h.D + t, z1)
        if o.wall == "W": return box(-t, a, z0, f + inward, b, z1)
        if o.wall == "E": return box(h.L - f - inward, a, z0, h.L + t, b, z1)
        x0 = h.p["plan"]["wing"] if o.wall == "CW" else h.hall_x[1]; O = box(x0 - f - inward, a, z0, x0 + 2 + f + inward, b, z1)
        return O ^ self.s.arch_cut(o, x0 - f - inward - 1, x0 + 2 + f + inward + 1) if o.kind == "arch" else O

    def h_openings(self):
        BL = self._blockers()
        def clash(M, own=None):
            b = M.bounding_box(); out = []
            for n, kind, mat, m, pb in BL:
                if own and self.assembly(n) == own or not bhit(b, pb): continue
                X = M ^ m
                if vol(X) > .005: out.append((n, kind, X))
            return out
        for o in self.h.openings:                                                          # model openings (their glass and frames are inside them)
            O = self.opening_box(o) - union([box(x0, -50, z0, x1, 50, z1) for i, x0, x1, z0, z1 in self.h.spandrels if i == o.id] + [box(x0, -50, -50, x1, 200, 200) for i, x0, x1 in self.h.mullions if i == o.id]); what = {"window": "window", "bigwindow": "window bay", "door": "outside door", "xdoor": "doorway", "arch": "arch"}.get(o.kind, o.kind)
            G = defaultdict(list)
            for n, kind, X in clash(O): G[kind].append((n, X))
            p = {"S": (o.c, self.h.fin + .2), "N": (o.c, self.h.D - self.h.fin - .2), "W": (self.h.fin + .2, o.c), "E": (self.h.L - self.h.fin - .2, o.c)}.get(o.wall)
            for kind, L in G.items():
                X = union([x for _, x in L]); b = X.bounding_box(); ns = ", ".join(n for n, _ in L)
                lv, rn = self.locate(*p, (b[2] + b[5]) / 2, 2.0) if p else self.locb(b, 2.0)
                if kind == "ceiling": how = f"its head at z {o.z1:.2f} is above the underside of {ns} at z {b[2]:.2f}: the glass runs into the ceiling"
                elif kind == "floor slab": how = f"{ns} cross it at z {b[2]:.2f} to {b[5]:.2f}: a floor edge shows in the opening"
                else: how = f"{ns} ({kind}) stands in it at x {b[0]:.2f} to {b[3]:.2f}, y {b[1]:.2f} to {b[4]:.2f}"
                self.add("h", "error", lv, rn, f"{what} {o.id} ({o.wall} wall, z {o.z0:.2f} to {o.z1:.2f}): {how} ({vol(X):.2f} cu ft)", bb(X), f"{o.id} {kind}")
        for n, mat, m, pb in self.parts:                                                   # glass that is not in a model opening: guards
            if mat != "glass" or n in ("glass", "glass_big"): continue
            own = self.assembly(n)
            for k, kind, X in clash(m, own):
                for C in split(X, .005):
                    if vol(C) < .005: continue
                    b = C.bounding_box(); lv, rn = self.locb(b, 2.0)
                    self.add("h", "error", lv, rn, f"{n} runs into {k} ({kind}) at z {b[2]:.2f} to {b[5]:.2f} ({vol(C):.3f} cu ft)", bb(C), f"{n} {k}")

    # ------------------------------------------------------------ i: the heater
    def i_heater(self):
        h = self.h; H = [(n, mat, m, pb) for n, mat, m, pb in self.parts if n.startswith("heater_")]; c = HT.C; cx, cy = c; L = HT.LANDING; at = lambda b: [round(float(v), 2) for v in b]
        if not H: self.add("i", "error", "main", "Great hall", "no heater parts in the scene", [cx, cy, 0], "missing"); return
        # 1. it shares space with nothing (the floors, deck and ceilings are cut round it; stone it bears on only touches it)
        for n, mat, m, pb in H:
            for o, omat, om, ob in self.parts:
                if o.startswith("heater_") or not bhit(pb, ob): continue
                X = m ^ om
                if vol(X) > 2e-3: b = X.bounding_box(); lv, rn = self.locb(b); self.add("i", "error", lv, rn, f"{n} runs into {o} ({vol(X):.3f} cu ft)", bb(X), f"{n}|{o}")
            X = union([m ^ q for q, qb, part in self.SP if not str(part).startswith("heater_") and bhit(pb, qb)])
            if vol(X) > 2e-3: b = X.bounding_box(); lv, rn = self.locb(b); self.add("i", "error", lv, rn, f"{n} runs into the shell stone ({self.stone_names(X)}, {vol(X):.3f} cu ft)", bb(X), f"{n}|stone")
        # 2. the bridge and its landing never touch the column: clear gap all round at the deck
        col = next(m for n, mat, m, pb in H if n == "heater_column"); deck = [m for n, mat, m, pb in self.parts if (n.startswith(("heater_landing", "heater_oculus", "gallery_", "bannister", "floor_oak")) and bhit(pb, (cx - 4, cy - 4, 11.5, cx + 4, cy + 4, 18)))]
        for z in (11.95, 12.75, 13.9, 14.5, 17.4):
            P = poly2d(col.slice(z)); Q = shapely.union_all([poly2d(m.slice(z)) for m in deck]); gap = P.distance(Q) if not (P.is_empty or Q.is_empty) else 99
            if gap < 1.0: self.add("i", "error", "second", "Bridge", f"the deck or its guard comes within {gap:.2f} ft of the column at z {z} (keep 1 ft: the heater moves on its own)", [cx, cy, z], f"bridge gap {z}")
        # 3. guards round the oculus and on the landing's arc: 42 in over the deck
        G = union([m for n, mat, m, pb in self.parts if n in ("bannister_glass", "bannister_metal")]); ring = lambda r0, r1: (Manifold.cylinder(10, r1, quality=96) - Manifold.cylinder(12, r0, quality=96).translate((0, 0, -1))).translate((cx, cy, 13.0))
        for nm, r0, r1, frac in (("oculus", L["guard"] - .3, L["guard"] + .3, .9), ("landing arc", L["r"] - .5, L["r"] + .1, .45)):
            X = G ^ ring(r0, r1); top = bb(X)[5] if not X.is_empty() else 0
            if top < L["deck"][2] + h.GUARD - .05: self.add("i", "error", "second", "Bridge", f"the {nm} guard tops out at z {top:.2f}, under {h.GUARD * 12:.0f} in over the deck", [cx, cy, top], f"guard {nm}")
            arcs = poly2d(X.slice(L["deck"][2] + 1.5)); got = arcs.length / 2 / (2 * math.pi * L["guard"]) if nm == "oculus" else 1
            if got < frac: self.add("i", "error", "second", "Bridge", f"the {nm} guard runs round only {got:.0%} of the oculus", [cx, cy, 15.5], f"guard {nm} round")
        # 4. headroom over the landing: nothing but the column and the guards within 6 ft 8 in of the deck
        air = (Manifold.cylinder(HEADROOM, L["r"] - .1, quality=96) - Manifold.cylinder(HEADROOM + 2, L["guard"] + .1, quality=96).translate((0, 0, -1))).translate((cx, cy, L["deck"][2] + .05))
        X = union([air ^ m for n, mat, m, pb in self.parts if not n.startswith(("heater_column", "bannister")) and bhit(pb, air.bounding_box())])
        if vol(X) > 1e-3: self.add("i", "error", "second", "Bridge", f"headroom over the landing: {vol(X):.2f} cu ft of solid within 6 ft 8 in of the deck", bb(X), "landing headroom")
        # 5. the four lights (glass on every face): a hearth in front of and beside each (OBC 9.22.5.1 with the raised fire chamber, CSA B365,
        #    MFeuV 4.(8)); 48 in clear of upholstery in front of the glass (CSA B365, fuelling side), 36 in in any direction (IRC R1002.5); the aisles 3 ft wide
        S = shapely.union_all([sg.Polygon(q) for mat, q, z0, z1, bev in HT.sofa_parts()]); hr = next((m for n, mat, m, pb in H if n == "heater_hearth_ring"), None)
        HR = poly2d(hr.slice(HT.FL - .1)) if hr is not None else sg.Polygon()
        for f in HT.FACES:
            need = sg.box(*HT.hearth_need(f)); miss = need.difference(HR.buffer(.01)).area
            if miss > .01: self.add("i", "error", "main", "Great hall", f"the hearth leaves {miss:.2f} sq ft uncovered in front of or beside the {f} light ({HT.hearth_ext()['front_mm']} mm in front, {HT.hearth_ext()['side_mm']} mm each side)", [*need.bounds], f"hearth {f}")
            zone = sg.box(*HT.view_zone(f))
            if zone.intersection(S).area > .01: self.add("i", "error", "main", "Great hall", f"a sofa stands within 48 in in front of the {f} light", [*zone.bounds], f"light zone {f}")
            d = sg.LineString(HT.glass_line(f)).distance(S)
            if d < HT.CODE["any"]: self.add("i", "error", "main", "Great hall", f"upholstery {d * 12:.0f} in from the {f} glass (keep 36 in)", [*zone.bounds], f"light any {f}")
        for k in range(4):
            A = sg.Polygon(HT.aisle(k, HT.PIT["r_front"], HT.PIT["r_rim"], HT.PIT["gap"] - .02))
            if A.intersection(S).area > .01: self.add("i", "error", "main", "Great hall", f"the aisle at {HT.GAPS[k]} degrees is narrower than {HT.PIT['gap']:.0f} ft", [*A.bounds], f"aisle {k}")
        # 6. combustibles: 4 in from the heater's surface (IRC R1002.5 exception: walls 8 in and more), wood and upholstery included
        comb = [(n, m) for n, mat, m, pb in self.parts if mat in ("oak", "oak_floor", "drywall", "lumber", "fabric", "carpet", "rug") and bhit(pb, (cx - 6, cy - 6, HT.FL, cx + 6, cy + 6, 28))]
        for z in np.arange(HT.FL + .3, HT.CEIL, 1.0):
            P = sg.Polygon(HT.outline(float(z)))
            for n, m in comb:
                Q = poly2d(m.slice(float(z)))
                if not Q.is_empty and P.distance(Q) < 4 / 12: self.add("i", "error", *self.locate(cx, cy, float(z)), f"{n} within 4 in of the heater at z {z:.1f}", [cx, cy, float(z)], f"combustible {n}")
        # 7. the stack: 3 ft above the ridge it passes, 2 ft above anything within 10 ft (the ridge is the highest thing there)
        st = self.s.parts.get("granite_stack"); rd = self.s.parts.get("granite_ridge")
        if st is None or rd is None: self.add("i", "error", "attic", "Rec room", "no stack on the ridge", [cx, 25, 70], "stack")
        else:
            top = st[1].bounding_box()[5] - HT.STACK["posts"] - HT.STACK["cap"]; near = (rd[1] ^ box(cx - 12, 13, 0, cx + 12, 37, 99)).bounding_box()[5]
            if top < near + HT.STACK["above"] - .01: self.add("i", "error", "attic", "Rec room", f"the stack's shaft stops at z {top:.2f}, under 3 ft over the ridge (z {near:.2f})", [cx, 25, top], "stack height")
        # 8. headroom under the basin and the ring beam in the lobby, the wine room and storage; the round wall clear of the basement doors and the arches
        lo = min(m.bounding_box()[2] for n, mat, m, pb in H if n in ("heater_basin", "heater_ring_beam"))
        if lo - h.lv["basement"] < HEADROOM: self.add("i", "error", "basement", "Theater lobby", f"{lo - h.lv['basement']:.2f} ft under the ring beam", [cx, cy, lo], "basin headroom")
        PR = poly2d(HT.footprint_solid({n: (mat, m) for n, mat, m, pb in H}).slice(h.lv["basement"] + 1.0))      # the round wall and the hearth pier, a foot up
        for nm, Z in self._clear_zones("basement"):
            if Z.intersection(PR).area > .01: self.add("i", "error", "basement", self.room_at(*Z.centroid.coords[0], "basement").name if self.room_at(*Z.centroid.coords[0], "basement") else None, f"the round wall or the hearth pier stands in the clear path of {nm}", [*Z.bounds], f"pier door {nm}")
        # 9. the pool table keeps 4 1/2 ft of cue room clear of stone and the flue; a 3 ft walk between each spiral well and the pit's curb (owner 2026-12-20: the
        #    pit grew 1 ft all round for more seats, 4 ft -> 3.0 ft)
        pt = next((i for i in h.items if i.name == "pool table"), None)
        if pt:
            q = box(pt.x0 - 4.5, pt.y0 - 4.5, pt.z0 + 2.4, pt.x1 + 4.5, pt.y1 + 4.5, pt.z0 + 3.4); X = union([q ^ m for n, mat, m, pb in H if bhit(pb, q.bounding_box())] + [q ^ m for m in self.stones(q.bounding_box())])
            if vol(X) > .01: self.add("i", "error", "attic", "Rec room", f"the pool table's cue room runs into stone ({self.stone_names(X) if vol(X) else ''})", bb(X), "pool table cue room")
        for s_ in [s_ for s_ in h.stairs if s_["kind"] == "spiral"]:
            d = math.dist(s_["c"], c) - s_["well"] - HT.PIT["r_rim"] - HT.PIT["curb_over"]
            if d < 3.0 - 1e-6: self.add("i", "error", "main", "Great hall", f"{s_['name']}: its well is {d:.2f} ft from the pit's curb (keep 3 ft)", [*s_["c"], 0], f"spiral {s_['name']}")
        self.add("i", "info", "main", "Great hall", f"{len(H)} heater parts checked; column to deck {min(poly2d(col.slice(z)).distance(shapely.union_all([poly2d(m.slice(z)) for m in deck])) for z in (12.75, 13.9)):.2f} ft at the deck", [cx, cy, 0], "summary")

    def j_services(self):
        """Services (rockhouse.services): in stone only inside the sleeve stones; 1 ft clear of the heater; nothing in the bare-stone rooms but the floor
        slots; no clash between runs (junctions apart), with the plant, its working space or the furniture; E-W runs through the frame beams only by
        web openings up to half the beam's depth; plant-room headroom; every chase in a finished room off a hall; the site separations; no roof penetration."""
        from . import services as SV
        from .calcs.mep import run
        h = self.h; R = run(h); fit = {z["zone"] for z in R["fancoils"]}; SLU = union([box(*q["box"]) for q in SV.SLEEVES]); I = []
        for r in SV.RUNS: I += [(r["id"], r["kind"], b[:6], b[6], r) for b in SV.segments(r)]
        for q in SV.PLANT: x0, y0, x1, y1 = SV.plan(q); I.append((q["id"], "plant", (x0, y0, SV.zr(q)[0], x1, y1, SV.zr(q)[1]), None, q))
        I += [("panel " + q["id"], "panel", q["box"], None, q) for q in SV.PANELS] + [("chase " + k, "chase", (c["box"][0], c["box"][1], z0, c["box"][2], c["box"][3], z1), None, c) for k, c in SV.CHASES.items() for z0, z1 in c["z"]]
        I += [("cellar unit " + k, "fancoil", u["box"], None, u) for k, u in SV.CELLAR["units"].items()]
        I += [("fan-coil " + z, "fancoil", f["box"], None, f) for z, f in SV.FANCOIL_SPOTS.items() if z in fit] + [("grille " + z, "grille", f["grille"], None, f) for z, f in SV.FANCOIL_SPOTS.items() if z in fit and f["grille"]]
        I += [(f"slot {k}", "slot", (q[0], q[1], q[4] - .25, q[2], q[3], q[4] - .01), None, None) for k, q in enumerate(SV.SLOTS)] + [("hood chimney", "chase", (110.2, 12.2, 8.5, h.L - h.fin, 13.8, 12.0), None, None)]
        RUN = {"duct", "pipe", "drain", "vent", "water", "conduit", "gas"}; ins = [(n, m, pb) for n, mat, m, pb in self.parts if mat == "insulation"]
        H = [(n, m, pb) for n, mat, m, pb in self.parts if n.startswith("heater_")]; bare = union([m for M in self.s.bare_air(0.0).values() for m in M]); bb_ = bare.bounding_box()
        other = [(n, mat, m, pb) for n, mat, m, pb in self.parts if not n.startswith(("services_", "site_", "hood_chimney", "heater_")) and mat not in STONE]
        lv = lambda b: self.level_at((b[2] + b[5]) / 2); web = 0
        for n, k, b, ax, src in I:
            M = box(*b); g = list(b); q = box(g[0] - 1, g[1] - 1, g[2] - 1, g[3] + 1, g[4] + 1, g[5] + 1); l_ = lv(b); rm = self.room_of_box((b[0], b[1], b[3], b[4]), l_); rn = rm.name if rm else None
            X = union([M ^ m for m in self.stones(b)] + [M ^ m for _, m, pb in ins if bhit(b, pb)]) - SLU
            if vol(X) > 1e-3: self.add("j", "error", l_, rn, f"{n} ({k}) runs into stone or its insulation outside a sleeve stone ({vol(X):.3f} cu ft)", bb(X), f"{n} stone")
            for hn, m, pb in H:
                if src and src.get("serves") == "heater" and hn != "heater_ring_beam": continue                      # its own air duct
                if bhit(q.bounding_box(), pb) and vol(q ^ m) > 1e-4: self.add("j", "error", l_, rn, f"{n} ({k}) comes within 1 ft of {hn}", bb(q ^ m), f"{n}|{hn}")
            if k != "slot" and bhit(b, bb_) and vol(M ^ bare) > 1e-4: self.add("j", "error", l_, rn, f"{n} ({k}) stands in a bare-stone room or on its stone", bb(M ^ bare), f"{n} bare")
            for o, omat, om, ob in other:
                if not bhit(b, ob) or (src and src.get("serves") == "heater" and o == "floor_flags"): continue      # the lidded channel in the floor
                X = M ^ om
                if vol(X) < 1e-4: continue
                if o.startswith("steel_beams") and k in RUN and ax in (0, 1):
                    hh = SV.half(src)[1] * 2 - .08 if k == "duct" else SV.half(src)[1] * 2 - .04; d = h.p["steel_sections"]["B2"]["d"] / 304.8; web += 1
                    if hh > .5 * d: self.add("j", "error", l_, rn, f"{n}: a web opening {hh * 12:.1f} in high in a {d * 12:.1f} in beam (over half its depth)", bb(X), f"{n} web")
                elif o.startswith(("partitions_", "drywall_shell", "attic_shower_backing")) and k in RUN: self.add("j", "info", l_, rn, f"{n} passes through {o} (sleeved and fire-stopped)", bb(X), f"{n}|{o}")
                else: self.add("j", "error", l_, rn, f"{n} ({k}) runs into {o} ({vol(X):.3f} cu ft)", bb(X), f"{n}|{o}")
            if k in ("chase", "panel", "grille", "plant"):
                for it in h.items:
                    ib = (it.x0, it.y0, it.z0, it.x1, it.y1, it.z1)
                    if bhit(b, ib, -.01): self.add("j", "error", l_, rn, f"{n} stands in the {it.name}", list(b), f"{n}|{it.name}")
            if b[5] < -2.0 and b[2] >= -14 and k != "plant" and not (src and src.get("serves") == "heater" and ax == 2):                                         # plant-room headroom: runs over the floor, but where they drop into their equipment
                over = any(bhit((b[0], b[1], -14, b[3], b[4], -7), (SV.plan(p)[0] - .7, SV.plan(p)[1] - .7, -14, SV.plan(p)[2] + .7, SV.plan(p)[3] + .7, -7)) for p in SV.PLANT)
                if b[2] < -14 + HEADROOM and not (ax == 2 and over): self.add("j", "error", l_, rn, f"{n} ({k}) leaves {b[2] + 14:.2f} ft headroom in the plant room", list(b), f"{n} headroom")
        runs = [(n, k, b, src) for n, k, b, ax, src in I if k in RUN]; plant = [(n, b, src) for n, k, b, ax, src in I if k == "plant"]
        touch = lambda p, b, g=.05: all(b[i] - g <= p[i] <= b[i + 3] + g for i in range(3)); segs = {r["id"]: [b[:6] for b in SV.segments(r)] for r in SV.RUNS}
        meets = lambda a, c: any(touch(p, b) for p in (a["pts"][0], a["pts"][-1]) for b in segs[c["id"]])
        for i, (n, k, b, src) in enumerate(runs):
            for n2, k2, b2, src2 in runs[i + 1:]:
                if n == n2 or not bhit(b, b2, -1e-3): continue
                join = ({k, k2} <= {"drain", "vent"} or k == k2) and (meets(src, src2) or meets(src2, src))
                if not join: self.add("j", "error", lv(b), None, f"{n} ({k}) clashes with {n2} ({k2})", [max(b[j], b2[j]) for j in range(3)] + [min(b[j + 3], b2[j + 3]) for j in range(3)], f"{n}|{n2}")
            for pn, pb, p in plant:
                if bhit(b, pb, -1e-3) and not any(touch(q_, pb, .1) for q_ in (src["pts"][0], src["pts"][-1])): self.add("j", "error", lv(b), "Mechanical / unfinished", f"{n} ({k}) runs through {pn}", list(b), f"{n}|{pn}")
                sv = SV.svc_box(p)
                if b[2] < -7.5 and bhit((b[0], b[1], -14, b[3], b[4], -7.5), (sv[0], sv[1], -14, sv[2], sv[3], -7.5), -1e-3) and not any(touch(q_, pb, .1) for q_ in (src["pts"][0], src["pts"][-1])):
                    self.add("j", "error", lv(b), "Mechanical / unfinished", f"{n} ({k}) runs through the working space of {pn}", list(b), f"{n}|{pn} space")
        for i, (n, pb, p) in enumerate(plant):
            for n2, pb2, p2 in plant:
                if n2 == n: continue
                sv = SV.svc_box(p2)
                if bhit(pb, pb2, -1e-3) and n < n2: self.add("j", "error", "basement", "Mechanical / unfinished", f"{n} and {n2} overlap", list(pb), f"{n}|{n2}")
                if bhit((pb[0], pb[1], -14, pb[3], pb[4], -7.5), (sv[0], sv[1], -14, sv[2], sv[3], -7.5), -1e-3): self.add("j", "error", "basement", "Mechanical / unfinished", f"{n} stands in the working space of {n2}", list(sv), f"{n}|{n2} space")
            S = self.stones((pb[0] - 1, pb[1] - 1, pb[2], pb[3] + 1, pb[4] + 1, pb[5]))
            if any(vol(box(pb[0] - 1, pb[1] - 1, pb[2] + .1, pb[3] + 1, pb[4] + 1, pb[5]) ^ m) > 1e-3 for m in S): self.add("j", "error", "basement", "Mechanical / unfinished", f"{n} stands within 1 ft of the stone (free-standing, off the walls)", list(pb), f"{n} off stone")
        for k, c in SV.CHASES.items():
            for z0, z1 in c["z"]:
                l_ = self.level_at(z0 + 1); r_ = self.room_of_box(c["box"], l_)
                if r_ is None or r_.finish != "finished" or r_.name in ("Great hall", "Entry", "Rec room", "Theater lobby", House.LOUNGE): self.add("j", "error", l_, r_.name if r_ else None, f"chase {k} is not in a finished drywall room", [*c["box"][:2], z0, *c["box"][2:], z1], f"chase {k} room")
                else: self.add("j", "info", l_, r_.name, f"chase {k}: access panel in the {r_.name.lower()} ({c['holds']})", [*c["box"][:2], z0, *c["box"][2:], z1], f"chase {k} access")
        for a, b_, d, req in SV.separations(h):
            self.add("j", "error" if d < req else "info", "-", "site", f"{a} to {b_}: {d:.1f} m ({'under' if d < req else 'over'} the {req:g} m required)", [0, 0], f"sep {a}|{b_}")
        top = max(b[5] for n, k, b, ax, src in I); eave = h.z_plank(0)
        self.add("j", "error" if top > eave - .5 else "info", "attic", None, f"no service rises above z {top:.2f} (eave {eave:.2f}): no roof penetration, the heater's stack is the only one", [0, 0, top], "roof")
        fr = [x for x in h.frames]; ew = sum(1 for n, k, b, ax, src in I if k in RUN and ax == 0 and b[5] > -2.0 and b[2] < 28.0 for x in fr if b[0] < x < b[3])
        self.add("j", "info", "-", None, f"{len(SV.SLEEVES)} sleeve stones; {ew} crossings of frame lines by E-W runs in the floor zones (web openings; {web} of them drawn in the plant room and storage)", [0, 0], "summary")

    def solid_at(self, p):
        return any(bhit((*p, *p), pb) and m.winding_number([p])[0] != 0 for n, mat, m, pb in self.parts if mat not in STONE) or any(m.winding_number([p])[0] != 0 for m in self.stones((*p, *p)))

    def in_room(self, p, g=1.0):
        """In or beside (window reveals, door openings) a room's open volume."""
        q = sg.Point(p[0], p[1]); return any(rv["z0"] < p[2] < rv["z1"] and rv["P"].buffer(g).contains(q) for rv in self.rooms)

    # ------------------------------------------------------------ run
    def run(self):
        for k, fn in (("a", self.a_clash), ("b", self.b_void), ("c", self.c_lights), ("d", self.d_items), ("e", self.e_plan), ("f", self.f_stairs), ("g", self.g_zfight), ("h", self.h_openings), ("i", self.i_heater), ("j", self.j_services)):
            t = time.time(); fn(); self.t[k] = round(time.time() - t, 2)
        return self.apply_allow()

    def apply_allow(self, allow=None):
        """Mark the findings the allowlist accepts (fnmatch on the key)."""
        allow = (yaml.safe_load(ALLOW.read_text()) if ALLOW.exists() else []) if allow is None else allow
        for x in self.f:
            a = next((a for a in allow or [] if fnmatch.fnmatchcase(x.key, a["key"])), None)
            x.allowed = a["reason"] if a else ""
        return self.f


def predicted_lights(h):
    """Ceiling lights where blender/build_scene.py lighting() puts them (kept in step with it by hand): flat ceiling downlights,
    moved out of stair wells by its off_well(), and attic pendants under the planks, clear of the ribs."""
    LV = h.lv; out = []
    def room(n, lv): return next((r for r in h.rooms if r.name == n and r.level == lv), None)
    def off_well(x, y, z):
        if z < -.1:                                                          # off the heater's basin and ring beam in the basement
            R = HT.BASIN["ledge"][1] + 1.0; d = math.hypot(x - HT.C[0], y - HT.C[1])
            if d < R: x, y = (HT.C[0] + (x - HT.C[0]) * R / d, HT.C[1] + (y - HT.C[1]) * R / d) if d > 1e-3 else (HT.C[0] + R, HT.C[1])
        for s in h.stairs:
            up = LV[s["levels"][-1]]
            if s["kind"] == "spiral":                                        # a spiral passes up through every floor above its first: its whole height is a well
                if not s["z0"] < z < s["z1"] + .1: continue
                (cx, cy), r = s["c"], s["r"] + 1.5; d = math.hypot(x - cx, y - cy)
                if d < r: k = r / max(d, 1e-3); x, y = (cx + (x - cx) * k, cy + (y - cy) * k) if d > 1e-3 else (cx + r, cy)
            elif "rect" in s and up - 4.6 <= z <= up + .1:
                q0, r0, q1, r1 = s["rect"]
                if q0 - 1 < x < q1 + 1 and r0 - 1 < y < r1 + 1: x = q0 - 1.5 if x - q0 < q1 - x else q1 + 1.5
        return SV.off_chase(x, y, z)                                         # and out of the service chases (rockhouse.services)
    def grid(x0, y0, x1, y1, z, step=8.5, dots=True, hang=None, hall=False):
        nx, ny = max(1, round((x1 - x0) / step)), max(1, round((y1 - y0) / step))
        for i in range(nx):
            for j in range(ny):
                x, y = x0 + (i + .5) * (x1 - x0) / nx, y0 + (j + .5) * (y1 - y0) / ny
                if callable(z):
                    for f in h.frames:
                        if abs(x - f) < 2.2: x = f + (2.2 if x >= f else -2.2)
                    x, y = off_well(x, y, LV["attic"])
                    top = z(y); zz = min(top - (1.4 if top - 1.7 - LV["attic"] >= 80 / 12 else .8), LV["attic"] + 10.5); zz = max(zz, min(LV["attic"] + 9.3, top - .8)) if hall else zz; out.append(dict(x=x, y=y, z=zz - .3, top=zz, mount=top, kind="pendant"))       # globe zz-.3..zz on a cord
                elif hang is not None:                                                # unfinished basement: caged bulb on a cord from the subfloor, between joists, off the beams
                    x, y = off_well(x, y, z)
                    for f in h.frames:
                        if abs(x - f) < 1.0: x = f + (1.0 if x >= f else -1.0)
                    y = (math.floor(y / 1.333) + .5) * 1.333; zb = z - .3; out.append(dict(x=x, y=y, z=zb + .15, top=zb + .4, mount=hang, kind="cage"))
                else: x, y = off_well(x, y, z); out.append(dict(x=x, y=y, z=z - .02, top=z, mount=z, kind="downlight" if dots else "area"))
    g, en, gw, ge, br = room("Great hall", "main"), room("Entry", "main"), room("Gallery west", "second"), room("Gallery east", "second"), room("Bridge", "second")
    special = {id(r) for r in (g, en, gw, ge, br) if r}
    if g and gw and ge and br:
        q = g.rects[0]; top = LV["main"] + g.ceiling; a, b = gw.rects[0][2], ge.rects[0][0]; c0, c1 = br.rects[0][1], br.rects[0][3]; tip = gw.rects[0][3]; e = en.rects[0] if en else (q[0], q[3], q[2], q[3])
        for r in ((a, q[1], b, c0), (a, c1, b, tip), (q[0], tip, q[2], e[3])): grid(*r, top, 9)
        for r in ((q[0], q[1], a, tip), (b, q[1], q[2], tip), (a, c0, b, c1)) + tuple(tuple(q_) for r_ in (gw, ge) for q_ in r_.rects[1:]): grid(*r, 12.1, 7)   # and under the window landings
        for r in (gw, ge, br): grid(*r.rects[0], LV["second"] + r.ceiling, 8)
    for r in h.rooms:
        if id(r) in special: continue
        if r.name == "Pantry":                                                      # over the aisles and the counter (House.pantry), not on the walk-in boxes
            for x, y in h.pantry["lights"]: grid(x - .5, y - .5, x + .5, y + .5, LV[r.level] + r.ceiling)
            continue
        if r.lit == []: out += [dict(x=l["x"], y=l["y"], z=l["z"] - .02, top=l["z"], mount=l["z"], kind="downlight") for l in HT.round_room_lights() if l["kind"] == "downlight"]   # the cove and the niche strips are not ceiling lights
        for q in r.rects if r.lit is None else r.lit:                               # as lighting(): the round room's neighbours by their untrimmed rects, the room by its own fittings
            if (q[2] - q[0]) * (q[3] - q[1]) < 4: continue
            bare = r.level == "basement" and r.finish == "unfinished"
            grid(*q, h.z_plank if r.level == "attic" and r.name != "Corridor" else LV[r.level] + r.ceiling, 8.5, not bare, LV["main"] - .17 if bare else None, r.name.startswith(CIRC))
    return out


def report(A, path_md=OUT / "audit.md", path_json=OUT / "audit.json", secs=None):
    F_ = A.f; live = [x for x in F_ if not x.allowed]; count = lambda c, s: sum(1 for x in live if x.check == c and x.sev == s)
    summ = {c: {s: count(c, s) for s in ("error", "warning", "info")} for c in RATIONALE}
    path_json.parent.mkdir(parents=True, exist_ok=True)
    path_json.write_text(json.dumps(dict(summary=summ, seconds=secs, check_seconds=A.t, light_source=getattr(A, "light_src", ""), rationale=RATIONALE, findings=[asdict(x) for x in F_]), indent=1))
    L = ["# RockHouse pre-delivery audit", "", f"Run time {secs:.1f} s. Lights: {getattr(A, 'light_src', '')} ({getattr(A, 'n_lights', 0)}). Allowlist: rockhouse/audit_allow.yaml.", "",
         "| check | errors | warnings | info | what it guards |", "|---|---|---|---|---|"]
    L += [f"| {c} | {summ[c]['error']} | {summ[c]['warning']} | {summ[c]['info']} | {RATIONALE[c]} |" for c in RATIONALE]
    for sev in ("error", "warning", "info"):
        X = [x for x in live if x.sev == sev]
        if not X: continue
        L += ["", f"## {sev.capitalize()}s ({len(X)})"]
        for lv in LEVELS + ("-",):
            for rn in sorted({x.room for x in X if x.level == lv}):
                L += ["", f"### {lv} / {rn}"] + [f"- **{x.check}** {x.msg}  `at {x.at}`  `{x.key}`" for x in X if x.level == lv and x.room == rn]
    al = [x for x in F_ if x.allowed]
    if al: L += ["", f"## Allowed ({len(al)})", ""] + [f"- **{x.check}** {x.msg} `{x.key}`: {x.allowed}" for x in al]
    path_md.write_text("\n".join(L) + "\n"); return summ


def main():
    t = time.time(); A = Audit(); A.run(); secs = time.time() - t; summ = report(A, secs=secs)
    print(f"audit {secs:.1f} s  " + "  ".join(f"{c}: {v['error']}E {v['warning']}W" for c, v in summ.items()) + f"  -> {OUT / 'audit.md'}")
    return sum(v["error"] for v in summ.values())


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
