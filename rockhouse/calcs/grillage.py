"""A small elastic grillage (nodes move down and tilt; members bend, shear is ignored, and twist): the bridge round the chimney's oculus.
Before the fire and floor study (2026-12-23) the south bridge girder was checked as if it were straight; it is cut at the oculus, and its moment must go
round the ring curb. kN, m, rad."""
import math
import numpy as np
from ..heater import C as HC, LANDING as LD

FT = 0.3048; E = 200e6; G = 77e6


def torsion(s):
    """St Venant constant of an open I section, m4; warping is left out (safe)."""
    b, d, tf, tw = (s[k] / 1000 for k in ("b", "d", "tf", "tw")); return (2 * b * tf ** 3 + (d - 2 * tf) * tw ** 3) / 3


def boxed(s, t):
    """(J, I) of the I section boxed by two side plates t mm thick between its flanges' edges (Bredt)."""
    b, d, tf, tw = (s[k] / 1000 for k in ("b", "d", "tf", "tw")); t /= 1000; bm, dm = b - t, d - tf; return 4 * (bm * dm) ** 2 / (2 * dm / t + 2 * bm / tf), 2 * t * (d - 2 * tf) ** 3 / 12


def solve(N, M, fixed, F, pin=()):
    """N {name: (x, y)}, M [(a, b, EI, GJ)], fixed: names with no deflection, F {name: kN down}. pin: indices of members with no moment at both ends.
    Returns ({name: deflection down, m}, [(max |bending|, |torsion|, shear) per member], {support: kN})."""
    ix = {k: 3 * i for i, k in enumerate(N)}; n = 3 * len(N); K = np.zeros((n, n)); f = np.zeros(n); keep = []
    for k, v in F.items(): f[ix[k]] += v
    for i, (a, b, EI, GJ) in enumerate(M):
        d = np.subtract(N[b], N[a]) ; L = float(np.hypot(*d)); c, s = d / L; T = np.zeros((6, 6))             # local: w, slope along the member, twist
        for j in (0, 3): T[j, j] = 1; T[j + 1, j + 1] = c; T[j + 1, j + 2] = s; T[j + 2, j + 1] = -s; T[j + 2, j + 2] = c
        k = np.zeros((6, 6)); q = EI / L ** 3 * np.array([[12, 6 * L, -12, 6 * L], [6 * L, 4 * L * L, -6 * L, 2 * L * L], [-12, -6 * L, 12, -6 * L], [6 * L, 2 * L * L, -6 * L, 4 * L * L]])
        if i in pin: q = q * 0
        w = [0, 1, 3, 4]; k[np.ix_(w, w)] += q; t = GJ / L * (0 if i in pin else 1); k[2, 2] += t; k[5, 5] += t; k[2, 5] -= t; k[5, 2] -= t
        dof = [*range(ix[a], ix[a] + 3), *range(ix[b], ix[b] + 3)]; K[np.ix_(dof, dof)] += T.T @ k @ T; keep.append((dof, T, k))
    free = [i for i in range(n) if i not in {ix[k] for k in fixed}]; u = np.zeros(n); u[free] = np.linalg.solve(K[np.ix_(free, free)] + 1e-6 * np.eye(len(free)), f[free]); out = []
    for dof, T, k in keep: r = k @ T @ u[dof]; out.append((max(abs(r[1]), abs(r[4])), abs(r[2]), abs(r[0])))
    R = K @ u - f; return {k: float(u[i]) for k, i in ix.items()}, out, {k: float(-R[ix[k]]) for k in fixed}


def bridge(h, w, line=0.0, gallery=(0.0, 0.0), ties=1, box_t=0.0, self_kN_m=0.0, strip=(22.0, 28.0)):
    """The two bridge girders, the oculus ring, the landing's arc and its three radials, under w kPa on the bridge and the landing, `line` kN/m of
    guard on the ring and the arc, and the gallery girders' reactions (south, north) kN each side. ties: 1, two G1 between the girders at the landing's
    ends, their ends fixed; 2, two more beside the ring. box_t: side plates (mm) that box the ring and the arc."""
    s = h.p["steel_sections"]["G1"]; from .checks import section
    sec = section(s); EI = E * sec["I"]; GJ = G * torsion(s); sr = dict(s, b=.6 * 304.8); Jb, Ib = boxed(sr, box_t) if box_t else (0, 0); EIr, GJr = E * (section(sr)["I"] + Ib), (G * Jb if box_t else G * torsion(sr))      # the curved curbs' flanges are 7.2 in wide
    x0, x1 = h.hall_x[0] - .5, h.hall_x[1] + .5; cx, cy = HC; ys, yn = h.D / 2 - 2.75, h.D / 2 + 2.75; r, R = LD["well"] + .3, LD["r"] - .26; gx = (h.hall_x[0] + h.fin + 6, h.hall_x[1] - h.fin - 6)
    e = math.sqrt(r * r - (ys - cy) ** 2); ea = math.sqrt(R * R - (ys - cy) ** 2); N = {}; M = []; F = {}; kind = []
    P = lambda k, x, y: N.setdefault(k, (x * FT, y * FT))
    def mem(a, b, t): M.append((a, b, EIr if t in ("ring", "arc") else EI, GJr if t in ("ring", "arc") else GJ)); kind.append(t)
    def load(k, v): F[k] = F.get(k, 0) + v
    xs = sorted({x0, gx[0], cx - ea, cx - e, cx + e, cx + ea, gx[1], x1, 41.5, 47.8, 56.0, 64.2, 70.5})
    for x in xs: P(("n", round(x, 3)), x, yn)
    for a, b in zip(xs, xs[1:]): mem(("n", round(a, 3)), ("n", round(b, 3)), "north")
    xw, xe = [x for x in xs if x <= cx - e + 1e-6], [x for x in xs if x >= cx + e - 1e-6]
    for X in (xw, xe):
        for x in X: P(("s", round(x, 3)), x, ys)
        for a, b in zip(X, X[1:]): mem(("s", round(a, 3)), ("s", round(b, 3)), "south")
    a0 = math.degrees(math.atan2(ys - cy, e)); hits = [("s", round(cx + e, 3)), ("s", round(cx - e, 3))]
    def arc(rad, A, tag, ends):
        for i, a in enumerate(A[1:-1]): P((tag, round(a, 2)), cx + rad * math.cos(math.radians(a)), cy + rad * math.sin(math.radians(a)))
        k = [ends[0], *[(tag, round(a, 2)) for a in A[1:-1]], ends[1]]
        for a, b, p, q in zip(k, k[1:], A, A[1:]): mem(a, b, tag); L_ = rad * math.radians(abs(q - p)) * FT; [load(z, (line + self_kN_m) * L_ / 2) for z in (a, b)]
        return k
    south = sorted({180 - a0, 195, 210, 225, 247.5, 270, 292.5, 315, 330, 345, 360 + a0}); arc(r, south, "ring", (hits[1], hits[0]))
    arc(r, [a0, 65, 90, 115, 180 - a0], "ring", hits)
    b0 = math.degrees(math.atan2(ys - cy, ea)); arc(R, sorted({180 - b0, 180, 202.5, 225, 247.5, 270, 292.5, 315, 337.5, 360, 360 + b0}), "arc", (("s", round(cx - ea, 3)), ("s", round(cx + ea, 3))))
    for a in (225, 270, 315): mem(("ring", float(a) if ("ring", float(a)) in N else a), ("arc", float(a) if ("arc", float(a)) in N else a), "radial")
    if ties:
        for x in (cx - ea, cx + ea): mem(("s", round(x, 3)), ("n", round(x, 3)), "tie")
        if ties > 1: [mem(("s", round(x, 3)), ("n", round(x, 3)), "tie") for x in (cx - e, cx + e)]
    # floor loads: a strip each side of the girders on the bridge (no floor in the oculus), the landing shared between ring and arc by its angle
    for tag, X in (("n", xs), ("s", xw), ("s", xe)):
        for a, b in zip(X, X[1:]): v = (w * (strip[1] - strip[0]) / 2 * FT + self_kN_m) * (b - a) * FT / 2; load((tag, round(a, 3)), v); load((tag, round(b, 3)), v)
    for k in [k for k in N if k[0] in ("ring", "arc") and k[1] > 175]:
        rm = (LD["well"] + LD["r"]) / 2; A = (LD["r"] ** 2 - LD["well"] ** 2) / 2 * math.radians(22.5 if k[0] == "arc" else 18.0) / 2 * FT ** 2; load(k, w * A)
    for x in gx:
        for tag, v in zip("sn", gallery): load((tag, round(x, 3)), v)
    d, m, Rz = solve(N, M, [("n", round(x0, 3)), ("n", round(x1, 3)), ("s", round(x0, 3)), ("s", round(x1, 3))], F)
    top = {}
    for t, q in zip(kind, m): p = top.get(t, (0, 0, 0)); top[t] = tuple(max(a, b) for a, b in zip(p, q))
    return dict(members=top, sag=max(d.values()), stub=max(v for k, v in d.items() if k[0] == "s"), where=max(d, key=d.get), reactions=Rz, total=sum(F.values()), landing=max(v for k, v in d.items() if k[0] in ("arc", "ring")),
                hz=math.sqrt(9.81 * sum(v * d[k] for k, v in F.items()) / sum(v * d[k] ** 2 for k, v in F.items())) / 2 / math.pi)          # Rayleigh, from the shape under these loads
