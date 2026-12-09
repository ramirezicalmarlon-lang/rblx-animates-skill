"""Paso 4 - Musica. plan["musica"] puede ser:
  - el nombre de una pista de repertorio/musica (sin extension), p. ej. "parque_alegre" -> se ajusta a la duracion;
  - un prompt en ingles -> MusicGen (gratis, local) a traves del motor de audio de HyperFrames; la pista nueva se
    guarda tambien en repertorio/musica/<slug>.mp3 para reutilizarla.
    python estudio/musica.py <trabajo>/plan.json"""
import json, os, subprocess, sys, time, shutil
import common as C

plan = json.load(open(sys.argv[1], encoding="utf-8"))
W = os.path.dirname(os.path.abspath(sys.argv[1]))
out = os.path.join(W, "musica.wav")
m = plan["musica"]
lib = os.path.join(C.REPERTORIO, "musica", m + ".mp3")
end = plan["end"]
if os.path.exists(lib):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-stream_loop", "-1", "-i", lib, "-t", str(end), "-af",
                    f"afade=t=out:st={max(0, end - 1.2)}:d=1.2", "-ar", "48000", out], check=True)
    print("musica de repertorio:", m)
    sys.exit(0)

hf = os.path.join(W, "_bgm"); os.makedirs(hf, exist_ok=True)
js = f"""import {{ generateBgmDetached }} from {json.dumps(os.path.join(C.HF, 'skills/media-use/audio/scripts/lib/bgm.mjs'))};
const r = generateBgmDetached({{ prompt: {json.dumps(m)}, durationS: {end}, hyperframesDir: {json.dumps(hf)}, hasVoice: true, anomalies: [] }});
console.log(JSON.stringify(r));"""
open(os.path.join(hf, "bgm.mjs"), "w").write(js)
env = dict(os.environ, PATH=os.path.dirname(C.QPY) + os.pathsep + os.environ["PATH"])
r = json.loads(subprocess.check_output(["node", os.path.join(hf, "bgm.mjs")], env=env).decode().strip().splitlines()[-1])
print("MusicGen lanzado:", r.get("provider"), r.get("mode"), flush=True)
track = os.path.join(hf, r["path"])
pid = r.get("pid")
t0 = time.time()
while not os.path.exists(track):
    if pid and subprocess.run(["kill", "-0", str(pid)], capture_output=True).returncode != 0 and not os.path.exists(track):
        raise SystemExit("MusicGen fallo: ver " + str(r.get("log")))
    if time.time() - t0 > 1800:
        raise SystemExit("MusicGen tardo demasiado")
    time.sleep(5)
time.sleep(2)
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", track, "-af", f"afade=t=out:st={max(0, end - 1.2)}:d=1.2",
                "-ar", "48000", out], check=True)
keep = os.path.join(C.REPERTORIO, "musica", plan["slug"] + ".mp3")
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", track, "-c:a", "libmp3lame", "-q:a", "2", keep], check=True)
print("musica generada ->", out, "(guardada tambien en", keep + ")")
