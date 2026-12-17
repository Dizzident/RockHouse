"""uv run python unreal/RockHouse/Scripts/sounds.py   Synthesised weather sounds -> out/sounds/*.wav (nothing recorded, so no licences)."""
import sys, wave
from pathlib import Path
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
OUT = Path(__file__).resolve().parents[3] / "out/sounds"; OUT.mkdir(parents=True, exist_ok=True); SR = 44100; rng = np.random.default_rng(11)
band = lambda x, lo, hi, o=2: sosfilt(butter(o, [lo, hi], "band", fs=SR, output="sos"), x); low = lambda x, f, o=2: sosfilt(butter(o, f, fs=SR, output="sos"), x)
def noise(n, p=0.): f = np.fft.rfftfreq(n, 1 / SR); s = np.fft.rfft(rng.normal(size=n)); s[1:] /= f[1:] ** (p / 2); s[0] = 0; x = np.fft.irfft(s, n); return x / x.std()
def slow(n, hz): k = max(int(n / SR * hz) + 4, 5); return np.interp(np.linspace(0, k - 3, n), np.arange(k), rng.uniform(0, 1, k))
def loop(x, s=2.5): n = int(s * SR); r = np.linspace(0, 1, n)[:, None] if x.ndim > 1 else np.linspace(0, 1, n); y = x[:-n].copy(); y[:n] = x[:n] * np.sqrt(r) + x[-n:] * np.sqrt(1 - r); return y
def save(name, x, peak=.85):
    x = np.asarray(x); x = x / np.abs(x).max() * peak
    with wave.open(str(OUT / f"{name}.wav"), "wb") as w: w.setnchannels(x.shape[1] if x.ndim > 1 else 1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype("<i2").tobytes())
    print(name, round(len(x) / SR, 1), "s")
def rain():
    n = 34 * SR; ch = []
    for _ in range(2):
        x = band(noise(n, .6), 500, 9000) * .30 + band(noise(n, 1.4), 120, 700) * .16; d = np.zeros(n); k = 26000; at = rng.integers(0, n - 800, k); a = rng.pareto(2.2, k).clip(0, 9)
        for f in (2100, 3400, 5200): m = rng.integers(0, 3, k) == 0; z = np.zeros(n); np.add.at(z, at[m], a[m]); t = np.arange(500) / SR; d += fftconvolve(z, np.sin(2 * np.pi * f * t) * np.exp(-t * 900))[:n]
        ch.append(x * (.85 + .3 * slow(n, .3)) + d * .10)
    save("rain", loop(np.stack(ch, 1)), .6)
def wind():
    n = 44 * SR; g = slow(n, .22); ch = []
    for _ in range(2):
        x = low(noise(n, 2), 260) * (.35 + g) * .8
        for f in (330, 520, 900, 1700): x += band(noise(n, 1), f * .8, f * 1.25) * slow(n, .5) * g * (330 / f) ** .5 * .6
        x += band(noise(n, .5), 2500, 8000) * g ** 2 * .22; ch.append(x)
    save("wind", loop(np.stack(ch, 1)), .6)
def thunder(name, near):
    n = int((9 if near else 12) * SR); t = np.arange(n) / SR; out = np.zeros((n, 2))
    path = np.cumsum(rng.normal(0, 1, (400, 3)), 0) * 22 + np.linspace([0, 0, 0], [rng.uniform(-900, 900), 500, 1500], 400); d = np.linalg.norm(path + [0, 300 if near else 1900, 0], axis=1); arr = (d - d.min()) / 343
    for c in range(2):
        z = np.zeros(n); i = ((arr + rng.uniform(0, .004, 400)) * SR).astype(int); k = i < n; np.add.at(z, i[k], (rng.pareto(1.6, 400).clip(0, 8) * (d.min() / d))[k]); w = np.arange(int(.02 * SR)) / (.02 * SR); pulse = (1 - 2 * w) * np.exp(-w * 2)
        x = fftconvolve(z, pulse)[:n]; env = np.exp(-t * (.42 if near else .33)); rum = low(noise(n, 2.2), 95 if near else 70) * (.35 + slow(n, 2.2)) * env * np.minimum(t * (6 if near else 1.2), 1)
        if near: crack = band(noise(n, .4), 900, 9000) * (np.exp(-t * 26) + .6 * np.exp(-np.abs(t - .11) * 60) + .4 * np.exp(-np.abs(t - .21) * 40)); y = x / np.abs(x).max() * 1.1 + rum * .42 + crack * .34
        else: y = low(x, 220) / np.abs(low(x, 220)).max() * .7 + rum * .6
        ir = noise(int(3 * SR)) * np.exp(-np.arange(int(3 * SR)) / SR * 2.1); y = y + low(fftconvolve(y, ir)[:n], 700) / 260; out[:, c] = np.tanh(y * 1.1) * np.minimum((n - np.arange(n)) / SR, 1)
    save(name, out, .95)
def birds():
    n = 40 * SR; x = np.zeros((n, 2))
    def note(f0, f1, dur, vib=0): t = np.arange(int(dur * SR)) / SR; f = f0 + (f1 - f0) * t / dur + vib * np.sin(2 * np.pi * 28 * t); e = np.sin(np.pi * t / dur) ** .6; p = 2 * np.pi * np.cumsum(f) / SR; return (np.sin(p) + .12 * np.sin(2 * p)) * e
    def put(at, s, pan, g): i = int(at * SR); m = min(len(s), n - i); x[i:i + m, 0] += s[:m] * g * (1 - pan); x[i:i + m, 1] += s[:m] * g * pan
    for _ in range(5):                                                 # white-throated sparrow: long clear whistles, then triplets
        at, pan, g = rng.uniform(0, 34), rng.uniform(.15, .85), rng.uniform(.10, .3); put(at, note(3400, 3400, .45), pan, g); put(at + .55, note(4300, 4300, .5), pan, g)
        for k in range(3):
            for j in range(3): put(at + 1.15 + k * .52 + j * .15, note(4280, 4250, .12), pan, g)
    for _ in range(12):                                                # chickadee: fee-bee
        at, pan, g = rng.uniform(0, 38), rng.uniform(.1, .9), rng.uniform(.06, .22); put(at, note(3950, 3850, .36), pan, g); put(at + .45, note(3350, 3300, .42), pan, g)
    for _ in range(7):                                                 # hermit thrush: held note then flutes
        at, pan, g = rng.uniform(0, 37), rng.uniform(.1, .9), rng.uniform(.05, .16); f = rng.uniform(1900, 3000); put(at, note(f, f, .5), pan, g); [put(at + .55 + k * .13, note(f * q, f * q * 1.05, .14, 160), pan, g * .8) for k, q in enumerate(rng.uniform(1.2, 2.1, 5))]
    ir = noise(int(1.6 * SR)) * np.exp(-np.arange(int(1.6 * SR)) / SR * 4); wet = np.stack([fftconvolve(x[:, c], ir)[:n] for c in (0, 1)], 1); save("birds", loop(x + wet / 55 + low(noise(n, 1), 2500)[:, None] * .0025), .5)
def night():
    n = 30 * SR; x = np.zeros((n, 2)); t = np.arange(n) / SR
    for _ in range(9):
        f, rate, pan = rng.uniform(4100, 4900), rng.uniform(1.6, 2.4), rng.uniform(.1, .9); ph = (t * rate + rng.uniform()) % 1; s = np.sin(2 * np.pi * f * t) * (ph < .38) * np.abs(np.sin(2 * np.pi * 31 * t)) ** 1.5 * rng.uniform(.04, .16); x[:, 0] += s * (1 - pan); x[:, 1] += s * pan
    save("night", loop(x + low(noise(n, 1), 1800)[:, None] * .003), .4)
rain(); wind(); birds(); night()
for k in range(3): thunder(f"thunder_near{k}", True); thunder(f"thunder_far{k}", False)
def stone(name):
    """A heavy block set down: dull body, a few short ringing modes, grit."""
    n = int(.7 * SR); t = np.arange(n) / SR; x = low(noise(n, 1), 300) * np.exp(-t * 26) * .9 + band(noise(n, .3), 1500, 7000) * np.exp(-t * 70) * .35 + band(noise(n, .5), 900, 5000) * np.exp(-np.abs(t - .05) * 45) * .10
    for f in rng.uniform(350, 2600, 7): x += np.sin(2 * np.pi * f * t) * np.exp(-t * rng.uniform(25, 70)) * rng.uniform(.05, .25) * (700 / f) ** .4
    save(name, x * np.minimum(t * 900, 1), .7)
for k in range(4): stone(f"stone{k}")
