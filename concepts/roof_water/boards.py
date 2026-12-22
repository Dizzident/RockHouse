"""Second line under the granite (owner, 2026-12-22): do the lapped glass boards keep water that is running down the drained cavity out of the attic?
Every joint between the boards is open (one 3/16 in cell), there is a gap round every strut, and the planks' joints are open. Water starts everywhere on
the face of the boards, but for the patch below each channel (sheltered_share): a drop that lands there can run into the hole round the strut. `plain`: square board edges, no channel; `lapped`: params roof.boards. Water on the struts themselves is not in it, and can
run down them into the attic. uv run python concepts/roof_water/boards.py -> out/roof_water/boards.json"""
import json, math, sys
import numpy as np
import water as W
from scipy.ndimage import binary_dilation


def boards(z, S, lapped):
    """Open the joints of the boards in the zone's cells; returns the cells of the channels."""
    J = S.kit.R; b = z.h.p["roof"]["boards"]; g = z.g; V = W.V; n0 = J.t + J.cavity; nl = n0 + b["top"] / 2; nt = n0 + b["top"]; nb = n0 + J.cg; k = J.slope; c = J.course
    y = z.o[1] + (np.arange(z.n[1]) + .5) * V; zz = z.o[2] + (np.arange(z.n[2]) + .5) * V; x = z.o[0] + (np.arange(z.n[0]) + .5) * V
    n = z.depth; s = y[:, None] * J.cs + (zz[None] - z.h.z_top(0) * 12) * J.sn; gl = g == -1; st = np.isin(z.g0, [i for i, q in enumerate(z.pc) if q and q[1] in ("RT", "RTu", "RTd", "RTr")])
    I = np.argwhere(st & (np.abs(n - n0) < .75)[None]); lx = np.unique(I[:, 0]); H_ = []                                      # where each strut pierces the boards' face: (middle in x, half width, plan y); the plates lean, so each has its own y
    for q in np.split(lx, np.where(np.diff(lx) > 3)[0] + 1):
        sy = np.unique(I[(I[:, 0] >= q[0]) & (I[:, 0] <= q[-1]), 1]); H_ += [(z.o[0] + (q.mean() + .5) * V, len(q) * V / 2, z.o[1] + (r.mean() + .5) * V) for r in np.split(sy, np.where(np.diff(sy) > 5)[0] + 1)]
    y0_ = min(q[2] for q in H_); ys = [np.mean([q[2] for q in H_ if q[2] < y0_ + 9])]                                            # the lowest row, both leans together
    surf = lambda yy: yy / J.cs - n0 * J.tanp                                                        # s of the board face at plan y (n = n0)
    S0 = surf(ys[0]) - c / 2; h = .5 * V * 1.42; near = lambda q, p, w=h: np.abs((q - p + w) % c) < 2 * w; o = np.zeros(z.n, bool); u = lambda q: np.broadcast_to(q, z.n)
    X0 = 18 * round(z.o[0] / 18) + (z.h.roof_zones[0][0] * 12 % 18); xm = (x - X0 + 9) % 36 - 9                             # side joints midway between two struts, 36 in apart
    f = s - S0 - k * (n - n0)
    if lapped:
        o |= u(near(f, 0) & (n < nl + V)) | u((np.abs(n - nl) < h) & ((f + V) % c < b["lap"] + 2 * V)) | u(near(f, b["lap"]) & (n > nl - V) & (n < nt))
        N = n[None]; X = xm[:, None, None]
        o |= ((np.abs(X) < h) & (N < nl + V)) | ((np.abs(N - nl) < h) & (X > -b["side"] - V) & (X < V)) | ((np.abs(X + b["side"]) < h) & (N > nl - V) & (N < nt)) | ((N >= nl) & (N < nl + b["slot"]) & (np.abs(X + b["side"] / 2) < b["slot"] / 2))
    else: o |= u(near(f, 0) & (n < nt)) | ((np.abs(xm)[:, None, None] < h) & (n[None] < nt))
    o |= u(np.abs(n - nt) < h) | u(near(f, c / 2) & (n > nt)) | ((np.abs((xm + 9) % 18 - 9 - 4.5) < h)[:, None, None] & (n[None] > nt))                                   # the inner layer: square edges, staggered
    ring = binary_dilation(st, iterations=1) & ~st; o |= ring; ch = np.zeros(z.n, bool)
    lee = np.zeros(z.n, bool)
    for cx, hw, yy in H_:
        xx = np.abs(x - cx)[:, None, None]; r = (s - surf(yy))[None]; w = hw + 3.25; top = w + 1 - xx                              # a roof-shaped channel round the uphill side, its ends running past the hole
        ch |= (xx < w) & (np.abs(r - top) < b["chan"] / 2 * 1.41) & (n[None] < n0 + b["chan_d"])
        lee |= (xx < w - .5) & (r < top) & (r > -2.2) & (n[None] < n0 + b["chan"])                                                     # sheltered by the channel: only water off the strut itself could wet it
    if lapped: o |= ch
    g[o & gl] = 0; return lee if lapped else np.zeros(z.n, bool)


def case(S, lapped, box):
    base = W.zones; W.zones = lambda h: {**base(h), "field": box} if box else base(h); z = W.Zone(S, "field", "H"); W.zones = base
    pl = [i for i, q in enumerate(z.pc) if q and q[0] == "sandstone_plank"]; lee = boards(z, S, lapped); src = (z.sup & (z.g == 0) & ~lee & (z.depth > 18.75)).astype(np.uint8); tot = (z.sup & (z.g == 0) & (z.depth > 18.75)).sum()
    room = np.broadcast_to((z.depth > 47) & (z.depth < 50), z.n) & (z.g == 0); none = np.zeros(z.n, np.uint8); lift, path = z.head(src, tgt=room, outs=z.outside(none))
    return dict(attic_cells=int(room.sum()), source_cells=int(src.sum()), sheltered_share=round(1 - float(src.sum()) / float(tot), 3), lift_mm=lift, path=path[:: max(1, len(path) // 10)])


if __name__ == "__main__":
    S = W.shell("H"); out = {}
    for nm, lp in (("plain", False), ("lapped", True)):
        for bn, bx in (("open roof", None), ("over a rib", (90., 126., -19., 21.))): out[f"{nm}, {bn}"] = r = case(S, lp, bx); print(nm, bn, r["attic_cells"], r["sheltered_share"], r["lift_mm"], r["path"][:2], r["path"][-3:], flush=True)
    (W.OUT / "boards.json").write_text(json.dumps(out, indent=1))
