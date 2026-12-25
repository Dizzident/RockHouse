"""v3 study: why the vaults are quartz sandstone: how much of a dolostone vault the water in the hill could dissolve in 10,000 years. `python concepts/v3/water.py`
Carbonate equilibrium in soil water: the most dolomite a litre can take up, from the pressure of carbon dioxide in the soil (closed system: the water leaves the soil and gets no more on the way down; open: it does).
Only water that gets through the clay and the flags reaches the vaults; first it meets lime (marl in the clay, chips in the valleys, the lime render), which it takes up before any vault stone."""
import math, sys
from pathlib import Path
from scipy.optimize import brentq
Y = 10000.


def constants(T):
    """Plummer and Busenberg 1982: log10 of KH, K1, K2 and of calcite's Ksp at T deg C; dolomite's from Hyeong and Capuano 2001 (well ordered, -17.0 to -17.2 at 25 C)."""
    K = T + 273.15; l = math.log10(K)
    kh = 108.3865 + .01985076 * K - 6919.53 / K - 40.45154 * l + 669365. / K ** 2; k1 = -356.3094 - .06091964 * K + 21834.37 / K + 126.8339 * l - 1684915. / K ** 2; k2 = -107.8871 - .03252849 * K + 5151.79 / K + 38.92561 * l - 563713.9 / K ** 2
    kc = -171.9065 - .077993 * K + 2839.319 / K + 71.595 * l; kd = -17.0 - .012 * (25 - T) * -1; return [10 ** q for q in (kh, k1, k2, kc, kd)]


def uptake(pco2, T, stone="dolomite", open_=True):
    """g of stone a litre of soil water dissolves until it can take no more."""
    KH, K1, K2, Kc, Kd = constants(T); Kw = 10 ** (-14.94 + .043 * (T - 0))
    def state(pH, c):                                                   # c: mol of divalent cations; charge balance residual
        H = 10 ** -pH; I = 3 * c; g1 = 10 ** (-.5 * (math.sqrt(I) / (1 + math.sqrt(I)) - .3 * I)); g2 = g1 ** 4
        if open_: C = KH * pco2
        else: tot = KH * pco2 + c * (2 if stone == "dolomite" else 1) * (.5 if stone == "dolomite" else 1); C = tot / (1 + K1 / (H * g1) + K1 * K2 / (H * H * g2))
        hc = K1 * C / (H * g1); co = K2 * hc * g1 / (H * g2); return 2 * c + H / g1 - hc - 2 * co - Kw / (H * g1), co * g2, g2
    def sat(c):
        pH = brentq(lambda p: state(p, c)[0], 3, 12); _, a3, g2 = state(pH, c)
        return math.log10(c * g2 * a3 / Kc) if stone == "calcite" else math.log10((c / 2 * g2) ** 2 * a3 ** 2 / Kd)
    c = brentq(sat, 1e-6, 2e-2); return c * (100.09 if stone == "calcite" else 184.4 / 2), brentq(lambda p: state(p, c)[0], 3, 12)


def main():
    print("a litre of soil water takes up, g (and its pH then):")
    for T in (6., 15.):
        for p in (.003, .01, .03): print(f"   {T:4.0f} C, CO2 {p * 100:.1f}% of soil air:  dolomite open {uptake(p, T)[0]:.2f} ({uptake(p, T)[1]:.1f})  closed {uptake(p, T, open_=False)[0]:.2f}   calcite open {uptake(p, T, 'calcite')[0]:.2f}  closed {uptake(p, T, 'calcite', False)[0]:.2f}")
    g = uptake(.01, 10.)[0]; print(f"used: 1% CO2, 10 C, open to the soil air: {g:.2f} g/L")
    lime = {"marl in the clay, a quarter lime": .076 * 1900 * .25, "render on the vaults, a third lime": .040 * 1700 * .33}; have = sum(lime.values()); print("lime the water meets first, kg/m2:", {k: round(v) for k, v in lime.items()}, "=", round(have))
    for nm, mm in (("as built", 4), ("the clay cracked and rooted through, the flags still lapped", 60), ("as a poor clay cover in the field, the worst reported", 200), ("no clay, no flags: every drop that the meadow lets through", 550)):
        t = mm * g; tot = t * Y / 1000; loss = max(0, tot - have) / 2650 * 1000; print(f"   {nm:64s} {mm:4d} mm a year: takes up {t:5.1f} g/m2 a year, the lime lasts {have * 1000 / t:7,.0f} years, then the vaults' backs lose {loss:4.0f} mm by year 10,000 (of {1.5 * 304.8:.0f})")
    q = .006; print(f"quartz sandstone: silica from quartz comes to about {q * 1000:.0f} mg/L at 10 C, so with every drop that the meadow lets through: {550 * q * Y / 1000 / 2350 * 1000:.0f} mm in 10,000 years at the very most")


if __name__ == "__main__": main()
