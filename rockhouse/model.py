"""Single source of truth for geometry. Everything else (calcs, sheets, Blender) reads this."""
from __future__ import annotations
import json, math
from dataclasses import dataclass, field, asdict
from functools import cached_property
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent.parent
FT = 0.3048


@dataclass
class Opening:
    id: str; kind: str; wall: str; level: str
    c: float; w: float; z0: float; z1: float       # centre along wall, width, sill, head
    note: str = ""
    @property
    def h(self): return self.z1 - self.z0


@dataclass
class Room:
    id: str; name: str; level: str; rects: list; ceiling: float; finish: str = "finished"
    @property
    def area(self): return sum((r[2] - r[0]) * (r[3] - r[1]) for r in self.rects)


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


class House:
    def __init__(self, path=ROOT / "params.yaml"):
        self.p = yaml.safe_load(Path(path).read_text())
        p = self.p
        self.L, self.D = p["plan"]["length"], p["plan"]["depth"]
        self.ts, self.tg = p["wall"]["sandstone"], p["wall"]["granite"]
        self.tw = self.ts + self.tg
        self.fin = p["wall"]["finish"]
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
        r = self.p["roof"]; return (r["plank_in"] + r["cavity_in"] + r["granite_in"]) / 12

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

    LEG = 33.5 / 12                                                     # depth of the roof edge, granite face to leg tip

    def eave_low(self, ye): return self.edge(ye, self.LEG, 0)[1]         # lowest point of the granite eave

    @property
    def ridge_top(self): return self.ridge + 11.25 / 12 / math.cos(self.pitch)   # top of the ridge saddle

    def wet_height(self, zone, v):
        """Highest point (z, ft) that rain blown at v m/s reaches on the south glass. A ray must clear both the nose and the granite leg."""
        ye = self.roof_zones[zone][2]; n = (self.p["roof"]["granite_in"] + 1 + self.p["roof"]["plank_in"] + .5) / 12; zt = self.z_top(ye)
        yg = self.glass["y"] if zone == 1 else 0
        return min(zt + (ye - yg) / (v / 6.5), zt - n * math.cos(self.pitch) + (ye - yg + n * math.sin(self.pitch)) / (v / 6.5))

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

    @cached_property
    def piers(self):
        """(grid, side, x0, x1, y_inner, y_outer) granite piers outside the ring wall."""
        out = []
        pw, ew = self.p["pier"]["width"], self.p["pier"]["end_width"]
        for side in "SN":
            for g in self.grid:
                if g == 0: x0, x1 = -self.tw, -self.tw + ew
                elif g == self.L: x0, x1 = self.L + self.tw - ew, self.L + self.tw
                elif g in self.cross_lines: x0, x1 = g - ew / 2, g + ew / 2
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
        s = -self.tw - self.p["pier"]["depth"] - o
        sh = -self.tw - self.p["pier"]["hall_depth"] - o
        n = self.D + self.tw + self.p["pier"]["depth"] + o
        ew = self.p["pier"]["end_width"] / 2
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
        o = []
        bays = [(4.5, 6), (13.5, 6), (22.5, 6), (31.5, 6)]
        east = [(self.L - c, w) for c, w in reversed(bays)]
        hall = [(44, 9), (56, 9), (68, 9)]
        kitchen = (98.5, 107.5)
        n = 0
        for side in "SN":
            for c, w in bays + east:
                main_sill = 3.5 if (side == "S" and c in kitchen) or (side == "N" and c == 107.5) else 1.0
                n += 1
                if side == "N" and c == 4.5:
                    o.append(Opening("D02", "door", side, "main", c, 6, 0, 10, "Mudroom door with sidelight"))
                else:
                    o.append(Opening(f"W{n:02d}", "window", side, "main", c, w, main_sill, 10))
                n += 1
                o.append(Opening(f"W{n:02d}", "window", side, "second", c, w, 15, 24))
        for i, (c, w) in enumerate(hall):
            o.append(Opening(f"W5{i+1}", "bigwindow", "S", "main", c, w, 0.5, 22.5, "Bay of two-storey window"))
            o.append(Opening(f"W6{i+1}", "window", "N", "second", c, w, 15, 24, "Balcony hallway window"))
            if c == 56: o.append(Opening("D01", "door", "N", "main", c, w, 0, 10, "Front entry, pair with sidelights"))
            else: o.append(Opening(f"W7{i+1}", "window", "N", "main", c, w, 1, 10))
        o += [Opening("D10", "xdoor", "CW", "main", 33.0, 3, 0, 7.5), Opening("D11", "xdoor", "CW", "second", 33.0, 3, 14, 21.5),
              Opening("D12", "xdoor", "CW", "basement", 3.0, 3.5, -14, -6.5, "Theater"),
              Opening("D13", "xdoor", "CE", "second", 33.0, 3, 14, 21.5), Opening("D14", "xdoor", "CE", "basement", 33.0, 3, -14, -6.5),
              Opening("A01", "arch", "CE", "main", 13.0, 20, 0, 11.5, "Open-concept arch, hall to kitchen")]
        return o

    glass = {"x0": 39.5, "x1": 72.5, "z0": 0.5, "z1": 22.5, "y": -0.22}     # big window: three panels, each let into the stone piers either side, at the inner face of the sandstone

    @property
    def glass_bays(self): return [(o.c - o.w / 2, o.c + o.w / 2) for o in self.openings if o.kind == "bigwindow"]

    # ---------- rooms ----------
    @cached_property
    def rooms(self):
        f, L = self.fin, self.L
        c = self.lv["ceiling"]
        hx0, hx1 = self.hall_x[0] + f, self.hall_x[1] - f
        yS, yN = f, self.D - f
        R = []
        # second floor wings, west then mirrored east
        def mir(r, m): return [L - r[2], r[1], L - r[0], r[3]] if m else r
        for m, s, (na, nb) in ((False, "W", ("Primary bedroom", "Bedroom 2")), (True, "E", ("Bedroom 4", "Bedroom 3"))):
            R += [Room(f"2{s}1", na, "second", [mir([f, yS, 17.75, 24.6], m)], c),
                  Room(f"2{s}2", nb, "second", [mir([18.25, yS, 35.3, 24.6], m)], c),
                  Room(f"2{s}3", "Ensuite", "second", [mir([f, 25.1, 8.0, yN], m)], c),
                  Room(f"2{s}4", "Walk-in", "second", [mir([8.5, 25.1, 12.75, 30.4], m)], c),
                  Room(f"2{s}5", "Vestibule", "second", [mir([13.25, 25.1, 17.75, 30.9], m), mir([8.5, 30.9, 17.75, yN], m)], c),
                  Room(f"2{s}6", "Ensuite", "second", [mir([18.25, 25.1, 26.1, 30.4], m)], c),
                  Room(f"2{s}7", "Closet", "second", [mir([26.6, 25.1, 30.8, 30.4], m)], c),
                  Room(f"2{s}8", "Vestibule", "second", [mir([31.3, 25.1, 35.3, 30.9], m)], c),
                  Room(f"2{s}9", "Corridor", "second", [mir([18.25, 30.9, 36, yN], m)], c)]
        R.append(Room("2H1", "Balcony hallway", "second", [[42.9, 26, hx1, 31], [hx0, 31, hx1, yN]], c))
        # main
        R += [Room("1H1", "Great hall", "main", [[42.9, yS, hx1, 26], [hx0, yS, 42.9, 6]], self.lv["hall_ceiling"]),
              Room("1H2", "Entry", "main", [[42.9, 26, hx1, yN], [hx0, 31, 42.9, yN]], c),
              Room("1E1", "Kitchen", "main", [[94, yS, L - f, 25.0]], c),
              Room("1E2", "Dining", "main", [[76.7, yS, 94, 25.0]], c),
              Room("1E3", "Breakfast room", "main", [[76.7, 25.0, 102.5, yN]], c),
              Room("1E4", "Pantry", "main", [[103, 25.5, L - f, yN]], c),
              Room("1W1", "Library / office", "main", [[18.25, yS, 35.3, 24.6]], c),
              Room("1W2", "Den", "main", [[f, yS, 17.75, 24.6]], c),
              Room("1W3", "Mudroom", "main", [[f, 25.1, 8.75, yN]], c),
              Room("1W4", "Storage", "main", [[9.25, 25.1, 14.0, 30.4]], c),
              Room("1W5", "Powder", "main", [[21.5, 25.1, 27.0, 30.4]], c),
              Room("1W6", "Laundry", "main", [[27.5, 25.1, 35.3, 30.4]], c),
              Room("1W7", "Corridor", "main", [[9.25, 30.9, 36, yN], [14.5, 25.1, 21.0, 30.9]], c)]
        # basement
        R += [Room("0W1", "Movie theater", "basement", [[f, yS, 35.3, 24.6]], c),
              Room("0W2", "AV / storage", "basement", [[f, 25.1, 35.3, yN]], c, "unfinished"),
              Room("0H1", "Theater lobby", "basement", [[42.9, yS, 55.75, yN], [hx0, yS, 42.9, 6], [hx0, 31, 42.9, yN]], c),
              Room("0H2", "Unfinished basement", "basement", [[56.25, 0, 74, 36]], c, "unfinished"),
              Room("0E1", "Mechanical / unfinished", "basement", [[76, 0, L, 36]], c, "unfinished")]
        return R

    @cached_property
    def partitions(self):
        f, L, y1 = self.fin, self.L, self.D - self.fin
        W = []
        def add(level, *r, mirror=False):
            W.append(Partition(level, *r))
            if mirror: W.append(Partition(level, L - r[2], r[1], L - r[0], r[3]))
        for r in [(f, 24.6, 35.3, 25.1), (17.75, f, 18.25, 24.6), (17.75, 25.1, 18.25, y1), (8.0, 25.1, 8.5, y1), (12.75, 25.1, 13.25, 30.4),
                  (8.5, 30.4, 13.25, 30.9), (18.25, 30.4, 31.3, 30.9), (26.1, 25.1, 26.6, 30.4), (30.8, 25.1, 31.3, 30.4)]:
            add("second", *r, mirror=True)
        for r in [(f, 24.6, 35.3, 25.1), (17.75, f, 18.25, 24.6), (8.75, 25.1, 9.25, y1), (14.0, 25.1, 14.5, 30.4), (21.0, 25.1, 21.5, 30.4),
                  (27.0, 25.1, 27.5, 30.4), (9.25, 30.4, 14.5, 30.9), (21.0, 30.4, 35.3, 30.9),
                  (102.5, 25.0, 103.0, y1), (103.0, 25.0, L - f, 25.5)]:
            add("main", *r)
        for r in [(f, 24.6, 35.3, 25.1), (55.75, f, 56.25, y1)]:
            add("basement", *r)
        return W

    @cached_property
    def doors(self):
        L = self.L; d = []
        def add(i, lv, ax, x, y, w=2.83, h=7.0, mirror=False, cased=False):
            d.append(IntDoor(i, lv, ax, x, y, w, h, cased))
            if mirror: d.append(IntDoor(i.replace("W", "E"), lv, ax, L - x, y, w, h, cased))
        add("2W-a", "second", "y", 18.0, 33.1, mirror=True); add("2W-b", "second", "x", 15.5, 24.85, 3.0, mirror=True)
        add("2W-c", "second", "y", 8.25, 33.1, 2.67, mirror=True); add("2W-d", "second", "y", 13.0, 27.7, 2.67, mirror=True)
        add("2W-e", "second", "x", 33.3, 24.85, mirror=True); add("2W-f", "second", "y", 31.05, 27.7, 2.67, mirror=True)
        add("2W-g", "second", "x", 21.0, 24.85, 2.67, mirror=True)
        add("1W-a", "main", "x", 19.7, 24.85, 2.67); add("1W-b", "main", "x", 16.2, 24.85, 2.67); add("1W-c", "main", "y", 9.0, 33.1)
        add("1W-d", "main", "x", 11.6, 30.65, 2.67); add("1W-e", "main", "x", 24.2, 30.65, 2.67); add("1W-f", "main", "x", 31.4, 30.65)
        add("1E-a", "main", "x", 105.0, 25.25, 3.0)
        add("0W-a", "basement", "x", 33.0, 24.85); add("0H-a", "basement", "y", 56.0, 33.0, 3.0)
        return d

    # ---------- stair ----------
    @cached_property
    def stair(self):
        n = 24; rise = (self.lv["second"] - self.lv["main"]) / n; run = 11 / 12
        x0, x1 = self.hall_x[0] + self.fin, self.hall_x[0] + self.fin + 4.0
        y0 = 6.0; landing = 25 - (n - 2) * run
        steps = []; y = y0
        for i in range(1, n):                       # tread i top at i*rise
            depth = landing if i == n // 2 else run
            steps.append((y, y + depth, i * rise)); y += depth
        return {"n": n, "rise": rise, "run": run, "x0": x0, "x1": x1, "y0": y0, "y1": y, "landing": landing, "steps": steps,
                "guard": 3.5}

    # ---------- fixed items (cabinets, fixtures, furniture) ----------
    @cached_property
    def items(self):
        I = []; L = self.L
        def a(n, lv, *b, m="wood"): I.append(Item(n, lv, *b, m))
        e = L - self.fin
        # kitchen: east run + south run + island. counters 3'-0", tops 2 in granite
        a("base cabinet E1", "main", e - 2, 2.7, e, 10.5, 0, 2.83, m="cabinet"); a("base cabinet E2", "main", e - 2, 15.5, e, 19.4, 0, 2.83, m="cabinet")
        a("base cabinet S", "main", 93, self.fin, e, 2.7, 0, 2.83, m="cabinet")
        a("granite counter E1", "main", e - 2.1, 2.8, e, 10.5, 2.83, 3.0, m="counter"); a("granite counter E2", "main", e - 2.1, 15.5, e, 19.4, 2.83, 3.0, m="counter")
        a("granite counter S", "main", 93, self.fin, e, 2.8, 2.83, 3.0, m="counter")
        a("double-wide gas range", "main", e - 2.3, 10.5, e, 15.5, 0, 3.0, m="steel"); a("range hood", "main", e - 2, 10.5, e, 15.5, 6.0, 8.5, m="steel")
        a("refrigerator", "main", e - 2.5, 19.5, e, 24.5, 0, 7.5, m="steel")
        a("upper cabinet E1", "main", e - 1.1, 2.7, e, 10.3, 4.6, 8.5, m="cabinet"); a("upper cabinet E2", "main", e - 1.1, 15.7, e, 19.4, 4.6, 8.5, m="cabinet")
        a("island base", "main", 100.2, 6.5, 103.8, 20.5, 0, 2.83, m="cabinet"); a("island granite top", "main", 99, 6.2, 104, 20.8, 2.83, 3.0, m="counter")
        a("integral granite sink (island)", "main", 101.9, 12.0, 103.5, 14.7, 2.1, 3.0, m="sink")
        a("integral granite sink (main)", "main", 96.9, 1.0, 100.1, 2.5, 2.1, 3.0, m="sink")
        for k in range(5): a(f"stool {k+1}", "main", 97.6, 7.5 + 2.6 * k, 98.9, 8.8 + 2.6 * k, 0, 2.2, m="fabric")
        for k, (y0, y1) in enumerate([(26.2, 28.0)]): a("pantry shelving S", "main", 107.5, 25.5, e, 26.9, 0, 8, m="cabinet")
        a("pantry shelving E", "main", e - 1.4, 26.9, e, 35.3, 0, 8, m="cabinet"); a("pantry shelving W", "main", 103, 28.9, 104.2, 35.3, 0, 8, m="cabinet")
        a("dining table", "main", 81.5, 7, 86, 18, 2.3, 2.5, m="wood"); a("breakfast table", "main", 85, 28.5, 90, 32.5, 2.3, 2.5, m="wood")
        for k in range(4):
            a(f"chair W{k}", "main", 79.9, 7.8 + 2.6 * k, 81.4, 9.3 + 2.6 * k, 0, 1.5, m="fabric"); a(f"chair E{k}", "main", 86.1, 7.8 + 2.6 * k, 87.6, 9.3 + 2.6 * k, 0, 1.5, m="fabric")
        # great hall
        a("rug", "main", 49, 5, 67, 20, 0, 0.05, m="rug"); a("sofa N", "main", 53, 17, 63, 20, 0, 1.4, m="fabric"); a("sofa W", "main", 48.5, 7.5, 51.5, 15.5, 0, 1.4, m="fabric")
        a("sofa E", "main", 64.5, 7.5, 67.5, 15.5, 0, 1.4, m="fabric"); a("coffee table", "main", 55, 10, 61, 13.5, 0.9, 1.3, m="counter")
        # bedrooms
        for m, s in ((0, "W"), (1, "E")):
            for nm, x0, x1 in (("A", 0.9, 7.9), ("B", 28.1, 35.1)):
                q = (x0, x1) if not m else (L - x1, L - x0)
                a(f"bed {s}{nm}", "second", q[0], 9.5, q[1], 16.0, 14, 16.0, m="linen")
            a(f"rug {s}", "second", *((3, 7.5, 13, 18) if not m else (L - 13, 7.5, L - 3, 18)), 14, 14.05, m="rug")
            # fixtures
            def f_(n, x0, y0, x1, y1, z): q = (x0, x1) if not m else (L - x1, L - x0); a(f"{n} {s}", "second", q[0], y0, q[1], y1, 14, 14 + z, m="fixture")
            f_("tub A", 0.8, 25.2, 3.3, 30.5, 1.8); f_("vanity A", 3.9, 25.2, 7.9, 27.0, 2.8); f_("wc A", 0.8, 31.8, 3.0, 33.2, 1.4)
            f_("tub B", 18.35, 25.2, 20.85, 30.3, 1.8) if False else f_("shower B", 22.9, 25.2, 26.0, 28.4, 0.4)
            f_("vanity B", 18.35, 28.5, 22.4, 30.3, 2.8); f_("wc B", 23.7, 28.8, 26.0, 30.2, 1.4)
        a("powder wc", "main", 21.7, 25.3, 23.1, 27.3, 0, 1.4, m="fixture"); a("powder vanity", "main", 24, 25.2, 26.9, 26.9, 0, 2.8, m="fixture")
        a("washer dryer", "main", 27.7, 25.2, 33.5, 27.7, 0, 3.2, m="steel"); a("library desk", "main", 24, 9, 30, 12, 2.3, 2.5, m="wood")
        a("library shelves", "main", 34.1, 2, 35.3, 23, 0, 9, m="cabinet"); a("den sofa", "main", 4, 14, 12, 17, 0, 1.4, m="fabric")
        # theater: screen on west, three tiers
        B = self.lv["basement"]
        a("screen", "basement", 0.8, 4, 1.0, 21.5, B + 2.5, B + 10.5, m="screen")
        for k, (x0, h) in enumerate([(13, 0.0), (19.5, 1.0), (26, 2.0)]):
            if h: a(f"riser {k}", "basement", x0 - 1, 5.2, 31.2, 24.6, B + h - 1, B + h, m="carpet")
            for j in range(5): a(f"recliner {k}{j}", "basement", x0, 6.4 + 3.5 * j, x0 + 3, 9.2 + 3.5 * j, B + h, B + h + 1.5, m="leather")
        a("lobby bar", "basement", 50, 12, 52.5, 24, B, B + 3.5, m="cabinet")
        return I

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
        return W

    def export(self, path):
        """Write everything Blender needs (Blender's Python has no yaml or shapely)."""
        d = {"p": self.p, "openings": [asdict(o) for o in self.openings], "rooms": [dict(asdict(r), area=r.area) for r in self.rooms],
             "partitions": [asdict(w) for w in self.partitions], "doors": [asdict(x) for x in self.doors], "items": [asdict(i) for i in self.items],
             "stair": self.stair, "walls": self.stone_walls, "piers": self.piers, "roof_zones": self.roof_zones, "glass": self.glass,
             "frames": self.frames, "cross_lines": self.cross_lines, "hall_x": self.hall_x, "ridge": self.ridge, "roof_dz": self.roof_dz,
             "rib": [(y, self.rib_intrados(y), self.z_plank(y)) for y in [i * self.D / 48 for i in range(49)]]}
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text(json.dumps(d, indent=1))
        return d


if __name__ == "__main__":
    h = House()
    print("ridge", round(h.ridge, 2), "stair ends y", h.stair["y1"], "landing", h.stair["landing"])
    for side_y in (-10.5, -12.5, -15.5, -17.5): print("soffit z at", side_y, round(h.z_plank(side_y), 2))
    for r in h.rooms: print(r.id, r.name, round(r.area, 1))
