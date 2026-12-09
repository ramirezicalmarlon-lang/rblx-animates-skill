"""Mezcla final: voces + musica (con ducking bajo las voces) + efectos especiales del kit + pajaritos sintetizados."""
import numpy as np, wave, subprocess, os

SR = 48000
DUR = 19.5
N = int(DUR * SR)
SFX = "/home/user/rblx-animates-skill/kit/sfx"
A = "/root/rai/audio"


def load(p):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float64) / 32768


def put(buf, sig, t0, g=1.0, maxdur=None):
    if maxdur:
        sig = sig[:int(maxdur * SR)].copy()
        f = min(len(sig), int(0.05 * SR)); sig[-f:] *= np.linspace(1, 0, f)
    i = int(t0 * SR); j = min(N, i + len(sig))
    buf[i:j] += sig[:j - i] * g


voice = np.zeros(N); fx = np.zeros(N)
LINES = [("r1", 5.2), ("a1", 7.1), ("r2", 10.4), ("a2", 11.4), ("r3", 13.9)]
for n, t in LINES:
    put(voice, load(f"{A}/{n}.wav"), t, 1.0)

music = load(f"{A}/music.wav")[:N]
music = np.pad(music, (0, N - len(music)))
# ducking: baja la musica cuando hablan
duck = np.ones(N)
for n, t in LINES:
    d = len(load(f"{A}/{n}.wav")) / SR
    i0, i1 = int((t - 0.1) * SR), int((t + d + 0.1) * SR)
    duck[i0:i1] = 0.45
k = int(0.08 * SR); duck = np.convolve(duck, np.ones(k) / k, "same")
music *= duck

# efectos especiales (tiempo, archivo, ganancia, duracion maxima)
S = lambda f: load(os.path.join(SFX, f + ".wav"))
cues = [
    (0.0, "footsteps", 0.35, 4.2), (0.3, "pop", 0.5, None),
    (3.45, "ding", 0.6, None), (3.5, "gasp", 0.25, 0.6), (4.3, "ding", 0.6, None),
    (8.8, "whoosh", 0.55, None), (9.0, "footsteps", 0.4, 0.85),
    (9.85, "pop", 0.8, None), (9.86, "sparkle", 0.6, None),
    (15.5, "confetti", 0.6, None), (15.55, "cheer", 0.5, 3.6), (15.8, "kids_laugh", 0.25, 2.0),
    (16.2, "boing", 0.45, None), (17.05, "boing", 0.4, None), (18.0, "sparkle", 0.35, None),
]
for t, f, g, md in cues:
    put(fx, S(f), t, g, md)

# palmada del choque de manos (sintetizada)
rng = np.random.default_rng(1)
n = int(0.18 * SR); tt = np.arange(n) / SR
clap = rng.standard_normal(n) * np.exp(-tt / 0.03); clap = np.convolve(clap, np.ones(3) / 3, "same")
put(fx, clap, 9.85, 0.5)

# pajaritos del parque (sintetizados), suaves de fondo
amb = np.zeros(N)
for i in range(16):
    t0 = rng.uniform(0.2, DUR - 1); m = int(rng.integers(2, 4))
    for c in range(m):
        d = 0.09; nn = int(d * SR); tt = np.arange(nn) / SR
        f = rng.uniform(2800, 4200) + 1800 * np.sin(np.pi * tt / d)
        ch = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * tt / d) ** 2
        put(amb, ch, t0 + c * 0.13, 0.05)

mix = voice * 1.0 + music * 0.38 + fx * 0.8 + amb
fo = int(0.6 * SR); mix[-fo:] *= np.linspace(1, 0, fo)
mix /= max(1.0, np.abs(mix).max() / 0.95)
with wave.open(f"{A}/mix.wav", "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix * 32767).astype(np.int16).tobytes())
print("mix ok", np.abs(mix).max())
