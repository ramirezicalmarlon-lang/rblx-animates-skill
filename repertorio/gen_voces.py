"""Genera la muestra de voz de cada personaje con Qwen3-TTS VoiceDesign (gratis, Apache 2.0, CPU)."""
import json, os, sys, time, torch, soundfile as sf
from qwen_tts import Qwen3TTSModel
torch.set_num_threads(4)
HERE = os.path.dirname(os.path.abspath(__file__))
V = json.load(open(os.path.join(HERE, "voces_qwen.json")))
m = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign", device_map="cpu", dtype=torch.float32)
for k, v in V.items():
    out = os.path.join(HERE, "voces", f"{k}.wav")
    if os.path.exists(out):
        continue
    t = time.time()
    w, sr = m.generate_voice_design(text=v["muestra"], language="Spanish", instruct=v["instruct"])
    sf.write(out, w[0], sr)
    print(k, f"{len(w[0])/sr:.1f}s audio en {time.time()-t:.0f}s", flush=True)
print("FIN")
