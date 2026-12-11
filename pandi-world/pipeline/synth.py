"""Protsedurali audio: SFX va quvnoq sarguzasht musiqasi (faqat numpy). Mavjud fayllarga tegmaydi:
o'zingizning assets/sfx/*.wav yoki assets/audio/bgm.wav ustuvor. Ishlatish: python3 pipeline/synth.py <davomiylik_s>"""
import os, sys, wave
import numpy as np
SR = 44100
root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets')
sfx_dir = os.path.join(root, 'sfx'); aud_dir = os.path.join(root, 'audio')
os.makedirs(sfx_dir, exist_ok=True); os.makedirs(aud_dir, exist_ok=True)
rng = np.random.default_rng(7)
T = lambda d: np.arange(int(d * SR)) / SR
def save(path, x):
    x = np.clip(x, -1, 1)
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype('<i2').tobytes())
def lp(x, n): return np.convolve(x, np.ones(n) / n, 'same')
def env(n, a=0.01, r=0.1):
    e = np.ones(n); na = max(1, int(a * SR)); nr = max(1, int(r * SR)); e[:na] = np.linspace(0, 1, na); e[-nr:] *= np.linspace(1, 0, nr); return e
def norm(x, k=0.9): return k * x / (np.max(np.abs(x)) + 1e-9)
def sweep(d, f0, f1, curve=1.0, vib=0.0, vf=0.0):
    t = T(d); f = f0 + (f1 - f0) * (t / d) ** curve + vib * np.sin(2 * np.pi * vf * t)
    return np.sin(2 * np.pi * np.cumsum(f) / SR)

def chirp1(f0, f1, d=0.12): return 0.5 * sweep(d, f0, f1, 0.8, 80, 35) * env(int(d * SR), 0.008, 0.04)
def birds(d=3.2):
    x = np.zeros(int(d * SR))
    for st in (0.1, 0.45, 0.62, 1.4, 1.62, 1.8, 2.5, 2.7):
        c = chirp1(rng.uniform(2400, 3400), rng.uniform(3600, 4800), rng.uniform(0.07, 0.14)); i = int(st * SR); x[i:i + len(c)] += c * 0.6
    return norm(x, 0.6)
def yawn(d=1.3):
    t = T(d); f = 330 + 120 * np.sin(np.pi * t / d) - 140 * (t / d) ** 2
    v = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.4 * np.sin(4 * np.pi * np.cumsum(f) / SR)
    n = lp(rng.standard_normal(len(t)), 8) * 0.5
    return norm((v * 0.6 + n * 0.3) * np.sin(np.pi * t / d) ** 1.5, 0.6)
def pop(d=0.2):
    t = T(d); return 0.7 * sweep(d, 450, 1150, 0.5) * np.exp(-t * 22)
def bell(f, d=1.2, g=0.4):
    t = T(d); return g * (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * f * 2.76 * t) + 0.2 * np.sin(2 * np.pi * f * 5.4 * t)) * np.exp(-t * 4.5)
def chime(d=1.6):
    x = np.zeros(int(d * SR))
    for i, f in enumerate((784, 988, 1175, 1568)):
        b = bell(f, 1.2, 0.35); s = int(i * 0.11 * SR); x[s:s + len(b)] += b[: len(x) - s]
    return norm(x, 0.7)
def sparkle(d=1.0):
    x = np.zeros(int(d * SR))
    for i, f in enumerate((1568, 1976, 2349, 2637, 3136, 3951)):
        b = bell(f, 0.5, 0.2); s = int(i * 0.07 * SR); x[s:s + len(b)] += b[: len(x) - s]
    return norm(x, 0.6)
def whoosh(d=1.1):
    t = T(d); n = rng.standard_normal(len(t)); k = np.linspace(0, 1, len(t))
    return norm((lp(n, 30) * 3) * np.sin(np.pi * k) ** 2 + 0.25 * (n - lp(n, 6)) * np.sin(np.pi * k) ** 3, 0.8)
def burner(d=1.8):
    t = T(d); n = rng.standard_normal(len(t)); k = t / d
    return norm((lp(n, 60) * 6 + (n - lp(n, 10)) * 0.4) * np.minimum(1, t / 0.2) * np.exp(-((k - 0.4) / 0.45) ** 2), 0.7)
def thud(d=0.5):
    t = T(d); return norm(np.sin(2 * np.pi * (70 * np.exp(-t * 6) + 40) * t) * np.exp(-t * 9) + 0.3 * lp(rng.standard_normal(len(t)), 40) * np.exp(-t * 18), 0.9)
def chirp(d=0.5):
    x = np.zeros(int(d * SR))
    for st, a, b in ((0.0, 1100, 2100), (0.2, 1300, 2500)):
        c = chirp1(a, b, 0.16); i = int(st * SR); x[i:i + len(c)] += c
    return norm(x, 0.55)
def ding(d=1.2):
    t = T(d); return 0.5 * (np.sin(2 * np.pi * 1318 * t) + 0.4 * np.sin(2 * np.pi * 2637 * t)) * np.exp(-t * 4)

def boing(d=0.5):
    t = T(d); f = 200 + 260 * np.sin(2 * np.pi * 7 * t) * np.exp(-t * 5) + 80 * (1 - t / d)
    return 0.6 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 5)
def wind(d=2.0):
    t = T(d); n = lp(rng.standard_normal(len(t)), 40) * 4
    return norm(n * (0.35 + 0.65 * np.sin(np.pi * t / d) ** 2), 0.6)
def flutter(d=0.9):
    t = T(d); n = rng.standard_normal(len(t)) - lp(rng.standard_normal(len(t)), 5)
    return norm(n * (0.5 + 0.5 * np.sin(2 * np.pi * 14 * t)) ** 2 * np.sin(np.pi * t / d), 0.5)
def tada(d=1.2):
    x = np.zeros(int(d * SR))
    for i, (f, g) in enumerate(((523, 0.35), (659, 0.35), (784, 0.35), (1047, 0.5))):
        b = bell(f, 0.9, g); s = int(i * 0.09 * SR); x[s:s + len(b)] += b[: len(x) - s]
    return norm(x, 0.7)

for name, fn in {'birds': birds, 'yawn': yawn, 'pop': pop, 'chime': chime, 'sparkle': sparkle, 'whoosh': whoosh, 'burner': burner, 'thud': thud, 'chirp': chirp, 'ding': ding, 'boing': boing, 'wind': wind, 'flutter': flutter, 'tada': tada}.items():
    path = os.path.join(sfx_dir, name + '.wav')
    if not os.path.exists(path): save(path, fn()); print('yaratildi', path)

# ---- Musiqa: quvnoq sarguzasht (C-Am-F-G, 112 BPM), pizzicato + glockenspiel + bas + shaker ----
dur = float(sys.argv[1]) if len(sys.argv) > 1 else 60.0
bgm = os.path.join(aud_dir, 'bgm.wav')
if not os.path.exists(bgm):
    bpm = 112; beat = 60 / bpm; n = int((dur + 2) * SR); y = np.zeros(n)
    N = {'C': 261.63, 'D': 293.66, 'E': 329.63, 'F': 349.23, 'G': 392.0, 'A': 440.0, 'B': 493.88}
    def hz(name, o): return N[name] * 2 ** (o - 4)
    chords = [('C', ['C', 'E', 'G']), ('A', ['A', 'C', 'E']), ('F', ['F', 'A', 'C']), ('G', ['G', 'B', 'D'])]
    def pluck(f, d=0.5, g=0.3):
        t = T(d); return g * (np.sin(2 * np.pi * f * t) + 0.5 * np.sin(4 * np.pi * f * t) + 0.25 * np.sin(6 * np.pi * f * t)) * np.exp(-t * 9)
    def add(x, at, s):
        i = int(at * SR)
        if i < len(x): x[i:i + len(s)] += s[: len(x) - i]
    bar = 4 * beat; nbars = int((dur + 2) / bar) + 1
    mel = [['E', 'G', 'A', 'G'], ['C', 'E', 'G', 'E'], ['A', 'C', 'A', 'G'], ['D', 'G', 'B', 'G']]
    for b in range(nbars):
        root_n, tri = chords[(b // 2) % 4]; t0 = b * bar; lvl = 0.5 + 0.5 * min(1, t0 / 14)
        for k in range(8):                                   # arpeggio (pizzicato)
            f = hz(tri[k % 3], 4 + (k // 3) % 2); add(y, t0 + k * beat / 2, pluck(f, 0.4, 0.22 * lvl))
        add(y, t0, pluck(hz(root_n, 2), 0.9, 0.5 * lvl)); add(y, t0 + 2 * beat, pluck(hz(root_n, 2), 0.7, 0.4 * lvl))
        if b >= 2:                                           # glockenspiel ohangi
            for k, nm in enumerate(mel[b % 4]): add(y, t0 + k * beat, bell(hz(nm, 6), 0.9, 0.16 * lvl))
        for k in range(8):                                   # shaker
            if b >= 1: add(y, t0 + k * beat / 2 + beat / 4, lp(rng.standard_normal(int(0.05 * SR)), 3) * np.exp(-T(0.05) * 70) * 0.06 * lvl)
    y = y[: int(dur * SR)]; y *= np.minimum(1, T(dur) / 1.0) * np.minimum(1, (dur - T(dur)) / 2.0)
    save(bgm, norm(y, 0.85)); print('yaratildi', bgm)
