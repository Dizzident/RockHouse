"""v3 study: is it a cave? Daylight and echo, room by room. `python concepts/v3/comfort.py`
Daylight: rays from points 2.8 ft over the floor out through the drawn glass (export.end_wall), past the porch, to an overcast sky (CIE), trees on the skyline; what the walls give back by the split-flux formula of the British Building Research Establishment.
Echo: Eyring's formula from the areas of stone, glass, plaster, rugs, books and seats."""
import math, sys
from pathlib import Path
import numpy as np, shapely
from shapely.geometry import box
sys.path.insert(0, str(Path(__file__).parent))
from blocks import House
from export import arch, end_wall
from plan import BEST, Plan
from row import Section
F = .3048; TAU, CLEAN = .62, .92                             # triple glass with a laminated outer pane; dirt


def daylight(p, h, names, n=40000, seed=1):
    s = h.s; rng = np.random.default_rng(seed); out = {}; G = {(i, sd): end_wall(s, i, sd)[1] for i in range(3) for sd in "SN"}; A = {i: arch(s, i, 0.) for i in range(3)}
    for nm in names:
        r = p.rooms[nm]; x0, y0, x1, y1 = r["box"]; i = min(range(3), key=lambda k: abs((x0 + x1) / 2 - s.xc[k])); sd = "S" if y0 < 1 else "N"; g, a = G[i, sd], A[i]; z0 = r["z"] + 2.8; X = np.linspace(x0 + 1.6, x1 - 1.6, 7); Y = np.linspace(y0 + 1.6, y1 - 1.6, 7); D = np.zeros((7, 7)); dep = h.south if sd == "S" else h.north
        u = rng.random((n, 2)); sn = np.sqrt(u[:, 0]); d = np.c_[sn * np.cos(2 * np.pi * u[:, 1]), sn * np.sin(2 * np.pi * u[:, 1]), np.sqrt(1 - u[:, 0])]; d = d[d[:, 1] < -1e-3] if sd == "S" else d[d[:, 1] > 1e-3]; el = np.arcsin(d[:, 2]); hor = math.radians(3 if sd == "S" else 18); L = np.where(el > hor, (1 + 2 * np.sin(el)) / 3, .1); gw = g if nm != "Bedroom W1" else g      # trees: across the lake, and 100 ft behind the house
        wall = box(x0, r["z"], x1, 40) if nm not in ("Great room", "Library loft", "Foyer", "Gallery") else box(-99, 0, 99, 99)
        for j, x in enumerate(X):
            for k, y in enumerate(Y):
                q = lambda yy: (lambda t: shapely.points(np.c_[x + t * d[:, 0], z0 + t * d[:, 2]]))(np.abs(yy - y) / np.abs(d[:, 1])); yg, ye = (-.26, -h.brk - dep) if sd == "S" else (h.L + .26, h.L + h.brk + dep); ok = shapely.contains(g.intersection(wall), q(yg)) & shapely.contains(a, q(ye)); D[j, k] = (L * ok).sum() / n / (7 / 9)
        gl = g.intersection(wall).area; W, dp = x1 - x0, y1 - y0; ht = a.intersection(wall).area / W; S = 2 * W * dp + 2 * (W + dp) * ht; R = .45; Ri = .42; th = math.degrees(math.atan2(a.bounds[3] - 5, dep)); C = 39 if sd == "S" else 30
        irc = .85 * gl / (S * (1 - R)) * (C * .75 * .35 + 5 * Ri) / 100                 # the porch hides about half of the sky from the glass
        D = (D + irc) * TAU * CLEAN * 100; out[nm] = (D.mean(), D.min(), D.max(), gl, W * dp)
    return out


ALPHA = dict(stone=.04, plaster=.05, glass=.05, oak=.10, floor=.02, rug=.35, books=.35, people=0, felt=.75)      # shares of the sound taken up, 500 to 1000 Hz


def echo(V, S, seats, felt=0.):
    """Reverberation time, s. V ft3; S: ft2 by material; seats: m2 of absorption by furniture and people."""
    v = V * F ** 3; a = sum(ALPHA[k] * q * F * F for k, q in S.items()) + seats + felt * ALPHA["felt"]; st = sum(S.values()) * F * F; am = a / st; return .161 * v / (-st * math.log(1 - am) + .003 * v), a


if __name__ == "__main__":
    s = Section(**BEST); h = House(s); p = Plan(s, h.L); print("daylight factor, % of the light outdoors under an overcast sky (over 2% a room feels daylit, over 5% bright; Ontario homes often 1-2%)")
    for nm, (m, lo, hi, g, f) in daylight(p, h, ["Great room", "Kitchen and dining", "Primary bedroom", "Bedroom W1", "Bedroom W2", "Office"]).items(): print(f"   {nm:20s} mean {m:4.1f}  darkest corner {lo:4.1f}  by the glass {hi:4.1f}   glass {g:4.0f} ft2 = {g / f * 100:.0f}% of the floor")
    A1 = arch(s, 1).area; per = 2 * s.th[1] * s.R; L = h.L; m = p.m; lp = p.rooms["Library loft"]["box"]; V = A1 * (p.h1 + 0) + 12.4 * 14 * (L - p.h1) + (lp[2] - lp[0]) * 7.4 * (lp[3] - p.h1)
    S = dict(stone=per * p.h1 + 2 * 9 * p.h1 * .85 + 12.4 * 20 + 16 * 8, glass=.8 * A1 + 60, plaster=A1 * .6 + 2 * 20 * 10, oak=.2 * A1 + 16 * 15 * 2 + 200, floor=2 * m * p.h1 + 12.4 * 20 - 260 - 60, rug=260 + 60, books=7.4 * 7.4 + 2 * 14.5 * 6.3)
    print(f"echo in the great hall with its gallery, foyer and loft ({V * F ** 3:.0f} m3):"); 
    for n, felt, seat in (("bare", 0, 0), ("furnished", 0, 9), ("furnished, 25 m2 of wool felt or acoustic plaster", 25, 9), ("furnished, 50 m2", 50, 9), ("furnished, 75 m2", 75, 9)): q = dict(S) if n != "bare" else {**S, "rug": 0, "books": 0, "stone": S["stone"] + S["books"], "floor": S["floor"] + S["rug"]}; t, a = echo(V, q, seat, felt); print(f"   {n:52s} {t:.1f} s")
    k = p.rooms["Kitchen and dining"]["box"]; W, d = k[2] - k[0], k[3]; A2 = arch(s, 2).intersection(box(k[0], 0, k[2], 40)).area; S = dict(stone=(s.R * 1.35 + 9) * d, glass=.75 * A2, plaster=A2, oak=10 * 6.6 * 2 + 300, floor=W * d, rug=0, books=0); print(f"echo in the kitchen and dining room ({A2 * d * F ** 3:.0f} m3):"); [print(f"   {n:52s} {echo(A2 * d, S, 5, q)[0]:.1f} s") for n, q in (("furnished", 0), ("with 15 m2 of felt", 15), ("with 25 m2", 25))]
