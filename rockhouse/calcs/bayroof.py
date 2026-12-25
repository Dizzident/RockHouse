"""The roof of bay-long bars (params roof.bars: bay) in the checks: what stands where is read off the real pieces (rockhouse.pieces.Shell), not typed.

A bar passes its weight and its snow to the planks through plates near its ends, not spread along the span. A plate's design load is the mean over its
bar's plates times 1.24 (the most one plate carries over the mean, at rest, in the rigid-body run of the roof, plates all alike); an eave bar also carries
part of the row above, and takes the run's own mean. A rigid stone on four plates of unequal length stands on two or three of them (the same model with
dry seats: the busiest at 3.0 to 3.9 times the mean for plates 0.5 to 2 mm short), so every plate's foot is set in a fresh bed of the house's lime mix;
'bed gone or badly set' is checked beside it with one plate at BED times the mean. With every plate's load taken from the model at rest, eave plates
A carry 9.6 to 12.5 kN (mean 11.1) and B 7.6 to 9.3 (mean 8.55), at most 1.13 times their own mean, and field rows up to 1.15 times the mean as a whole row,
but field planks read .82 (wings) and .61 (hall) at most. Over the hall the long stones lean on the short ones (a short stone's plates carry up to 2.3 times their own share, 9 kN;
a long one's at most .93 of theirs, 11 kN): with the model's own loads on every plate and the design snow the hall's planks read at most .96 of 1.20 at the key
grooves and no plate carries more than the most loaded one assumed here, so the assumption stays on the safe side."""
import math
from collections import defaultdict
from functools import lru_cache
import numpy as np
from ..model import FT
from ..stone import Joint, two_course, roof_bar, roof_section, plank_section, strut_rows, strut_head, _Key

IN = 0.0254
PEAK = 1.24                  # most loaded plate over the mean one (rigid-body run at rest, 12 ft double bar: A 19.6 / 15.9, B 18.2 / 15.2 kN)
BED = 4.0                    # the plate over a lost or badly set bed, over the mean
EAVE = ({-1: 11.4, 1: 8.6}, 144)   # kN mean on plate A and B of an eave bar at rest (each pair of its two rows), and that bar's length, in (the same run)
SNOW_10K = 5.5               # kPa: 1-in-10,000-year snow, as concepts/allstone/calc.py
GRANITE = 26.5               # kN/m3


def facts(h): return _facts(_Key(h))


@lru_cache(maxsize=2)
def _facts(key):
    """bars: code, kind, courses, n (in), side, weight and snow area; plates: bar, side of the roof, u (middle along the roof half, in), foot (plan y in the half's
    frame), plank row j, length and lean; area: the roof's sloping area under the bars, m2."""
    from ..pieces import Shell
    h = key.h; S = Shell(h); K = S.kit; J = K.R; c = math.cos(h.pitch)
    piece = {}
    for p in S.P:
        if p.kind in ("granite_roof", "granite_eave", "granite_verge"): T = np.asarray(p.T); piece[p.key[2], round(T[0][3] * 12), round(T[1][3] * 12)] = p
    bars = []
    for q in K.bay:
        T = S.F[q["side"]].at(q["x"], q["y"], 0); p = piece[q["side"], round(T[0][3]), round(T[1][3])]
        bars.append(dict(q, piece=(p.kind, str(p.key)), weight=p.m.volume() * FT ** 3 * GRANITE, plan=q["n"] * 18 * q["courses"] * IN ** 2))
    rows = {(cr, k): strut_rows(two_course(J) if cr == 2 else J, k) for cr, k in ((1, "field"), (1, "eave"), (1, "ridge"), (2, "field"))}
    plates = []
    for i, q in enumerate(bars):
        D = two_course(J) if q["courses"] == 2 else J
        for s, yf, yh, fl in rows[q["courses"], q["kind"]]:
            rise = strut_head(D, yh) - fl; lean = abs(yh - yf) / rise; low = q["kind"] != "eave" or yf > 36
            for s_, u in q["legs"]:
                if s_ == s: plates.append(dict(bar=i, lane=s, side=q["side"], u=q["x"] + u + J.plate_w / 2, foot=q["y"] + yf, j=math.floor((q["y"] + yf + 372) / 18), rise=rise, length=math.hypot(rise, yh - yf), lean=lean, ridge=q["kind"] == "ridge", low=low))
    return dict(bars=bars, plates=plates, area=sum(q["plan"] for q in bars) / c, strut=J.strut, width=J.plate_w, n_bars=len(bars), ridge_rows=None)


def loads(h, snow, peak=PEAK):
    """Load (kN) of every plate under a snow of `snow` kPa on plan: peak times the mean."""
    F = facts(h); n = defaultdict(int)
    for p in F["plates"]: n[p["bar"]] += 1
    out = []
    for p in F["plates"]:
        q = F["bars"][p["bar"]]; W, S = q["weight"], snow * q["plan"]
        mean = EAVE[0][p["lane"]] * q["n"] / EAVE[1] * (1 + S / W) if q["kind"] == "eave" else (W + S) / n[p["bar"]]
        out.append(peak * mean)
    return out


# ---------------------------------------------------------------------------------------------------------------- planks
def _bearings(h, a, b):
    """The two bearings of a plank from line a to line b, each (centre, how far the support's face stands from it), in: on a rib leaf beside the line, on half a
    cross wall, or 12 in into a gable's sandstone."""
    rb = h.p["rib"]; e = (rb["slot_in"] + rb["leaf_in"]) / 2; cw = h.p["plan"]["cross_wall"] * 3; cross = [round(g * 12) for g in h.cross_lines]; L = round(h.L * 12); ts = h.ts * 12
    at = lambda x, sg: (x - sg * ts / 2, ts / 2) if x in (0, L) else (x + sg * cw, cw) if x in cross else (x + sg * e, rb["leaf_in"] / 2)
    return at(0 if a < 0 else a, 1), at(L if b > L else b, -1)


def planks(h, snow, peak=PEAK):
    """Every plank of both slopes with the loads its plates put on it: dict(j, a, b (in), side, hall, warm, span (m), at: [(m from the first bearing, kN)])."""
    F = facts(h); P = loads(h, snow, peak); e = round(h.roof_zones[0][0] * 12 + 6); xs = [e] + sorted(round(g * 12) for g in h.frames + list(h.cross_lines)) + [round(h.L * 12) - e]
    c0, c1 = (round(v * 12) for v in h.cross_lines); jb = round((372 - h.ins[1] * 12) / 18) if h.p["roof"].get("eave_break_in") else None
    on = defaultdict(list)
    for p, N in zip(F["plates"], P):
        if not p["ridge"]:
            a, b = next((a, b) for a, b in zip(xs, xs[1:]) if a <= p["u"] < b or b == xs[-1]); on[p["side"], p["j"], a, b].append((p["u"], N))
    out = []
    for (side, j, a, b), L in on.items():
        (s0, f0), (s1, f1) = _bearings(h, a, b)
        out.append(dict(side=side, j=j, a=a, b=b, hall=c0 <= a and b <= c1, warm=j == jb, s0=s0, face=(f0 * IN, f1 * IN), span=(s1 - s0) * IN, at=[((u - s0) * IN, N) for u, N in L]))
    return out


def one_heavy(planks_, f):
    """Every plank of planks(peak=1) with each of its plates in turn at f times the mean, the others at the mean. All of them at the peak at once would put a
    quarter more on a plank than the roof weighs."""
    return [dict(q, at=[(a, N * (f if i == k else 1)) for i, (a, N) in enumerate(q["at"])]) for q in planks_ for k in range(len(q["at"]))]


def moment(q, w, x):
    """Bending moment (kNm) at x m from the first bearing: own weight w kN/m and the plates (one over a bearing goes straight down)."""
    L = q["span"]; return w * x * (L - x) / 2 + sum(N * (x * (L - a) if x < a else a * (L - x)) / L for a, N in q["at"] if 0 < a < L)


def reaction(q, w, end):
    """Load on a bearing (kN), end 0 or 1, what stands over it included."""
    L = q["span"]; return w * L / 2 + sum(N * min(max((L - a) / L if end == 0 else a / L, 0), 1) for a, N in q["at"])


def shear(q, w, x, end):
    """Shear (kN) at x m in from a bearing, at the rib's face."""
    L = q["span"]; A = [(a if end == 0 else L - a, N) for a, N in q["at"] if 0 < a < L]
    return sum(N * (L - a) / L for a, N in A) + w * (L / 2 - x) - sum(N for a, N in A if a < x)


# ---------------------------------------------------------------------------------------------------------------- the bar
def section(h, courses=2, weep=True, worn=0.0):
    """True section of a bar (n, s in inches) with its slot and land, less the weep through the land, worn `worn` in off its weather face."""
    from manifold3d import CrossSection
    J = Joint(h, "roof"); D = two_course(J) if courses == 2 else J; m = roof_section(D)
    if weep: k, c, n0, n1, g = D.slope, D.course, D.lip - D.land - .01, D.lip + .01, D.gap; m = m - CrossSection([[(n0, c + k * n0 - .01), (n1, c + k * n1 - .01), (n1, c + k * n1 + g + .1), (n0, c + k * n0 + g + .1)]])
    if worn: m = m ^ CrossSection([[(worn, -99), (99, -99), (99, 199), (worn, 199)]])
    return max(m.to_polygons(), key=len)


def lower_room(h):
    """{kind: least level room, in, between a bar's slots and its plates as it comes straight down}: the bar's true section raised 0 to 3 in by eighths."""
    import shapely.geometry as sg
    J = Joint(h, "roof"); D = two_course(J); out = {}
    for nm, X, kind in (("one course", J, "field"), ("eave", J, "eave"), ("two courses", D, "field"), ("ridge", J, "ridge")):
        bar = sg.MultiPolygon([sg.Polygon([(X.sn * n + X.cs * s, X.sn * s - X.cs * n) for n, s in q]) for q in roof_section(X, kind).to_polygons() if len(q) > 2]); room = 9.0
        for _, yf, yh, fl in strut_rows(X, kind):
            H = strut_head(X, yh); t = X.strut / 2
            for up in np.arange(25) / 8:
                zs = {z + e for z in [c[1] + up for g in bar.geoms for c in g.exterior.coords] + [fl, H] for e in (-1e-5, 1e-5)}
                for z in [z for z in zs if fl < z < H]:
                    y = yf + (yh - yf) * (z - fl) / (H - fl); hit = bar.intersection(sg.LineString([(y - 30, z - up), (y + 30, z - up)]))
                    for g in getattr(hit, "geoms", [hit]):
                        if not g.is_empty: room = min(room, max(g.bounds[0] - (y + t), (y - t) - g.bounds[2]))
        out[nm] = float(room)
    return out


def stress_per_kNm(P, f):
    """Largest tension (MPa) per kNm of midspan moment in section P (inches) under a load along the unit vector f, the bar free to bend sideways."""
    from .checks import props
    A, cn, cs, Ixx, Iyy, Ixy = props([tuple(map(float, q)) for q in P]); I = np.array([[Iyy, Ixy], [Ixy, Ixx]]) * IN ** 4; v = np.linalg.solve(I, f)
    return max(float(v @ ((q - (cn, cs)) * IN)) for q in np.asarray(P)) / 1000


def bar(h):
    """The longest two-course field bar as a beam on the plates at its two ends, the row above on its land. Stresses in MPa."""
    F = facts(h); q = max((b for b in F["bars"] if b["courses"] == 2 and not b["sq"]), key=lambda b: b["n"]); J = Joint(h, "roof"); D = two_course(J); c, s = math.cos(h.pitch), math.sin(h.pitch)
    P = section(h); from .checks import props
    _, cn, cs, *_ = props([tuple(map(float, v)) for v in P])
    yh = sum(D.bay["double"]["head"]) / 2; y_cg = cs * c + cn * s; share = (yh - y_cg) / (18 * D.courses)          # of its own weight, what a bar puts on the land of the one below (moments about the plates' heads)
    share_snow = (yh - 9 * D.courses) / (18 * D.courses)
    L = q["n"] * IN; W = q["weight"]; S = (SNOW_10K + h.p["hail"]["depth_mm"] / 1000 * h.p["hail"]["rho_layer"] * 9.81 / 1000) * q["plan"]
    span = (q["n"] - 2 * (J.bay["lanes"][0] + J.plate_w / 2)) * IN                                             # between the outer plates
    lasting = W * (1 + share); total = lasting + S * (1 + share_snow); M = lambda P_: P_ / L * span ** 2 / 8
    down = np.array((c, -s))                                                                                   # gravity in (n, s)
    out = dict(code=q["code"], n=q["n"], span=span, weight=W, above=W * share, snow=S * (1 + share_snow), lasting=M(lasting) * stress_per_kNm(P, down), total=M(total) * stress_per_kNm(P, down),
               across=M(total) * c * stress_per_kNm(P, np.array((1.0, 0))), along=M(total) * s * stress_per_kNm(P, np.array((0, -1.0))))
    for lab, y in (("design", h.p["weathering"]["design"]), ("upper", h.p["weathering"]["upper"])):
        e = y * h.p["weathering"]["years"] / 1000 / 25.4; P_ = section(h, worn=e); k = _area(P_) / _area(P)
        out["worn_" + lab] = M(total - (1 - k) * W * (1 + share)) * stress_per_kNm(P_, down); out["worn_" + lab + "_mm"] = e * 25.4
    out["lift"] = 2 * W / L * L ** 2 / 8 * max(stress_per_kNm(P, np.array(f, float)) for f in ((1, 0), (-1, 0), (0, 1), (0, -1)))      # slung at its very ends, any way up it lies flat
    return out


def _area(P):
    x, y = np.asarray(P).T; return abs(float((x * np.roll(y, -1) - np.roll(x, -1) * y).sum())) / 2
