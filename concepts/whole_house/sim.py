"""Whole-house stability study, step 2: the house of geometry.py on the simulator of dem.cu. `python concepts/whole_house/sim.py check` runs the textbook cases.
Sizes in metres, newtons, kilograms. The floors, the skins and the snow are weights on the stones that carry them: they brace nothing (the stone-only rule)."""
import ctypes, json, os, subprocess, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT)); OUT = Path(os.environ.get("WH_OUT") or ROOT / "out/whole_house"); G = 9.81; F = .3048
KN, KT, BETA = 5e9, .4, 1e-4        # joint stiffness (Pa/m, ASSUMED: sawn dry joints 1 to 10 GPa/m), shear share, damping of the joints (s): about 0.3% at 10 Hz, so friction does the damping
_so, _cu = OUT / "dem.so", Path(__file__).with_name("dem.cu")
if not _so.exists() or _so.stat().st_mtime < _cu.stat().st_mtime: OUT.mkdir(parents=True, exist_ok=True); subprocess.run(["nvcc", "-O3", "-shared", "-Xcompiler", "-fPIC", "-o", str(_so), str(_cu)], check=True)
C = ctypes.CDLL(str(_so)); f4 = lambda a: np.ascontiguousarray(a, np.float32); p = lambda a: a.ctypes.data_as(ctypes.c_void_p) if a is not None else None; cf = ctypes.c_float


class Model:
    """m, cen, inertia, load (N, standing), extra mass is in m; contacts i, j (-1: the rock), point, normal (i to j), area, opening."""
    def __init__(s, m, cen, inertia, load, i, j, pt, n, a, g, mu=.6):
        s.m, s.cen, s.I, s.load, s.i, s.j, s.pt, s.n, s.a, s.g = (np.array(q) for q in (m, cen, inertia, load, i, j, pt, n, a, g)); s.mu = np.full(len(s.a), mu, float); s.kn = np.full(len(s.a), KN); s.off = np.zeros(len(s.m), np.uint8)

    def weigh(s, wmax=3e4):
        """Small stones between stiff faces (7 kg deck keys, thin struts) would set a time step of a microsecond. They get more inertia, never more weight, until wmax (rad/s).
        Returns (stones touched, tonnes of false mass)."""
        k = s.kn * s.a; K = np.zeros(len(s.m)); T = np.zeros(len(s.m)); live = np.ones(len(k), bool)
        for q, o in ((s.i, live), (s.j, s.j >= 0)): r2 = ((s.pt[o] - s.cen[q[o]]) ** 2).sum(1); np.add.at(K, q[o], k[o]); np.add.at(T, q[o], k[o] * r2)
        m0 = s.m.copy(); s.m = np.maximum(s.m, 2 * K / wmax ** 2); lam = np.linalg.eigvalsh(s.I)[:, 0]; add = np.maximum(0, 2 * T / wmax ** 2 - lam); s.I = s.I + add[:, None, None] * np.eye(3); return int(((s.m > m0) | (add > 0)).sum()), round((s.m - m0).sum() / 1000, 1)

    def freq(s):
        k = s.kn * s.a; K = np.zeros(len(s.m)); T = np.zeros(len(s.m)); live = np.ones(len(k), bool); lam = np.linalg.eigvalsh(s.I)[:, 0]
        for q, o in ((s.i, live), (s.j, s.j >= 0)): r2 = ((s.pt[o] - s.cen[q[o]]) ** 2).sum(1); np.add.at(K, q[o], k[o]); np.add.at(T, q[o], k[o] * r2)
        return np.sqrt(2 * np.maximum(K / s.m, T / lam))

    def dt(s):
        w = s.freq().max(); z = BETA * w / 2; return .84 * 2 / w * (np.sqrt(1 + z * z) - z)            # .7 until 2026-12-24: same answers to .95 of the limit

    def run(s, rec=None, dr=.005, settle=2., tail=1., damp=6., watch=(), every=.01, stop=30, dt=None, state=None, drop=()):
        dt = dt or s.dt(); nb, nc = len(s.m), len(s.a); jj = np.maximum(s.j, 0); kn = np.where(s.off[s.i] | ((s.j >= 0) & (s.off[jj] > 0)), 0, s.kn); ev = max(1, int(every / dt)); na = 0 if rec is None else len(rec); nr = int((na * dr + tail) / dt) if na else 0
        path = np.zeros((nr // ev + 2, max(1, len(watch)), 3), np.float32); u, q, mx, pk, F0, sp = np.zeros((nb, 3), np.float32), np.zeros((nb, 4), np.float32), np.zeros(nb, np.float32), np.zeros(nc, np.float32), np.zeros((nc, 3), np.float32), cf(0); st = np.zeros(13 * nb + 3 * nc, np.float32)
        r = [f4(x) for x in (s.m, np.linalg.inv(s.I).reshape(nb, 9), s.load, s.pt - s.cen[s.i], np.where((s.j >= 0)[:, None], s.pt - s.cen[jj], 0), s.n, s.a, np.maximum(s.g, 0), kn, s.mu, np.zeros((1, 3)) if rec is None else rec)]; I, J, W = (np.ascontiguousarray(x, np.int32) for x in (s.i, s.j, watch if len(watch) else [0]))
        e = C.run(nb, nc, p(r[0]), p(r[1]), p(r[2]), p(np.ascontiguousarray(s.off)), p(I), p(J), p(r[3]), p(r[4]), p(r[5]), p(r[6]), p(r[7]), p(r[8]), p(r[9]), cf(KT), cf(BETA), cf(dt), cf(settle), cf(damp), p(r[10]), na, cf(dr), cf(tail), len(watch), p(W), ev, p(path), p(u), p(q), p(mx), p(pk), p(F0), ctypes.byref(sp), int(stop), p(None if state is None else f4(state)), p(st), len(drop), p(np.ascontiguousarray(drop if len(drop) else [0], np.int32)))
        if e < 0: raise RuntimeError("simulator failed")
        return dict(stopped=bool(e), dt=dt, u=u, q=q, max=mx, peak=pk, F0=F0, speed=sp.value, path=path[: nr // ev + 1], state=st, left=None if state is None else u - np.asarray(state[: 13 * nb]).reshape(nb, 13)[:, :3], every=ev * dt)


def house(mu=.6, snow_kpa=.8, floors=True, live=0.):
    z = np.load(OUT / "blocks.npz"); from rockhouse.model import House; from rockhouse.pieces import Shell
    h = House(); S = Shell(h); m0 = z["vol"] * z["gamma"] / G * 1000; m = m0.copy(); load = np.zeros((len(m), 3)); load[:, 2] = -m0 * G; kind, part, box, cen = z["kind"], z["part"], z["box"], z["cen"]; info = {}
    from scipy.spatial import cKDTree
    def put(i, kg, down=True): m[i] += kg; load[i, 2] -= kg * G * down
    # the roof skin on the planks under it
    pl = np.nonzero(np.char.endswith(kind.astype(str), "plank"))[0]; tp = cKDTree(np.c_[cen[pl][:, :2]]); w = 0
    bars = []                                                 # bay-long bars (over 60 in) do not rest at their middle: each plate's share goes to the plank its foot stands on
    if S.kit.bay:
        from rockhouse.calcs.bayroof import facts
        Fc = facts(h); bars = [(i, b) for i, b in enumerate(Fc["bars"]) if b["n"] > 60]
        for i, b in bars:
            mine = [p for p in Fc["plates"] if p["bar"] == i]
            for p in mine:
                c = np.array(S.F[p["side"]].at(p["u"], p["foot"], 0))[:2, 3] / 12 * F; near = np.nonzero((box[pl][:, 0] <= c[0]) & (c[0] <= box[pl][:, 3]))[0]
                kg = b["weight"] / G * 1000 / len(mine); put(pl[near[np.argmin(np.abs(cen[pl][near, 1] - c[1]))]], kg); w += kg
    moved = {b["piece"] for _, b in bars}; assert len(moved) == len(bars), "two bars under one key"
    for q in S.P:
        if q.part in ("granite_roof_S", "granite_roof_N", "granite_struts", "roof_strips", "granite_eave", "granite_verge", "granite_ridge") and q.kind != "granite_plank":
            b = np.array(q.m.bounding_box()) * F; c = (b[:3] + b[3:]) / 2; kg = q.m.volume() * F ** 3 * 26.5 / G * 1000
            if (q.kind, str(q.key)) in moved: continue
            put(pl[tp.query(c[:2])[1]], kg); w += kg
    info["roof skin t"] = w / 1000; pa = (box[pl][:, 3] - box[pl][:, 0]) * (box[pl][:, 4] - box[pl][:, 1]); 
    for i, a in zip(pl, pa): put(i, a * snow_kpa * 1000 / G)
    info["snow t"] = pa.sum() * snow_kpa / G
    # the wall skin: it stands on its own plinth, the wall holds it sideways
    wl = np.nonzero((kind == "sandstone_wall") | (kind == "sandstone_rib"))[0]; tw = cKDTree(cen[wl]); w = 0
    for q in S.P:
        if q.kind in ("granite_wall", "granite_head", "granite_sill", "granite_baffle", "granite_tie") and (q.code or "")[:2] not in ("PS", "PZ"): b = np.array(q.m.bounding_box()) * F; kg = q.m.volume() * F ** 3 * 26.5 / G * 1000; put(wl[tw.query((b[:3] + b[3:]) / 2)[1]], kg, False); w += kg
    info["wall skin t"] = w / 1000
    # floors: each long steel beam hands half of its strip to the stone under each end
    w = 0
    if floors:
        import shapely; from shapely.geometry import box as bx
        st = [np.array(q.m.bounding_box()) * F for q in S.P if q.kind == "steel"]; st = [b for b in st if b[5] - b[2] < 1. and max(b[3] - b[0], b[4] - b[1]) > 3]; A = 112 * 50 * F * F; D = h.p["dead"]
        for lev, dl in ((0, D["main_floor"]), (14, D["floor"]), (28, D["attic"])):
            B = [b for b in st if lev * F - 1.1 < b[5] < lev * F + .3]; Lt = sum(max(b[3] - b[0], b[4] - b[1]) for b in B)
            for b in B:
                ax = 0 if b[3] - b[0] > b[4] - b[1] else 1; kg = A * (dl + D["partitions"] + live) * 1000 / G * (b[3 + ax] - b[ax]) / Lt / 2
                for e in (b[ax] + .1, b[3 + ax] - .1): c = (b[:3] + b[3:]) / 2; c[ax] = e; c[2] = b[2] - .2; put(wl[tw.query(c)[1]], kg); w += kg
    info["floors t"] = w / 1000
    # what stands on the rock: every stone with nothing under it
    ci, cj, cn = z["ci"], z["cj"], z["cn"]; under = np.zeros(len(m), bool); under[ci[cn[:, 2] < -.5]] = True; under[cj[cn[:, 2] > .5]] = True; low = np.nonzero(~under)[0]; gi, gp, ga = [], [], []; info["on the rock"] = 0; info["hanging"] = []
    for i in low:
        b = box[i]
        if b[2] > .05: info["hanging"].append((str(kind[i]), str(z["code"][i]), (b / F).round(1).tolist())); continue
        info["on the rock"] += 1; X, Y = np.linspace(b[0], b[3], 4), np.linspace(b[1], b[4], 4)
        for x in X:
            for y in Y: gi.append(i); gp.append((x, y, b[2])); ga.append((b[3] - b[0]) * (b[4] - b[1]) / 16)
    ng = len(gi); M = Model(m, cen, z["inertia"] * (z["gamma"] / G * 1000)[:, None, None] * (m / m0)[:, None, None], load, np.r_[ci, gi], np.r_[cj, np.full(ng, -1)], np.r_[z["cp"], gp], np.r_[cn, np.tile([0, 0, -1.], (ng, 1))], np.r_[z["ca"], ga], np.r_[z["cg"], np.zeros(ng)], mu)
    M.kind, M.part, M.code, M.key, M.box, M.info, M.m0 = kind, part, z["code"], z["key"], box, info, m0; info["stone t"] = m0.sum() / 1000; info["total t"] = m.sum() / 1000; info["false mass"] = M.weigh(); return M


def settled(mu=.6, tag="", change=None, **k):
    """The house at rest under its standing loads, kept in out/whole_house: (model, state). change(model): what is different about it, named by tag."""
    M = house(mu, **k); change and change(M); import hashlib; h = hashlib.sha1(_cu.read_bytes() + b"".join(np.ascontiguousarray(q).tobytes() for q in (M.m, M.load, M.pt, M.g, M.kn, M.mu, M.a))).hexdigest()[:12]; q = OUT / f"rest_{tag}{h}.npy"
    if q.exists(): return M, np.load(q)
    r = M.run(settle=4.); st = r["state"]; M.rest = r
    if np.abs(r["u"]).max() > .1 or r["speed"] > 2e-3: raise RuntimeError(f"does not come to rest: moved {np.abs(r['u']).max():.3f} m, speed {r['speed']:.4f}")
    st[: 13 * len(M.m)].reshape(-1, 13)[:, 3:9] = 0; np.save(q, st); return M, st


def vanish(M, st, idx, n=600, look=120, apart=16., group=8):
    """Take out each stone of idx: up to `group` at once, at least `apart` ft from each other, for a short look; alone for n steps of 5 ms wherever more than one other moves 5 mm.
    Gives (stone, moves of every stone in m). Against 195 full runs one by one this gave every count right; looser settings did not (2026-12-24)."""
    f = M.cen / F; run = lambda g, k: (lambda d: (d.__setitem__(g, 0), d)[1])(np.linalg.norm(M.run(np.zeros((k, 3)), dr=.005, settle=0, tail=0, state=st, drop=[int(q) for q in g], stop=False)["left"], axis=1)); left = [int(i) for i in idx]
    while left:
        g = []
        for i in list(left):
            if len(g) < group and all(np.linalg.norm(f[i] - f[q]) > apart for q in g): g.append(i); left.remove(i)
        d = run(g, look); who = np.array(g)[np.argmin(np.linalg.norm(f[:, None] - f[g][None], axis=2), axis=1)]
        for i in g: e = np.where(who == i, d, 0); yield i, (run([i], n) if (e > .005).sum() > 1 and look < n else e)


def slab(sizes, mu=.6, tilt=0.):
    """A stack of boxes (b, d, h) on the rock."""
    m, c, I, L, i, j, P, N, A = [], [], [], [], [], [], [], [], []; z = 0
    for k, (b, d, h) in enumerate(sizes):
        w = b * d * h * 2500; m.append(w); c.append((0, 0, z + h / 2)); I.append(np.diag([d * d + h * h, b * b + h * h, b * b + d * d]) * w / 12); L.append((w * G * np.sin(tilt), 0, -w * G * np.cos(tilt)))
        for x in (-b / 2, b / 2):
            for y in (-d / 2, d / 2): i.append(k); j.append(k - 1); P.append((x, y, z)); N.append((0, 0, -1)); A.append(b * d / 4)
        z += h
    return Model(m, c, I, L, i, j, P, N, A, np.zeros(len(A)), mu)


def check():
    R = []; say = lambda n, got, want: (R.append(abs(got / want - 1)), print(f"{n}: {got:.4g}, theory {want:.4g} ({100 * (got / want - 1):+.1f}%)"))
    ramp = lambda M, amax: M.run(np.c_[np.linspace(0, amax, 1001), np.zeros((1001, 2))], dr=.01, settle=1, tail=.0, watch=[len(M.m) - 1], every=.01, stop=False)
    M = slab([(1, 1, .3)], .6); r = ramp(M, 1. * G); say("a flat block starts to slide at (g)", np.argmax(abs(r["path"][:, 0, 0] - r["path"][0, 0, 0]) > .003) * r["every"] / 10, .6)
    M = slab([(.6, 1, 2.4)], .7); r = ramp(M, .5 * G); say("a tall block starts to tip at (g)", np.argmax(abs(r["path"][:, 0, 0] - r["path"][0, 0, 0]) > .003) * r["every"] / 10 * .5, .25)
    M = slab([(.6, 1, .6)] * 4, .7); r = ramp(M, .5 * G); say("the same block sawn in four, dry", np.argmax(abs(r["path"][:, 0, 0] - r["path"][0, 0, 0]) > .003) * r["every"] / 10 * .5, .25)
    # Housner 1963: a block let go from a lean th0 comes upright after T/4 = acosh(1 / (1 - th0 / al)) / p, p = sqrt(3 g / 4 R)
    b, H = .3, 1.2; al = np.arctan(b / H); Rr = np.hypot(b, H); pp = np.sqrt(3 * G / 4 / Rr); th0 = .3 * al; want = np.arccosh(1 / (1 - th0 / al)) / pp
    M = slab([(.6, 1, 2.4)], .9); a = np.zeros((2000, 3)); a[:, 0] = 0; a0 = .4 * G; n = 0; push = 60; a[20:20 + push, 0] = a0; r = M.run(a, dr=.005, settle=1, tail=0, watch=[0], every=.001, stop=False); x = r["path"][:, 0, 0] - r["path"][0, 0, 0]; t = np.arange(len(x)) * r["every"]; k = np.argmax(abs(x)); top = abs(x[k]) / (H * 1.0); z = k + np.argmax(abs(x[k:]) < .02 * abs(x[k])); want = np.arccosh(1 / (1 - top / al)) / pp; say(f"the tipped block (lean {top / al:.2f} of its limit) falls back in (s)", t[z] - t[k], want)
    M = slab([(1, 1, 1)] * 5); r = M.run(settle=2); f = np.bincount(M.i, r["F0"][:, 2], 5); say("weight on the rock under five blocks (kN)", abs(f[0]) / 1000, 5 * 2500 * G / 1000); return max(R)


if __name__ == "__main__":
    if sys.argv[1:] == ["check"]: print("worst", check())
