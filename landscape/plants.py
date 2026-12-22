"""Shrubs, ferns, grasses and flowers from card atlases: <name>_LOD0/1.glb. Slots bark + leaf (needle for juniper). Metres, origin at ground."""
import json
import numpy as np
from trees import nrm, bend, tube, CARDS
from world import OUT
from glb import Mesh, write

UVC = lambda k, fl, w=.5: (lambda u0, v0: ((u0 + .25 + (w - .004) / 2, u0 + .25 - (w - .004) / 2) if fl else (u0 + .25 - (w - .004) / 2, u0 + .25 + (w - .004) / 2), (v0 + .498, v0 + .002)))((k % 2) * .5, (k // 2) * .5)


class P:
    def __init__(s, sp, seed): s.sp, s.r, s.M = sp, np.random.default_rng(seed), None; s.cards, s.wood = [], []
    def card(s, p, d, n, size, cell=None, arch=0., seg=1, w=.5): s.cards.append((np.asarray(p, float), nrm(np.asarray(d, float)), nrm(np.asarray(n, float)), size, s.r.integers(4) if cell is None else cell, arch, seg, w, s.r.random(), s.r.random() < .5))
    def stem(s, Q, r0, r1=.002): s.wood.append((Q, np.linspace(r0, r1, len(Q))))


def mesh(p, keep, ksize, slot, H, R, ctr, seg_cap=9, nup=.35, aomin=.2):
    M = Mesh(); r = np.random.default_rng(1); n = max(1, int(round(len(p.cards) * keep))); ix = r.permutation(len(p.cards))[:n]; sway = lambda v: np.clip(.75 * np.clip(v[:, 2] / H, 0, 1) ** 1.4 + .25 * np.clip(np.hypot(v[:, 0], v[:, 1]) / R, 0, 1), 0, 1)
    ao = lambda v: np.clip(aomin + (1 - aomin) * np.clip(np.linalg.norm(v / [R, R, H], axis=1) ** 1.3 + .12, 0, 1), 0, 1); bk = {"juniper": "juniper"}.get(p.sp, "shrub")
    for i in ix:
        b, d, nn, sz, cell, arch, seg, w, rnd, fl = p.cards[i]; sz = sz * ksize; X = nrm(np.cross(d, nn)); seg = min(seg, seg_cap); t = np.linspace(0, 1, seg + 1); q = [b]; dd = d.copy()
        for k in range(seg): q.append(q[-1] + dd * sz / seg); c, sn = np.cos(arch / seg), np.sin(arch / seg); dd = nrm(dd + np.array([0, 0, -1.]) * arch / seg)
        q = np.array(q); V = np.stack([q - X * sz * w, q + X * sz * w], 1).reshape(-1, 3); (ua, ub), (va, vb) = UVC(cell, fl, w); uv = np.stack([np.c_[np.full(seg + 1, ua), va + (vb - va) * t], np.c_[np.full(seg + 1, ub), va + (vb - va) * t]], 1).reshape(-1, 2); a = np.arange(seg) * 2; f = np.concatenate([np.c_[a, a + 1, a + 3], np.c_[a, a + 3, a + 2]]); out = nrm(nrm((V - ctr) * [1, 1, 1.]) + [0, 0, nup]); M.add(slot, V, out, uv, np.c_[np.full(len(V), rnd), sway(V), ao(V), np.ones(len(V))], f)
    for Q, rr in p.wood[:max(2, int(len(p.wood) * min(1, keep * 1.4)))]: v, n_, uv, f = tube(Q, rr, 4 if keep > .9 and rr[0] > .015 else 3, .8, r, None, .06); M.add("bark", v, n_, uv, np.c_[np.zeros(len(v)), sway(v), ao(v), np.ones(len(v))], f)
    return M


def ball(p, n, R, H, size, stems=8, base=.1, up=.5, zmin=.12, tilt=.5):
    """Stems from the crown of the root, leafy shoots over a dome."""
    r = p.r; ends = []
    for k in range(stems): a = 6.283 * k / stems + r.normal(0, .3); e = np.array([np.cos(a) * R * r.uniform(.3, .8), np.sin(a) * R * r.uniform(.3, .8), H * r.uniform(.5, .85)]); b = np.array([np.cos(a), np.sin(a), 0]) * base * r.uniform(.2, 1); Q = bend(b, e - b + [0, 0, H * .3], np.linalg.norm(e - b), 4, r, -.25, .1); p.stem(Q, .006 + .006 * H); ends.append(Q); [p.stem(bend(Q[j], nrm(Q[-1] - Q[0]) + r.normal(0, .55, 3), H * r.uniform(.22, .42), 2, r, .1, .1), .003 + .002 * H, .0015) for j in (2, 3, 3, 4) if n > 160]
    for i in range(n): Q = ends[i % stems]; t = r.uniform(.25, 1); b = np.array([np.interp(t * 4, range(5), Q[:, j]) for j in range(3)]) + r.normal(0, .10, 3) * [R, R, H * .6]; b[2] = max(b[2], zmin * H); d = nrm(nrm(b * [1, 1, .3] + r.normal(0, .25 * R, 3)) * .8 + [0, 0, up] + r.normal(0, .25, 3)); p.card(b - d * size * .25, d, nrm(b * [1, 1, .6] + [0, 0, H * .6] + r.normal(0, tilt, 3) * H), size * r.uniform(.8, 1.2))


def serviceberry(p):
    r = p.r
    for k in range(5):
        a = k * 1.256 + r.normal(0, .3); Q = bend((np.cos(a) * .1, np.sin(a) * .1, -.1), (np.cos(a) * .35, np.sin(a) * .35, 1), r.uniform(3., 4.2), 7, r, .1, .12); p.stem(Q, .022, .005)
        for j in range(7):
            t = r.uniform(2.2, 7); b = np.array([np.interp(t, range(8), Q[:, i]) for i in range(3)]); e = r.uniform(0, 6.28); S = bend(b, (np.cos(e), np.sin(e), .75), r.uniform(.45, 1.1), 3, r, .2, .15); p.stem(S, .008, .003)
            for m in range(6 - (j == 0)): c = S[r.integers(1, 4)]; d = nrm(S[-1] - S[0] + r.normal(0, .55, 3)); p.card(c, d, nrm(r.normal(0, .5, 3) + [0, 0, .8] + (c - [0, 0, 2]) * .4), r.uniform(.34, .46))


def juniper(p, R, H):
    r = p.r
    for k in range(15): a = k * 2.4; L = R * r.uniform(.65, 1.05); Q = bend((0, 0, .03), (np.cos(a), np.sin(a), .32), L, 5, r, .25, .12); Q[:, 2] *= H / max(Q[-1, 2], .2) * r.uniform(.6, 1.); p.stem(Q, .014, .004); [p.card((lambda b: b)(Q[min(int(t * 5), 4)] + (Q[min(int(t * 5) + 1, 5)] - Q[min(int(t * 5), 4)]) * (t * 5 % 1)), nrm(nrm(Q[-1] - Q[0]) * [1, 1, .4] + [0, 0, r.uniform(.25, .9)] + r.normal(0, .35, 3)), nrm(r.normal(0, .55, 3) + [0, 0, .8]), r.uniform(.30, .45)) for t in np.linspace(.12, 1, 24)]


def fronds(p, n, L, lean, arch, w, stemh=0.):
    r = p.r
    for k in range(n): a = k * 2.399 + r.normal(0, .25); le = r.uniform(*lean); d = np.array([np.cos(a) * np.sin(le), np.sin(a) * np.sin(le), np.cos(le)]); nn = np.cross(np.cross(d, [0, 0, 1.]), d) * -1 ; p.card(np.array([np.cos(a), np.sin(a), 0]) * .04 - d * .02, d, -nn + r.normal(0, .12, 3), L * r.uniform(.75, 1.1), None, arch * r.uniform(.7, 1.3), 5, w)


def tuft(p, n, cells, h, spread, lean=.22):
    r = p.r
    for k in range(n): a = k * 2.399 / 2 + r.normal(0, .3); o = r.normal(0, spread, 2); b = np.array([*o, -.015]); yaw = k * np.pi / n * 3 + r.normal(0, .3); nn = np.array([np.cos(yaw), np.sin(yaw), 0]); d = nrm(np.array([*(o * lean / max(spread, 1e-3)), 1.])); p.card(b, d, nn, h * r.uniform(.8, 1.12), cells[k % len(cells)], .25, 2)


#        atlas, H, R, builder, (LOD1 share, size gain)
SP = dict(
    serviceberry_A=("serviceberry", 4.2, 1.9, serviceberry, (.30, 1.75)), serviceberry_B=("serviceberry", 2.6, 1.3, lambda p: ball(p, 260, 1.1, 2.2, .46, 8, .12, .7), (.3, 1.75)),
    dogwood_A=("dogwood", 1.7, 1.2, lambda p: ball(p, 235, 1.15, 1.6, .43, 11, .22, .8), (.3, 1.75)), dogwood_B=("dogwood", 1.2, .8, lambda p: ball(p, 190, .75, 1.1, .38, 10, .15, .8), (.3, 1.75)),
    juniper_A=("juniper", .6, 1.5, lambda p: juniper(p, 1.5, .45), (.3, 1.7)), juniper_B=("juniper", .45, 1.0, lambda p: juniper(p, 1.0, .32), (.3, 1.7)),
    blueberry_A=("blueberry", .42, .55, lambda p: ball(p, 250, .55, .38, .17, 12, .22, .7), (.3, 1.75)), blueberry_B=("blueberry", .32, .35, lambda p: ball(p, 150, .34, .28, .15, 9, .14, .7), (.3, 1.75)),
    sweetfern_A=("sweetfern", .9, .6, lambda p: ball(p, 230, .6, .8, .32, 10, .12, .8), (.3, 1.75)), bracken_A=("bracken", .9, .9, lambda p: fronds(p, 7, 1.15, (.45, .95), 1.25, .5), (1., 1.)), bracken_B=("bracken", .7, .7, lambda p: fronds(p, 4, .95, (.35, .9), 1.35, .5), (1., 1.)),
    woodfern_A=("woodfern", .6, .6, lambda p: fronds(p, 13, .80, (.45, 1.05), 1.15, .27), (.7, 1.1)), woodfern_B=("woodfern", .45, .45, lambda p: fronds(p, 8, .62, (.4, 1.1), 1.2, .27), (.7, 1.1)),
    grass_A=("grass", .75, .4, lambda p: tuft(p, 14, (0, 0, 2), .74, .11), (.4, 1.15)), grass_B=("grass", .42, .35, lambda p: tuft(p, 12, (1, 1, 3), .46, .10), (.4, 1.15)), grass_C=("grass", .85, .4, lambda p: tuft(p, 12, (2, 3, 0), .80, .12), (.4, 1.15)),
    aster_A=("wildflowers", .8, .35, lambda p: tuft(p, 9, (0,), .80, .10), (.45, 1.1)), goldenrod_A=("wildflowers", .95, .35, lambda p: tuft(p, 9, (1,), .92, .10), (.45, 1.1)), daisy_A=("wildflowers", .6, .3, lambda p: tuft(p, 7, (2,), .58, .09), (.45, 1.1)), susan_A=("wildflowers", .65, .3, lambda p: tuft(p, 7, (3,), .64, .09), (.45, 1.1)))


def lawn(p, n, half, h):
    """A square of mown turf: short blade cards on a jittered grid, turned every way, so that squares set side by side show no edge."""
    r = p.r; m = int(round(n ** .5)); s = 2 * half / m
    for i in range(m):
        for j in range(m): a = r.uniform(0, 6.283); b = np.array([-half + (i + r.random()) * s, -half + (j + r.random()) * s, -.012]); p.card(b, (r.normal(0, .28), r.normal(0, .28), 1.), (np.cos(a), np.sin(a), 0), h * r.uniform(.75, 1.25), (0, 0, 1)[r.integers(3)], r.normal(.25, .2), 1)


SP.update({f"lawn_{q}": ("grass", .12, .7, lambda p: lawn(p, 196, .52, .105), (.5, 1.35)) for q in "AB"})


def main():
    info = {}
    for k, (key, (sp, H, R, fn, (f1, g1))) in enumerate(SP.items()):
        p = P(sp, 100 + k); fn(p); slot = "needle" if sp == "juniper" else "leaf"; flat = sp in ("grass", "wildflowers"); ctr = np.array([0, 0, -H * .6 if flat else 0.]); tri = [write(OUT / f"{key}_LOD{l}.glb", {key: mesh(p, f, g, slot, H, R, ctr, (9, 2 if sp in ("bracken", "woodfern") else 1)[l], 1.2 if flat else .35, .35 if flat else .22)}, 1.) for l, (f, g) in enumerate(((1., 1.), (f1, g1)))]; info[key] = dict(species=sp, height_m=H, radius_m=R, tris=tri); print(key, tri)
    json.dump(info, open(OUT / "_build/plants.json", "w"), indent=1)


if __name__ == "__main__": main()
