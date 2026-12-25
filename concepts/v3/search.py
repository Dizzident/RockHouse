"""v3 study: search of the vault row. Keeps what stands with the margins in LIM and sorts by price at one finished area.
python concepts/v3/search.py [share of the grid] [finished ft2] [output json]"""
import itertools, json, math, random, sys
from multiprocessing import Pool
from row import Section, snow_cases
from quant import Quant
LIM = dict(gsf=2.4, snow=1.8, bare=1.1, quake=.22); QK = dict(south=5.5, north=4.5, tf=2.5, glass_s=.75, glass_n=.35, ell=4.8)
def loft(s, L, floor=9.2, ends=40.):
    """Oak loft over the windowless middle of the tallest vault, counted where there is 6 ft 8 in of height; none under 16 ft of vault."""
    i = max(range(len(s.n)), key=lambda j: s.crown[j]); d = s.R ** 2 - (floor + 6.67 - s.zc[i]) ** 2
    return 2 * math.sqrt(d) * max(0., L - ends) if s.crown[i] >= 16.8 and d > 49 else 0.
def one(a):
    S, target = a
    try:
        s = Section(**S); w = s.widths(); N = len(w)
        if min(w) < 18 or min(s.crown) < 12.3 or max(s.crown) > 22: return None
        q = Quant(s, L=30., **QK); L = 50.
        for _ in range(6): L = max(24., (target + q.unfinished - loft(s, L)) / (1 - q.part) / sum(w)); L = min(L, 90.)
        if not 34 <= L <= 72: return None
        k = s.quake()
        if k < LIM["quake"]: return None
        g = s.gsf(steps=6)
        if g < LIM["gsf"]: return None
        sn = min(s.gsf(steps=5, snow=f) for f in snow_cases().values()); bare = s.gsf(steps=5, side=(0, 0))
        if sn < LIM["snow"] or bare < LIM["bare"]: return None
        q = Quant(s, L=L, **QK, loft=loft(s, L)); r = q.price()
        return dict(S=S, L=round(L, 1), w=[round(x, 1) for x in w], crown=[round(c, 1) for c in s.crown], gsf=round(g, 2), snow=round(sn, 2), quake=round(k, 3), bare=round(bare, 2), total=r["total"], direct=r["direct"], fin=q.fin, loft=round(q.loft), stones=round(q.stones), ft3=round(q.stone_ft3), kw=round(q.kw, 1), hill=round(s.z0, 1), light=round(q.light_mean, 1), shell=sum(sum(g.values()) for k, g in r["groups"].items() if k.startswith("stone") or k == "hill"))
    except ValueError: return None
def grid(share=1.):
    G = []
    for R, ch, t, T, ta, hn, hs in itertools.product((17., 18., 19., 20., 21., 22., 24.), (2.5, 3.0), (1.0, 1.15, 1.3), (2.5, 2.75, 3.0, 3.25), (2., 2.5), (.4, .7), HS):
        dl = 2 * math.asin(ch / 2 / R); ns = [n for n in range(5, 20) if 12.5 <= R * math.sin(min(n * dl / 2, 1.55)) and n * dl / 2 < 1.4]
        for n in ns:
            for m in [k for k in ns if n + 1 <= k <= n + 6]: G.append((dict(n=(n, m, n), R=R, chord=ch, t=t, T=T, hs=hs, ta=ta, haunch=hn, cover=3.8, slope=1 / 12), TARGET))
    random.seed(1); random.shuffle(G); return G[: int(len(G) * share)]
HS = tuple(float(x) for x in sys.argv[4].split(",")) if len(sys.argv) > 4 else (8.5, 9.)
TARGET = float(sys.argv[2]) if len(sys.argv) > 2 else 5500.
if __name__ == "__main__":
    G = grid(float(sys.argv[1]) if len(sys.argv) > 1 else 1.); print(len(G), "cases", flush=True)
    with Pool(14) as p: R = [r for r in p.imap_unordered(one, G, chunksize=16) if r]
    R.sort(key=lambda r: r["total"]); json.dump(R, open(sys.argv[3] if len(sys.argv) > 3 else "/games/Projects/RockHouse-v3/out/v3_search.json", "w")); print(len(R), "stand")
    f = lambda r: f"${r['total']/1e6:.2f}M n {r['S']['n']} R {r['S']['R']:.0f} ch {r['S']['chord']} t {r['S']['t']} T {r['S']['T']} ta {r['S']['ta']} hn {r['S']['haunch']} L {r['L']} w {r['w']} crown {min(r['crown'])}-{max(r['crown'])} loft {r['loft']} gsf {r['gsf']} snow {r['snow']} bare {r['bare']} q {r['quake']} {r['stones']} pcs {r['kw']} kW shell {r['shell']/1e6:.2f}"
    for hs in HS:
        for lo, hi in ((14, 16), (16, 17.2), (17.2, 18.5), (18.5, 23)):
            X = [r for r in R if r["S"]["hs"] == hs and lo <= max(r["crown"]) < hi]; print("springing", hs, "tallest crown", lo, "-", hi, len(X)); [print("  ", f(r)) for r in X[:3]]
