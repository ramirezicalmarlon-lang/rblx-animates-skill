"""Cliente minimo de VoiceStudio (debpalash/VoiceStudio), corriendo en local en http://127.0.0.1:3900.
Solo motores con licencia comercial (Apache-2.0): voxcpm2 y cosyvoice. OmniVoice (CC-BY-NC) e IndexTTS no se usan.
    arrancar()                       -> levanta el backend si no responde (instalado por estudio/setup.sh)
    generar(texto, salida, motor, ref=..., ref_texto=..., instruct=..., seed=...)"""
import os, subprocess, time, urllib.request

URL = os.environ.get("VOICESTUDIO_URL", "http://127.0.0.1:3900")
DIR = os.path.expanduser("~/.estudio/vstudio")
MOTORES = ("voxcpm2", "cosyvoice")


def vivo():
    try:
        return urllib.request.urlopen(URL + "/health", timeout=3).status == 200
    except Exception:
        return False


def arrancar(espera=180):
    if vivo():
        return
    log = open(os.path.expanduser("~/.estudio/vstudio_api.log"), "a")
    subprocess.Popen([os.path.join(DIR, ".venv/bin/python"), "-m", "uvicorn", "main:app", "--app-dir", "backend",
                      "--host", "127.0.0.1", "--port", URL.rsplit(":", 1)[1]], cwd=DIR, stdout=log, stderr=log,
                     start_new_session=True)
    t0 = time.time()
    while time.time() - t0 < espera:
        if vivo():
            return
        time.sleep(3)
    raise RuntimeError("VoiceStudio no arranco; mira ~/.estudio/vstudio_api.log")


def generar(texto, salida, motor="voxcpm2", ref=None, ref_texto=None, instruct=None, seed=None, idioma="Spanish"):
    assert motor in MOTORES, f"motor {motor} no permitido (solo {MOTORES})"
    cmd = ["curl", "-s", "-X", "POST", URL + "/generate", "-o", salida, "-w", "%{http_code}",
           "--form-string", f"text={texto}", "--form-string", f"language={idioma}",
           "--form-string", f"engine={motor}", "--form-string", "effect_preset=raw"]
    if ref:
        cmd += ["-F", f"ref_audio=@{ref}"]
        if ref_texto:
            cmd += ["--form-string", f"ref_text={ref_texto}"]
    if instruct:
        cmd += ["--form-string", f"instruct={instruct}"]
    if seed is not None:
        cmd += ["--form-string", f"seed={seed}"]
    code = subprocess.run(cmd, capture_output=True, text=True, timeout=1800).stdout.strip()
    if code != "200":
        msg = open(salida, errors="replace").read()[:300] if os.path.exists(salida) else ""
        raise RuntimeError(f"VoiceStudio {motor} -> {code}: {msg}")
    return salida


# --- instalacion de motores (la llama estudio/setup.sh) ---------------------------------------------------------
# El instalador de VoiceStudio baja algunas dependencias de CosyVoice como tarball de GitHub, que el proxy de las
# sesiones en la nube bloquea; aqui se traen con git a la misma ruta y con la marca de revision que espera.
EXTRAS_COSY = [("third_party/Matcha-TTS", "https://github.com/shivammehta25/Matcha-TTS.git", "dd9105b34bf2be2230f4aa1e4769fb586a3c824e"),
               ("third_party/PyWorld", "https://github.com/JeremyCCHsu/Python-Wrapper-for-World-Vocoder.git", "f31ad88d543fdaebbda2d0c9a5e4d4f991ae0b6c"),
               ("third_party/PyWorld/lib/World", "https://github.com/mmorise/World.git", "d625e7608ca23a870018f01e7c562ac683d9847f")]


def _post(ruta):
    req = urllib.request.Request(URL + ruta, method="POST")
    return urllib.request.urlopen(req, timeout=60).read().decode()


def _estado(motor):
    import json
    return json.loads(urllib.request.urlopen(f"{URL}/engines/sidecar/{motor}/install/status", timeout=30).read())


def _esperar(motor):
    while True:
        e = _estado(motor)
        j = e.get("job") or {}
        if e.get("installed") or j.get("state") in ("succeeded", "failed"):
            return e
        time.sleep(10)


def instalar_motores():
    import shutil
    arrancar()
    for motor in MOTORES:
        if _estado(motor).get("installed"):
            print(f"  {motor}: ya instalado"); continue
        print(f"  {motor}: instalando ...", flush=True)
        _post(f"/engines/sidecar/{motor}/install")
        e = _esperar(motor)
        if not e.get("installed") and motor == "cosyvoice":
            base = os.path.join(os.path.expanduser("~/.omnivoice/engines/cosyvoice/CosyVoice"))
            for ruta, repo, rev in EXTRAS_COSY:
                d = os.path.join(base, ruta)
                keep = os.path.join(d, "lib") if ruta.endswith("PyWorld") else None
                if os.path.isdir(d) and not os.path.exists(os.path.join(d, ".voicestudio_source_revision")):
                    shutil.rmtree(d)
                if not os.path.isdir(d):
                    subprocess.run(["git", "clone", "-q", repo, d], check=True)
                    subprocess.run(["git", "-C", d, "checkout", "-q", rev], check=True)
                    shutil.rmtree(os.path.join(d, ".git"), ignore_errors=True)
                    if ruta.endswith("Matcha-TTS"):
                        shutil.rmtree(os.path.join(d, "data"), ignore_errors=True)
                open(os.path.join(d, ".voicestudio_source_revision"), "w").write(rev + "\n")
            _post(f"/engines/sidecar/{motor}/install")
            e = _esperar(motor)
        print(f"  {motor}: {'ok' if e.get('installed') else 'FALLO: ' + str((e.get('job') or {}).get('error'))}", flush=True)


if __name__ == "__main__":
    import sys
    if "--instalar" in sys.argv:
        instalar_motores()
