"""v3 house: what each rule costs if it is kept, one at a time (they do not add up), and how much room is left where it is broken. By hand and by quant.py; the shaking tests are in shake.py and checks.py.
python concepts/v3_house/rules.py"""
import math, sys
import numpy as np
from blocks import BEST, F, G, GAM, House, M_
from quant import F2, F3, Quant
V2 = dict(floor=16768, skin_m2=2036, joints=8282 + 1578 + 1171, sandstone=2833 + 3373, works=3296, steel=770, skin=14332 + 5838, lime=332, basement=182 + 358)      # v2's bill, middle, thousands of dollars before markups: `joints` its positioned faces and through passes


def slab(L, t, w, slope, snow=0., worn=0., mor=10.3):
    """Bending of one roof slab, MPa: L clear span, t thickness, w width in ft. Across its thickness and, as it lies on a slope, along its width too; both meet at one corner. Its seat is half a wall deep, the push at a third of that."""
    s = (L + 2 * M_ / 6) * F; t0 = (t - worn) * F; b = w * F; c, n = math.cos(slope), math.sin(slope); q = GAM["granite"] * t0 + snow * c; return q * c * s * s / 8 / (t0 * t0 / 6) / 1e3 + q * n * b * s * s / 8 / (t0 * b * b / 6) / 1e3


def feet(h, snow=0., floors=0.):
    """Weight on the rock under each wall, kN and kPa: every slab half to each wall it lies on."""
    W = {f"W{i}": 0. for i in range(h.N)}; W |= {"S": 0., "N": 0.}
    for p in h.S:
        k = p["m"].volume() * F3 * GAM[p["mat"]]; b = np.array(p["m"].bounding_box())
        if p["kind"] in ("slab", "ridge"):
            j = int(p["part"][1:]); k += snow * (b[3] - b[0]) * F * (h.r if p["kind"] == "slab" else 0) * F
            for i in (j, j + 1): W[f"W{i}"] += k / 2
        else: W[p["part"]] += k
    for i in range(h.N):
        for bay in (i - 1, i):
            if 0 <= bay < len(h.bays): W[f"W{i}"] += 2 * floors * (h.X[bay + 1] - h.X[bay]) / 2 * h.D * F2
    A = {k: (h.D if k[0] == "W" else sum(h.bays) * M_ / 1) * h.tw * F2 for k in W}; return {k: (round(W[k]), round(W[k] / A[k])) for k in W}


if __name__ == "__main__":
    h = House(); q = Quant(h); r = q.price(); base = r["total"]; mk = r["total"] / r["direct"]; env = (q.wall + q.roof) * F2; g = r["groups"]; say = lambda n, d: print(f"  {n:78s} {d * mk / 1e6:+6.2f}M")
    print(f"as proposed ${base / 1e6:.2f}M; markups x{mk:.4f}; outside {env:.0f} m2 (v2 {V2['skin_m2']})\nif one rule were kept:")
    rej = g["stone: skin (grey_granite_reclaimed)"]; vol = sum(p["count"] * p["ft3"] for p in q.P if p["kind"] == "granite_wall" and p["reject"]); unit = (sum(rej.values()) - rej.get("programs and jigs", 0)) / vol; print(f"  a cubic foot more of wall granite ${unit:.0f}, {vol:.0f} ft3 now")
    slabs = sum(p["count"] * p["ft2"] for p in q.P if p["name"] == "slab") / 2
    pr = g["stone: skin (grey_granite)"]; up = (pr["raw block"] + pr["freight"] + pr["setting"]) / sum(p["count"] * p["ft3"] for p in q.P if p["kind"].startswith("granite") and not p["reject"]); print(f"  a cubic foot more of slab granite ${up:.0f}")
    for mm in (87, 250): d = mm / 304.8; say(f"stone to lose {mm} mm to the weather everywhere (walls and slabs thicker)", d * (q.wall * unit + q.roof * (4 / (4 - .75)) * up))
    say("joints that keep rain out by themselves, cut to 1/16 in (v2's price a m2)", V2["joints"] * 1e3 / V2["skin_m2"] * env)
    say("the whole of v2's shell a m2 of outside, in place of v3's", (V2["skin"] + V2["sandstone"] + V2["works"] + V2["steel"] + V2["lime"]) * 1e3 / V2["skin_m2"] * env - r["shell"])
    say("a second stone wall behind the outer one, 360 mm of sandstone", q.wall * M_ * sum(g["stone: backing (quartz_sandstone_reclaimed)"].values()) / sum(p["count"] * p["ft3"] for p in q.P if p["kind"] == "sandstone_wall"))
    say("roof on stone arches with piers (v2's sandstone and centring a ft2 of floor)", (V2["sandstone"] + V2["works"]) * 1e3 / V2["floor"] * q.fin - sum(g["stone: backing (quartz_sandstone_reclaimed)"].values()) - sum(g["stone: temporary works"].values()))
    say("steel floors, basement floor and its pit in rock (v2's, a ft2 of floor)", (V2["steel"] + V2["basement"]) * 1e3 / V2["floor"] * q.fin - g["floors"]["timber floors, upper"])
    for n, k, d in (("outer walls sawn smooth", dict(sawn=True), {}), ("battery for the whole house for three days", dict(days=3), {}), ("all rules of the plant, battery for the essentials: without sprinklers", dict(sprinklers=False), {}), ("without the tests for the exemption", dict(proof=False), {}), ("hall and all other slabs 0.90 ft thick", {}, dict(t=.9)), ("hall and all other slabs 0.85 ft thick", {}, dict(t=.85))): print(f"  {n:78s} {(Quant(House(**d), **k).price()['total'] - base) / 1e6:+6.2f}M")
    print("\nbending of the roof slabs, MPa (granite breaks at 10.3; our own limit for ever 2.06):")
    for n, m in (("hall", 14), ("other bays", 10)):
        L = m * M_
        for t in (.75, .85, .9): print(f"  {n:10s} {t:.2f} ft: own weight {slab(L, t, h.w, h.b):.2f} ({slab(L, t, h.w, h.b) / 10.3:.0%}), worn 30 mm {slab(L, t, h.w, h.b, worn=30 / 304.8):.2f}, worn 87 mm {slab(L, t, h.w, h.b, worn=87 / 304.8):.2f}; with 5.5 kPa of snow {slab(L, t, h.w, h.b, 5.5):.2f}, worn 30 {slab(L, t, h.w, h.b, 5.5, 30 / 304.8):.2f}, worn 87 {slab(L, t, h.w, h.b, 5.5, 87 / 304.8):.2f}")
    print("\nweight on the rock, kN and kPa (the code presumes 1,000 kPa for sound rock):"); print("  at rest", feet(h)); print("  with 5.5 kPa snow and 2.5 kPa on the floors", feet(h, 5.5, 2.5))
    print("\nwind that lifts a slab off its seats by itself, km/h (weight across the slope against suction of 1.5 times the wind's pressure, room behind open to the wind):"); w = GAM["granite"] * h.t * F * math.cos(h.b); print(f"  new {math.sqrt(w * 1e3 / 1.5 / .613) * 3.6:.0f}, worn 87 mm {math.sqrt(GAM['granite'] * (h.t * F - .087) * math.cos(h.b) * 1e3 / 1.5 / .613) * 3.6:.0f}; at a suction of 2: {math.sqrt(w * 1e3 / 2 / .613) * 3.6:.0f}")
