"""uv run python -m rockhouse.kitlab [--check | --rib | --machining | --json FILE | --v2]"""
import json
import sys
from . import catalogue as C, check, machining as M, rib


def table(T):
    print(f"{'code':8s} {'kind':16s} {'count':>6s} {'length x section, in':24s} {'ft3':>6s} {'faces':>5s} {'hand':4s} {'basis':8s} {'spare in':>8s} {'per block':>9s} {'yield':>5s}  name")
    for t in T:
        fit = f"{t.margin:8.1f}" if t.fits else "   prime"
        print(f"{t.code:8s} {t.kind:16s} {t.count:6d} {' x '.join('%g' % d for d in t.dims):24s} {t.ft3:6.2f} {t.faces:5d} {'yes' if t.chiral else '':4s} {t.basis:8s} {fit} {t.per_block:9d} {t.block_yield:5.2f}  {t.name}")


def kinds(base, kit, T):
    b = C.by_kind(base); k = C.by_kind(kit, {t.code: t.fits for t in T}); tot = lambda d, f: sum(v[f] for v in d.values())
    print(f"\n{'kind':16s} {'types':>11s} {'programs':>11s} {'pieces':>13s} {'ft3':>15s} {'faces > 6':>15s} {'in envelope':>13s}     (v2 -> kit)")
    for kind in sorted(set(b) | set(k)):
        x, y = b.get(kind), k.get(kind); z = dict(types=0, programs=0, pieces=0, ft3=0, extra=0, fit=0); x, y = x or z, y or z
        print(f"{kind:16s} {x['types']:5d}->{y['types']:4d} {x['programs']:5d}->{y['programs']:4d} {x['pieces']:6d}->{y['pieces']:5d} {x['ft3']:7.0f}->{y['ft3']:6.0f} {x['extra']:7d}->{y['extra']:6d} "
              f"{100 * x['fit'] / max(x['pieces'], 1):5.0f}%->{100 * y['fit'] / max(y['pieces'], 1):4.0f}%")
    print(f"{'all stone':16s} {tot(b, 'types'):5d}->{tot(k, 'types'):4d} {tot(b, 'programs'):5d}->{tot(k, 'programs'):4d} {tot(b, 'pieces'):6d}->{tot(k, 'pieces'):5d} {tot(b, 'ft3'):7.0f}->{tot(k, 'ft3'):6.0f} "
          f"{tot(b, 'extra'):7d}->{tot(k, 'extra'):6d} {100 * tot(b, 'fit') / tot(b, 'pieces'):5.0f}%->{100 * tot(k, 'fit') / tot(k, 'pieces'):4.0f}%")
    print("profiles (one bar or slab, cut to lengths):", len({t.profile or t.code for t in T}), " assumed (not redesigned) types:", sum(1 for t in T if t.basis == "assumed"),
          "holding", sum(t.count for t in T if t.basis == "assumed"), "pieces")


def blocks(T):
    print("\nReject blocks of full envelope size needed, if every piece came from one (geometric yield, sound stone):")
    for stone in ("granite", "sandstone"):
        S = [t for t in T if t.stone == stone and t.fits]; n = sum(t.count / t.per_block for t in S); v = sum(t.count * t.ft3 for t in S)
        print(f"  {stone:9s} {sum(t.count for t in S):6d} pieces, {v:7.0f} ft3 from {n:6.0f} blocks ({n * C.ENV_FT3:7.0f} ft3): yield {v / (n * C.ENV_FT3):.2f}")
    P = [t for t in T if not t.fits]; print(f"  prime blocks: {sum(t.count for t in P)} planks, {sum(t.count * t.ft3 for t in P):.0f} ft3 ({', '.join(t.code for t in P)})")
    print("Plank bending / long-term limit (v2 check scaled by the section modulus of the rebated bar):", ", ".join(f"{k} {v:.2f}" for k, v in C.plank_bending().items()),
          f"; v2 at a key pocket, hall: {C.P.PLANK_MPA['hall'] / C.P.PLANK_MPA['limit'] / C.P.V2_POCKET_Z:.2f}")


def costs(base, kit):
    for title, choice in (("prime stone (kit/stones.yaml defaults)", None), ("reject blocks for everything but the planks", C.reclaimed())):
        if title.startswith("reject") and choice is None: print("\n(reject-block stone is not in this tree's kit/stones.yaml: run in the v2 tree for that case)"); continue
        pb, pk = C.prices(base, choice), C.prices(kit, choice)
        print(f"\nStone work, CAD million, {title}:  v2 -> kit (saving)")
        for line in ("raw block", "inspection", "freight", "sawing", "features", "honed face", "setting", "programs and jigs", "scaffold, cranes", "stone work"):
            if line not in pb["low"] and line not in pk["low"]: continue
            print(f"  {line:18s} " + "   ".join(f"{s}: {pb[s].get(line, 0) / 1e6:6.2f} -> {pk[s].get(line, 0) / 1e6:6.2f} ({(pb[s].get(line, 0) - pk[s].get(line, 0)) / 1e6:+6.2f})" for s in ("low", "mid", "high")))


def machining(T=None, base=None):
    print(f"\n{'piece':42s} {'faces':>5s} {'rip':>10s} {'cross':>10s} {'local':>10s} {'deficit in3':>11s} {'minutes low/mid/high':>22s} {'shop CAD low/mid/high':>24s} {'model: sawing + features, CAD':>32s}")
    for name, stone, c, mins, saw, feat in M.compare():
        cad = [m / 60 * M.RATES[s]["shop"] for m, s in zip(mins, ("low", "mid", "high"))]
        print(f"{name:42s} {c['faces']:5d} " + " ".join(f"{c[k][0]:2d}/{c[k][1]:6.0f}" for k in ("rip", "cross", "local")) + f" {c['deficit']:11.0f} "
              f"{'%5.0f %5.0f %5.0f' % mins:>22s} {'%6.0f %6.0f %6.0f' % tuple(cad):>24s} {'%5.0f+%4.0f .. %5.0f+%4.0f' % (saw[0], feat[0], saw[2], feat[2]):>32s}")
    print("faces/area in2 by class. rip: full-length through pass. cross: end cut. local: tool positioned on the piece. deficit: stone no through pass removes.")
    print("\nThe v2 block taken apart (granite, two set-ups):")
    for k, name, faces, local, deficit, mins in M.parts(): print(f"  {k:5s} {name:14s} faces {faces:2d}  positioned {local:2d}  deficit {deficit:5.0f} in3  minutes {mins[0]:4.0f} {mins[1]:4.0f} {mins[2]:4.0f}")
    if T is None: return
    print("\nGranite skins, whole house, by the pass model (standard pieces of equal total volume):")
    R = M.skins(T, base)
    for name, n, h, cad in R: print(f"  {name:16s} {n:6.0f} pieces-equivalent  hours {h[0]:6.0f} {h[1]:6.0f} {h[2]:6.0f}   CAD million {cad[0] / 1e6:5.2f} {cad[1] / 1e6:5.2f} {cad[2] / 1e6:5.2f}")
    a = [sum(r[3][i] for r in R if r[0].startswith("v2")) for i in range(3)]; b = [sum(r[3][i] for r in R if r[0].startswith("kit")) for i in range(3)]
    print("  saving, CAD million: " + "  ".join(f"{(x - y) / 1e6:5.2f} ({100 * (x - y) / x:.0f}%)" for x, y in zip(a, b)))


def main(a):
    if "--check" in a: sys.exit(0 if check.show(check.run()) else 1)
    if "--rib" in a: print(rib.report()); return
    if "--v2" in a: print(M.v2_blocks()); return
    T, D = C.build(); base = C.baseline(); kit = C.bill(T, base)
    if "--json" in a: open(a[a.index("--json") + 1], "w").write(json.dumps(kit, indent=1)); return
    if "--machining" in a: machining(T, base); return
    table(T); kinds(base, kit, T); blocks(T); costs(base, kit); machining(T, base); print(); check.show(check.run(quick=True))


main(sys.argv[1:])
