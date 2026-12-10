"""Protsedurali audio: agar assets/audio/bgm.mp3 va sfx/*.wav yo'q bo'lsa, ularni yaratadi (mavjudlarini o'zgartirmaydi)."""
import os, subprocess, wave
import numpy as np
SR = 44100
root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'audio')
os.makedirs(os.path.join(root, 'sfx'), exist_ok=True)

def save(path, x):
    x = np.clip(x, -1, 1)
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype('<i2').tobytes())

def env(n, a=0.005, r=0.2):
    e = np.ones(n); na = int(a * SR); e[:na] = np.linspace(0, 1, na); nr = int(r * SR); e[-nr:] *= np.linspace(1, 0, nr); return e

rng = np.random.default_rng(7)
def shutter():
    n = int(0.22 * SR); t = np.arange(n) / SR
    click = lambda off, g: np.roll(rng.standard_normal(n) * np.exp(-t * 90) * g, int(off * SR))
    return 0.8 * (click(0, 1) + click(0.07, 0.7)) + 0.3 * np.sin(2 * np.pi * 1800 * t) * np.exp(-t * 60)
def whoosh():
    n = int(1.1 * SR); t = np.arange(n) / SR; nz = rng.standard_normal(n)
    k = np.convolve(nz, np.ones(40) / 40, 'same'); lp = np.convolve(nz, np.ones(400) / 400, 'same') * 6
    mix = (k * np.linspace(0, 1, n) + lp * (1 - np.linspace(0, 1, n))) * np.sin(np.pi * t / 1.1) ** 2
    return 0.7 * mix / np.max(np.abs(mix))
def pop():
    n = int(0.18 * SR); t = np.arange(n) / SR; f = 500 + 700 * np.exp(-t * 30)
    return 0.7 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 22)
def ding():
    n = int(1.0 * SR); t = np.arange(n) / SR
    return 0.5 * (np.sin(2 * np.pi * 1318 * t) + 0.4 * np.sin(2 * np.pi * 2637 * t)) * np.exp(-t * 4)

for name, fn in [('shutter', shutter), ('whoosh', whoosh), ('pop', pop), ('ding', ding)]:
    p = os.path.join(root, 'sfx', name + '.wav')
    if not os.path.exists(p): save(p, fn()); print('yaratildi', p)

bgm = os.path.join(root, 'bgm.mp3')
if not os.path.exists(bgm):
    dur = 47; n = dur * SR; t = np.arange(n) / SR; bpm = 112; beat = 60 / bpm
    y = np.zeros(n)
    chords = [[261.6, 329.6, 392], [220, 261.6, 329.6], [174.6, 220, 261.6], [196, 246.9, 293.7]]
    mel = [523.3, 587.3, 659.3, 784, 659.3, 587.3, 523.3, 392]
    def note(f0, start, ln, g, kind='sine'):
        i = int(start * SR); m = min(int(ln * SR), n - i)
        if m <= 0: return
        tt = np.arange(m) / SR; w = np.sin(2 * np.pi * f0 * tt) + (0.3 * np.sin(4 * np.pi * f0 * tt) if kind == 'sine' else 0)
        y[i:i + m] += g * w * env(m, 0.01, min(0.25, ln * 0.8))
    for b in range(int(dur / beat)):
        s = b * beat; ch = chords[(b // 4) % 4]
        for f in ch: note(f / 2, s, beat * 0.95, 0.05) if b % 4 == 0 else None
        note(ch[0] / 4, s, beat * 0.4, 0.16)                                     # bas
        note(mel[b % 8] * (1 if (b // 8) % 2 == 0 else 1.0), s + beat * 0.5, beat * 0.4, 0.07)   # ukulele-ga o'xshash
        i = int(s * SR); m = int(0.06 * SR)
        if i + m < n and b % 2 == 0: y[i:i + m] += 0.3 * np.sin(2 * np.pi * (120 * np.exp(-np.arange(m) / SR * 30)) * np.arange(m) / SR) * np.exp(-np.arange(m) / SR * 40) * 3  # zarba
        if i + m < n and b % 2 == 1: y[i:i + m] += 0.07 * rng.standard_normal(m) * np.exp(-np.arange(m) / SR * 60)           # shaker
    y *= np.minimum(1, np.minimum(t / 1.5, (dur - t) / 2.5)); y = 0.55 * y / np.max(np.abs(y))
    tmp = os.path.join(root, '_bgm.wav'); save(tmp, y)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', tmp, '-codec:a', 'libmp3lame', '-b:a', '160k', bgm], check=True); os.remove(tmp)
    print('yaratildi', bgm)
