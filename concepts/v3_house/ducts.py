"""v4: do the four openings for the main duct weaken the inner walls? Each is 2 modules by one course (28 x 28 in; the duct needs 24 x 12) in the ground floor's top course, with a lintel over it, clear of the doors under and over it.
The duct makes one bend, in the hall. Prints v3's house and the same with the openings: at rest, then in three made-up earthquakes.
python concepts/v3_house/ducts.py 3.15          (or 7; about 70 s each)"""
import copy, sys
import numpy as np
from blocks import House, model, openings
from shake import rest, shake
AT = {1: 18, 2: 18, 3: 19, 4: 19}                                      # inner wall: the module where its opening starts


def pierced(**k):
    h = House(**k); O = copy.deepcopy(openings(h.bays, h.DM, h.front)); z = h.rock + 5 * h.c          # 9.45 ft: the course under the upper floor
    for w, a in AT.items(): O["walls"][w] = [*O["walls"][w], (a, a + 2, z, z + h.c)]
    return House(open_=O, **k)


if __name__ == "__main__":
    for name, h in (("v3", House()), ("with four duct openings", pierced())):
        M = model(h); ok, u, _, st = rest(M); print(f"{name}: {len(M.m)} stones, {sum(p['kind'] == 'lintel' for p in h.S)} lintels, at rest {ok}, most {u.max() * 1000:.1f} mm", flush=True)
        for s in map(float, sys.argv[1:]):
            R = [shake(M, st, q, s) for q in (0, 1, 2)]; print(f"   {s:g}x, records 0, 1, 2: most {', '.join(f'{d.max() * 1000:.0f}' for d, _, _ in R)} mm, left {', '.join(f'{L.max() * 1000:.0f}' for _, L, _ in R)}, stones moved over 0.3 m {sum(int((d > .3).sum()) for d, _, _ in R)}", flush=True)
