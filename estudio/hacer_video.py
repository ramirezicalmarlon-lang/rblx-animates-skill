"""Guion -> video. Corre los pasos en orden; cada uno se salta si ya esta hecho (se puede relanzar sin perder nada).
    python3 estudio/hacer_video.py estudio/guiones/<guion>.json [--paso voces|plan|stills|musica|render|montaje]
                                   [--hasta stills] [--pct 50] [--tomas 3]
Pasos:
  voces   Qwen3-TTS, mejor de N tomas segun Whisper           (~15-40 s por dialogo)
  plan    linea de tiempo, camaras, subtitulos, efectos       (instantaneo)
  stills  fotos de control de cada beat en <trabajo>/stills    (~15 s cada una)  <- REVISALAS antes de seguir
          + QA de pies: cuanto patina o se hunde cada pie, por personaje y beat (~1 min)
  musica  pista del repertorio o MusicGen nueva               (0-3 min)
  render  animacion completa en Blender                        (~10 s por cuadro sin GPU: 20 s de video ~ 1,5 h)
  montaje HyperFrames: textos + voces + musica + efectos       (~1,5 min) -> videos/<slug>.mp4
El render es largo: lanzalo en segundo plano (nohup ... &) y vigila <trabajo>/render.log."""
import json, os, shutil, subprocess, sys, glob, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as C

a = sys.argv[1:]
guion = os.path.abspath(a[0])
opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
PASOS = ["voces", "plan", "stills", "musica", "render", "montaje"]
solo = opt("--paso"); hasta = opt("--hasta", "montaje"); pct = opt("--pct", "50"); tomas = opt("--tomas", "3")
G = C.load_guion(guion)
W = C.workdir(G)
shutil.copy(guion, os.path.join(W, "guion.json"))
plan_p = os.path.join(W, "plan.json")
todo = [solo] if solo else PASOS[:PASOS.index(hasta) + 1]
print("trabajo:", W, "| pasos:", ", ".join(todo), flush=True)


def run(cmd, **kw):
    print("$", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True, cwd=HERE, **kw)


for p in todo:
    t0 = time.time()
    if p == "voces":
        run([C.QPY, "voces.py", guion, "--tomas", tomas])
        for k, v in json.load(open(os.path.join(W, "voz/voces.json"), encoding="utf-8")).items():
            flag = "" if v["score"] >= 0.95 else "   <-- REVISAR: Whisper oyo otra cosa"
            print(f"  {k} {v['quien']:8s} {v['dur']:.2f}s  '{v['texto']}' -> oido '{v['oido']}' ({v['score']}){flag}")
    elif p == "plan":
        run([sys.executable, "plan.py", guion])
    elif p == "stills":
        shutil.rmtree(os.path.join(W, "stills"), ignore_errors=True)
        n_beats = len(json.load(open(plan_p, encoding="utf-8"))["beats"])
        for intento in range(8):                         # Blender a veces se cae: relanza y sigue con las que faltan
            r = subprocess.run([C.BPY, "escena.py", plan_p, "stills", "40"], cwd=HERE, stdout=subprocess.DEVNULL)
            if r.returncode == 0 and len(glob.glob(os.path.join(W, "stills/*.png"))) >= n_beats:
                break
        st = sorted(glob.glob(os.path.join(W, "stills/*.png")))
        from_bpy = f"""
import glob
from PIL import Image
fs={st!r}; ims=[Image.open(f).resize((216,384)) for f in fs]
Wd=Image.new('RGB',(216*len(ims),384)); [Wd.paste(im,(i*216,0)) for i,im in enumerate(ims)]; Wd.save({os.path.join(W, 'stills_tira.png')!r})"""
        subprocess.run([C.BPY, "-c", from_bpy], check=True)
        print("tira de control:", os.path.join(W, "stills_tira.png"))
        qa = subprocess.run([C.BPY, "escena.py", plan_p, "qa"], cwd=HERE, capture_output=True, text=True).stdout
        print("pies (deberia quedar < 1,5 cm/cuadro de media):")
        print("\n".join(l for l in qa.splitlines() if l.strip().startswith(("pies", "patas", "TOTAL"))))
    elif p == "musica":
        run([sys.executable, "musica.py", plan_p])
    elif p == "render":
        plan = json.load(open(plan_p, encoding="utf-8"))
        n = int(round(plan["end"] * C.FPS)) + 1
        fr = os.path.join(W, "frames"); os.makedirs(fr, exist_ok=True)
        log = open(os.path.join(W, "render.log"), "a")
        for intento in range(200):           # Blender a veces se cae: se reanuda donde quedo
            hechos = len(glob.glob(os.path.join(fr, "f_*.png")))
            print(f"  render: {hechos}/{n} cuadros", flush=True)
            if hechos >= n:
                break
            subprocess.run([C.BPY, "escena.py", plan_p, "anim", pct, "0", str(n - 1)], cwd=HERE, stdout=log, stderr=log)
        else:
            raise SystemExit("el render no termino")
    elif p == "montaje":
        run([sys.executable, "montaje.py", plan_p])
    print(f"== {p} listo en {time.time() - t0:.0f}s", flush=True)
