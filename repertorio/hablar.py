"""Dice frases con la voz fija de un personaje del repertorio (Qwen3-TTS Base, clonando su muestra de voces/).
    python hablar.py lineas.json salida_dir
lineas.json: [{"id": "r1", "quien": "rai", "texto": "¡Ale! ¡Hola, amigo!"}, ...]"""
import json, os, sys, time, torch, soundfile as sf
from qwen_tts import Qwen3TTSModel
torch.set_num_threads(4)
HERE = os.path.dirname(os.path.abspath(__file__))
V = json.load(open(os.path.join(HERE, "voces_qwen.json")))
lines = json.load(open(sys.argv[1])); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
m = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-Base", device_map="cpu", dtype=torch.float32)
prompts = {}
for ln in lines:
    q = ln["quien"]
    if q not in prompts:
        ref = next(p for p in (os.path.join(HERE, "voces", f"{q}.{e}") for e in ("wav", "mp3")) if os.path.exists(p))
        prompts[q] = m.create_voice_clone_prompt(ref_audio=ref, ref_text=V[q]["muestra"])
    t = time.time()
    w, sr = m.generate_voice_clone(text=ln["texto"], language="Spanish", voice_clone_prompt=prompts[q])
    sf.write(os.path.join(out, f"{ln['id']}.wav"), w[0], sr)
    print(ln["id"], q, f"{len(w[0])/sr:.2f}s en {time.time()-t:.0f}s", flush=True)
print("FIN", flush=True)
