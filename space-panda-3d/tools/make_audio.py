"""Protsedurali kosmik audio: sci-fi sintezator musiqa + SFX (raketa, boing, begona signallari, whoosh...).
Mavjud fayllarni o'zgartirmaydi: o'zingizning assets/audio/bgm.mp3 yoki sfx/*.wav fayllaringiz ustuvor."""
import os, subprocess, wave
import numpy as np
SR = 44100
root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'audio')
sfx_dir = os.path.join(root, 'sfx'); os.makedirs(sfx_dir, exist_ok=True)
rng = np.random.default_rng(11)
T = lambda d: np.arange(int(d * SR)) / SR

def save(path, x):
    x = np.clip(x, -1, 1)
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype('<i2').tobytes())
def lp(x, n): return np.convolve(x, np.ones(n) / n, 'same')
def env(n, a=0.01, r=0.1):
    e = np.ones(n); na = max(1, int(a * SR)); nr = max(1, int(r * SR)); e[:na] = np.linspace(0, 1, na); e[-nr:] *= np.linspace(1, 0, nr); return e

def beep(f=880, d=0.18):
    t = T(d); return 0.5 * np.sin(2 * np.pi * f * t) * env(len(t), 0.005, 0.06)
def rocket(d=5.0):
    t = T(d); n = rng.standard_normal(len(t))
    rumble = lp(n, 220) * 14; hiss = (n - lp(n, 12)) * 0.35
    g = np.minimum(1, t / 0.8) * np.minimum(1, (d - t) / 1.2) * (0.45 + 0.55 * t / d)
    return 0.6 * (rumble + hiss) * g / np.max(np.abs(rumble + hiss))
def whoosh(d=1.1):
    t = T(d); n = rng.standard_normal(len(t)); k = np.linspace(0, 1, len(t))
    x = (lp(n, 30) * 3) * np.sin(np.pi * k) ** 2 + 0.25 * (n - lp(n, 6)) * np.sin(np.pi * k) ** 3
    return 0.8 * x / np.max(np.abs(x))
def boing(d=0.55):
    t = T(d); f = 180 + 420 * np.exp(-t * 7) * (1 + 0.5 * np.sin(2 * np.pi * 22 * t))
    return 0.6 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 5)
def pop(d=0.2):
    t = T(d); f = 450 + 700 * np.exp(-t * 28); return 0.7 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 22)
def chirp(d=0.26, f0=900, f1=1900):
    t = T(d); f = f0 + (f1 - f0) * (t / d) ** 0.7 + 60 * np.sin(2 * np.pi * 30 * t)
    return 0.45 * np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(t), 0.01, 0.08)
def clap(d=0.5):
    t = T(d); n = rng.standard_normal(len(t)); c = n * np.exp(-t * 55)
    s = sum(0.25 * np.sin(2 * np.pi * f * t) * np.exp(-t * 6) for f in (1568, 2093, 2637))
    return 0.7 * c + s
def sparkle(d=0.9):
    t = T(d); x = np.zeros(len(t))
    for i, f in enumerate((1568, 1976, 2349, 2637, 3136)):
        st = int(i * 0.07 * SR); tt = t[: len(t) - st]; x[st:] += 0.22 * np.sin(2 * np.pi * f * tt) * np.exp(-tt * 7)
    return x
def thud(d=0.5):
    t = T(d); return 0.9 * np.sin(2 * np.pi * (70 * np.exp(-t * 6) + 40) * t) * np.exp(-t * 9) + 0.3 * lp(rng.standard_normal(len(t)), 40) * np.exp(-t * 18)
def ding(d=1.1):
    t = T(d); return 0.5 * (np.sin(2 * np.pi * 1318 * t) + 0.4 * np.sin(2 * np.pi * 2637 * t)) * np.exp(-t * 4)

items = {'beep': lambda: beep(880, 0.17), 'beep_go': lambda: beep(1320, 0.45), 'rocket': rocket, 'whoosh': whoosh, 'boing': boing,
         'pop': pop, 'chirp': chirp, 'highfive': clap, 'sparkle': sparkle, 'thud': thud, 'ding': ding}
for name, fn in items.items():
    p = os.path.join(sfx_dir, name + '.wav')
    if not os.path.exists(p): save(p, fn()); print('yaratildi', p)

bgm = os.path.join(root, 'bgm.mp3')
if not os.path.exists(bgm):
    dur = 42; n = dur * SR; t = T(dur); y = np.zeros(n)
    bpm = 100; beat = 60 / bpm
    chords = [[146.8, 174.6, 220.0], [116.5, 146.8, 174.6], [130.8, 164.8, 196.0], [110.0, 138.6, 164.8]]   # Dm Bb C A
    def tone(f0, st, ln, g, wave='saw'):
        i = int(st * SR); m = min(int(ln * SR), n - i)
        if m <= 0: return
        tt = np.arange(m) / SR; ph = 2 * np.pi * f0 * tt
        w = (np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.25 * np.sin(3 * ph)) if wave == 'saw' else np.sin(ph)
        y[i:i + m] += g * w * env(m, 0.03, min(0.4, ln * 0.7))
    bar = beat * 4
    for b in range(int(dur / bar)):
        ch = chords[b % 4]
        for f in ch: tone(f, b * bar, bar * 1.02, 0.05)                              # pad
        for k in range(8):                                                           # arpeggio
            tone(ch[k % 3] * 2 * (2 if k % 4 == 3 else 1), b * bar + k * beat / 2, beat * 0.45, 0.055, 'sine')
        tone(ch[0] / 2, b * bar, beat * 1.8, 0.11, 'sine'); tone(ch[0] / 2, b * bar + beat * 2, beat * 1.8, 0.09, 'sine')   # bas
    y *= np.minimum(1, np.minimum(t / 2.0, (dur - t) / 3.0)); y = 0.6 * y / np.max(np.abs(y))
    tmp = os.path.join(root, '_bgm.wav'); save(tmp, y)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', tmp, '-codec:a', 'libmp3lame', '-b:a', '160k', bgm], check=True); os.remove(tmp); print('yaratildi', bgm)
