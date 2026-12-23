"""If a roof stone does come down: what do the floors do?  .venv/bin/python concepts/whole_house/impact.py
Hand energy check, one stone at a time, free fall from its place to the attic floor. Joists as drawn: 2x10 at 16 in over the frame bays, ASSUMED mean
short-term strength 35 MPa and E 9.5 GPa, three share the blow. Beams: galvanized 350W, plastic hinge at mid-span, 0.05 rad at each end (ASSUMED, so they stay on
their seats). The energy lost in the blow itself is ignored, which is on the safe side; so is the load already on the floor, which is not."""
import numpy as np
import sim
from rockhouse.calcs.checks import section
from rockhouse.model import House

h = House(); FT = .3048; z0 = h.lv["attic"]; d = np.load(sim.OUT / "blocks.npz"); f = d["cen"] / FT; kd, co = d["kind"].astype(str), d["code"].astype(str); m = d["vol"] * d["gamma"] / 9.81 * 1000
inside = (f[:, 1] > h.fin) & (f[:, 1] < h.D - h.fin) & (f[:, 0] > 0) & (f[:, 0] < h.L) & (f[:, 2] > z0 + 1)
b, t = .038, .235; Z, I = b * t * t / 6, b * t ** 3 / 12
def joist(L): P = 4 * 35e6 * Z / L; return 3 * P * P / (2 * 48 * 9.5e9 * I / L ** 3) / 1000
beam = lambda s: 2 * .05 * section(h.p["steel_sections"][s])["Z"] * 350e3
bays = np.array([9, *h.bays[1:]]); print("joist spans (ft)", bays, "; energy to break three joists, kJ:", {int(b_): round(joist(b_ * FT), 1) for b_ in sorted(set(bays))}, "; energy the beams take, kJ:", {s: round(beam(s)) for s in ("T1", "B1")})
for k in ("sandstone_rib", "sandstone_plank", "granite_plank", "sandstone_wall"):
    q = np.nonzero(inside & (kd == k))[0]
    if len(q):
        E = m[q] * 9.81 * (f[q, 2] - z0) * FT / 1000; i = q[E.argmax()]
        print(f"{k}: {len(q)} stones over the attic floor, {m[q].min():.0f}-{m[q].max():.0f} kg, {np.median(E):.0f} kJ typical, worst {E.max():.0f} kJ ({co[i]}, {m[i]:.0f} kg from {f[i, 2] - z0:.0f} ft); stopped by the joists {(E < joist(min(bays) * FT)).mean():.0%}, by a wing beam {(E < beam('B1')).mean():.0%}, by a hall beam {(E < beam('T1')).mean():.0%}")
