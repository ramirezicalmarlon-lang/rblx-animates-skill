"""Paso 1 - Voces. Lee el guion, genera cada dialogo con la voz fija de su personaje (VoiceStudio en local, motor de
repertorio/voces_vs.json clonando la muestra de repertorio/voces/<id>.wav), hace N tomas, elige con Whisper la que
mejor se entiende, recorta silencios y normaliza. Escribe <trabajo>/voz/<id>.wav y <trabajo>/voz/voces.json {id: {dur, texto, oido, score}}.
    ~/.estudio/qvenv/bin/python estudio/voces.py guion.json [--tomas 3]"""
import json, os, re, subprocess, sys, time, difflib
import numpy as np, soundfile as sf
import common as C

args = sys.argv[1:]
G = C.load_guion(args[0])
TOMAS = int(args[args.index("--tomas") + 1]) if "--tomas" in args else 3
W = C.workdir(G)
OUT = os.path.join(W, "voz"); os.makedirs(OUT, exist_ok=True)
VS = json.load(open(os.path.join(C.REPERTORIO, "voces_vs.json")))
P = C.personajes()

lineas = [b for b in G["beats"] if b.get("texto") and b["accion"] in ("habla",)]
meta_p = os.path.join(OUT, "voces.json")
meta = json.load(open(meta_p)) if os.path.exists(meta_p) else {}
todo = [b for b in lineas if not (b["id"] in meta and meta[b["id"]]["texto"] == b["texto"] and os.path.exists(os.path.join(OUT, b["id"] + ".wav")))]
print(f"{len(lineas)} dialogos, {len(todo)} por generar, {TOMAS} tomas cada uno", flush=True)
if not todo:
    sys.exit(0)

import vstudio
from faster_whisper import WhisperModel
import scipy.signal as ss
vstudio.arrancar()
ear = WhisperModel("small", device="cpu", compute_type="int8")
TMP = os.path.join(OUT, "_toma.wav")


def norm(t):
    t = t.lower()
    for a, b in zip("áéíóúü", "aeiouu"):
        t = t.replace(a, b)
    t = t.replace("ñ", "n").replace("ny", "n").replace("ni", "n")
    return re.sub(r"[^a-z0-9]", "", t)      # letras seguidas: "es Toño" = "Estoño" no cuenta como error


def oir(w, sr):
    y = ss.resample_poly(w, 16000, sr).astype(np.float32)
    segs, _ = ear.transcribe(y, language="es")
    return " ".join(s.text.strip() for s in segs)


for b in todo:
    vz = VS[P[b["quien"]]["voz"]]
    ref = os.path.join(C.REPERTORIO, vz["archivo"])
    best = None
    for k in range(TOMAS):
        t0 = time.time()
        vstudio.generar(b["texto"], TMP, vz["motor"], ref=ref, ref_texto=vz["muestra"])
        w, sr = sf.read(TMP, dtype="float32")
        w = w.mean(1) if w.ndim > 1 else w
        heard = oir(w, sr)
        score = difflib.SequenceMatcher(None, norm(b["texto"]), norm(heard)).ratio()
        print(f"  {b['id']} toma {k+1}: {score:.2f} '{heard}' ({time.time()-t0:.0f}s)", flush=True)
        if best is None or score > best[0]:
            best = (score, w, sr, heard)
        if score >= 0.999:
            break
    score, w, sr, heard = best
    raw = os.path.join(OUT, b["id"] + "_raw.wav"); sf.write(raw, w, sr)
    fin = os.path.join(OUT, b["id"] + ".wav")
    tempo = float(b.get("tempo", 1.0))
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", raw, "-af",
                    "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
                    f"atempo={tempo},loudnorm=I=-16:TP=-1.5", "-ar", "48000", "-ac", "1", fin], check=True)
    os.remove(raw)
    if os.path.exists(TMP): os.remove(TMP)
    meta[b["id"]] = dict(texto=b["texto"], quien=b["quien"], dur=round(C.dur(fin), 3), oido=heard, score=round(score, 3))
    json.dump(meta, open(meta_p, "w"), ensure_ascii=False, indent=1)
print("FIN voces", flush=True)
