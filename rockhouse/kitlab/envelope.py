"""Does a piece fit the reject-block envelope, and how many come out of one block.

fits(): the piece must fit inside 1.5 x 1.0 x 0.8 m in some orientation. The length of a bar lies along one envelope
edge and its profile may be turned in the plane of the other two (searched every half degree). This is a true fit test;
the oriented bounding box that rockhouse.bill records is the box of least volume, which can be longer than the piece
needs (the roof bar is 60.3 in long in its least-volume box but 56.9 in when laid square)."""
import math
import numpy as np
from . import plan as P


def box_of(poly, deg):
    a = math.radians(deg); p = np.asarray(poly, float) @ np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
    return p.max(0) - p.min(0)


def fits(poly, length, env=P.ENVELOPE, allow=2 * P.REJECT_KERF):
    """(ok, margin in inches, how it lies). allow = stock lost to the two saw cuts that free each dimension."""
    best = (False, -1e9, None)
    for i in range(3):
        if length + allow > env[i]: continue
        a, b = [env[j] for j in range(3) if j != i]
        for deg in np.arange(0, 180, 0.5):
            w, h = box_of(poly, deg); m = min(a - w - allow, b - h - allow)
            if m > best[1]: best = (m >= 0, float(m), (i, float(deg)))
    return best


def cuboid_fits(dims, env=P.ENVELOPE, allow=0.0):
    return all(d + allow <= e + 1e-6 for d, e in zip(sorted(dims), sorted(env)))


def per_block(dims, block=P.ENVELOPE, kerf=P.REJECT_KERF):
    """Most box-shaped pieces from one block by three sets of parallel cuts (same rule as rockhouse.kit.quarry_yield):
    best of the six orientations. Returns (count, volume share)."""
    from itertools import permutations
    best = 0
    for d in set(permutations(dims)):
        n = 1
        for a, b in zip(d, block): n *= int((b + kerf) // (a + kerf))
        best = max(best, n)
    return best, best * dims[0] * dims[1] * dims[2] / (block[0] * block[1] * block[2])


def nest_pitch(poly, step=0.05, kerf=P.REJECT_KERF):
    """Bars of one profile cut side by side from a slab: every other bar turned half a turn so the Z sections nest.
    Returns the average slab width used per bar (n direction) against the plain bounding width."""
    from shapely.geometry import Polygon
    from shapely import affinity
    a = Polygon(poly); b = affinity.rotate(a, 180, origin="centroid"); w = a.bounds[2] - a.bounds[0]
    def gap(q, r):
        d = 0.0
        while d < w + kerf + 1:
            if q.distance(affinity.translate(r, d, 0)) >= kerf: return d
            d += step
        return w + kerf
    return (gap(a, b) + gap(b, a)) / 2, w + kerf
