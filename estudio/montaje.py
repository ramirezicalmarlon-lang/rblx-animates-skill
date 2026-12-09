"""Paso 6 - Montaje final en HyperFrames: video de Blender + textos animados + voces + musica (con ducking) +
efectos. Escribe el proyecto en <trabajo>/hf, lo verifica, lo renderiza a <trabajo>/<slug>.mp4 y deja una copia
ligera en videos/<slug>.mp4 del repositorio.
    python estudio/montaje.py <trabajo>/plan.json [--sin-render]"""
import json, os, shutil, subprocess, sys
import common as C

plan = json.load(open(sys.argv[1], encoding="utf-8"))
W = os.path.dirname(os.path.abspath(sys.argv[1]))
HFD = os.path.join(W, "hf")
END = plan["end"]
for d in ("assets/video", "assets/voz", "assets/sfx", "assets/bgm", "assets/fonts", "compositions"):
    os.makedirs(os.path.join(HFD, d), exist_ok=True)
CLI = ["node", os.path.join(C.HF, "skills/hyperframes/scripts/plugin-cli.mjs")]

# ---- recursos
vid = os.path.join(HFD, "assets/video/escena.mp4")
subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(C.FPS), "-i", os.path.join(W, "frames/f_%04d.png"),
                "-vf", "scale=1080:1920:flags=lanczos", "-c:v", "libx264", "-crf", "16", "-g", "30", "-pix_fmt", "yuv420p",
                vid], check=True)
for k in plan["voz"]:
    shutil.copy(os.path.join(W, "voz", k + ".wav"), os.path.join(HFD, "assets/voz", k + ".wav"))
for f in {s["f"] for s in plan["sfx"]}:
    shutil.copy(os.path.join(C.REPERTORIO, "sonidos", f + ".mp3"), os.path.join(HFD, "assets/sfx", f + ".mp3"))
shutil.copy(os.path.join(W, "musica.wav"), os.path.join(HFD, "assets/bgm/musica.wav"))
shutil.copy(os.path.join(C.KIT, "assets/fonts/Bangers-Regular.ttf"), os.path.join(HFD, "assets/fonts/"))
json.dump({"$schema": "https://hyperframes.heygen.com/schema/hyperframes.json",
           "registry": "https://raw.githubusercontent.com/heygen-com/hyperframes/main/registry",
           "paths": {"blocks": "compositions", "components": "compositions/components", "assets": "assets"},
           "media": {"autoProxy": True}, "authoringSkill": "hyperframes"}, open(os.path.join(HFD, "hyperframes.json"), "w"), indent=2)
json.dump({"name": plan["slug"], "private": True, "type": "module"}, open(os.path.join(HFD, "package.json"), "w"), indent=2)
json.dump({"id": plan["slug"], "name": plan["slug"]}, open(os.path.join(HFD, "meta.json"), "w"), indent=2)

D = {}
def fdur(rel):
    if rel not in D:
        D[rel] = C.dur(os.path.join(HFD, rel))
    return D[rel]

# ---- pistas de audio (cada una con duracion explicita; lanes sin solapes)
lanes = {}
def lane(kind, t0, t1):
    base = {"voz": 2, "musica": 3, "sfx": 4}[kind]
    k = base if kind != "sfx" else 4
    while any(not (t1 <= a or t0 >= b) for a, b in lanes.get(k, [])):
        k += 1
    lanes.setdefault(k, []).append((t0, t1))
    return k

audio = []
for k, v in sorted(plan["voz"].items(), key=lambda kv: kv[1]["t"]):
    rel = f"assets/voz/{k}.wav"; d = min(fdur(rel), END - v["t"])
    audio.append(f'<audio id="v-{k}" class="clip" src="{rel}" data-start="{v["t"]:.3f}" data-duration="{d:.3f}" '
                 f'data-track-index="{lane("voz", v["t"], v["t"] + d)}" data-volume="1"></audio>')
# musica con ducking: base 0.32, 0.12 bajo la voz, 0.42 en la celebracion
pts = [(0, 0.32)]
for a, b in plan["duck"]:
    pts += [(max(0, a - 0.1), 0.32), (a + 0.05, 0.12), (b, 0.12), (b + 0.15, 0.32)]
for bt in plan["beats"]:
    if bt["accion"] == "celebran":
        pts += [(bt["t0"], 0.32), (bt["t0"] + 0.15, 0.42)]
pts.append((END, pts[-1][1]))
pts = sorted({round(t, 3): v for t, v in pts}.items())
auto = json.dumps({"version": 1, "lanes": [{"target": "volume", "points": [{"t": t, "v": v} for t, v in pts]}]})
audio.append(f'<audio id="musica" class="clip" src="assets/bgm/musica.wav" data-start="0" data-duration="{min(END, fdur("assets/bgm/musica.wav")):.3f}" '
             f"data-track-index=\"3\" data-volume=\"1\" data-fade-in=\"0.3\" data-fade-out=\"1.2\" data-automation='{auto}'></audio>")
for i, s in enumerate(plan["sfx"]):
    rel = f"assets/sfx/{s['f']}.mp3"
    if s["t"] >= END:
        continue
    d = fdur(rel) - s["ms"]
    if s["d"]:
        d = min(d, s["d"])
    d = min(d, END - s["t"])
    ms = f' data-media-start="{s["ms"]}"' if s["ms"] else ""
    fo = ' data-fade-out="0.25"' if s["d"] else ""
    audio.append(f'<audio id="s{i:02d}-{s["f"].replace("_", "")}" class="clip" src="{rel}" data-start="{s["t"]:.3f}"{ms} '
                 f'data-duration="{d:.3f}" data-track-index="{lane("sfx", s["t"], s["t"] + d)}" data-volume="{s["v"]}"{fo}></audio>')

index = f"""<!doctype html>
<html lang="es">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1080, height=1920" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ margin: 0; width: 1080px; height: 1920px; overflow: hidden; background: #000; }}
      #root {{ width: 100%; height: 100%; position: relative; }}
      #escena {{ position: absolute; left: 0; top: 0; width: 1080px; height: 1920px; object-fit: contain; z-index: 1; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{END}" data-width="1080" data-height="1920">
      <video id="escena" class="clip" src="assets/video/escena.mp4" data-start="0" data-duration="{END}" data-track-index="0" muted playsinline></video>
      <div id="textos" data-composition-id="textos" data-composition-src="compositions/textos.html" data-start="0" data-duration="{END}"
           data-track-index="1" data-track-kind="captions" data-width="1080" data-height="1920" style="z-index: 2"></div>
      {chr(10).join('      ' + a for a in audio).strip()}
    </div>
    <script>
      const tl = gsap.timeline({{ paused: true }});
      window.__timelines["main"] = tl;
    </script>
  </body>
</html>
"""
open(os.path.join(HFD, "index.html"), "w", encoding="utf-8").write(index)

# ---- textos
esc = lambda s: s.replace("&", "&amp;").replace("<", "&lt;")
els, tw = [], []
first_end = plan["beats"][0]["t1"] if plan["beats"] else 3.3
if plan.get("titulo"):
    td = max(1.6, min(3.3, first_end) - 0.25)
    els.append(f'<div id="tx-titulo" class="clip titulo" data-start="0.25" data-duration="{td:.2f}"><span>{esc(plan["titulo"])}</span></div>')
    tw += ['tl.fromTo("#tx-titulo span",{scale:0,rotation:-8},{scale:1,rotation:0,duration:0.45,ease:"back.out(2.2)"},0.25);',
           f'tl.to("#tx-titulo span",{{scale:0,duration:0.18,ease:"back.in(2)"}},{0.25 + td - 0.2:.2f});']
for i, g in enumerate(plan["tags"]):
    els.append(f'<div id="tx-tag{i}" class="clip etiqueta" data-start="{g["t0"]:.3f}" data-duration="{g["d"]:.3f}">'
               f'<span style="background:{g["color"]}">{esc(g["texto"])}</span></div>')
    tw.append(f'tl.fromTo("#tx-tag{i} span",{{x:-260,opacity:0}},{{x:0,opacity:1,duration:0.22,ease:"power3.out"}},{g["t0"]:.3f});')
for i, c in enumerate(plan["caps"]):
    els.append(f'<div id="tx-c{i}" class="clip sub" data-start="{c["t0"]:.3f}" data-duration="{c["d"]:.3f}"><span class="{c["color"]}">{esc(c["texto"])}</span></div>')
    tw.append(f'tl.fromTo("#tx-c{i} span",{{scale:0.55}},{{scale:1,duration:0.2,ease:"back.out(3)"}},{c["t0"]:.3f});')
cel = [b for b in plan["beats"] if b["accion"] == "celebran"]
if plan.get("texto_final"):
    tf = (cel[0]["t0"] + 0.2) if cel else max(0, END - 3.0)
    lines = "<br/>".join(esc(x) for x in plan["texto_final"].split("|"))
    els.append(f'<div id="tx-fin" class="clip fin" data-start="{tf:.3f}" data-duration="{END - tf:.3f}"><span>{lines}</span></div>')
    tw.append(f'tl.fromTo("#tx-fin span",{{scale:0,rotation:6}},{{scale:1,rotation:0,duration:0.5,ease:"back.out(2.4)"}},{tf:.3f});')
textos = f"""<template>
  <style>
    @font-face {{ font-family: "Bangers"; src: url("assets/fonts/Bangers-Regular.ttf"); }}
    #root {{ position: absolute; inset: 0; font-family: "Bangers", sans-serif; }}
    #root .clip {{ position: absolute; left: 110px; right: 110px; text-align: center; }}
    #root span {{ display: inline-block; -webkit-text-stroke: 14px #0a0a0a; paint-order: stroke fill;
                  text-shadow: 6px 9px 0 rgba(0,0,0,0.55); letter-spacing: 2px; }}
    .titulo {{ top: 420px; }} .titulo span {{ font-size: 170px; color: #ffd23a; }}
    .sub {{ top: 1060px; }} .sub span {{ font-size: 96px; color: #fff; }}
    .sub span.y {{ color: #ffd23a; }}
    .etiqueta {{ top: 1180px; text-align: left !important; }}
    .etiqueta span {{ font-size: 80px; color: #fff; -webkit-text-stroke: 8px #0a0a0a; padding: 6px 34px 0;
                      border: 7px solid #0a0a0a; border-radius: 26px; text-shadow: none; }}
    .fin {{ top: 400px; }} .fin span {{ font-size: 112px; line-height: 1.04; color: #ffd23a; }}
  </style>
  <div id="root" data-composition-id="textos" data-width="1080" data-height="1920">
{chr(10).join('    ' + e for e in els)}
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
{chr(10).join('    ' + x for x in tw)}
    window.__timelines["textos"] = tl;
  </script>
</template>
"""
open(os.path.join(HFD, "compositions/textos.html"), "w", encoding="utf-8").write(textos)

# ---- verificar y renderizar
chk = subprocess.run(CLI + ["check", "--json"], cwd=HFD, capture_output=True, text=True)
import glob
rep = max(glob.glob(os.path.join(HFD, ".hyperframes/artifacts/checks/*.json")), key=os.path.getmtime)
s = open(rep).read()
errs = s.count('"severity": "error"')
print(f"hyperframes check: {errs} errores, {s.count('outside_safe_zone')} avisos de zona segura (informe: {rep})")
if errs:
    raise SystemExit("Corrige los errores del check antes de renderizar")
if "--sin-render" in sys.argv:
    sys.exit(0)
final = os.path.join(W, plan["slug"] + ".mp4")
subprocess.run(CLI + ["render", ".", "-o", final, "-q", "delivery", "--quiet"], cwd=HFD, check=True)
os.makedirs(os.path.join(C.REPO, "videos"), exist_ok=True)
ligero = os.path.join(C.REPO, "videos", plan["slug"] + ".mp4")
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", final, "-c:v", "libx264", "-crf", "20", "-preset", "slow",
                "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", ligero], check=True)
print("VIDEO:", final, "\ncopia ligera:", ligero)
