# Mide claridad (Whisper) y tono (F0) de cada candidata y de la muestra Qwen original -> <carpeta>/a.json. Correr con ~/.estudio/qvenv/bin/python.
import json, os, sys, re, difflib, glob
import numpy as np, librosa
from faster_whisper import WhisperModel
D = sys.argv[1]; R = "/home/user/rblx-animates-skill/repertorio"
V = json.load(open(f"{R}/voces_qwen.json"))
FR = ["¡Hola! ¿Quieres venir a jugar al parque conmigo?", "¡No puede ser! ¿De verdad hiciste eso tú solito?"]
ear = WhisperModel("small", device="cpu", compute_type="int8")
def norm(t):
    t = t.lower()
    for a, b in zip("áéíóúü", "aeiouu"): t = t.replace(a, b)
    return re.sub(r"[^a-z0-9]", "", t.replace("ñ", "n"))
def f0(y):
    f, vf, _ = librosa.pyin(y, fmin=70, fmax=900, sr=16000, frame_length=1024)
    f = f[~np.isnan(f)]; return float(np.median(f)) if len(f) else 0.0
out_p = f"{D}/a.json"; out = json.load(open(out_p)) if os.path.exists(out_p) else {}
files = sorted(glob.glob(f"{D}/*.wav")) + [f"{R}/voces/{q}.mp3" for q in V]
for p in files:
    k = os.path.basename(p)
    if k in out: continue
    y, _ = librosa.load(p, sr=16000)
    m = re.search(r"_(\d)\.wav$", k)
    if m: ref = FR[int(m.group(1))]
    elif k.endswith("_muestra.wav") or k.endswith(".mp3"): ref = V[k.split("__")[0].split(".")[0]]["muestra"]
    else: continue
    heard = " ".join(s.text for s in ear.transcribe(y, language="es")[0])
    out[k] = {"oido": heard.strip(), "clar": difflib.SequenceMatcher(None, norm(ref), norm(heard)).ratio(),
              "f0": f0(y), "dur": len(y) / 16000}
    json.dump(out, open(out_p, "w"), ensure_ascii=False, indent=0)
print("a listo", len(out))
