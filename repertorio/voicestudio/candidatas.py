# Genera voces candidatas en VoiceStudio por personaje: diseno VoxCPM2 (2 semillas) + clon VoxCPM2 (fase vox) y clon CosyVoice 3 (--cosy).
#   python3 candidatas.py <carpeta> [ids...] [--cosy]
import json, os, sys
sys.path.insert(0, "/home/user/rblx-animates-skill/estudio")
import vstudio as v
R = "/home/user/rblx-animates-skill/repertorio"
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
V = json.load(open(f"{R}/voces_qwen.json")); D = json.load(open(f"{R}/voicestudio/diseno_en.json"))
FR = ["¡Hola! ¿Quieres venir a jugar al parque conmigo?", "¡No puede ser! ¿De verdad hiciste eso tú solito?"]
ids = [a for a in sys.argv[2:] if not a.startswith("--")] or list(V)
FASE = "cosy" if "--cosy" in sys.argv else "vox"
v.arrancar()
for q in ids:
    ref = f"{R}/voces/{q}.mp3"; mu = V[q]["muestra"]
    def go(name, fn):
        p = f"{OUT}/{q}__{name}.wav"
        if os.path.exists(p) and os.path.getsize(p) > 1000: return
        try: fn(p)
        except Exception as e: print("ERR", q, name, e, flush=True)
    # 1) diseno: muestra desde la descripcion (2 semillas), luego clonarla
    if FASE == "cosy":
        for i, t in enumerate(FR):
            go(f"cclon_{i}", lambda p: v.generar(t, p, "cosyvoice", ref=ref, ref_texto=mu))
        print("ok", q, flush=True); continue
    for sd in (11, 23):
        go(f"vdis{sd}_muestra", lambda p: v.generar(mu, p, "voxcpm2", instruct=D[q], seed=sd))
        dm = f"{OUT}/{q}__vdis{sd}_muestra.wav"
        for i, t in enumerate(FR):
            go(f"vdis{sd}_{i}", lambda p: v.generar(t, p, "voxcpm2", ref=dm, ref_texto=mu))
    for i, t in enumerate(FR):
        go(f"vclon_{i}", lambda p: v.generar(t, p, "voxcpm2", ref=ref, ref_texto=mu))
    print("ok", q, flush=True)
