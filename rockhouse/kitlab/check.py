"""Self-check of the kit: every run filled, every piece in the envelope, counts, and the claims the report rests on.

  uv run python -m rockhouse.kitlab --check        (about 40 s)"""
from . import plan as P, profiles as F, fill, catalogue as C, machining as M, rib


def run(quick=False):
    """[(what, value, limit or expectation, ok)]"""
    R = []; add = lambda what, value, limit, ok: R.append((what, value, limit, bool(ok)))
    for name, rows in (("wall bar", F.wall_checks()), ("roof bar", F.roof_checks())):
        for what, v, lim, ok in rows: add(f"{name}: {what}", round(float(v), 2), round(float(lim), 2) if isinstance(lim, (int, float)) else lim, ok)
    T, D = C.build(); W = D["walls"]; piers = D["piers"]
    add("runs that stock lengths cannot fill (walls and piers)", sum(len(w.bad) for w in W.values()) + len(piers.bad), 0, not any(w.bad for w in W.values()) and not piers.bad)
    add("perpends with less than 9 in lap on the course below", sum(w.stacked() for w in W.values()) + piers.stacked(), 0, not any(w.stacked() for w in W.values()) and not piers.stacked())
    for name, w in W.items():
        laid = sum(l * c for (f, l), c in w.n.items() if "." not in f) + sum((36 if f.endswith(".rake") else l) * c for (f, l), c in w.n.items() if "." in f)
        add(f"{name}: inches laid = inches of run", round(laid), round(w.length), abs(laid - w.length) < 1e-6)
    skin = {l for n, w in W.items() if n.startswith("skin") for (f, l) in w.n}
    add("granite skin lengths used", sorted(skin), [18, 36], skin <= {18, 36})
    out = [t.code for t in T if not t.fits]
    add("types outside the 1.5 x 1.0 x 0.8 m envelope (declared: roof planks)", out, list(C.PRIME), sorted(out) == sorted(C.PRIME))
    add("types that fit but yield no piece from an envelope block", [t.code for t in T if t.fits and t.per_block < 1], [], all(t.per_block >= 1 for t in T if t.fits))
    add("piece types", len(T), 80, len(T) <= 80)
    add("pieces", sum(t.count for t in T), "> 0 of every type", all(t.count > 0 for t in T))
    lat = D["lattice"]; add("roof on the half-block lattice (blocks long, courses per slope)", (lat["blocks"], lat["courses"]), (40.5, 25), (lat["blocks"], lat["courses"]) == (40.5, 25))
    base = C.baseline(); b = C.by_kind(base); k = C.by_kind(C.bill(T, base), {t.code: t.fits for t in T})
    e0, e1 = sum(v["extra"] for v in b.values()), sum(v["extra"] for v in k.values())
    add("faces beyond six, kit against v2", e1, e0, e1 < 0.6 * e0)
    add("shape types, kit against v2", sum(v["types"] for v in k.values()), sum(v["types"] for v in b.values()), sum(v["types"] for v in k.values()) < 0.15 * sum(v["types"] for v in b.values()))
    c = M.classify(F.solid(F.wall_bar(F.WALL), 36, F.wall_kerf()))
    add("wall bar: faces that need the tool positioned on the piece (v2 block: 25)", c["local"][0], 6, c["local"][0] <= 6)
    add("wall bar: stone a through pass cannot remove, in3 (v2 block: 2655)", round(c["deficit"], 1), 40, c["deficit"] < 40)
    lim = P.PLANK_MPA["hall"] / P.PLANK_MPA["limit"]                              # no worse than v2's own figure for the hall, on its plain section
    for name, v in C.plank_bending().items():
        if "stayed" not in name: add("plank bending / long-term limit, " + name + " (v2 hall, plain section: %.3f)" % lim, round(v, 3), round(lim, 3), v <= lim + 1e-9)
    if not quick:
        W2, X2 = fill.shell(piers=P.PIER_X_V2, plank_z0=426)
        bad = sum(len(w.bad) for w in W2.values()); add("same filler on the unchanged v2 dimensions: runs it cannot fill (the check has teeth)", bad, "> 100", bad > 100)
        R += rib.check()
    return R


def show(R):
    for what, v, lim, ok in R: print(("ok   " if ok else "FAIL ") + f"{what}: {v}   [{lim}]")
    bad = [r for r in R if not r[3]]; print(f"{len(R) - len(bad)} of {len(R)} checks pass"); return not bad
