"""v3 study: the floor plan of the three-vault house, its rules and its take-off. Feet; x east from the middle of the hall, y north from the lake glass (0) to the entrance glass (L).
The wings are counted out to where there is 6 ft 8 in of height; the lower strip beyond, down to the floor, holds wardrobes, ducts and tanks and is not counted.
`python concepts/v3/plan.py [L]` prints the rooms and the rule checks."""
import math, sys
from collections import Counter
from shapely.geometry import LineString, Point, box
from shapely.ops import unary_union
from row import Section
BEST = dict(n=(10, 13, 10), R=21., chord=3., t=1.5, T=3.25, hs=9., ta=1.5, haunch=.6, cover=3.8, slope=1 / 12, rock=-7 / 3, gs=23.)
P = .42                                                     # partition, ft


class Plan:
    def __init__(p, s: Section, L=51.75, north=13.3, bath=6.1, hall=5.):
        """north: depth of the north bedrooms. bath: depth of the strip of bathrooms behind them. hall: width of the cross hall."""
        p.s, p.L = s, L; a = s.half[1] + s.T; q = 6.67 - s.zc[2]; c = s.xc[2]; o = c + math.sqrt(s.R ** 2 - q * q); foot = c + math.sqrt(s.R ** 2 - s.zc[2] ** 2); m = s.half[1]; p.a, p.o, p.m, p.c, p.foot = a, o, m, c, foot
        yb = L - north; yv = yb - P - bath; h1 = yv - P; h0 = h1 - hall; p.h0, p.h1, p.yb, p.yv = h0, h1, yb, yv; R = p.rooms = {}; D = p.doors = []; nh = 4.4
        ps = min(17., h0 - P - 11.); kd = min(20., max(18.2, h0 - P - 8.6))                       # depth of the primary bedroom and of the kitchen
        def room(n, x0, y0, x1, y1, use, fin=True, z=0.): R[n] = dict(box=(min(x0, x1), y0, max(x0, x1), y1), use=use, fin=fin, z=z)
        # great hall (middle vault)
        room("Great room", -m, 0, m, h0, "living"); room("Gallery", -m, h0, m, h1, "hall"); f = 6.2; yn = yb + 1.4
        room("Foyer", -f, h1, f, L, "hall"); room("Office", -m, yn, -f - P, L, "office"); room("Powder", -f - P - 4.6, yv, -f - P, yn - P, "wc"); room("Coats", -m, yv, -f - 2 * P - 4.6, yn - P, "store")
        room("Mudroom", f + P, yn, m, L, "mud"); room("Laundry", f + P, yv, m, yn - P, "laundry"); d = s.R ** 2 - (9.2 + 6.67 - s.zc[1]) ** 2; w = math.sqrt(max(0, d)); p.loft = w > 5
        if p.loft: room("Library loft", -w, h0 - 2.5, w, yn - P, "loft", z=9.2)
        # wings: west the primary suite, east the kitchen; north of the hall two bedrooms each
        for sg, W in ((-1, "W"), (1, "E")):
            X = lambda u: sg * u; mid = c + .6
            room(f"Hall {W}", X(a), h0, X(mid + 4.), h1, "hall")
            for nm, x0, x1, b0, b1 in ((f"Bedroom {W}1", a, mid - P / 2, a, mid - P / 2 - P - 4.2), (f"Bedroom {W}2", mid + P / 2, o, mid + P / 2 + 4.2 + P, o)):
                room(nm, X(x0), yb, X(x1), L, "bed"); room(nm + " bath", X(b0), yv, X(b1), yb - P, "bath"); e0, e1 = (b1 + P, x1) if x0 == a else (x0, b0 - P); room(nm + " lobby", X(e0), yv, X(e1), yb, "lobby")
            if W == "W":
                room("Primary bedroom", X(a), 0, X(o), ps, "bed"); room("Hall S W", X(a), ps + P, X(a + nh), h0, "hall"); cx = a + nh + P + 11.2
                room("Primary closet", X(a + nh + P), ps + P, X(cx), h0 - P, "closet"); room("Primary bath", X(cx + P), ps + P, X(o), h0 - P, "bath"); room("Linen", X(mid + 4. + P), h0, X(o), h1, "store")
            else:
                room("Kitchen and dining", X(a), 0, X(o), kd, "kitchen"); room("Hall S E", X(a), kd + P, X(a + nh), h0, "hall"); cx = mid + 4.
                room("Pantry", X(a + nh + P), kd + P, X(cx), h0 - P, "pantry"); room("Plant room", X(cx + P), kd + P, X(o), h1, "plant", fin=False)
        # doors: (from, to, kind). stone: an opening through a bearing wall
        D += [("Outside N", "Foyer", "front"), ("Outside N", "Mudroom", "outer"), ("Foyer", "Gallery", "open"), ("Great room", "Gallery", "open"), ("Gallery", "Hall W", "stone"), ("Gallery", "Hall E", "stone"), ("Great room", "Kitchen and dining", "stone"), ("Great room", "Kitchen and dining", "stone"),
              ("Foyer", "Office", "leaf"), ("Foyer", "Powder", "leaf"), ("Gallery", "Coats", "leaf"), ("Gallery", "Laundry", "leaf"), ("Laundry", "Mudroom", "leaf"), ("Foyer", "Mudroom", "leaf"), ("Hall W", "Hall S W", "open"), ("Hall S W", "Primary bedroom", "leaf"), ("Primary bedroom", "Primary closet", "leaf"), ("Primary bedroom", "Primary bath", "leaf"),
              ("Hall W", "Linen", "leaf"), ("Hall E", "Hall S E", "open"), ("Hall S E", "Kitchen and dining", "open"), ("Kitchen and dining", "Pantry", "leaf"), ("Hall E", "Plant room", "leaf")]
        for W in "WE":
            for k in "12": b = f"Bedroom {W}{k}"; D += [(f"Hall {W}", b + " lobby", "leaf"), (b + " lobby", b, "open"), (b + " lobby", b + " bath", "leaf")]
        if p.loft: D.append(("Foyer", "Library loft", "stair"))

    area = lambda p, n: (lambda b: (b[2] - b[0]) * (b[3] - b[1]))(p.rooms[n]["box"])
    height = lambda p, x: (lambda i: p.s.zc[i] + math.sqrt(max(0, p.s.R ** 2 - (x - p.s.xc[i]) ** 2)))(min(range(3), key=lambda j: abs(x - p.s.xc[j])))
    fin = property(lambda p: sum(p.area(n) for n, r in p.rooms.items() if r["fin"]))
    unfinished = property(lambda p: sum(p.area(n) for n, r in p.rooms.items() if not r["fin"]))
    beds = property(lambda p: sum(r["use"] == "bed" for r in p.rooms.values()))
    baths = property(lambda p: sum({"bath": 1, "wc": .5}.get(r["use"], 0) for r in p.rooms.values()))
    fixtures = property(lambda p: 5 + 3 * (sum(r["use"] == "bath" for r in p.rooms.values()) - 1) + 2 * sum(r["use"] == "wc" for r in p.rooms.values()) + 3 + 1 + 2 + 1 + 2)      # kitchen, pantry, laundry, mudroom sink, hose taps
    count = lambda p, k: Counter(d[2] for d in p.doors)[k]

    AT = {("Hall S W", "Primary bedroom"): (-22.3,), ("Primary bedroom", "Primary closet"): (-27.,), ("Primary bedroom", "Primary bath"): (-39.6,), ("Kitchen and dining", "Pantry"): (26.8,), ("Foyer", "Powder"): (34.2,), ("Gallery", "Coats"): (-14.2,), ("Gallery", "Laundry"): (9.,), ("Laundry", "Mudroom"): (15.,), ("Foyer", "Mudroom"): (42.4,), ("Foyer", "Office"): (48.6,)}      # middles of the doors that are not simply put in the middle of the wall

    def openings(p, stone=None):
        """Every door with its place: (from, to, kind, x, y, axis, width). axis: the way the wall runs. stone: blocks.DOORS."""
        out = []; n = Counter()
        for a, b, k in p.doors:
            if k == "stair": continue
            if "Outside" in a: r = p.rooms[b]["box"]; out.append((a, b, k, (r[0] + r[2]) / 2, p.L, "x", 4. if k == "front" else 3.)); continue
            A, B = box(*p.rooms[a]["box"]), box(*p.rooms[b]["box"])
            if k == "stone":
                w = 0 if p.rooms[b]["box"][0] < 0 else 1; D = sorted(d for d in (stone or {0: [(27., 31.5)], 1: [(27., 31.5), (4.5, 9.), (13.5, 18.)]})[w] if (d[0] > p.h0 - 1) == (a == "Gallery")); y0, y1 = D[n[b]]; n[b] += 1; out.append((a, b, k, (-1 if w == 0 else 1) * (p.m + p.s.T / 2), (y0 + y1) / 2, "y", y1 - y0)); continue
            g = A.buffer(P + .05, join_style=2).intersection(B.buffer(P + .05, join_style=2)); x0, y0, x1, y1 = g.bounds; ax = "x" if x1 - x0 > y1 - y0 else "y"; lo, hi = (max(A.bounds[0], B.bounds[0]), min(A.bounds[2], B.bounds[2])) if ax == "x" else (max(A.bounds[1], B.bounds[1]), min(A.bounds[3], B.bounds[3])); w = hi - lo if k == "open" else 2.9
            c = p.AT.get((a, b), ((lo + hi) / 2,))[0]; c = min(max(c, lo + w / 2 + (.05 if k == "leaf" else 0)), hi - w / 2 - (.05 if k == "leaf" else 0)); out.append((a, b, k, c if ax == "x" else (x0 + x1) / 2, (y0 + y1) / 2 if ax == "x" else c, ax, w))
        return out

    def walls(p):
        """The partitions on plan, without their doors."""
        floor = unary_union([box(-p.m, 0, p.m, p.L), box(-p.o, 0, -p.a, p.L), box(p.a, 0, p.o, p.L)]); return floor.difference(unary_union([box(*r["box"]).buffer(1e-6) for r in p.rooms.values() if r["z"] == 0]))

    def partitions(p):
        """Net area of the partitions up to the vault, ft2 (one side), and their length."""
        s, L = p.s, p.L; floor = unary_union([box(-p.m, 0, p.m, L), box(-p.o, 0, -p.a, L), box(p.a, 0, p.o, L)]); left = floor.difference(unary_union([box(*r["box"]).buffer(1e-6) for r in p.rooms.values() if r["z"] == 0])); A = l = 0.
        for g in getattr(left, "geoms", [left]):
            x0, y0, x1, y1 = g.bounds; n = 200
            for i in range(n):                                                                  # by thin slices, at the height of the vault over each
                x = x0 + (x1 - x0) * (i + .5) / n; c = g.intersection(LineString([(x, y0 - 1), (x, y1 + 1)])).length * (x1 - x0) / n / P; l += c; A += c * p.height(x)
        return A - 21 * (p.count("leaf")) - 30 * p.count("open"), l

    def stone_m2(p):
        """Stone seen from inside: vaults and walls, m2."""
        s = p.s; ring = sum(2 * s.th[i] * s.R for i in range(3)) + 2 * (math.acos(-s.zc[2] / s.R) - s.th[2]) * s.R; return (ring + 4 * s.hs) * p.L * .3048 ** 2

    def check(p):
        """The owner's rules for the plan. Returns what breaks them."""
        bad = []; adj = {}; tch = lambda a, b: box(*p.rooms[a]["box"]).distance(box(*p.rooms[b]["box"]))
        for a, b, k in p.doors: adj.setdefault(a, set()).add(b); adj.setdefault(b, set()).add(a)
        for a, b, k in p.doors:
            if "Outside" in a or k == "stair": continue
            A, B = box(*p.rooms[a]["box"]), box(*p.rooms[b]["box"]); g = A.buffer(p.s.T + .1 if k == "stone" else P + .05, join_style=2).intersection(B); run = max(g.bounds[2] - g.bounds[0], g.bounds[3] - g.bounds[1]) if not g.is_empty else 0
            if run < 2.9: bad.append(f"no wall wide enough for a door between {a} and {b} ({run:.1f} ft)")
        halls = {n for n, r in p.rooms.items() if r["use"] in ("hall", "lobby")} | {"Great room"}
        for n, r in p.rooms.items():
            x0, y0, x1, y1 = r["box"]; w, d = x1 - x0, y1 - y0
            if w < 0 or d < 0: bad.append(f"{n}: negative size")
            need = {"bed": 11.5, "living": 20, "kitchen": 15, "hall": 4.2, "bath": 5.4, "lobby": 3.8, "office": 9, "closet": 7, "mud": 8, "laundry": 6, "pantry": 6, "wc": 4, "plant": 8, "loft": 9}.get(r["use"], 3)
            if min(w, d) < need - 1e-6: bad.append(f"{n}: {w:.1f} x {d:.1f} ft, narrower than {need}")
            if r["use"] in ("bed", "living", "kitchen", "office") and y0 > .01 and y1 < p.L - .01: bad.append(f"{n}: no window")
            if r["use"] in ("bed", "office", "laundry", "mud", "wc", "plant", "loft") and not adj.get(n, set()) & halls: bad.append(f"{n}: not reached from a hall")
        seen, todo = {"Outside N"}, ["Outside N"]                                                # every room can be reached, and only through halls, lobbies or its own suite
        while todo:
            a = todo.pop()
            for b in adj.get(a, ()):
                if b in seen: continue
                seen.add(b); u = p.rooms[b]["use"]
                if u in ("hall", "lobby", "living") or (b == "Primary bedroom") or u == "kitchen": todo.append(b)
        bad += [f"{n}: only reached through another room" for n in p.rooms if n not in seen]
        B = [(n, box(*r["box"])) for n, r in p.rooms.items() if r["z"] == 0]; bad += [f"{a} overlaps {b}" for i, (a, A) in enumerate(B) for b, C in B[i + 1:] if A.intersection(C).area > .01]
        return bad


if __name__ == "__main__":
    s = Section(**BEST); p = Plan(s, float(sys.argv[1]) if len(sys.argv) > 1 else 51.75); A, l = p.partitions()
    for n, r in p.rooms.items(): b = r["box"]; print(f"{n:24s} {b[2] - b[0]:5.1f} x {b[3] - b[1]:5.1f} ft  {p.area(n):6.0f} ft2   x {b[0]:6.1f}..{b[2]:6.1f}  y {b[1]:5.1f}..{b[3]:5.1f}  height {max(p.height(b[0]), p.height(b[2]), p.height((b[0] + b[2]) / 2)):.1f}")
    print(f"finished {p.fin:.0f} ft2, unfinished {p.unfinished:.0f}, {p.beds} bedrooms, {p.baths} baths, {p.fixtures} fixtures; partitions {A:.0f} ft2, {l:.0f} ft; doors {dict(Counter(d[2] for d in p.doors))}; stone seen {p.stone_m2():.0f} m2; low strip starts {p.o:.1f}, floor ends {p.foot:.1f}"); print("rules broken:", p.check() or "none")
