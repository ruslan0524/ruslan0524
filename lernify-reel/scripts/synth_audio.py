"""Procedural music + SFX for the Lernify reel (numpy only, no samples, no copyrighted material).
Writes assets/audio/music/lernify_theme.wav, assets/audio/sfx/*.wav and assets/audio/cues.json.
Edit CUES / chords below and re-run:  python3 scripts/synth_audio.py"""
import numpy as np, wave, json, os
SR = 48000; D = 23.0; N = int(SR * D)
rng = np.random.default_rng(7)
def t_(n): return np.arange(n) / SR
def save(path, x, stereo=True):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    x = np.clip(x, -1, 1)
    if x.ndim == 1: x = np.stack([x, x], 1)
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype('<i2').tobytes())
def fft_filter(x, lo=None, hi=None):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    m = np.ones_like(f)
    if lo: m *= 1 / (1 + (lo / np.maximum(f, 1)) ** 4)      # high-pass
    if hi: m *= 1 / (1 + (f / hi) ** 4)                      # low-pass
    return np.fft.irfft(X * m, len(x))
def env(n, a, r, curve=2.0):
    e = np.ones(n); na = max(1, int(a * SR)); e[:na] = np.linspace(0, 1, na) ** 1.5
    nr = max(1, min(n, int(r * SR))); e[-nr:] *= np.linspace(1, 0, nr) ** curve
    return e
def midi(m): return 440 * 2 ** ((m - 69) / 12)
def place(buf, x, at, gain=1.0, pan=0.0):
    i = int(at * SR)
    if i >= len(buf): return
    x = x[: len(buf) - i]
    buf[i:i + len(x), 0] += x * gain * (1 - max(0, pan)); buf[i:i + len(x), 1] += x * gain * (1 + min(0, pan))
# ---------------- SFX ----------------
def whoosh(dur=0.9, up=True):
    n = int(SR * dur); noise = rng.standard_normal(n)
    out = np.zeros(n); bands = 12
    for b in range(bands):  # sweeping band-pass built from successive filtered slices
        pass
    sweep = np.linspace(300, 5200, n) if up else np.linspace(5200, 300, n)
    ph = np.cumsum(sweep) / SR
    nz = fft_filter(noise, lo=250, hi=6500)
    am = np.sin(np.pi * np.linspace(0, 1, n)) ** 2.2
    tone = np.sin(2 * np.pi * ph * 0.5) * 0.12
    return (nz * 0.55 + tone) * am
def impact(dur=1.6):
    n = int(SR * dur); t = t_(n)
    f = 48 + 90 * np.exp(-t * 9); kick = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 3.2)
    air = fft_filter(rng.standard_normal(n), lo=2500) * np.exp(-t * 4) * 0.25
    shim = sum(np.sin(2 * np.pi * midi(m) * t) * 0.06 for m in (81, 88, 93)) * np.exp(-t * 2.2)
    return kick * 0.9 + air + shim
def chime(note=88, dur=1.4):
    n = int(SR * dur); t = t_(n)
    x = sum(a * np.sin(2 * np.pi * midi(note) * k * t) * np.exp(-t * d) for k, a, d in ((1, .6, 3.2), (2.01, .25, 4.5), (3.98, .12, 7)))
    return x * env(n, 0.002, 0.3)
def tick(dur=0.18):
    n = int(SR * dur); t = t_(n)
    return (np.sin(2 * np.pi * 1900 * t) * 0.35 + fft_filter(rng.standard_normal(n), lo=3000) * 0.2) * np.exp(-t * 38)
def pop(dur=0.35):
    n = int(SR * dur); t = t_(n)
    f = 260 + 520 * np.exp(-t * 28)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 14) * 0.8
def riser(dur=3.2):
    n = int(SR * dur); t = t_(n)
    nz = fft_filter(rng.standard_normal(n), lo=600, hi=9000)
    f = 200 * 2 ** (t / dur * 3); tone = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.08
    return (nz * 0.35 + tone) * (np.linspace(0, 1, n) ** 2.4)
def sparkle(dur=1.2):
    n = int(SR * dur); out = np.zeros(n)
    for i, m in enumerate((93, 97, 100, 105)):
        s = int(i * 0.07 * SR); seg = n - s; tt = t_(seg)
        out[s:] += np.sin(2 * np.pi * midi(m) * tt) * np.exp(-tt * 6) * 0.25
    return out
lib = {'whoosh_up': whoosh(0.9, True), 'whoosh_down': whoosh(0.9, False), 'impact': impact(), 'chime': chime(), 'chime_hi': chime(93),
       'tick': tick(), 'pop': pop(), 'riser': riser(), 'sparkle': sparkle()}
for k, v in lib.items(): save(f'assets/audio/sfx/{k}.wav', v * 0.9)
# cue sheet: (sfx, time s, gain, pan)  -- matches src/timeline.ts
CUES = [('tick', 0.20, 0.55, -.3), ('tick', 0.29, 0.55, -.1), ('tick', 0.38, 0.55, .1), ('tick', 0.47, 0.55, .2), ('tick', 0.56, 0.6, .3), ('impact', 0.85, 0.5, 0),
        ('whoosh_up', 0.95, 0.9, 0), ('impact', 1.40, 1.0, 0), ('sparkle', 1.50, 0.6, 0),
        ('whoosh_up', 2.65, 0.7, 0), ('pop', 3.9, 0.35, 0), ('pop', 5.05, 0.35, 0),
        ('whoosh_up', 6.25, 0.7, 0), ('pop', 7.2, 0.3, 0), ('tick', 7.6, 0.5, -.3), ('tick', 7.9, 0.5, -.1), ('tick', 8.2, 0.5, .1), ('tick', 8.5, 0.5, .3), ('pop', 8.8, 0.3, 0), ('pop', 9.35, 0.6, 0),
        ('whoosh_up', 9.85, 0.7, 0), ('pop', 10.9, 0.3, 0), ('chime', 11.0, 0.6, -.2), ('sparkle', 11.15, 0.55, .2), ('chime_hi', 12.2, 0.65, .2),
        ('whoosh_up', 13.45, 0.7, 0), ('pop', 14.45, 0.3, 0), ('pop', 15.2, 0.3, 0), ('pop', 15.75, 0.4, 0), ('chime_hi', 16.2, 0.5, .3), ('pop', 16.75, 0.6, 0),
        ('whoosh_up', 17.1, 0.75, 0), ('pop', 17.8, 0.3, 0), ('whoosh_down', 18.7, 0.8, 0), ('impact', 19.4, 1.0, 0), ('sparkle', 19.9, 0.6, 0),
        ('pop', 21.1, 0.5, 0), ('chime', 21.2, 0.45, 0), ('pop', 21.5, 0.55, 0), ('chime_hi', 21.55, 0.5, 0), ('sparkle', 22.0, 0.35, 0)]
sfx = np.zeros((N, 2))
for k, at, g, p in CUES: place(sfx, lib[k], at, g, p)
save('assets/audio/sfx_track.wav', sfx)
# ---------------- Music (96 BPM, A minor lift -> F C G) ----------------
BPM = 96; beat = 60 / BPM
mus = np.zeros((N, 2))
chords = [(57, (0, 3, 7, 12)), (53, (0, 4, 7, 12)), (48, (0, 4, 7, 12)), (55, (0, 4, 7, 12))]  # Am F C G
bar = 4 * beat; nb = int(D / bar) + 1
for b in range(nb):
    root, iv = chords[b % 4]; at = b * bar
    if at >= D: break
    n = int(bar * SR * 1.15); t = t_(n)
    pad = np.zeros(n)
    for k in iv:
        f = midi(root + k)
        for det in (-0.12, 0, 0.12):
            pad += np.sin(2 * np.pi * f * (1 + det * 0.01) * t + det) + 0.3 * np.sin(4 * np.pi * f * t)
    pad = fft_filter(pad / 12, hi=2200) * env(n, 0.5, 0.9, 1.2)
    place(mus, pad, at, 0.55)
    bass = np.sin(2 * np.pi * midi(root - 12) * t) * env(n, 0.02, 0.5) * 0.5
    place(mus, bass, at, 0.55)
    # arpeggio pluck (enters at 3s, full from 7s)
    if at >= 2.8:
        for i in range(8):
            tt = at + i * beat / 2
            if tt >= D - 0.2: break
            nn = int(0.5 * SR); t2 = t_(nn)
            m = root + 12 + iv[i % 4] + (12 if i % 8 >= 4 else 0)
            x = (np.sin(2 * np.pi * midi(m) * t2) + 0.35 * np.sin(4 * np.pi * midi(m) * t2)) * np.exp(-t2 * 7)
            place(mus, fft_filter(x, hi=5000), tt, 0.2 + (0.06 if at >= 7 else 0), pan=(-.35 if i % 2 else .35))
    # kick + hat from 7s, none during final hold fade
    if 6.9 <= at < 22.5 or (at < 6.9 and False):
        for i in range(4):
            tt = at + i * beat
            nn = int(0.4 * SR); t2 = t_(nn); f = 55 + 80 * np.exp(-t2 * 25)
            place(mus, np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t2 * 9), tt, 0.5)
            hat = fft_filter(rng.standard_normal(int(0.08 * SR)), lo=7000) * np.exp(-t_(int(0.08 * SR)) * 60)
            place(mus, hat, tt + beat / 2, 0.16)
# side-chain-ish duck of music under SFX peaks, master fades
duck = 1 - 0.35 * np.clip(np.abs(fft_filter(sfx[:, 0], hi=8)) * 0 + np.convolve(np.abs(sfx[:, 0]), np.ones(2400) / 2400, 'same') * 6, 0, 1)
mus *= duck[:, None]
tt = t_(N); fade = np.minimum(1, tt / 1.2) * np.minimum(1, (D - tt) / 1.6)
mus *= fade[:, None]
mus = np.tanh(mus * 1.1)
save('assets/audio/music/lernify_theme.wav', mus * 0.8)
json.dump([{'sfx': k, 'time': a, 'gain': g} for k, a, g, p in CUES], open('assets/audio/cues.json', 'w'), indent=1)
print('ok', len(CUES), 'cues')
