"""Musica original alegre (numpy): marimba + bajo saltarin + acordes + bateria ligera. 19.5 s, 48 kHz.
La energia sigue la historia: intro ligera, pausa en el '!', subida en la carrera, golpe en el choque, fiesta al final."""
import numpy as np, wave, sys

SR = 48000
DUR = 19.5
BPM = 124
B = 60 / BPM
N = int(DUR * SR)
out = np.zeros(N)
rng = np.random.default_rng(3)


def midi(m):
    return 440 * 2 ** ((m - 69) / 12)


def env(n, a=0.005, d=0.25):
    t = np.arange(n) / SR
    e = np.minimum(1, t / a) * np.exp(-t / d)
    return e


def add(sig, t0, gain=1.0):
    i = int(t0 * SR)
    if i >= N:
        return
    j = min(N, i + len(sig))
    out[i:j] += sig[:j - i] * gain


def marimba(m, dur=0.35):
    n = int(dur * SR); t = np.arange(n) / SR; f = midi(m)
    s = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * f * 4 * t) * np.exp(-t / 0.03)
    return s * env(n, 0.002, 0.16)


def bass(m, dur):
    n = int(dur * SR); t = np.arange(n) / SR; f = midi(m)
    s = np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 2 * f * t)
    return np.tanh(1.5 * s) * env(n, 0.004, dur * 0.6)


def pad(ms, dur):
    n = int(dur * SR); t = np.arange(n) / SR
    s = sum(np.sin(2 * np.pi * midi(m) * t * (1 + d)) for m in ms for d in (-0.003, 0.003))
    a = np.minimum(1, t / 0.15) * np.minimum(1, (dur - t) / 0.2).clip(0, 1)
    return s * a / (2 * len(ms))


def kick():
    n = int(0.3 * SR); t = np.arange(n) / SR
    f = 50 + 90 * np.exp(-t / 0.04)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.12)


def clap():
    n = int(0.2 * SR); t = np.arange(n) / SR
    s = rng.standard_normal(n) * (np.exp(-t / 0.05) + 0.6 * np.exp(-((t - 0.012) % 0.011) / 0.003) * (t < 0.035))
    return np.convolve(s, np.ones(4) / 4, "same")


def hat():
    n = int(0.06 * SR); t = np.arange(n) / SR
    s = rng.standard_normal(n); s = np.diff(s, prepend=0)
    return s * np.exp(-t / 0.015)


def riser(dur):
    n = int(dur * SR); t = np.arange(n) / SR
    f = 300 * (1 + 6 * (t / dur) ** 2)
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.3 + rng.standard_normal(n) * 0.25) * (t / dur) ** 2


# progresion I - V - vi - IV en Do mayor (C G Am F), un acorde por compas
CH = [(60, 64, 67), (55, 59, 62), (57, 60, 64), (53, 57, 60)]
ROOT = [36, 43, 45, 41]
MEL = [[72, 76, 79, 76, 74, 72, 74, 76], [74, 71, 74, 79, 77, 74, 71, 74],
       [72, 76, 72, 69, 72, 76, 81, 79], [77, 76, 74, 72, 74, 72, 69, 72]]


def level(t):
    """Intensidad por seccion (0..1)."""
    if t < 3.4: return 0.75
    if t < 5.2: return 0.35          # el "!" - casi todo se calla
    if t < 8.8: return 0.55          # saludos (bajo de la voz)
    if t < 9.85: return 0.8          # carrera
    if t < 15.5: return 0.5          # charla
    return 1.0                       # fiesta


bar = 4 * B
t = 0.0
k = 0
while t < DUR:
    c = k % 4
    L = level(t)
    add(pad(CH[c], bar), t, 0.22 * L)
    for b8 in range(8):
        tt = t + b8 * B / 2
        if tt >= DUR: break
        Lb = level(tt)
        if not (3.4 <= tt < 5.2):
            add(marimba(MEL[c][b8]), tt, 0.32 * Lb)
        if b8 % 2 == 0:
            add(bass(ROOT[c] + (12 if b8 == 4 else 0), B * 0.9), tt, 0.35 * Lb)
            add(kick(), tt, 0.5 * Lb if Lb > 0.4 else 0)
        if b8 in (2, 6) and Lb > 0.45:
            add(clap(), tt, 0.25 * Lb)
        add(hat(), tt + B / 4, 0.12 * Lb)
    t += bar; k += 1

add(riser(1.05), 8.8, 0.35)                       # subida antes del choque de manos
# un "tada" de marimba en el choque y al empezar la fiesta
for i, m in enumerate((72, 76, 79, 84)):
    add(marimba(m, 0.6), 9.85 + i * 0.05, 0.4)
    add(marimba(m, 0.8), 15.5 + i * 0.06, 0.45)

# fade final
fo = int(1.2 * SR); out[-fo:] *= np.linspace(1, 0, fo)
out /= np.abs(out).max() + 1e-9
out *= 0.8
pcm = (out * 32767).astype(np.int16)
with wave.open(sys.argv[1] if len(sys.argv) > 1 else "music.wav", "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print("ok")
