"""Single source of truth for geometry. Everything else (calcs, sheets, Blender) reads this."""
from __future__ import annotations
import json, math
import numpy as np
from dataclasses import dataclass, field, asdict
from functools import cached_property
from pathlib import Path
import yaml
from . import heater as HT

ROOT = Path(__file__).resolve().parent.parent
FT = 0.3048


@dataclass
class Opening:
    id: str; kind: str; wall: str; level: str
    c: float; w: float; z0: float; z1: float       # centre along wall, width, sill, head
    note: str = ""
    inset: float = 0.0                              # outer walls: granite jamb stub between each pier and the opening (ft); 0 = the opening fills its skin panel
    @property
    def h(self): return self.z1 - self.z0


@dataclass
class Room:
    id: str; name: str; level: str; rects: list; ceiling: float; finish: str = "finished"
    lit: list = None         # rectangles its ceiling lights are laid over (default: rects); [] for a room lit by its own fittings
    clear: float = None      # its floor area where the rects only approximate it (the round room)
    @property
    def area(self): return self.clear if self.clear is not None else sum((r[2] - r[0]) * (r[3] - r[1]) for r in self.rects)


@dataclass
class Partition:
    level: str; x0: float; y0: float; x1: float; y1: float


@dataclass
class IntDoor:
    id: str; level: str; axis: str; x: float; y: float; w: float; h: float = 7.0   # axis = direction the leaf spans
    cased: bool = False


@dataclass
class Item:
    name: str; level: str; x0: float; y0: float; x1: float; y1: float; z0: float; z1: float; mat: str = "wood"


def spiral_fins(s):
    """Fins of a spiral stair from model.stairs, bottom first: k (1..n), a0 nosing angle, a1 back edge (degrees, in the climbing direction), am middle,
    z top, kind: tread, approach (the one under a floor), floor (flush with a floor, out to the well), top (flush with the top floor)."""
    th = 360 / s["per_turn"]; t = 1 if s["turn"] == "ccw" else -1; ps = s.get("per_storey", s["n"]); out = []
    for k in range(1, s["n"] + 1):
        a0 = s["a1st"] + t * ((k - 1) * th - th / 2); m = k % ps
        out.append(dict(k=k, a0=a0, a1=a0 + t * th, am=a0 + t * th / 2, z=s["z0"] + k * s["rise"], kind="top" if k == s["n"] else "floor" if m == 0 else "approach" if m == ps - 1 else "tread"))
    return out


class House:
    def __init__(self, path=ROOT / "params.yaml", p=None):
        self.p = p if p is not None else yaml.safe_load(Path(path).read_text())
        p = self.p
        self.L, self.D = p["plan"]["length"], p["plan"]["depth"]
        self.ts, self.tg = p["wall"]["sandstone"], p["wall"]["granite"]
        self.tw = self.ts + self.tg                                       # sandstone + skin zone (granite bar, drained gap, cellular glass)
        self.fin = p["wall"]["finish"]                                    # outer wall of a drywall room: service layer + drywall (the stone is warm)
        self.fin_x = p["wall"].get("finish_cross", self.fin)              # finish zone on a cross wall
        self.grid = p["grid_x"]
        self.lv = p["levels"]
        self.pitch = math.radians(p["roof"]["pitch_deg"])
        self.tan = math.tan(self.pitch)

    # ---------- roof ----------
    def z_plank(self, y):
        """Underside of sandstone roof plank."""
        return self.p["roof"]["plank_z0"] + self.tan * min(y, self.D - y)

    @property
    def roof_t(self):
        r = self.p["roof"]; return (r["plank_in"] + r.get("cg_in", 0) + r["cavity_in"] + r["granite_in"]) / 12

    @property
    def roof_dz(self): return self.roof_t / math.cos(self.pitch)

    def z_top(self, y): return self.z_plank(y) + self.roof_dz

    @property
    def ridge(self): return self.z_top(self.D / 2)

    def pier_depth(self, side, gx):
        return self.p["pier"]["hall_depth"] if side == "S" and gx in self.hall_lines else self.p["pier"]["depth"]

    def edge(self, ye, n, q, south=True):
        """World (y, z) of a roof-edge point: n feet in from the weather face, q feet up the slope from the nose at plan position ye."""
        c, t = math.cos(self.pitch), math.sin(self.pitch); d = 1 if south else -1; return ye + d * (q * c + n * t), self.z_top(ye) + q * t - n * c

    @property
    def LEG(self):
        """Depth of the roof edge, granite face to leg tip (ft): granite, cavity, cellular glass, plank, 1/2 in."""
        r = self.p["roof"]; return (r["granite_in"] + r["cavity_in"] + r.get("cg_in", 0) + r["plank_in"] + .5) / 12

    @property
    def ins(self):
        """The cellular glass between the granite skin and the sandstone, as distances out from the inner face of an outer wall (ft): (inner, outer)
        in the field of a wall; behind a pier it is pier_back to the sandstone."""
        W = self.p["stone_unit"]["wall"]; return self.ts, self.tw - (W["t"] + W["drain"]) / 12

    @property
    def pier_back(self):
        """Back face of a granite pier, out from the inner face of the wall (ft): the cellular glass runs on behind it."""
        return self.tw - self.p["stone_unit"]["wall"]["pier_back"] / 12

    @property
    def win_d(self):
        """Windows and doors stand in the plane of the insulation: the middle of their frames this far out from the inner face (ft)."""
        a, b = self.ins; return (a + b) / 2

    def eave_low(self, ye): return self.edge(ye, self.LEG, 0)[1]         # lowest point of the granite eave

    @property
    def ridge_top(self): return self.ridge + 11.25 / 12 / math.cos(self.pitch)   # top of the ridge saddle

    def wet_height(self, zone, v):
        """Highest point (z, ft) that rain blown at v m/s reaches on the south glass. A ray must clear both the nose and the granite leg."""
        ye = self.roof_zones[zone][2]; n = self.LEG; zt = self.z_top(ye)
        yg = self.glass["y"] if zone == 1 else -self.win_d
        return min(zt + (ye - yg) / (v / 6.5), zt - n * math.cos(self.pitch) + (ye - yg + n * math.sin(self.pitch)) / (v / 6.5))

    def bay(self, zone):
        """Largest rib spacing (centre to centre of the south piers) in the wings or the hall, ft."""
        xs = sorted({(q[2] + q[3]) / 2 for q in self.piers if q[1] == "S"}); a, b = self.hall_x
        d = [(x1 - x0, (x0 + x1) / 2) for x0, x1 in zip(xs, xs[1:])]
        return max(w for w, m in d if (a < m < b) == (zone == "hall"))

    @property
    def hall_x(self): return (self.p["plan"]["wing"] + self.p["plan"]["cross_wall"],
                              self.L - self.p["plan"]["wing"] - self.p["plan"]["cross_wall"])

    @property
    def hall_lines(self): return [g for g in self.grid if self.hall_x[0] < g < self.hall_x[1]]

    @property
    def cross_lines(self): return [self.hall_x[0] - 1, self.hall_x[1] + 1]

    @property
    def frames(self):
        """Grid lines that carry a steel frame in a twin-leaf stone rib."""
        return [g for g in self.grid if g not in (0, self.L) and g not in self.cross_lines]

    @property
    def bays(self):
        """(wing, hall) frame spacing in feet: the width of roof each rib carries."""
        w = [b - a for a, b in zip(self.grid, self.grid[1:]) if b <= self.hall_x[0]]; hl = [b - a for a, b in zip(self.grid, self.grid[1:]) if a >= self.cross_lines[0] and b <= self.cross_lines[1]]
        return max(w), max(hl)

    @cached_property
    def piers(self):
        """(grid, side, x0, x1, y_inner, y_outer) granite piers outside the ring wall."""
        out = []
        pw, ew = self.p["pier"]["width"], self.p["pier"]["end_width"]; cw = self.p["pier"].get("cross_width", ew)
        for side in "SN":
            for g in self.grid:
                if g == 0: x0, x1 = -self.tw, -self.tw + ew
                elif g == self.L: x0, x1 = self.L + self.tw - ew, self.L + self.tw
                elif g in self.cross_lines: x0, x1 = g - cw / 2, g + cw / 2
                else: x0, x1 = g - pw / 2, g + pw / 2
                d = self.pier_depth(side, g)
                if side == "S" and g in self.cross_lines: d = self.p["pier"]["hall_depth"]
                if side == "S": out.append((g, side, x0, x1, -self.tw, -self.tw - d))
                else: out.append((g, side, x0, x1, self.D + self.tw, self.D + self.tw + d))
        return out

    @cached_property
    def roof_zones(self):
        """(x0, x1, y_south_eave, y_north_eave). One plane per slope; the hall zone slides lower on the south."""
        v, o = self.p["roof"]["verge"], self.p["roof"]["overhang"]
        ow = self.p["roof"].get("wing_overhang", o)          # wing eaves sit a whole number of courses (along the slope) from the hall eave
        s = -self.tw - self.p["pier"]["depth"] - ow
        sh = -self.tw - self.p["pier"]["hall_depth"] - o
        n = self.D + self.tw + self.p["pier"]["depth"] + ow
        ew = self.p["pier"].get("cross_width", self.p["pier"]["end_width"]) / 2 + self.p["roof"].get("hall_past", 0)   # the hall roof runs just past the cross-line piers
        a, b = self.cross_lines[0] - ew, self.cross_lines[1] + ew
        return [(-self.tw - v, a, s, n), (a, b, sh, n), (b, self.L + self.tw + v, s, n)]

    def rib_intrados(self, y):
        """Pointed intrados of the stone rib (quadratic bezier from springing to apex)."""
        r = self.p["rib"]; y = min(y, self.D - y)
        a = self.D / 2
        P0, P1, P2 = (0.0, r["spring_z"]), tuple(r["control"]), (a, self.z_plank(a) - r["apex_depth"])
        A, B, C = P0[0] - 2 * P1[0] + P2[0], 2 * (P1[0] - P0[0]), P0[0] - y
        t = -C / B if abs(A) < 1e-9 else (-B + math.sqrt(max(B * B - 4 * A * C, 0))) / (2 * A)
        return (1 - t) ** 2 * P0[1] + 2 * t * (1 - t) * P1[1] + t * t * P2[1]

    # ---------- openings ----------
    @cached_property
    def openings(self):
        """Windows and doors stand in the plane of the cellular glass (win_d); the sandstone is a deep reveal round them inside. Bays line up between
        the buttresses (grid lines 9 ft apart)."""
        o = []; D = self.D
        bays = [(4.5, 6), (13.5, 6), (22.5, 6), (31.5, 6)]
        east = [(self.L - c, w) for c, w in reversed(bays)]
        hall = [(44, 9), (56, 9), (68, 9)]
        kitchen = (98.5, 107.5)
        # Second-floor wing windows (owner, 2026-12-20): the drywall casings round the rib haunches stood in front of the 6 ft windows. Each is now 5 ft wide,
        # a 6 in granite jamb stub between it and each pier (inset), so 6 in of sandstone shows between a rib and the reveal and the casings stand beside
        # the windows like pilasters. Sills and heads as before.
        ib = "Between ribs: 5 ft, 6 in granite jamb stubs beside the rib casings"
        n = 0
        for side in "SN":
            for c, w in bays + east:
                main_sill = 3.5 if (side == "S" and c in kitchen) or (side == "N" and c == 107.5) else 1.0
                n += 1
                o.append(Opening(f"W{n:02d}", "window", side, "main", c, w, main_sill, 10))
                n += 1
                bath = 18 < c < 36 or 76 < c < 94
                o.append(Opening(f"W{n:02d}", "window", side, "second", c, w, 17.5 if bath else 15, 24, ("Ensuite: obscured glass, sill 3 ft 6 in. " if bath else "") + ib, inset=.5))
        for i, (c, w) in enumerate(hall):
            o.append(Opening(f"W5{i+1}", "bigwindow", "S", "main", c, w, 0.5, 22.5, "Bay of two-storey window"))
            o.append(Opening(f"W6{i+1}", "window", "N", "second", c, w, 15, 23, "Gallery window over the entry: head on the course joint below the 24 ft hall ceiling"))
            if c == 56: o.append(Opening("D01", "door", "N", "main", c, w, 0, 10, "Front entry, pair with sidelights"))
            else: o.append(Opening(f"W7{i+1}", "window", "N", "main", c, w, 1, 10))
        # gables: the corner bedrooms and the attic. Gable windows get no buttress shelter: deep reveal, sloped granite sill.
        for wall in "WE":
            for k, c in enumerate((12.5, D - 12.5)): o.append(Opening(f"W8{'WE'.index(wall)}{k}", "window", wall, "second", c, 6, 15, 24, "Corner bedroom gable window"))
            for k, c in enumerate((D / 2 - 12.5, D / 2, D / 2 + 12.5)): o.append(Opening(f"W9{'WE'.index(wall)}{k}", "window", wall, "attic", c, 6, 29.5, 37.5, "Attic gable window"))
        # the mudroom door is in the west gable (2026-12-22; it was in the north wall): no eave drains over a gable, so a snow slide off the north roof
        # cannot block it together with the front door and the areaway stair
        o.append(Opening("D02", "door", "W", "main", D - 12.5, 6, 0, 10, "Mudroom door with sidelights"))
        # Cross-wall doors: jambs on the 6 in module and heads on a course joint (8 ft 9 in above the floor), so the walls fill from stock lengths
        s, n_, hd = 16.5, D / 2 + 2.0, 8.75        # north suites are entered next to the bridge, at the tips of the H
        # D10 and D16 stood under a foot from the spiral wells (owner, 2026-12-20: "move this door so it isn't against the stairs"). With the spirals in the
        # front corners (H walkway, 2026-12-20) D16 moves south of the east well and D14 to the lounge's south-east corner: every cross-wall door stands
        # at least 3 ft clear of a stair's glass (tests: test_doors_clear_of_the_spirals).
        o += [Opening("D10", "xdoor", "CW", "main", 23.0, 3, 0, hd, "Hall to west corridor"), Opening("D15", "xdoor", "CW", "main", 12.25, 3.5, 0, hd, "Hall to library"),
              Opening("D16", "xdoor", "CE", "main", 34.5, 3, 0, hd, "Entry to breakfast room"),
              Opening("D11", "xdoor", "CW", "second", s, 3, 14, 14 + hd, "Gallery to primary suite"), Opening("D17", "xdoor", "CW", "second", n_, 3, 14, 14 + hd, "Gallery to bedroom 2"),
              Opening("D13", "xdoor", "CE", "second", s, 3, 14, 14 + hd, "Gallery to bedroom 4"), Opening("D18", "xdoor", "CE", "second", n_, 3, 14, 14 + hd, "Gallery to bedroom 3"),
              Opening("D19", "xdoor", "CW", "attic", D / 2 + .25, 3.5, 28, 28 + hd, "Rec room to gym"), Opening("D20", "xdoor", "CE", "attic", D / 2 + .25, 3.5, 28, 28 + hd, "Rec room to studio"),
              Opening("D12", "xdoor", "CW", "basement", 3.75, 3.5, -14, -14 + hd, "Lobby to theater"), Opening("D21", "xdoor", "CW", "basement", 28.0, 3, -14, -14 + hd, "Wine cellar to the lounge"),
              Opening("D14", "xdoor", "CE", "basement", 27.5, 3, -14, -14 + hd, "Lounge to plant room, beside the bar: solid-core, self-closing, smoke-sealed"),
              Opening("D22", "door", "E", "basement", 37.0, 6, -14, -14 + hd, "Plant room to the areaway: equipment door, second way out"),
              Opening("A01", "arch", "CE", "main", 13.0, 20, 0, 11.5, "Open-concept arch, hall to kitchen")]
        return [self._snap(q) for q in o]

    @property
    def course(self): return self.p["stone_unit"]["wall"]["course"] / 12

    @property
    def wall_z0(self): return -self.course                 # bottom of the first granite course, just below grade; every floor is a joint

    @property
    def half_block(self): return self.p["stone_unit"]["wall"]["width"] / 24

    def _snap(self, o):
        """Kit rule: an opening in the outer wall starts and stops on block joints. Sills and heads go to the nearest course
        joint (courses start 1.75 ft below the main floor, so every floor is a joint); jambs go to the nearest half block,
        counted out from the middle of each wing or the hall (gables: from mid-depth), so the house stays symmetric."""
        if o.wall not in ("S", "N", "W", "E"): return o
        c, hb = self.course, self.half_block; zs = lambda z: round(z / c) * c
        if o.wall in "SN":
            m = next(m for a, b, m in self.bays_x if a <= o.c <= b)
        else: m = self.D / 2
        q = lambda x: m + math.copysign(math.floor(abs(x - m) / hb + .5), x - m) * hb
        a, b = q(o.c - o.w / 2) + o.inset, q(o.c + o.w / 2) - o.inset                # an inset opening: its panel snaps, then the stubs come off each side
        return Opening(o.id, o.kind, o.wall, o.level, (a + b) / 2, b - a, zs(o.z0), zs(o.z1), o.note, o.inset)

    @property
    def bays_x(self):
        """(x0, x1, anchor) of the three wall runs on the long faces; joints are laid out from each anchor."""
        L = self.L; a, b = self.hall_x
        return [(-5, a - 1, 0.0), (a - 1, b + 1, L / 2), (b + 1, L + 5, L)]

    @property
    def glass(self):
        """Big window: three panels between the stone piers, in the plane of the cellular glass, behind the piers' back faces."""
        B = [o for o in self.openings if o.kind == "bigwindow"]
        return {"x0": min(o.c - o.w / 2 for o in B), "x1": max(o.c + o.w / 2 for o in B), "z0": B[0].z0, "z1": B[0].z1, "y": -self.win_d}

    @property
    def glass_bays(self): return [(o.c - o.w / 2, o.c + o.w / 2) for o in self.openings if o.kind == "bigwindow"]

    @property
    def spandrels(self):
        """Brushed stainless spandrel panels in the glass bays a gallery floor meets: (opening id, x0, x1, z0, z1). A slim panel in the plane of the
        glass (not a band filling the reveal, 2026-12-20): the window landing's floor runs through the reveal to it, and it stands KICK above that
        floor as the glass's kick plate, so no slab edge shows through the glass. The middle bay, with only the hall behind it, stays two storeys of glass."""
        z = self.lv["second"]; out = []
        for o in self.openings:
            a, b = o.c - o.w / 2, o.c + o.w / 2
            if o.kind == "bigwindow" and any(r.level == "second" and q[1] <= self.fin + .01 and q[0] < b and q[2] > a for r in self.rooms for q in r.rects): out.append((o.id, a, b, z - 2.25, z + self.KICK))
        return out

    WINDOW_LANDING = 6.0     # ft: depth of the window landing at the south end of each gallery leg, from the hall's south wall face (owner, 2026-12-20)
    KICK = 4 / 12            # ft: the stainless spandrel panel stands this far above the landing floor at the foot of the glass
    EDGE_IN = .49            # ft: a deck's edge member stands this far in from the deck edge (the gallery edge girders: G1 centre to deck edge)

    @cached_property
    def window_landings(self):
        """Owner, 2026-12-20 ("widen the south end only"): at the south end of each gallery leg the walkway widens across its whole glass bay, out
        to the face of the stone pier the hall rib springs from (the bay's far jamb, x 48.5 west and 63.5 east), for the last WINDOW_LANDING ft
        before the wall, and its floor runs on through the reveal to the glass. The landing's open edge is the plane of that pier's face: it
        continues the stone's face from the glass out into the hall. The rest of each leg stays 6 ft wide, so the hall round the heater keeps its size.
        Why 6 ft: it is the width of the legs and the bridge (one 6 ft module, so the landing reads as the leg turned across the bay), and its
        north edge falls on a head joint of the bare cross wall's course just above the floor (3 ft blocks laid from the south wall, joints at
        0, 3 and 6 ft), so the guard meets the stone on a joint.
        One dict per leg (0 west, 1 east): bay (x0, x1) the glass bay; rib: x of the pier face the open edge lines up with; leg: x of the leg's
        own open edge; rect [x0, y0, x1, y1]: the widening beside the leg (a rectangle of the gallery room); reveal [x0, y0, x1, y1]: the floor
        through the reveal, jamb to jamb, from the room face to the window frame's inner face; header (y): G1 across the reveal on seat angles
        bolted to both jambs (designed bearing on the pier, calcs.checks); edge (x): G1 under the open edge; beam (y): G1 under the landing's north
        edge from a seat angle on the cross wall, over the gallery girder, cantilevered to the edge member (pieces.Shell.steel, S-103)."""
        hx0, hx1 = self.hall_x[0] + self.fin_x, self.hall_x[1] - self.fin_x; g = 6.0; d = self.WINDOW_LANDING; yr = self.glass["y"] + .2   # frame members stand .2 inside the glass
        out = []
        for side, leg in ((0, hx0 + g), (1, hx1 - g)):
            a, b = next((a, b) for a, b in self.glass_bays if a < leg < b); rib = b if side == 0 else a; s = 1 if side == 0 else -1
            out.append(dict(side=side, bay=(a, b), rib=rib, leg=leg, rect=[leg, 0.0, rib, d] if side == 0 else [rib, 0.0, leg, d], reveal=[a, yr, b, 0.0],
                            depth=d, header=-1.29, edge=rib - s * self.EDGE_IN, beam=d - self.EDGE_IN, wall=self.hall_x[0] if side == 0 else self.hall_x[1]))
        return out

    @cached_property
    def stair_landings(self):
        """H walkway (owner, 2026-12-20): each gallery leg runs on north from the bridge to its spiral, which stands in the front corner of the entry. The
        second-floor exit faces south-south-east (model.stairs), so at the stair the leg widens to the same plane as its window landing at the south end
        (the face of the rib pier, x 48.5 west, 63.5 east), from STAIR_LANDING north to the well: a stair landing over 3 ft deep in front of the step-off.
        One dict a leg (0 west, 1 east): rect [x0, y0, x1, y1] the widening (a rectangle of the gallery room, cut by the well); edge (x): the open edge;
        meet (y): where that edge meets the well; tip: the leg's north end by the wall; framing (pieces.Shell.steel, S-103, calcs.checks.stair_landing):
        the gallery girder runs on from the bridge to girder_end; two G1 landing beams, beams[0] under the landing's south edge and beams[1] at the girder
        end, each from a seat angle on the cross wall over the girder, cantilevered to the edge member (x member) that spans between their tips."""
        out = []
        for l, st in zip(self.window_landings, self.stairs):
            (cx, cy), r = st["c"], st["well"]; s = 1 if l["side"] == 0 else -1; y0 = self.STAIR_LANDING; rib, leg = l["rib"], l["leg"]
            ye = self.gallery_girder_end
            out.append(dict(side=l["side"], rect=[leg, y0, rib, cy] if s > 0 else [rib, y0, leg, cy], edge=rib, leg=leg, wall=l["wall"], meet=cy - math.sqrt(r * r - (rib - cx) ** 2),
                            tip=cy - self.TIP_BACK, y0=y0, beams=(y0 + self.EDGE_IN, ye), member=rib - s * self.EDGE_IN, girder_end=ye, c=(cx, cy), well=r))
        return out

    @property
    def mullions(self):
        """Where a partition meets an outer window: (opening id, x0, x1) of a solid stainless mullion the partition dies into, so the window
        reads as two lights, one each side. The granite skin keeps one opening per panel between piers (the kit's rule), so the split is in the glazing."""
        out = []
        for o in self.openings:
            if o.wall not in "SN" or o.kind != "window": continue
            a, b = o.c - o.w / 2, o.c + o.w / 2; y = self.fin if o.wall == "S" else self.D - self.fin
            for p in self.partitions:
                if p.level == o.level and p.x0 < b and p.x1 > a and (p.y0 <= y + .01 if o.wall == "S" else p.y1 >= y - .01) and p.x1 - p.x0 < 1: out.append((o.id, round(p.x0 - .1, 3), round(p.x1 + .1, 3)))
        return out

    # ---------- layout helpers ----------
    def _mx(self, r): return [self.L - r[2], r[1], self.L - r[0], r[3]]           # mirror east-west
    def _my(self, r): return [r[0], self.D - r[3], r[2], self.D - r[1]]          # mirror north-south

    @property
    def suite_n(self):
        """North suites: bedroom and ensuite mirror the south ones, but the vestibule sits against the middle wall."""
        D = self.D
        f = self.fin; return {"bed": [f, D / 2 + .25, 18.2, D - f], "bath": [18.7, D - 14.3, 35.3, D - f], "hall": [18.7, D / 2 + .25, 35.3, D / 2 + 4.75],
                "wic": [18.7, D / 2 + 5.25, 35.3, D - 14.8]}

    LOUNGE = "Lounge, bar and wine wall"     # the basement's north half, the spirals in its corners (H walkway, 2026-12-20)
    TIP_BACK = 2.35          # each gallery leg runs on north past the bridge to its spiral and ends this far short of the well's centre, cut round the well
    STAIR_LANDING = 32.0     # y of the south edge of each stair landing: the leg widens to the rib plane there, as the window landing does at the south end
    GUARD = 3.5              # glass guards at floor edges (gallery, bridge, openings): 1070 mm, ASSUMED from OBC 9.8.8.3, to confirm. Stairs: their own "guard", 900 mm

    def _quad(self, r, mx, my):
        r = self._my(r) if my else r; return self._mx(r) if mx else r

    # suite in the south-west corner of the second floor; the other three are mirror images
    @property
    def SUITE(self):
        f = self.fin; return {"bed": [f, f, 18.2, 24.75], "bath": [18.7, f, 35.3, 14.3], "hall": [18.7, 14.8, 35.3, 19.3], "wic": [18.7, 19.8, 35.3, 24.75]}      # vestibules 4.5 ft wide
    SUITES = ((False, False, "Primary bedroom", "W1"), (False, True, "Bedroom 2", "W2"), (True, True, "Bedroom 3", "E2"), (True, False, "Bedroom 4", "E1"))

    # ---------- rooms ----------
    @cached_property
    def rooms(self):
        f, L, D = self.fin, self.L, self.D
        c = self.lv["ceiling"]; k = self.lv["attic_knee"]
        hx0, hx1 = self.hall_x[0] + self.fin_x, self.hall_x[1] - self.fin_x
        yS, yN = f, D - f; bS, bN = 0.0, D                                 # hall, entry, galleries and rec room: bare sandstone to the outer walls
        R = []
        for mx, my, name, s in self.SUITES:
            S = self.suite_n if my else self.SUITE; q = lambda r: self._quad(r, mx, False)
            R += [Room(f"2{s}1", name, "second", [q(S["bed"])], c), Room(f"2{s}2", "Ensuite", "second", [q(S["bath"])], c),
                  Room(f"2{s}3", "Vestibule", "second", [q(S["hall"])], c), Room(f"2{s}4", "Walk-in closet", "second", [q(S["wic"])], c)]
        g = 6.0; by = (D / 2 - 3, D / 2 + 3)
        tip = self.STAIR_Y - self.TIP_BACK                                # the legs run on north from the bridge to the spirals (H walkway, 2026-12-20)
        WL = self.window_landings; SL = self.stair_landings               # each leg widens to the rib at its south end (window_landings) and at its stair (stair_landings)
        R += [Room("2H1", "Gallery west", "second", [[hx0, bS, hx0 + g, tip], WL[0]["rect"], SL[0]["rect"]], 10),
              Room("2H2", "Gallery east", "second", [[hx1 - g, bS, hx1, tip], WL[1]["rect"], SL[1]["rect"]], 10),
              Room("2H3", "Bridge", "second", [[hx0 + g, by[0], hx1 - g, by[1]]], 10)]
        # main
        R += [Room("1H1", "Great hall", "main", [[hx0, bS, hx1, 32]], self.lv["hall_ceiling"]),
              Room("1H2", "Entry", "main", [[hx0, 32, hx1, bN]], self.lv["hall_ceiling"]),
              Room("1E1", "Kitchen", "main", [[94, yS, L - f, 25.0]], c),
              Room("1E2", "Dining", "main", [[76.7, yS, 94, 25.0]], c),
              Room("1E3", "Breakfast / family room", "main", [[76.7, 25.0, 99.0, yN], [99.0, 45.5, 102.5, yN]], c),     # a window nook by W29 where the pantry wall steps back off the glass
              Room("1E4", "Pantry", "main", [[99.5, 25.5, L - f, 45.0], [103.0, 45.0, L - f, yN]], c),                  # open walk-in pantry with the walk-in cooler and freezer (2026-12-20)
              Room("1W1", "Library / office", "main", [[18.25, yS, 35.3, 19.25]], c),
              Room("1W2", "Den", "main", [[f, yS, 17.75, 19.25]], c),
              # 5 ft wide, 5 1/2 ft south of where it was (2026-12-20), so D10 stands clear of the west spiral; its north wall is the old south one, on the
              # line of the frame posts at mid-depth
              Room("1W3", "Corridor", "main", [[f, 19.75, 35.3, 24.75]], c),
              Room("1W4", "Mudroom", "main", [[f, 25.25, 12.0, yN]], c),
              Room("1W5", "Powder", "main", [[12.5, 25.25, 18.0, 29.5]], c),
              # the laundry and the music room made one room (owner, 2026-12-20: "too small on its own for anything"; "blend the washing machine and
              # dryer into the room, and make this dual purpose, like a study"): a study, with the laundry behind cabinet doors on its south wall
              Room("1W6", "Study / laundry", "main", [[12.5, 30.0, 35.3, yN], [26.25, 25.25, 35.3, 30.0]], c),
              Room("1W7", "Storage", "main", [[18.5, 25.25, 25.75, 29.5]], c)]
        # attic: sloped ceilings under the roof planks; 'ceiling' is the lowest clear height, at the side walls
        # each wing: a 6 ft hallway from the rec room to the middle gable window (flat ceiling at 9.5 ft), every room off it; walls stand in the gaps between twin ribs
        R += [Room("3W4", "Corridor", "attic", [[18.25, 22.0, 35.3, 28.0]], 9.5), Room("3E4", "Corridor", "attic", [[76.7, 22.0, 93.75, 28.0]], 9.5),
              # a bedroom across each gable end, lit by its three gable windows; the windowless rooms open off the hallway between
              Room("3W5", "Attic bedroom west", "attic", [[f, yS, 17.75, yN]], k),
              Room("3W1", "Gym", "attic", [[18.25, yS, 35.3, 21.5]], k), Room("3W2", "Attic bath", "attic", [[18.25, 28.5, 26.75, yN]], k),
              Room("3W3", "Linen closet", "attic", [[27.25, 28.5, 35.3, yN]], k),
              Room("3H1", "Rec room", "attic", [[hx0, bS, hx1, bN]], k),
              Room("3E1", "Studio", "attic", [[76.7, yS, 93.75, 21.5]], k), Room("3E2", "Office", "attic", [[76.7, 28.5, 84.75, yN]], k),
              Room("3E3", "Attic bath", "attic", [[85.25, 28.5, 93.75, yN]], k),
              Room("3E5", "Attic bedroom east", "attic", [[94.25, yS, L - f, yN]], k)]
        # basement
        # owner 2026-12-20: the theater lobby (arcade, popcorn) and the north half of the middle bay are one open floor, no partitions between them.
        # H walkway (2026-12-20): the spirals come down in the north corners, and the old wine room and bar became one lounge: the bar on the east wall,
        # glass wine walls on the north and west walls, a seating group between the stairs (basement_fitout). The lobby takes the old wine room's
        # south strip (x to the storage wall, y 18 to 25.25). The old wine cellar 0W3 stays the cellar proper: the 13 C reserve, glass door D21.
        R += [Room("0W1", "Movie theater", "basement", [[f, yS, 35.3, 24.75]], c),
              Room("0W2", "AV / storage", "basement", [[f, 25.25, 20.5, yN]], c, "unfinished"),
              Room("0W3", "Wine cellar", "basement", [[21.0, 25.25, 35.3, yN]], c),
              Room("0H1", "Theater lobby", "basement", [[hx0, yS, 55.75, 25.25]], c),
              Room("0H4", self.LOUNGE, "basement", [[hx0, 25.25, hx1, yN]], c),                                 # the two spirals stand in its north corners
              Room("0H3", "Storage", "basement", [[56.25, 0, 74, 24.75]], c, "unfinished"),
              Room("0E1", "Mechanical / unfinished", "basement", [[76, 0, L, D]], c, "unfinished")]
        return self.round_room(R)

    @cached_property
    def partitions(self):
        f, L, D, y1 = self.fin, self.L, self.D, self.D - self.fin
        W = []
        def add(level, *r, mx=False, my=False):
            for a in (False, True) if mx else (False,):
                for b in (False, True) if my else (False,):
                    q = self._quad(list(r), a, b); W.append(Partition(level, *q))
        add("second", f, D / 2 - .25, 35.3, D / 2 + .25, mx=True)
        add("second", 18.2, f, 18.7, 24.75, mx=True, my=True)
        for r in [(18.7, 14.3, 35.3, 14.8), (18.7, 19.3, 35.3, 19.8), (18.7, D - 14.8, 35.3, D - 14.3), (18.7, D / 2 + 4.75, 35.3, D / 2 + 5.25)]: add("second", *r, mx=True)
        for r in [(f, 19.25, 35.3, 19.75), (17.75, f, 18.25, 19.25), (f, 24.75, 35.3, 25.25), (12.0, 25.25, 12.5, y1), (18.0, 25.25, 18.5, 29.5),
                  (12.5, 29.5, 25.75, 30.0), (25.75, 25.25, 26.25, 30.0), (99.0, 25.0, L - f, 25.5), (99.0, 25.5, 99.5, 45.5), (99.5, 45.0, 103.0, 45.5), (102.5, 45.5, 103.0, y1)]:   # pantry: the west wall steps east at y 45 to stay off W29
            add("main", *r)
        for x0, x1 in ((18.25, 35.3), (76.7, 93.75)): add("attic", x0, 21.5, x1, 22.0); add("attic", x0, 28.0, x1, 28.5)
        for x in (17.75, 93.75): add("attic", x, f, x + .5, y1)
        add("attic", 26.75, 28.5, 27.25, y1); add("attic", 84.75, 28.5, 85.25, y1)
        for r in [(f, 24.75, 35.3, 25.25), (55.75, f, 56.25, 25.25), (20.5, 25.25, 21.0, y1), (56.25, 24.75, 74.0, 25.25)]: add("basement", *r)
        return self.round_room_partitions(W)

    @cached_property
    def doors(self):
        L, D = self.L, self.D; d = []
        def add(i, lv, ax, x, y, w=2.83, h=7.0, mx=False, my=False, cased=False):
            for a in (False, True) if mx else (False,):
                for b in (False, True) if my else (False,):
                    d.append(IntDoor(i + ("E" if a else "") + ("N" if b else ""), lv, ax, L - x if a else x, D - y if b else y, w, h, cased))
        add("2-bed", "second", "y", 18.45, 17.05, 3.0, mx=True); add("2-bath", "second", "x", 27.0, 14.55, 2.83, mx=True)
        add("2-wic", "second", "x", 27.0, 19.55, 2.67, mx=True)
        add("2-bedN", "second", "y", 18.45, D / 2 + 2.5, 3.0, mx=True); add("2-wicN", "second", "x", 27.0, D / 2 + 5.0, 2.67, mx=True)
        add("2-bathN", "second", "y", 18.45, D - 7.5, 2.83, mx=True)           # north ensuites open off the bedroom
        add("1-den", "main", "x", 9.0, 19.5, 2.83);           # den off the corridor, not through the library
        add("1-mud", "main", "x", 6.0, 25.0, 3.0); add("1-pwd", "main", "x", 16.25, 25.0, 2.67)       # east end: basin and wc stand clear of its swing; clear of the frame post at x 18
        add("1-lau", "main", "y", 12.25, 42.0, 2.83); add("1-sto", "main", "x", 21.25, 25.0, 2.67); add("1-std", "main", "x", 30.0, 25.0, 3.0); add("1-pan", "main", "x", 102.85, 25.25, 4.0, cased=True)   # a 4 ft cased opening from the kitchen, no leaf
        add("3-bedW", "attic", "y", 18.0, 25.0, 3.0); add("3-bedE", "attic", "y", 94.0, 25.0, 3.0)                 # at the hallway ends
        add("3-gym", "attic", "x", 30.0, 21.75, 3.0); add("3-bath", "attic", "x", 22.5, 28.25, 2.83); add("3-lin", "attic", "x", 31.25, 28.25, 2.67)
        add("3-stu", "attic", "x", 81.0, 21.75, 3.0); add("3-off", "attic", "x", 80.75, 28.25, 3.0); add("3-bathE", "attic", "x", 89.5, 28.25, 2.83)
        add("0-th", "basement", "x", 33.0, 25.0); add("0-sto", "basement", "y", 56.0, 12.0, 3.0)
        add("0-av", "basement", "y", 20.75, 30.0, 2.83); add("0-th2", "basement", "x", 10.0, 25.0, 2.83)
        return self.round_room_doors(d)

    # ---------- stairs ----------
    TREAD = 0.86             # run 300 mm in from the narrow edge (OBC private stair minimum 255 mm)
    # H walkway (owner, 2026-12-20: "they walk in and the stairs are off to the side and the fire place is front and center is what they see, with the
    # walkway overhead"): the spirals stand in the front corners of the entry, as far north as the roof ribs allow over the top flight (STAIR_Y).
    # 24 risers a storey (7 in): with 13 fins a turn each storey turns 664.6 deg, so the four floors' exits fall 55.4 deg apart and all four face open
    # floor (basement NE, main ESE, second SSE onto the leg's stair landing, attic SW, west stair; the east one mirrored). With 22 risers they fell
    # 110.8 deg apart and the bottom faced the north wall and the top the corner (concepts/walkway).
    RISERS = 24              # 14 ft storey: 7 in (178 mm) rise, under the 200 mm limit
    STAIR_X, STAIR_Y = 44.6, 40.8   # west spiral's centre (the east one mirrors): the well rim 1.24 ft off the cross wall; y: the last that clears the hall ribs
    # "Floating fins" spiral (owner's choice, concepts/stairs/d_floating_fins.py): 10 ft diameter, 7 1/2 in brushed-stainless newel, 120 mm dark flamed
    # granite fins, 13 a turn so the fin joints stack on 13 vertical lines; a 5/8 in stainless rod on each line hangs the fin tips from a crown ring
    # carried on spokes from the newel head; frameless glass helix outside the fins. Feet.
    FINS = dict(r=5.0, post=3.75 / 12, well=5.36, per_turn=13, fin=.12 / FT, lap=3.0, rod_r=4.62, rod=.026, ring_z=35.25, glass_r=5.06, rail_r=4.9, land=-66.0,
                spoke=dict(w=2.5 / 12, root=6 / 12, tip=3 / 12), seat=4.85)            # crown ring's tapered spokes; inner edge of the seats under the floor and approach fins (2026-12-23)

    @cached_property
    def stairs(self):
        """Two spiral stairs stand in the front corners of the entry, one each side of the front door, and run the full height: basement (the corners of
        the lounge), main floor (you step off facing the hall), second floor (you step off south onto the stair landing at the end of the H's leg, cut
        round the well) and attic (rec room). They stand free in the open hall, in no room with a door, in front of W71 / W73 and W61 / W63
        (owner-accepted: glass stairs before those windows). The straight service stair off the pantry came out (owner, 2026-12-20): the plant room is
        reached from the lower hall (D14), equipment comes in through the areaway door (D22), and the areaway stair is the basement's second way out
        (a spiral stair may not be the only one for a theater): see House.areaway."""
        L, D, lv = self.L, self.D, self.lv; s = []; n = self.RISERS; rise = (lv["second"] - lv["main"]) / n; Fn = self.FINS; th = 360 / Fn["per_turn"]
        levels = ["basement", "main", "second", "attic"]; N = n * (len(levels) - 1)
        a1 = Fn["land"] - 2 * n * th + th                                  # centre angle of the first fin, so the second-floor fin faces the stair landing (west stair)
        a1 = (a1 + 180) % 360 - 180
        for name, c, t, a in (("Spiral stair west", (self.STAIR_X, self.STAIR_Y), 1, a1), ("Spiral stair east", (L - self.STAIR_X, self.STAIR_Y), -1, 180 - a1)):
            st = dict(name=name, kind="spiral", style="fins", c=c, **{k: Fn[k] for k in ("r", "post", "well", "per_turn", "fin", "lap", "rod_r", "rod", "ring_z", "glass_r", "rail_r", "spoke", "seat")},
                      turn="ccw" if t > 0 else "cw", a1st=a, z0=lv["basement"], z1=lv["attic"], n=N, rise=rise, per_storey=n, levels=levels, guard=3.0)
            F = spiral_fins(st); w = lambda q: (q + 180) % 360 - 180                # exits: plan angle you step off at each floor (basement: on), gaps: open arc of the well guards there
            st["exits"] = {"basement": w(F[0]["a0"] - t * th / 2)} | {lv_: w(F[n * i - 1]["am"]) for i, lv_ in enumerate(levels) if i}
            st["gaps"] = {lv_: [w(g[0]), w(g[0]) + g[1] - g[0]] for i, lv_ in enumerate(levels) if i for g in [sorted((F[n * i - 2]["a0"] - t * 2, F[n * i - 1]["a1"] + t * (Fn["lap"] + 2)))]}
            s.append(st)
        return s

    def gallery_tip(self, side=0):
        """Plan of a gallery leg (0 west, 1 east) north of the bridge, its stair landing included, with the arc of the spiral well cut out:
        (x0, y0, x1, y1, well centre, well radius) of its bounding box (the 6 ft leg to its tip and the landing to the rib plane)."""
        hx0, hx1 = self.hall_x[0] + self.fin_x, self.hall_x[1] - self.fin_x; st = self.stairs[side]; l = self.stair_landings[side]; tip = l["tip"]
        return (hx0, self.D / 2 + 3, l["edge"], tip, st["c"], st["well"]) if side == 0 else (l["edge"], self.D / 2 + 3, hx1, tip, st["c"], st["well"])

    @cached_property
    def floor_guards(self):
        """Glass guards at open floor edges, {level: [plan polyline [(x, y), ...]]}: the H gallery and bridge edges (second), the gallery tips cut round
        the spiral wells, and the well rims at the main floor and the attic. Each well rim is open where the stair steps off (its gap)."""
        f, D = 0.0, self.D; hx0, hx1 = self.hall_x[0] + self.fin_x, self.hall_x[1] - self.fin_x; g = 6.0; by0, by1 = D / 2 - 3, D / 2 + 3; tip = self.STAIR_Y - self.TIP_BACK
        sp = [s for s in self.stairs if s.get("style") == "fins"]; G = {"main": [], "second": [], "attic": []}
        def rim(s, lv, keep=lambda x, y: True, off=.12):                   # arcs of the well rim, outside the step-off gap, where keep(x, y)
            (cx, cy), r = s["c"], s["well"] + off; lo, hi = s["gaps"][lv]; A = np.arange(hi, lo + 360 + .01, 1.0); out, cur = [], []
            for a in A:
                p = (cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a)))
                if keep(*p): cur.append(p)
                elif cur: out.append(cur); cur = []
            return [q for q in out + [cur] if len(q) > 1 and math.dist(q[0], q[-1]) > .4]
        def meet(s, x):                                                     # y where the line x = const meets the well, south side
            (cx, cy), r = s["c"], s["well"]; return cy - math.sqrt(max(r * r - (x - cx) ** 2, 0))
        def arc_x(s, y, west):
            (cx, cy), r = s["c"], s["well"]; d = math.sqrt(max(r * r - (y - cy) ** 2, 0)); return cx - d if west else cx + d
        W, E = sp
        L_, cx, cy = HT.LANDING, *HT.C; xc = math.sqrt((L_["r"] - .2) ** 2 - (by0 - cy) ** 2); a = math.degrees(math.asin((by0 - cy) / L_["r"]))     # the heater's round landing on the bridge's south edge
        land = [(cx + (L_["r"] - .2) * math.cos(math.radians(t)), cy + (L_["r"] - .2) * math.sin(math.radians(t))) for t in np.linspace(180 - a, 360 + a, 49)]
        P_ = lambda l: [(l["rib"], f), (l["rib"], l["depth"]), (l["leg"], l["depth"]), (l["leg"], by0)]          # up the rib face's plane, round the window landing, on along the leg
        land_edge = lambda l: [P_(l)[i:i + 2] for i in range(3)]                                               # one straight run each, meeting at the corners like the rest of the H
        lw, le = self.window_landings
        SL = self.stair_landings                                            # the H's legs: on from the bridge to the stair landing, round it to the well
        st_edge = lambda l, s: [[(l["leg"], by1), (l["leg"], l["y0"])], [(l["leg"], l["y0"]), (l["edge"], l["y0"])], [(l["edge"], l["y0"]), (l["edge"], l["meet"] - .1)]]
        G["second"] += land_edge(lw) + st_edge(SL[0], W) + land_edge(le) + st_edge(SL[1], E) + [
                        [(hx0 + g, by0), (cx - xc, by0)] + land[1:-1] + [(cx + xc, by0), (hx1 - g, by0)], [(hx0 + g, by1), (hx1 - g, by1)], [(hx0, tip), (arc_x(W, tip, True), tip)], [(arc_x(E, tip, False), tip), (hx1, tip)],
                        HT.circle(L_["guard"], 72) + [HT.circle(L_["guard"], 72)[0]]]                # round the oculus, closed
        for s, (x0, x1) in ((W, (hx0, SL[0]["edge"])), (E, (SL[1]["edge"], hx1))):          # the well rim beside the leg and the landing, open where the stair steps off
            G["second"] += rim(s, "second", lambda x, y: x0 + .1 < x < x1 - .1 and SL[0]["y0"] < y < tip - .1)
            for lv in ("main", "attic"): G[lv] += rim(s, lv)
        return G

    @property
    def gallery_girder_end(self):
        """y where the gallery edge girders stop, clear of the spiral wells (they cantilever past the bridge to here): a landing beam (stair_landings)
        runs across at this line, its flange .2 ft clear of the well."""
        st = self.stairs[0]; return round(st["c"][1] - st["well"] - .2 - self.p["steel_sections"]["G1"]["b"] / 304.8 / 2, 3)

    # ---------- the attic baths (owner, 2026-12-20: "the shower should be built into the wall, and make better use of the space") ----------
    ATTIC_LINING = .1        # porcelain tiles on the shower walls (owner, 2026-12-25: plainer attic and basement); 1 1/4 in with their bed, membrane and cement board
    ATTIC_GAP = .02          # the lining and its backing stand 1/4 in clear of the rib stone: nothing is fixed to it, nothing cuts it
    ATTIC_WET = .4           # the wet wall across the back (studs and board: valve, supplies, the niche), in front of the outer wall's finish

    @cached_property
    def attic_baths(self):
        """Each attic bath (3W2, and 3E3 its mirror) as built: a walk-in shower across the north end, wall to wall between the two rib leaves.
        North of y ~47 the leaves stand on the floor; from there south their haunches rise over the 1 1/4 ft strip between leaf and partition. That
        strip is filled with a stud pier up to the soffit, so the shower's side walls run flush with the leaf faces from the floor; a wet wall
        closes the back. Every shower wall is lined in porcelain tiles to one datum, the plank's underside at the back wall's face: the back
        lining meets the planks, the side linings run level from there and end where the rib soffit comes down to the same height, and the
        piers' south faces, lined too, stop under the soffit. In front of the stone the lining stands clear of it (ATTIC_GAP); no stone is cut.
        South of the shower: a tiled bench beside the shower's open side, a double vanity on the bedroom wall, the wc on the opposite wall.
        Returns one dict a bath in world feet: shower floor, datum top (above the floor), the solids of the backing and lining, niche, glass,
        drain, valve and heads, and the bench, vanity and wc rectangles."""
        A = self.lv["attic"]; t, e, D = self.ATTIC_LINING, self.ATTIC_GAP, self.D; lf, sl = self.p["rib"]["leaf_in"] / 12, self.p["rib"]["slot_in"] / 24
        out = []
        for east in (False, True):
            r = next(r for r in self.rooms if r.name == "Attic bath" and (r.rects[0][0] > self.L / 2) == east); q = self._mx(r.rects[0]) if east else list(r.rects[0])   # worked in the west bath's terms
            gs = sorted(g for g in self.frames if q[0] - 1 < g < q[2] + 1); xl, xr = gs[0] + sl + lf, gs[-1] - sl - lf        # the leaf faces either side of the room
            yb = q[3] - self.ATTIC_WET - t; T = self.z_plank(yb) - A                                                            # the back lining's face; the datum
            lo, hi = D / 2, D
            for _ in range(60): m = (lo + hi) / 2; lo, hi = (m, hi) if self.rib_intrados(m) - A > T + .06 else (lo, m)
            yf = round(lo, 3); x0, x1 = xl + e + t, xr - e - t; y0 = yf - t                                                    # yf: the soffit is at the datum (+3/4 in)
            P = [(q[0], yf, A, xl + e, q[3], A + T), (xr - e, yf, A, q[2], q[3], A + T)]                                         # stud piers under the haunches (less the rib stone)
            W = (xl + e, yb + t, A, xr - e, q[3], A + T + 2)                                                                     # the wet wall, to the planks
            Ln = [(q[0], y0, A, x0, yf, A + T), (x1, y0, A, q[2], yf, A + T), (xl + e, yf, A, x0, yb, A + T), (x1, yf, A, xr - e, yb, A + T), (xl + e, yb, A, xr - e, yb + t, A + T + 2)]
            xc = (x0 + x1) / 2; nk = (xc + .95, yb - .01, A + 3.5, xc + 2.35, yb + .33, A + 4.6)                               # niche in the back wall, the glass side
            gl = (x1 - 3.4, x1)                                                                                                  # one fixed panel from the side the wc is on; the open side by the bench
            d = dict(name="attic shower" + (" E" if east else ""), east=east, z=A, top=round(T, 3), yf=yf, yb=yb, leaves=(xl, xr), shower=(x0, y0, x1, yb), backing=P + [W], lining=Ln,
                     niche=nk, niche_t=.05, glass=(*gl, yf - t / 2), drain=(x0 + .1, yb - .35, x1 - .1, yb - .15), outlet=(88.9 if east else 22.0, round(yb - .25, 2)),   # outlet: the shower drain, piped to its stack in the attic floor zone (services S-AW, S-AE)
                     valve=(x0 + 1.2, yb, A + 3.9), spray=(x0 + 1.9, yb), rain=(xc, yb, A + 7.35, 1.35), bench=(q[0], y0 - 3.75, q[0] + 1.6, y0), vanity=(q[0], 30.0, q[0] + 2.0, 36.0),
                     wc=(q[2] - 2.4, 38.95, q[2], 40.25), room=list(r.rects[0]))
            if east:                                                                                                             # mirror every x
                L = self.L; mb = lambda b: (L - b[3], b[1], b[2], L - b[0], b[4], b[5]); mr = lambda b: (L - b[2], b[1], L - b[0], b[3])
                d["backing"], d["lining"], d["niche"] = [mb(b) for b in d["backing"]], [mb(b) for b in d["lining"]], mb(d["niche"])
                for k in ("shower", "bench", "vanity", "wc", "drain"): d[k] = mr(d[k])
                d["glass"] = (L - d["glass"][1], L - d["glass"][0], d["glass"][2]); d["leaves"] = (L - d["leaves"][1], L - d["leaves"][0])
                for k in ("valve", "spray", "rain"): d[k] = (L - d[k][0], *d[k][1:])
            out.append(d)
        return out

    # ---------- pantry and areaway (owner, 2026-12-20) ----------
    WALKIN_WALL = 5 / 12     # insulated panels of the walk-in boxes: 5 in polyurethane in white-coated steel inside, brushed stainless outside
    AISLE = 4.0              # least clear width of a pantry aisle (owner's brief)

    @cached_property
    def pantry(self):
        """Open walk-in pantry over the old pantry and service-stair bay (owner, 2026-12-20: "redesign the pantry to be more open with a large walk
        in freezer, remove the steps down into the basement here"). Entered from the kitchen by a 4 ft cased opening; its west wall moved 3 1/2 ft into
        the breakfast room south of y 45 and steps back east to x 103 there, so no partition meets W29. Along the east gable (no windows on the main
        floor) stand the walk-in cooler and the walk-in freezer, doors on the 4 ft 4 in aisle; open shelving on the west wall; a granite work counter
        under W31 with its top below the sill, and nothing in front of W31 (owner, 2026-12-20: "the pantry window should have nothing in front of it").
        Plan boxes (x0, y0, x1, y1), feet. The condensing units are water-cooled, in the plant room under the boxes (rockhouse.services)."""
        e, yN = self.L - self.fin, self.D - self.fin
        win = next(o for o in self.openings if o.wall == "N" and o.level == "main" and 103 < o.c < e)                    # W31, sill 3 ft 6 in
        cool = dict(box=[105.0, 25.5, e, 32.0], h=8.5, temp=3.0, door=(30.0, 2.83), name="Walk-in cooler")
        frz = dict(box=[105.0, 32.0, e, 42.5], h=8.5, temp=-23.0, door=(37.25, 3.0), name="Walk-in freezer")
        t = self.WALKIN_WALL
        for q in (cool, frz): b = q["box"]; q["inside"] = [b[0] + t, b[1] + t, b[2] - t, b[3] - t]; q["area"] = (b[2] - b[0] - 2 * t) * (b[3] - b[1] - 2 * t)
        return dict(window=win.id, clear=[win.c - win.w / 2, yN - 4.0, win.c + win.w / 2, yN], sill=win.z0, head=win.z1,
                    shelving={"pantry shelving W": [99.5, 28.4, 100.67, 42.2], "pantry shelving NE": [110.62, 42.7, e, 47.1]},
                    counter=[103.0, 47.29, e, yN], walkins={"walk-in cooler": cool, "walk-in freezer": frz},
                    aisles={"aisle": [100.67, 28.4, 105.0, 42.2], "work aisle": [103.0, 42.5, 110.62, 47.29]},
                    lights=[(102.85, 29.6), (102.85, 37.2), (107.4, 45.9)])

    @cached_property
    def areaway(self):
        """Equipment route and the basement's second way out, with the service stair gone (owner, 2026-12-20). A stone-lined areaway cut in the rock
        against the east gable (no piers on a gable, and its north half is clear of the sleeves, snorkels and buried lines): a 9 x 12 ft landing at the
        basement floor in front of D22, a 6 ft pair of insulated stainless doors straight into the plant room's level floor, and a 4 ft granite stair
        (21 risers of 7 7/16 in, 10 1/2 in treads, a 3 ft landing half way: 12 ft 1 in is the most a flight may rise) rising north to a sill 6 in over grade, so that water on the ground does not run down it (2026-12-22). Its walls are catalogue granite blocks, 24 in thick, in 21 in courses to a cap
        1 ft 6 in over grade, with a brushed-stainless guard to 3 ft 6 in over grade; the rail over the landing lifts out, so a boom truck lowers a heat
        pump, a tank or a DOAS section straight onto the landing. The gable's skin runs down to the landing floor there (skin bars, a flat arch over
        D22, a threshold stone, plinth blocks): pieces.Shell.areaway."""
        d = next(o for o in self.openings if o.id == "D22"); B, g = self.lv["basement"], self.lv["grade"]; x0 = self.L + self.tw
        n = 21; sill = g + .5; rise = (sill - B) / n; run = 10.5 / 12; y0, y1 = d.c - d.w / 2 - 4.5, d.c + d.w / 2 + 4.5; sx = (120.5, 124.5); mid, ext = 9, 3 - run; at = lambda i: y1 + i * run + (ext if i > mid else 0); top = at(n - 1); yt = math.ceil(top + 2.5) + .5     # at least 3 ft at the top; the lining blocks need this multiple
        walls = {"S": dict(box=[x0, y0 - 2, 126.5, y0], stepped=False), "E": dict(box=[sx[1], y0, sx[1] + 2, yt], stepped=True),
                 "N": dict(box=[x0, y1, sx[0], y1 + 2], stepped=False), "W": dict(box=[sx[0] - 2, y1 + 2, sx[0], yt], stepped=True)}
        return dict(door=d.id, landing=[x0, y0, sx[1], y1], z=B, grade=g, stair=dict(rect=[sx[0], y1, sx[1], top], n=n, rise=rise, run=run, z0=B, z1=sill, up="+y", treads=[[at(i), at(i + 1), B + (i + 1) * rise] for i in range(n - 1)]),
                    walls=walls, cap=0.0, rail=g + self.GUARD, outline=[x0, y0 - 2, sx[1] + 2, yt], drain=[x0 + .4, d.c - d.w / 2, x0 + .9, d.c + d.w / 2],
                    lift=[x0 + .5, y0 + .5, sx[0], y1 - .5])

    @property
    def winter_walk(self):
        """Paved walk (x0, y0, x1, y1) from the apron at the mudroom door D02 to the side drive, west of where the roof drops its snow (2026-12-22). landscape/world.py WALK has the same."""
        return [(-22.0, 34.0, -16.0, 104.0), (-16.0, 98.0, 1.0, 104.0)]

    @cached_property
    def relief(self):
        """Flood relief shafts through the basement floor (2026-12-22): 10 in square, from the drained gravel up through the glass and the bedding, each under
        a loose 12 in granite lid on a gasket, flush with the flags. Rising ground water lifts the lids before it can lift the floor, and the basement fills
        evenly. In the rooms with bare flags, against walls, and one in the round tasting room, whose wall stands on the rock. (x, y) of their centres."""
        return [(90.0, 48.6), (109.0, 48.6), (80.0, 1.4), (105.0, 1.4), (3.0, 48.6), (18.0, 48.6), (70.0, 1.4), (72.0, 22.5), (61.1, 14.9)]

    def areaway_step_top(self, y):
        """Walking surface of the areaway at plan y: the landing, each tread, grade past the top."""
        A = self.areaway; s = A["stair"]; y1 = s["rect"][1]
        if y < y1: return A["z"]
        return next((z for a, b, z in s["treads"] if y < b), s["z1"])

    # ---------- fixed items (cabinets, fixtures, furniture) ----------
    @cached_property
    def items(self):
        I = []; L, D = self.L, self.D
        def a(n, lv, *b, m="wood"): I.append(Item(n, lv, *b, m))
        e = L - self.fin; o = self.fin - .7                                 # o: the layout was drawn for a 0.7 ft finish zone on the outer walls
        # kitchen: east run + south run + island. counters 3'-0", tops 2 in granite
        a("base cabinet E1", "main", e - 2, 2.7 + o, e, 10.5, 0, 2.83, m="cabinet"); a("base cabinet E2", "main", e - 2, 15.5, e, 19.4, 0, 2.83, m="cabinet")
        a("base cabinet S", "main", 94, self.fin, e, 2.7 + o, 0, 2.83, m="cabinet")
        a("granite counter E1", "main", e - 2.1, 2.8 + o, e, 10.5, 2.83, 3.0, m="counter"); a("granite counter E2", "main", e - 2.1, 15.5, e, 19.4, 2.83, 3.0, m="counter")
        a("granite counter S", "main", 94, self.fin, e, 2.8 + o, 2.83, 3.0, m="counter")
        a("double-wide gas range", "main", e - 2.3, 10.5, e, 15.5, 0, 3.0, m="steel"); a("range hood", "main", e - 2.33, 10.0, e, 16.0, 6.0, 8.5, m="steel")      # 6 in past the range each side and as deep (2026-12-22)
        a("refrigerator", "main", e - 2.5, 19.5, e, 24.5, 0, 7.5, m="steel")
        a("upper cabinet E1", "main", e - 1.1, 2.7 + o, e, 9.9, 4.6, 8.5, m="cabinet"); a("upper cabinet E2", "main", e - 1.1, 16.1, e, 19.4, 4.6, 8.5, m="cabinet")
        # to the ceiling (owner, 2026-12-22): a second row with lit glass doors, reached by a rolling ladder that hooks on a rail along each run; a closed one over the refrigerator
        a("upper glass cabinet E1", "main", e - 1.1, 2.7 + o, e, 9.9, 8.5, 11.95, m="cabinet"); a("upper glass cabinet E2", "main", e - 1.1, 16.1, e, 19.4, 8.5, 11.95, m="cabinet")
        a("upper cabinet over the refrigerator", "main", e - 2, 19.5, e, 24.5, 7.65, 11.95, m="cabinet")
        # the island stands 4 ft 6 in from the range (owner, 2026-12-22; it was 5 ft 6 in)
        a("island base", "main", 101.2, 6.5, 104.8, 20.5, 0, 2.83, m="cabinet"); a("island granite top", "main", 100, 6.2, 105, 20.8, 2.83, 3.0, m="counter")
        # under the counters: a dishwasher beside each sink, and the pull-out for waste, recycling and compost on the island sink's other side
        a("dishwasher (island)", "main", 102.8, 15.0, 104.8, 17.0, .33, 2.83, m="steel"); a("waste pull-out (island)", "main", 102.8, 9.9, 104.8, 11.7, .33, 2.83, m="cabinet")
        a("dishwasher (main)", "main", 100.25, self.fin, 102.25, 2.7 + o, .33, 2.83, m="steel")
        a("integral granite sink (island)", "main", 102.9, 12.0, 104.5, 14.7, 2.1, 3.0, m="sink")
        a("integral granite sink (main)", "main", 96.9, 1.0 + o, 100.1, 2.5 + o, 2.1, 3.0, m="sink")
        for k in range(5): a(f"stool {k+1}", "main", 98.6, 7.5 + 2.6 * k, 99.9, 8.8 + 2.6 * k, 0, 2.2, m="fabric")
        # pantry (House.pantry): open shelving on the walls, the walk-in cooler and freezer on the east gable, a granite work counter under W31
        P = self.pantry
        for n_, b in P["shelving"].items(): a(n_, "main", *b, 0, 8, m="cabinet")
        a("pantry cabinet N", "main", *P["counter"], 0, 2.83, m="cabinet"); a("pantry granite counter", "main", *P["counter"], 2.83, 3.0, m="counter")
        for n_, q in P["walkins"].items(): a(n_, "main", *q["box"], 0, q["h"], m="walkin")
        a("dining table", "main", 81.5, 7, 86, 18, 2.3, 2.5, m="wood"); a("breakfast table", "main", 85, 28.5, 90, 32.5, 2.3, 2.5, m="wood")
        for k in range(4):
            a(f"chair W{k}", "main", 79.9, 7.8 + 2.6 * k, 81.4, 9.3 + 2.6 * k, 0, 1.5, m="fabric"); a(f"chair E{k}", "main", 86.1, 7.8 + 2.6 * k, 87.6, 9.3 + 2.6 * k, 0, 1.5, m="fabric")
        a("family sofa", "main", 81, 44, 91, 47, 0, 1.4, m="fabric"); a("family rug", "main", 80, 36, 98, 47.5, 0, 0.05, m="rug")
        # great hall
        # great hall: the heater's sunken ring of sofas (rockhouse.heater) replaced the rug, the three sofas and the coffee table (2026-12-19)
        # suites
        for mx, my, name, s in self.SUITES:
            q = lambda *r: self._quad(list(r), mx, my); z = self.lv["second"]
            a(f"bed {s}", "second", *q(5.75, 17.6, 12.25, 24.6), z, z + 2.0, m="linen"); a(f"rug {s}", "second", *q(3, 12, 15, 22.5), z, z + .05, m="rug")
            # tub (low) under the outer window, shower in the inner corner by the cross wall, wc on the cross wall between them, vanity beside the door
            a(f"tub {s}", "second", *q(28.5, 1.2 + o, 34.0, 4.0 + o), z, z + 1.8, m="fixture"); a(f"shower {s}", "second", *q(30.6, 9.6, 35.3, 14.3), z, z + .4, m="fixture")
            a(f"vanity {s}", "second", *q(19.0, 12.3, 25.2, 14.25), z, z + 2.8, m="fixture"); a(f"wc {s}", "second", *q(32.85, 5.85, 35.25, 7.15), z, z + 1.4, m="fixture")
        a("powder wc", "main", 12.5, 27.35, 14.9, 28.65, 0, 1.4, m="fixture"); a("powder vanity", "main", 12.55, 25.25, 14.7, 26.5, 0, 2.8, m="fixture")
        a("library desk", "main", 18.3, 9.0, 21.3, 15.0, 2.3, 2.5, m="wood")   # desk on the den wall
        # study / laundry (owner, 2026-12-20): a calm study first. The laundry is a wall of oak joinery on the south partition, full-height flush doors
        # (pairs of leaves): a tall bay for the hanging rail and the ironing board, the washer and a ventless heat-pump dryer side by side under a folding
        # shelf, a deep basin bay, a supplies bay. Its drain and power come up in the washer and basin bays (rockhouse.services S-L, E-L).
        L_ = dict(z1=8.0, y0=30.0, y1=32.75)
        a("laundry cabinet, hanging and ironing", "main", 12.5, L_["y0"], 15.0, L_["y1"], 0, L_["z1"], m="cabinet"); a("washer dryer", "main", 15.0, L_["y0"], 20.5, L_["y1"], 0, L_["z1"], m="cabinet")
        a("laundry cabinet, deep basin", "main", 20.5, L_["y0"], 23.0, L_["y1"], 0, L_["z1"], m="cabinet"); a("laundry cabinet, supplies", "main", 23.0, L_["y0"], 25.75, L_["y1"], 0, L_["z1"], m="cabinet")
        # the study: a partners' desk with its end on the north wall between W21 and W23 (daylight both sides), a chair each side and one at its end;
        # a wall of books on the cross wall; a reading chair by the west wall
        # the desk is 3 ft wide: the solid stone between the two windows (W21 x 19.5-25.5, W23 x 28.5-34.5), so it stands in front of neither
        a("study desk", "main", 25.52, 42.3, 28.48, D - self.fin, 2.3, 2.5, m="wood"); a("study rug", "main", 23.0, 38.6, 31.6, 48.0, 0, .05, m="rug")
        a("study executive chair", "main", 23.3, 44.1, 25.4, 46.2, 0, 4.25, m="leather")                     # the working side, arms, swivel
        for k, (x, y) in enumerate(((29.5, 45.15), (27.0, 41.3))): a(f"study chair {k + 1}", "main", x - .8, y - .8, x + .8, y + .8, 0, 3.1, m="leather")
        a("study shelves", "main", 34.1, 26.0, 35.3, 40.0, 0, 9, m="cabinet"); a("study reading chair", "main", 12.7, 35.6, 15.0, 37.9, 0, 2.5, m="leather")
        a("library shelves", "main", 34.1, 2, 35.3, 9.5, 0, 9, m="cabinet"); a("library shelves N", "main", 34.1, 14.5, 35.3, 18.75, 0, 9, m="cabinet"); a("den sofa", "main", 4, 10.5, 12, 13.5, 0, 1.4, m="fabric")
        # attic
        A = self.lv["attic"]
        for b in self.attic_baths:                                          # one bath per wing, for its two bedrooms (attic_baths): the shower built in across the north end,
            e = " E" if b["east"] else ""                                   # a double vanity on the bedroom wall clear of the door, the wc opposite, a bench by the shower
            a(f"attic shower{e}", "attic", *b["shower"], A, A + .4, m="fixture"); a(f"attic vanity{e}", "attic", *b["vanity"], A, A + 2.8, m="fixture")
            a(f"attic wc{e}", "attic", *b["wc"], A, A + 1.4, m="fixture"); a(f"attic bath bench{e}", "attic", *b["bench"], A, A + 1.5, m="counter")
        for s, x0 in (("AW", 10.6), ("AE", 94.4)): a(f"bed {s}", "attic", x0, 9.0, x0 + 7.0, 15.5, A, A + 2.0, m="linen")       # headboard on the hallway-end wall
        # rec room: the heater's flue shell stands at (56, 20); the pool table moved south of it (5 ft cue room all round), the sofa to the north wall facing it
        a("pool table", "attic", 52, 9, 60, 13.5, A, A + 2.6, m="wood"); a("rec sofa", "attic", 52, 46.8, 60, 49.79, A, A + 1.4, m="fabric"); a("rec rug", "attic", 50.5, 41, 61.5, 49.5, A, A + .05, m="rug")
        a("office desk", "attic", 76.75, 33.0, 79.75, 39.0, A + 2.3, A + 2.5, m="wood"); a("gym mat", "attic", 20, 3.5, 32, 14.5, A, A + .05, m="rug")
        # theater: screen on west, three tiers
        B = self.lv["basement"]
        a("screen", "basement", self.fin + .1, 4, self.fin + .3, 21.5, B + 2.5, B + 10.5, m="screen")
        for k, (x0, h) in enumerate([(13, 0.0), (19.5, 1.0), (26, 2.0)]):
            if h: a(f"riser {k}", "basement", x0 - 1, 5.2, 31.2, 24.6, B + h - 1, B + h, m="carpet")
            for j in range(5): a(f"recliner {k}{j}", "basement", x0, 6.4 + 3.5 * j, x0 + 3, 9.2 + 3.5 * j, B + h, B + h + 1.5, m="fabric")
        # wine cellar 0W3: the 13 C reserve (laying down, cases); racks floor to ceiling round three walls, glass door to the wine room
        a("wine racks W", "basement", 21.0, 32.0, 22.3, D - self.fin, B, B + 9, m="wine"); a("wine racks N", "basement", 22.3, D - 2.0 - o, 35.3, D - self.fin, B, B + 9, m="wine")
        a("wine racks E", "basement", 34.0, 34.0, 35.3, D - 2.0 - o, B, B + 9, m="wine")
        I += self.basement_fitout()
        I += self.round_room_fitout(I)
        return I

    BAR = dict(back=(71.3, 29.5, 36.5), counter=(66.3, 68.8, 30.0, 35.0), stools=(30.9, 32.5, 34.1))   # (x0, y0, y1) against the east wall; (x0, x1, y0, y1); stool centres

    def basement_fitout(self):
        """The lounge, bar and wine wall, and the lobby's arcade (owner 2026-12-20; H walkway, 2026-12-20). The spirals land in the lounge's north
        corners, stepped onto from the open floor between them. Glass-fronted wine vaults, floor to ceiling in dressed sandstone frames, on the north wall
        between the stairs and on the west cross wall north of the reserve cellar's door (and the lobby's vault south of it), held at 13 C by the ducted
        cellar unit WC-1 (rockhouse.services CELLAR). The bar on the east cross wall, south of the east stair: a monolithic bar of fluted soapstone under
        a honed black granite top with waterfall ends, facing west, three stools; the lit back bar on the wall behind it (backlit onyx between fluted
        soapstone pilasters, black granite shelves, integral soapstone sink, two under-counter refrigerators and an ice maker). Between the stairs a
        seating group on a rug: a leather sofa with its back to the round room's north arch, two club chairs facing it, a soapstone table. The plant
        room's door D14 opens in the south-east corner, past the bar's south end. Clear paths stay open to the round room's arches."""
        I = []; B = self.lv["basement"]; D = self.D; f = self.fin; y1 = D - f; hx0 = self.hall_x[0] + self.fin_x; hx1 = self.hall_x[1] - self.fin_x; top = B + 11.94       # vaults and back bar meet the ceiling
        def a(n, *b, m="wood"): I.append(Item(n, "basement", *b, m))
        # theater lobby: popcorn cart beside the theater door (D12), four arcade cabinets on the south wall, a sofa on the bare stone wall
        a("popcorn machine", hx0 + .15, 6.4, hx0 + 2.35, 8.2, B, B + 5.7, m="popcorn")
        for k in range(4): a(f"arcade cabinet {k + 1}", 43.6 + 2.55 * k, f + .05, 45.9 + 2.55 * k, f + 2.95, B, B + 6.2, m="arcade")
        a("lobby sofa", hx0 + .2, 10.0, hx0 + 3.0, 17.0, B, B + 2.6, m="fabric")
        # wine walls: north (between the stairs, on the front door's axis), west (between the cellar door D21 and the west stair), the lobby's (south of D21)
        a("wine vault N", 51.0, y1 - 2.0, 61.0, y1, B, top, m="wine"); a("wine vault W", hx0, 30.25, hx0 + 1.6, 36.5, B, top, m="wine")
        a("wine vault SW", hx0, 18.25, hx0 + 1.6, 25.25, B, top, m="wine")
        # bar: on the east cross wall, facing west
        bx0, by0, by1 = self.BAR["back"]; cx0, cx1, cy0, cy1 = self.BAR["counter"]
        a("back bar", bx0, by0, hx1, by1, B, top, m="cabinet")
        a("under-counter refrigerator 1", bx0, 29.55, hx1 - .1, 31.45, B, B + 2.85, m="steel"); a("bar sink, integral soapstone", hx1 - 1.55, 31.6, hx1 - .35, 33.2, B + 2.2, B + 3.0, m="sink")
        a("ice maker", bx0, 33.35, hx1 - .1, 34.65, B, B + 2.85, m="steel"); a("under-counter refrigerator 2", bx0, 34.75, hx1 - .1, 36.45, B, B + 2.85, m="steel")
        a("bar counter", cx0, cy0, cx1, cy1, B, B + 3.5, m="counter")                                         # soapstone body, black granite top and waterfall ends
        for k, y in enumerate(self.BAR["stools"]): a(f"bar stool {k + 1}", cx0 - 1.55, y - .65, cx0 - .25, y + .65, B, B + 2.6, m="leather")
        # the seating group between the stairs, on the front door's axis: 3 ft and more clear to each stair's glass and to the vault
        a("lounge sofa", 53.0, 35.2, 59.0, 38.0, B, B + 2.4, m="leather"); a("lounge chair 1", 53.1, 42.0, 55.3, 44.3, B, B + 2.5, m="fabric"); a("lounge chair 2", 56.7, 42.0, 58.9, 44.3, B, B + 2.5, m="fabric")
        a("soapstone coffee table", 54.5, 39.0, 57.5, 41.0, B, B + 1.25, m="soapstone"); a("lounge rug", 51.6, 35.0, 60.4, 44.6, B, B + .05, m="rug")
        return I

    # ---------- the round room under the heater's pit (owner 2026-12-20: walkway concept D; geometry in rockhouse.heater ROUND) ----------
    # One block, so it merges cleanly with the basement plan beside it: every basement room is trimmed round the round wall (its edges stop inside
    # the stone, its lights laid out as before and kept off the ring), the round tasting room 0H5 is added, the partitions stop in the wall, the
    # storage door moves south off the ring, and the old wine-room tasting plinth gives way to the round table round the hearth pier.
    def round_room(self, R):
        out = []; y_lw = 25.25; yl = 25.25; xk = 42.0   # (H walkway: the lobby already runs to y 25.25 across the west arch) the lobby takes the strip in front of the west arch (it opens off a hall);
        for r in R:                                                                         # the wine room keeps its west 3.3 ft (the SW vault), if it has one
            if r.level != "basement": out.append(r); continue
            q0 = [list(q) for q in r.rects]
            if r.id == "0H1" and y_lw < yl: q0 += [[xk, y_lw, q[2], yl] for q in q0 if abs(q[3] - y_lw) < 1e-6 and q[0] < xk]
            if r.id == "0H4": q0 = [[q[0], q[1], xk, q[3]] if abs(q[1] - y_lw) < 1e-6 and abs(q[3] - yl) < 1e-6 and y_lw < yl and q[0] < xk else q for q in q0]
            q1 = [t for q in q0 for t in HT.ring_rects(q)]
            out.append(Room(r.id, r.name, r.level, q1, r.ceiling, r.finish, lit=None if q1 == q0 else q0))
        out.append(Room("0H5", "Tasting room", "basement", HT.room_rects(), HT.BASIN["slab"][0] - self.lv["basement"], lit=[], clear=round(HT.round_room_area(), 1)))
        return out

    def round_room_partitions(self, W):
        """Basement partitions stop in the middle of the round wall (the scene cuts them to its face)."""
        r = HT.rm(); cx, cy = HT.C; out = []
        for w in W:
            along_x = w.x1 - w.x0 >= w.y1 - w.y0; a, b, m, c, cm = (w.x0, w.x1, (w.y0 + w.y1) / 2, cx, cy) if along_x else (w.y0, w.y1, (w.x0 + w.x1) / 2, cy, cx)
            if w.level != "basement" or abs(m - cm) >= r: out.append(w); continue
            e = math.sqrt(r * r - (m - cm) ** 2)                                  # where its centre line meets the wall's middle circle
            if b <= c - e or a >= c + e: out.append(w); continue
            for u0, u1 in ((a, min(b, c - e)), (max(a, c + e), b)):
                if u1 - u0 > .05: out.append(Partition("basement", round(u0, 4), w.y0, round(u1, 4), w.y1) if along_x else Partition("basement", w.x0, round(u0, 4), w.x1, round(u1, 4)))
        return out

    def round_room_doors(self, d):
        """The storage door 0-sto stood inside the ring: it moves south on the same partition, to the lobby's south bay."""
        return [IntDoor(x.id, x.level, x.axis, x.x, 6.0, x.w, x.h, x.cased) if x.id == "0-sto" and math.dist((x.x, x.y), HT.C) < HT.ROUND["r1"] + 2 else x for x in d]

    def round_room_fitout(self, I):
        """The round table round the hearth pier is heater stone (rockhouse.heater ROUND_TABLE); its nine stools are furniture. The wine room's old
        tasting plinth and stools stood where the wall now is: dropped here if the basement fit-out still has them, and so is any other piece
        standing in the wall or (but a rug) in an arch's 2.5 ft path (rockhouse.heater.arch_zone)."""
        import shapely.geometry as sg
        Wl = HT.ring_plan(self.lv["basement"] + 1.0).buffer(.05); Z = Wl.union(sg.MultiPolygon([sg.Polygon(P) for a in HT.ROUND["arches"] for P in HT.arch_zone(a)]))
        I[:] = [i for i in I if not (i.level == "basement" and (i.name == "tasting table" or i.name.startswith("tasting stool")
                                                               or sg.box(i.x0, i.y0, i.x1, i.y1).intersection(Wl if i.mat == "rug" else Z).area > 1e-6))]
        T = HT.ROUND_TABLE; B = self.lv["basement"]; out = []
        for k, a in enumerate(T["stools"]):
            x, y = HT.C[0] + T["stool_r"] * math.cos(math.radians(a)), HT.C[1] + T["stool_r"] * math.sin(math.radians(a)); s = T["seat"]
            out.append(Item(f"round room stool {k + 1}", "basement", round(x - s, 3), round(y - s, 3), round(x + s, 3), round(y + s, 3), B, B + T["stool_h"], "leather"))
        return out

    # ---------- walls for drawing and 3D ----------
    @cached_property
    def stone_walls(self):
        """(name, material, x0, y0, x1, y1) ring and cross walls in plan."""
        L, D, s, t = self.L, self.D, self.ts, self.tw
        c0, c1 = self.p["plan"]["wing"], self.hall_x[1]
        cw = self.p["plan"]["cross_wall"]
        W = [("S", "sandstone", -s, -s, L + s, 0), ("N", "sandstone", -s, D, L + s, D + s), ("W", "sandstone", -s, 0, 0, D), ("E", "sandstone", L, 0, L + s, D),
             ("CW", "sandstone", c0, 0, c0 + cw, D), ("CE", "sandstone", c1, 0, c1 + cw, D),
             ("Sg", "granite", -t, -t, L + t, -s), ("Ng", "granite", -t, D + s, L + t, D + t), ("Wg", "granite", -t, -s, -s, D + s), ("Eg", "granite", L + s, -s, L + t, D + s)]
        i = self.ins[1]                                                    # the skin zone holds the cellular glass next to the sandstone
        W += [("Si", "insulation", -i, -i, L + i, -s), ("Ni", "insulation", -i, D + s, L + i, D + i), ("Wi", "insulation", -i, -s, -s, D + s), ("Ei", "insulation", L + s, -s, L + i, D + s)]
        return W

    def export(self, path):
        """Write everything Blender needs (Blender's Python has no yaml or shapely)."""
        d = {"p": self.p, "openings": [asdict(o) for o in self.openings], "rooms": [dict(asdict(r), area=r.area) for r in self.rooms],
             "partitions": [asdict(w) for w in self.partitions], "doors": [asdict(x) for x in self.doors], "items": [asdict(i) for i in self.items],
             "stairs": self.stairs, "walls": self.stone_walls, "piers": self.piers, "roof_zones": self.roof_zones, "glass": self.glass,
             "frames": self.frames, "cross_lines": self.cross_lines, "hall_x": self.hall_x, "ridge": self.ridge, "roof_dz": self.roof_dz,
             "rib": [(y, self.rib_intrados(y), self.z_plank(y)) for y in [i * self.D / 48 for i in range(49)]], "heater": HT.info(), "attic_baths": self.attic_baths,
             "pantry": self.pantry, "areaway": self.areaway}
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text(json.dumps(d, indent=1))
        return d


if __name__ == "__main__":
    h = House()
    print("ridge", round(h.ridge, 2))
    for side_y in (-10.5, -12.5, -15.5, -17.5): print("soffit z at", side_y, round(h.z_plank(side_y), 2))
    for r in h.rooms: print(r.id, r.name, round(r.area, 1))
