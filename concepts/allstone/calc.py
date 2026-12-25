"""Strength of the all-stone roof and walls with no steel at all: ribs, cross walls, gables, long walls. Writes results.json, which rockhouse.calcs.checks reads.
Run: .venv/bin/python concepts/allstone/calc.py   (about a minute on 9 processors). Friction 0.6 is the design value; 0.5 is the poor case."""
import os
os.environ.setdefault("OMP_NUM_THREADS", "1")
import json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
OUT = Path(__file__).with_name("results.json"); A = .123; AMP = 1.5; r2 = lambda v: None if v is None else round(float(v), 3)


def rib(nm, mu):
    from rockhouse.calcs import ribblocks as R
    a = dict(wing=R.WING, hall=R.HALL)[nm]; D = (4, 6, 8, R.I20)
    return dict(starts=[r2(max(R.cap(**a, mu=mu, SG=s, amp=AMP, snow=(.8, .8), decto=d) or 0 for d in D)) for s in (1, -1)], hand_over=[R.need(a, mu, A, AMP, s) for s in (1, -1)])


def gravity(nm):
    from rockhouse.calcs import ribblocks as R
    a = dict(wing=R.WING, hall=R.HALL)[nm]; C = {"dead": {}, "dead and full snow": dict(snow=(3.2, 3.2)), "1.25D + 1.5S, south": dict(snow=(4.8, 0), gd=1.25), "1.25D + 1.5S, north": dict(snow=(0, 4.8), gd=1.25), "dead and 10,000-year snow, south": dict(snow=(5.5, 0)), "dead and 10,000-year snow, both": dict(snow=(5.5, 5.5)), "1.25D + 1.5S, both": dict(snow=(4.8, 4.8), gd=1.25)}
    return {k: dict(friction=R.least_friction(**a, **v, decto=8), safety=R.gsf(0., mu=.4, **a, **v, decto=8) or None, safety_06=R.gsf(0., mu=.6, **a, **v, decto=8)) for k, v in C.items()}


def wall(w, H):
    from rockhouse.model import House
    from rockhouse.pieces import Shell
    from rockhouse.calcs import wallblocks as B
    import toe
    b, C, fix = B.ready(Shell(House()), w); T = 11.5 if w[0] == "C" else 5.5; rw = 31.6 * T * B.F * 50 * B.F; props = [(-.4 if s == 0 else 50.4, 21 * k / 12 + .3, 200 / 7) for s in (0, 1) for k in range(8, 15)]; out = {}
    for mu in (.6, .5):
        R = 1.46 * H["wing", mu] + H["hall", mu] if w[0] == "C" else 1.54 * H["wing", mu]; f = lambda **k: [r2(B.solve(w, s, mu, R=R, roofw=rw, roofself=rw, B=b, C=C, fix=fix, **k)) for s in (-1, 1)]
        out[str(mu)] = dict(hand_over=round(R), alone=f(), **({"with_pier": f(pier=props)} if w[0] == "C" else {}), rock_kpa=toe.wall(w, mu, R))
    return out


def rock(nm, mu):
    """The push (kN) a rib hands over when its footings may press the rock no harder than the limit in params.yaml."""
    import toe
    from rockhouse.model import House
    S = {"dead": (0, 0), "full snow": (3.2, 3.2), "snow south": (3.2, 0), "snow north": (0, 3.2), "10,000-year snow": (5.5, 5.5), "10,000-year snow, south": (5.5, 0), "10,000-year snow, north": (0, 5.5)}
    p = House().p; L = float(p["rock_bearing_kpa"] if mu > .55 else p["rock_quake_poor_kpa"]); return dict(limit=L, gravity={k: toe.pier(nm, .4, snow=s, rest=True)["at_rest"] for k, s in S.items()}, **toe.pier(nm, mu, L))


def long(face):
    from rockhouse.model import House
    from rockhouse.pieces import Shell
    from rockhouse.calcs import longwall as G
    P = G.pieces(Shell(House())); g = lambda *a, **k: [r2(v) if isinstance(v, float) else None for v in (G.wall(P, face, *a, push=s, **k) for s in (1, -1))]
    return {"0.6 packed": g(.6, 1.5), "0.5 packed": g(.5, 1.5), "0.5 packed, a quarter of the roof on the piers": g(.5, 1.5, lost=.25), "0.6 open": g(.6, 1.5, heads=False), "0.5 open": g(.5, 1.5, heads=False), "0.5 open, a quarter of the roof on the piers": g(.5, 1.5, heads=False, lost=.25)}


def main():
    from rockhouse.calcs.checks import stone_stamp
    from rockhouse.calcs.longwall import gable_strip
    from rockhouse.model import House
    with ProcessPoolExecutor(9) as X:
        rb = {(n, m): X.submit(rib, n, m) for n in ("wing", "hall") for m in (.6, .5)}; rk = {k: X.submit(rock, *k) for k in rb}; gr = {n: X.submit(gravity, n) for n in ("wing", "hall")}; lg = {f: X.submit(long, f) for f in "SN"}
        rb = {k: v.result() for k, v in rb.items()}; rk = {k: v.result() for k, v in rk.items()}; H = {k: max(*(q[0] for q in v["hand_over"]), rk[k]["south"], rk[k]["north"]) for k, v in rb.items()}; wl = {w: X.submit(wall, w, H) for w in ("CW", "CE", "W", "E")}
        res = dict(stamp=stone_stamp(House()), demand=A, roof_factor=AMP, rib={f"{n} {m}": v for (n, m), v in rb.items()}, rock={f"{n} {m}": v for (n, m), v in rk.items()}, gravity={k: v.result() for k, v in gr.items()}, wall={k: v.result() for k, v in wl.items()}, long={k: v.result() for k, v in lg.items()},
                   gable_strip=dict(free=r2(gable_strip(66.7)), tied=r2(gable_strip(24, z0=-99., top=-99.))))
    old = json.loads(OUT.read_text()) if OUT.exists() else {}
    for k in ("shake", "shake_bay"):
        if k in old: res[k] = old[k]                                              # shake.py's own results
    OUT.write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1))


if __name__ == "__main__": main()
