"""Pressure on the rock in the design earthquake (all-stone roof, 2026-12-22). A rib that may not press the rock harder than its limit rocks sooner and
hands more of its push to the deck: pier() gives that push. wall() gives the least peak pressure under a cross wall or gable carrying it. The ground is
cut into strips of about 6 in; a load counts only on the block it stands on, and no spread along the wall is counted. Run by calc.py."""
import json, sys
from pathlib import Path
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix, csr_matrix, hstack, vstack
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
F = .3048


def lay(h):
    """Pier footings of a rib (pieces.pier_footings), ft: past the pier's nose, length of a block, width."""
    from rockhouse.pieces import pier_footings
    out = {}
    for q, f in zip(h.piers, pier_footings(h)):
        if q[0] in (h.frames[0], h.frames[3]): out[("wing" if q[0] == h.frames[0] else "hall") + q[1]] = ((q[5] - f[1] / 12) if q[1] == "S" else f[3] / 12 - q[5], 2.5, (f[2] - f[0]) / 12)
    return out


def wall(w, mu, R, props=True):
    """kPa for (push south, push north) on a cross wall or gable that takes the ribs' hand-over R (kN)."""
    from rockhouse.calcs import wallblocks as B
    from rockhouse.model import House
    from rockhouse.pieces import Shell
    h = House(); bw = (h.p["footing"]["cross_width"] if w[0] == "C" else h.ts) * F;      # a gable stands on two rows: its own width only
    b, C, fix = B.ready(Shell(h), w); T = 11.5 if w[0] == "C" else 5.5; rw = 31.6 * T * F * 50 * F; out = []
    cut = [(i, (p + (q - p) * k / n, p + (q - p) * (k + 1) / n, t, nn)) for i, (p, q, t, nn) in fix for n in [max(1, round(float(np.hypot(*(q - p))) / .5))] for k in range(n)]
    pier = [(-.4 if s == 0 else 50.4, 21 * k / 12 + .3, 200 / 7) for s in (0, 1) for k in range(8, 15)] if props and w[0] == "C" else None; cap = {}
    for sg in (-1, 1):
        real = B.linprog
        def lp(o, A_eq, b_eq, bounds, method):
            meta = cap["meta"]; n = A_eq.shape[1] - 1; r, c, v = [], [], []; k = 0; x = 0                         # base strips are the last contacts: four rays each, one unit of normal force a ray
            first = n - 4 * len(cut) - (len(pier) if pier else 0)
            for s, (_, (p, q, *_r)) in enumerate(cut): r += [s] * 5; c += [first + 4 * s + e for e in range(4)] + [n + 1]; v += [1.] * 4 + [-float(np.hypot(*(q - p))) * F * bw]
            G = coo_matrix((v, (r, c)), shape=(len(cut), n + 2)).tocsr(); E = hstack([A_eq, csr_matrix((A_eq.shape[0], 1))]).tocsr(); z = np.zeros(n + 2); z[-1] = 1
            q_ = linprog(z, A_ub=G, b_ub=np.zeros(len(cut)), A_eq=E, b_eq=b_eq, bounds=list(bounds[:-1]) + [(cap["lam"],) * 2, (0, None)], method="highs"); out.append(None if q_.status else round(float(q_.x[-1]))); return q_
        cap["meta"] = None; B.linprog = lp
        for cap["lam"] in (0., 1.): B.solve(w, sg, mu, R=R, roofw=rw, roofself=rw, B=b, C=C, fix=cut, pier=pier)
        B.linprog = real
    return dict(at_rest=out[0], south=out[1], north=out[3])


def pier(nm, mu, limit=1000., ah=.123, amp=1.5, snow=(.8, .8), rest=False):
    """kN a rib must hand to the deck so that no granite pier presses the rock harder than limit (kPa); at rest: the least peak pressure."""
    from rockhouse.calcs import ribblocks as R
    a = dict(wing=R.WING, hall=R.HALL)[nm]; out = {}; L_ = lay(R.h)
    for lab, g, sg in (("at_rest", 0., 1), ("south", ah, 1), ("north", ah, -1))[:1 if rest else 3]:
        need = R.need(a, mu, g, amp, sg) if g else (0, 0, 8); E, r, G, bd, con = R.build(**a, mu=mu, SG=sg, amp=amp, snow=snow, decto=need[2]); n = E.shape[1]; bd = bd[:-1] + [(g, g)]; ids = {}; i = 0
        for s in "SN":
            for x, rg in (("A", range(-2, 11)), ("R", range(R.NR)), ("P", range(-2, 18))):
                for k in rg: ids[s, x, k] = i; i += 1
        at = [(s, k) for s in "SN" for k in range(9, 20)]; cols = []
        for s, k in at: _, y, z = R.area(R.St[k]); v = np.zeros(E.shape[0]); v[3 * ids[s, "R", k]] = sg; v[3 * ids[s, "R", k] + 2] = -(z + 15) * R.I * sg; cols.append(v)
        nh = len(at); S = []; Gx = []; keep = []
        for j, (u, l, p, q) in enumerate(con):
            if l is not None: continue
            bd[3 * j] = bd[3 * j + 1] = (0, 0); side = nm + u[0]; nose, back = q[0], p[0]; past, row, wide = L_[side] if u[1] == "P" else (0., (back - nose) / 12, a["trib"] * (1 - a["win"]));      # the wall leg: its own bed, over the solid part of the bay (it carries the bay's wall)
            every = []; o_ = nose - past * 12
            while o_ < back - 1:                                                                                               # each loose footing block by itself, from the nose in: its load must come through the pier's own foot
                hi = min(o_ + row * 12, back + 6); m = max(1, round((hi - o_) / 6)); own, arm = [], []
                for e in range(m):
                    yy = o_ + (hi - o_) * (e + .5) / m; y = yy * R.I if u[0] == "S" else 50 * F - yy * R.I; v = np.zeros(E.shape[0]); v[3 * ids[u] + 1] = 1; v[3 * ids[u] + 2] = y; own.append(len(cols) - nh); arm.append((yy - nose) * R.I - .05); cols.append(v); S.append((hi - o_) * R.I / m * wide * F)
                keep.append((own, arm)); every += own; o_ += row * 12
            Gx.append((3 * j + 2, every))
        E2 = hstack([E, csr_matrix(np.array(cols).T), csr_matrix((E.shape[0], 1))]).tocsr(); N = E2.shape[1]; ns = len(S); g_ = [np.r_[row, np.zeros(N - n)] for row in G]
        for t, own in Gx:                                                                                                     # friction under the pier comes from its strips
            for row in g_:
                if row[t] and not row[n + nh + own[0]]: row[[n + nh + o for o in own]] = -mu
            for q in (1, -1): v = np.zeros(N); v[t] = q; v[[n + nh + o for o in own]] = -mu; g_.append(v)
        G2 = [v for v in g_ if not (any(v[t] for t, _ in Gx) and np.count_nonzero(v[:n]) == 3)]
        for k, w in enumerate(S): v = np.zeros(N); v[n + nh + k] = 1; v[-1] = -w; G2.append(v)
        for own, arm in keep: v = np.zeros(N); v[[n + nh + o for o in own]] = -np.array(arm); G2.append(v)
        v = np.zeros(N); v[n:n + nh] = 1; G2.append(v); b = np.zeros(len(G2)); b[-1] = 1e6 if g else 0
        o = np.zeros(N); o[n:n + nh] = 1 if g else 0; o[-1] = 0 if g else 1; x = linprog(o, A_ub=csr_matrix(np.array(G2)), b_ub=b, A_eq=E2, b_eq=r, bounds=bd + [(0, 60)] * nh + [(0, None)] * ns + [(0, limit if g else None)], method="highs"); out[lab] = None if x.status else round(float(x.x[-1] if not g else x.x[n:n + nh].sum()))
    return out
