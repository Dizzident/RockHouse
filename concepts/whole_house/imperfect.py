"""Whole-house stability study, analysis 3: stones that are not perfect. Every bed gets a random tilt and every stone a random height error; the house settles on its high spots.
  .venv/bin/python concepts/whole_house/imperfect.py MU SEED TOL_MM ...     -> one line of JSON each
Bending in each stone from the forces that really reach it, on its box section, against the stone's bending strength (params.yaml: MOR; long-term share 0.2)."""
import json, sys
import numpy as np
import sim


def limed(M):
    """Contacts with a lime and sand bed under the fixes of 2026-12-23: the indoor sandstone and rib stones on each other and the footings, not the granite outdoors, the planks, the keys or the struts."""
    k = M.kind.astype(str); s = np.isin(k, ["sandstone_wall", "sandstone_rib"]); f = k == "footing"; o = s | f; j = np.maximum(M.j, 0); return o[M.i] & (o[j] | (M.j < 0)) & (abs(M.n[:, 2]) > .5)


def spoil(M, tol, seed, lime=None, rock=None):
    """tol (mm): the whole width of the error of a sawn face, 1/16 in either way = 3.2 mm. Gaps are measured from the first spot that touches."""
    r = np.random.default_rng(seed); t = tol / 1000; w = np.ones(len(M.a)) if lime is None else np.where(limed(M), lime / tol, 1.); w = w if rock is None else np.where(M.j < 0, rock / tol, w); nz = M.n[:, 2]; bed = abs(nz) > .5; up = np.where(nz < 0, M.i, M.j); lo = np.where(nz < 0, M.j, M.i); h = r.uniform(-t / 2, t / 2, len(M.m) + 1) * .5      # height error, half of it: the mason sorts stones by height in a course
    pid = np.unique(np.c_[M.i, M.j], axis=0, return_inverse=True)[1].ravel(); npair = pid.max() + 1; ga, gb = r.uniform(-1, 1, (2, npair)); L = np.zeros((npair, 3)); lo3 = np.full((npair, 3), 1e9); hi3 = -lo3; np.minimum.at(lo3, pid, M.pt); np.maximum.at(hi3, pid, M.pt); c = (lo3 + hi3) / 2; e = np.maximum(hi3 - lo3, .05); q = (M.pt - c[pid]) / e[pid]
    g = t / 2 * (ga[pid] * q[:, 0] + gb[pid] * q[:, 1]) + r.uniform(0, t / 8, len(pid)) - h[lo]; g *= w; a = np.full(len(M.m) + 1, 1e9); np.minimum.at(a, up[bed], g[bed]); G = np.maximum(M.g, 0).copy(); G[bed] += (g - a[up])[bed]; u = ~bed & (M.g < 1e-3); G[u] += r.uniform(0, t / 4, npair)[pid[u]]; M.g = G


def bending(M, F0):
    """Largest tension (MPa) on upright cuts through each stone, along both level axes: bending from every force on one side of the cut (thrust included) less the squeeze.
    Sections are the stone's outer box, so it is only an estimate for the sloping ring stones of the ribs."""
    n = len(M.m); b = M.box; s = np.zeros(n); f = np.r_[-F0, F0]; o = np.r_[M.i, M.j]; x = np.r_[M.pt, M.pt]; k = o >= 0; o, x, f = o[k], x[k], f[k]; zc = (b[:, 2] + b[:, 5]) / 2
    for ax in (0, 1):
        l0, l1 = b[:, ax], b[:, 3 + ax]; w = b[:, 4 - ax] - b[:, 1 - ax]; h = b[:, 5] - b[:, 2]; Z = w * h * h / 6
        for a in np.linspace(.1, .9, 9):
            c = l0 + a * (l1 - l0); q = x[:, ax] < c[o]; m = np.bincount(o[q], ((x[:, ax] - c[o]) * f[:, 2] - (x[:, 2] - zc[o]) * f[:, ax])[q], n) - M.load[:, 2] * a * (c - l0) / 2; N = -np.bincount(o[q], f[q, ax], n); s = np.maximum(s, (abs(m) / Z + N / w / h) / 1e6)
    return s


def measure(M, r):
    import yaml; q = yaml.safe_load((sim.ROOT / "params.yaml").read_text())["materials"]; s = bending(M, r["F0"]); mor = np.where(np.char.startswith(M.mat.astype(str), "granite"), q["granite"]["mor"], q["sandstone"]["mor"]); u = s / mor; p = np.linalg.norm(r["F0"], axis=1) / M.a / 1e6; out = {}
    for k in ("footing", "granite_pier", "sandstone_wall", "sandstone_rib", "sandstone_plank", "granite_plank"): v = u[M.kind == k]; out[k] = dict(n=len(v), median=round(float(np.median(v)), 3), p99=round(float(np.percentile(v, 99)), 2), over_long_term=int((v > .2).sum()), over_half=int((v > .5).sum()), breaks=int((v > 1).sum()))
    k = np.argsort(-u)[:8]; return dict(worst=[(str(M.kind[i]), str(M.code[i]), (M.cen[i] / .3048).round(1).tolist(), round(float(u[i]), 2)) for i in k], use_of_MOR=out, contact_MPa=dict(p50=round(float(np.median(p[p > 0])), 2), p99=round(float(np.percentile(p[p > 0], 99)), 1), max=round(float(p.max()), 1)), touching=round(float((p > 0).mean()), 2)), u


if __name__ == "__main__":
    mu, seed = float(sys.argv[1]), int(sys.argv[2])
    for a in sys.argv[3:]:                                    # TOL, or TOL:LIME, or TOL:LIME:ROCK: stones sawn to TOL, the lime beds leaving LIME of it; the rock under the footings trimmed to ROCK, with no levelling layer
        tol, lime = (*map(float, a.split(":")), None)[:2]; rock = float(a.split(":")[2]) if a.count(":") > 1 else None
        M = sim.house(mu); M.mat = np.load(sim.OUT / "blocks.npz")["mat"]
        if tol: spoil(M, tol, seed, lime, rock)
        r = M.run(settle=5.); d = np.linalg.norm(r["u"], axis=1) * 1000; R, u = measure(M, r); print(json.dumps(dict(tol_mm=tol, lime_mm=lime, rock_mm=rock, seed=seed, mu=mu, speed=round(r["speed"], 5), settle_mm=[round(float(v), 1) for v in np.percentile(d, [50, 99, 100])], **R)), flush=True); np.savez_compressed(sim.OUT / f"imperfect_{tol:g}{f'l{lime:g}' if lime else ''}{f'r{rock:g}' if rock else ''}_{seed}_{mu:g}.npz", use=u, F0=r["F0"], u=r["u"])
