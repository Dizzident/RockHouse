"""First checks of the small buildings, with v3's own test code (checks.py, shake.py, rules.py, the block simulator).
`python concepts/small_building/check.py NAME [rest quake more wind hand]`   NAME: A B C, and A_piers (the fallback for A). The seat of A is left out: it stands on the floor, which is not modelled."""
import math, sys
import numpy as np
import shell as SH
from shell import B, F, M_
import checks, rules
from shake import rest, shake, where
import imperfect, lose, quake, sim
from collections import Counter


def one_out(name):
    """Every stone in turn taken out, as v3's lose.py does it: what falls clear is taken away too and the rest run again."""
    h = SH.closed(SH.build(name, False), name); M = B.model(h); ok, u, r, st = rest(M); out = []
    for i, d in sim.vanish(M, st, list(range(len(M.m))), 200, group=2, apart=30.):
        w = [int(q) for q in np.flatnonzero(d > .05)]; fell, most, steps = lose.follow(M, st, [i]) if w else ([], float(d.max()), [])
        out.append((len(fell), str(M.code[i]), (M.cen[i] / F).round(0).astype(int).tolist(), round(float(M.m0[fell].sum() / 1000), 1), dict(Counter(M.code[fell].tolist())), steps))
    out.sort(key=lambda q: -q[0])
    print(f"{name}: {len(out)} stones taken out in turn (at rest {ok}); {sum(o[0] > 0 for o in out)} bring others down, {sum(o[0] > 2 for o in out)} more than two. How many come down: {dict(sorted(Counter(o[0] for o in out).items()))}")
    for o in out[:8]: print("    taken", o[1], o[2], "-> down", o[0], f"stones, {o[3]} t", o[4], o[5])


def pile(d, h, W, arm, sides=(), held=.003, ridge_at=(1.7, 2.5)):
    """The stack as four blocks, d ft deep across the gable wall and 1.8 ft along it, h ft tall, W kN, on a wall M_ wide whose outer face lies `arm` ft from the stack's middle.
    sides: -1 and +1, where a ridge stone's end stands `held` m from the stack (parts.py pile() of v3): it cannot give way there."""
    C = sim.slab([(d * F, 1.8 * F, h * F / 4)] * 4, .6); k = W * 1000 / 9.81 / C.m.sum(); C.m *= k; C.I *= k; C.load *= k
    e = C.j == -1; C.pt[e, 0] = np.where(C.pt[e, 0] < 0, -arm * F, (M_ - arm) * F)
    P = [(1, s * d / 2 * F, y * .9 * F, z * F, s) for s in sides for z in ridge_at for y in (-1., 1.)]
    if P:
        n = len(P); q = lambda a, b: np.concatenate([a, b]); C.i, C.j, C.pt, C.n = q(C.i, [p[0] for p in P]), q(C.j, [-1] * n), q(C.pt, [p[1:4] for p in P]), q(C.n, [[p[4], 0, 0] for p in P]); C.a, C.g, C.kn, C.mu = q(C.a, [C.a[0]] * n), q(C.g, [held] * n), q(C.kn, [C.kn[0]] * n), q(C.mu, [.6] * n)
    return C


def chimney(name):
    """The stack shaken by what the ridge of its building does in the 3.15x earthquakes, and pushed by the wind (by hand, as a rigid block tipping about a face of the gable wall)."""
    from scipy.signal import butter, filtfilt
    import fit
    h = SH.closed(SH.build(name, False), name); M = B.model(h); ok, u, r, st = rest(M); ridge = int(np.flatnonzero(M.kind == "ridge")[0]); Wr = M.m0[ridge] * 9.81e-3
    boxes = fit.chimney(name, h); z0 = min(c[2] for c in boxes); H = max(c[5] for c in boxes) - z0; top = max(p["m"].bounding_box()[5] for p in h.S); deep = boxes[0][3] - boxes[0][0]; vol = sum((c[3] - c[0]) * (c[4] - c[1]) * (c[5] - c[2]) for c in boxes) * F ** 3; Wn = vol * 26.5; Wo = Wn * 1.8 / deep
    cases = [("1.8 ft deep, on the middle of the wall, ridge both sides (v3's rule as it stands)", 1.8, Wo, M_ / 2, (-1, 1)), ("1.8 ft deep, on the middle of the wall, ridge on the inner side only (a gable end)", 1.8, Wo, M_ / 2, (1,)),
             (f"{deep:.1f} ft deep, flush with the wall's outer face, ridge on the inner side (as drawn)", deep, Wn, deep / 2, (1,))]
    res = [[] for _ in cases]; peaks = []
    for rec in range(7):
        a = quake.motion(rec)[:2600] * 3.15; R = M.run(a, dr=quake.DT, settle=0, tail=1, state=st.copy(), watch=[ridge], every=quake.DT, stop=False); x = R["path"][:len(a), 0, :].astype(float); b_, a_ = butter(4, 20 * 2 * R["every"]); acc = a[:len(x)] + filtfilt(b_, a_, np.gradient(np.gradient(x, R["every"], axis=0), R["every"], axis=0), axis=0); peaks.append(np.abs(acc).max(0) / 9.81)
        for k, (_, dd, W, arm, sides) in enumerate(cases):
            R2 = pile(dd, H, W, arm, sides).run(acc, dr=R["every"], settle=1, tail=1, stop=False); res[k].append((R2["max"].max() * 1000, np.linalg.norm(R2["u"], axis=1).max() * 1000))
    print(f"{name} chimney: {H:.1f} ft over its seat, {max(c[5] for c in boxes) - top:.1f} ft over the ridge. Ridge in the 3.15x earthquakes: peak along the ridge {max(p[0] for p in peaks):.2f} g, across {max(p[1] for p in peaks):.2f} g")
    q = .613 * (275 / 3.6) ** 2 / 1000; above = max(c[5] for c in boxes) - top + 1.0; force = 1.4 * q * above * F * 1.8 * F; over = force * (H - above / 2) * F; hold = (2.1) * F
    for (what, dd, W, arm, sides), v in zip(cases, res):
        out, inn = W * arm * F, W * (M_ - arm) * F
        print(f"  {what}: {W:.0f} kN. 7 quakes: most {max(x[0] for x in v):.0f} mm, left {max(x[1] for x in v):.0f} mm, fell in {sum(x[0] > 300 for x in v)}. Wind 275 km/h tips with {over:.1f} kNm: outward its weight holds {out:.1f} ({out / over:.1f} times){'' if -1 not in sides else f', a ridge stone outside would have to give {max(over - out, 0) / hold:.1f} kN'}; inward its weight holds {inn:.1f}, so the inner ridge stone gives {max(over - inn, 0) / hold:.1f} kN")
    print(f"  the ridge stone weighs {Wr:.0f} kN and by friction 0.6 holds {0.6 * Wr:.0f} kN before it slides")


def at_rest_and_quakes(name):
    h = SH.closed(SH.build(name, False), name); M = B.model(h); ok, u, r, st = rest(M, 5.); f = np.linalg.norm(r["F0"], axis=1) / M.a / 1e6; q = imperfect.bending(M, r["F0"]) / 10.3
    print(f"{name}: {len(M.m)} stones, {M.m0.sum() / 1000:.0f} t. At rest {ok}: most {u.max() * 1000:.1f} mm, joints to {f.max():.1f} MPa, bending / strength: slabs {q[M.kind == 'slab'].max():.3f}, worst stone {q.max():.3f} ({M.code[np.argmax(q)]})", flush=True)
    for sc in (3.15, 7.):
        res = []
        for rec in range(7):
            d, L, stopped = shake(M, st, rec, sc); res.append((d.max() * 1000, L.max() * 1000, int((d > .3).sum()), stopped, where(M, d, 2)))
        print(f"  {sc}x, records 0-6: most {min(x[0] for x in res):.0f} to {max(x[0] for x in res):.0f} mm, left {max(x[1] for x in res):.0f} mm, stones moved over 0.3 m {[x[2] for x in res]}, stopped early {sum(x[3] for x in res)}; worst {max(res)[4]}", flush=True)


def more(name):
    checks.House = lambda **k: SH.closed(SH.Shell(**k), name); kw = SH.DESIGNS[name]; k = 1
    cases = {"snow 5.5 kPa": dict(snow=lambda x, y: 5.5), "snow 5.5 kPa, north slope only": dict(snow=lambda x, y: 5.5 * (y > SH.DESIGNS[name]['D'] * M_ / 2)), "beds 3.2 mm out, no lime, shaken 2.1x": dict(spoil=(3.2, 1), quake=(1, 2.1)),
             "beds 3.2 mm out, no lime, shaken 2.1x, draw 2": dict(spoil=(3.2, 2), quake=(4, 2.1)), "friction 0.4, shaken 3.15x": dict(mu=.4, quake=(0, 3.15)), "worn 87 mm, shaken 3.15x": dict(worn=.285, quake=(1, 3.15)), "one slab cracked through, shaken 3.15x": dict(crack=[("S", 0, 1)], quake=(1, 3.15))}
    for n, c in cases.items(): checks.case(f"{name} {n}", kw, **c)


def wind(name, cp):
    """Suction of cp times the wind's pressure on the face of every roof slab that shows, pulling straight out from the slope."""
    h = SH.closed(SH.build(name, False), name); out = []
    for v in range(150, 451, 25):
        M = B.model(h); p = .613 * (v / 3.6) ** 2 * cp
        for i, s in enumerate(h.S):
            if s["kind"] not in ("slab", "ridge"): continue
            b = s["m"].bounding_box(); A = (b[3] - b[0]) * h.r * math.sqrt(2) * F * F * (1 if s["kind"] == "slab" else .8); c = (b[1] + b[4]) / 2
            n = np.array([0., 0., 1.]) if s["kind"] == "ridge" else np.array([0., -1. if c < h.D / 2 else 1., 1.]) / math.sqrt(2); M.load[i] += p * A * n
        r = M.run(settle=4.); u = np.linalg.norm(r["u"], axis=1) * 1000; print(f"  {name} wind {v} km/h, suction {cp}: most {u.max():.0f} mm, speed {r['speed']:.1e}, {M.code[np.argmax(u)]}", flush=True)
        if u.max() > 50: return v
    return None


def hand(name):
    h = SH.build(name, False); E = SH.eaves(h, name)
    if E:
        b = E[0]["m"].bounding_box(); d = (b[4] - b[1]) * F
        for what, dd in (("new", d), ("worn 87 mm", d - .087)): print(f"  {name} eave strip by hand, {dd * 1000:.0f} mm deep, {what}: the wind that would slide it (pressure coefficient 1.3, friction 0.6, lime not counted) {math.sqrt(.6 * dd * 26.5 * 1000 / 1.3 / .613) * 3.6:.0f} km/h")
    L = (SH.DESIGNS[name]["bay"] - 1) * M_
    for t in (.75, .9):
        v = {what: rules.slab(L, t, h.w, h.b, sn, worn) / 10.3 for what, sn, worn in (("own weight, for ever", 0, 0), ("worn 30 mm", 0, 30 / 304.8), ("worn 87 mm", 0, 87 / 304.8), ("new, with 5.5 kPa snow", 5.5, 0), ("worn 87 mm with snow", 5.5, 87 / 304.8))}
        print(f"  {name} slab by hand, span {L:.1f} ft, {t * 304.8:.0f} mm thick, share of breaking strength: " + ", ".join(f"{k} {x:.0%}" for k, x in v.items()))


if __name__ == "__main__":
    n = sys.argv[1]; what = sys.argv[2:] or ["rest", "more", "wind", "hand"]
    if "hand" in what: hand(n)
    if "rest" in what: at_rest_and_quakes(n)
    if "more" in what: more(n)
    if "lose" in what: one_out(n)
    if "chimney" in what: chimney(n)
    if "wind" in what: print(f"{n}: first speed with something moved over 50 mm: {wind(n, 2.0 if n.startswith('A') else 1.5)} km/h")
