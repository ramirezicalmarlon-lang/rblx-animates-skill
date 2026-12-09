"""Paso 2 - Plan. Convierte guion + duraciones de las voces en una linea de tiempo absoluta (plan.json):
tiempos de cada beat, posiciones, camaras, subtitulos, etiquetas de nombre, efectos de sonido y ducking.
    python estudio/plan.py guion.json"""
import json, os, re, sys
import common as C

G = C.load_guion(sys.argv[1])
W = C.workdir(G)
VOZ = json.load(open(os.path.join(W, "voz", "voces.json"), encoding="utf-8"))
P = C.personajes()
R = G["reparto"]
n = len(R)
SP = 4.0 if n == 2 else 3.2
X = {r: (i - (n - 1) / 2) * SP for i, r in enumerate(R)}
# mirar hacia el centro con un giro 3/4 hacia camara (yaw 0 = mira a camara, 90 = mira a +x)
REST = {r: (0 if abs(X[r]) < 0.1 else (55 if X[r] < 0 else -55)) for r in R}
H = 4.3   # altura de la cara de un personaje de escala 1


def cara(r):
    """Altura de la cara de r: los ninos son mas bajos (escala) y las mascotas dicen la suya en su ficha."""
    if "animal" in P[r]:
        return float(P[r]["animal"].get("altura_cara", 2.0)) * P[r].get("escala", 1.0)
    return H * P[r].get("escala", 1.0) * (1.15 if "nino" in P[r] else 1.0)

DUR = {"entran": 3.4, "ve": 0.95, "reacciona": 1.2, "chocan_manos": 2.5, "salta": 1.1, "celebran": 3.9,
       "se_van": 2.6, "pausa": 0.8, "sonido": 1.1}

# efectos por accion: (desfase, archivo en repertorio/sonidos, volumen, duracion max | None, inicio en el archivo)
SFX = {
    "titulo": [(0.22, "pop", 0.7, None, 0)],
    "entran": [(0, "pajaros", 0.22, None, 0), (0, "pasos", 0.4, 2.1, 0), (2.1, "pasos", 0.35, 1.3, 0)],
    "ve": [(0, "aparece", 0.55, 1.0, 0), (0.04, "ding", 0.28, 0.85, 0)],
    "risa": [(0.05, "risas", 0.3, 1.3, 0.25)],
    "chocan_manos": [(0, "whoosh", 0.5, 1.0, 0), (0.05, "corre", 0.45, 0.95, 0), (1.05, "choque", 1.0, 0.6, 0.4),
                     (1.08, "brillo_c", 0.35, 1.8, 0)],
    "salta": [(0.15, "boing", 0.5, None, 0)],
    "celebran": [(0, "corneta", 0.45, None, 0), (0.05, "ovacion", 0.5, None, 0), (0.4, "risas", 0.22, 3.4, 0.25),
                 (0.75, "boing", 0.5, None, 0), (1.6, "boing", 0.45, None, 0), (2.45, "brillo_c", 0.28, 1.4, 0)],
    "se_van": [(0, "pasos", 0.4, 2.1, 0)],
}


def mcu_cam(r, t0, t1, push=True):
    x = X[r]
    s = 0 if abs(x) < 0.1 else (1 if x < 0 else -1)          # la camara se pone del lado hacia donde mira
    h = cara(r); f = max(0.8 if "animal" in P[r] else 0.6, min(1.0, h / H))   # bajitos: camara mas cerca y baja
    a = (x + 3.0 * s * f, -10.6 * f, h + 0.7 * f); b = (x + 3.4 * s * f, -9.4 * f, h + 0.6 * f) if push else a
    return dict(t0=t0, t1=t1, a=a, b=b, ta=(x, 0, h - 0.2), tb=(x, 0, h), lens=(30, 34), fstop=2.8)


def wide(t0, t1):
    w = max(SP * (n - 1) + 8, 10)
    f = max(0.55, min(1.0, max(cara(r) for r in R) / H))     # reparto bajito (ninos, mascotas): camara mas cerca y baja
    d = w * 1.9 * f
    return dict(t0=t0, t1=t1, a=(0, -d - 4 * f, 1.0 + 4.0 * f), b=(0, -d, 1.0 + 3.6 * f), ta=(0, 3 * f, 0.6 + 2.8 * f),
                tb=(0, 2 * f, 0.6 + 2.8 * f), lens=(20, 21), fstop=8)


def two(t0, t1, xs, hs=(H, H)):
    cx = sum(xs) / len(xs); w = max(xs) - min(xs) + 4; h = sum(hs) / len(hs)
    return dict(t0=t0, t1=t1, a=(cx, -w * 3.4, h - 0.5), b=(cx, -w * 2.7, h - 0.2), ta=(cx, 0, h - 0.7),
                tb=(cx, 0, h - 0.3), lens=(28, 30), fstop=4)


def chunks(text):
    """Divide un dialogo en trozos de subtitulo por signos de puntuacion (max 3)."""
    parts = [p.strip() for p in re.findall(r"[¡¿]?[^.!?,;…]+[.!?,;…]*", text) if p.strip()]
    while len(parts) > 3:
        i = min(range(len(parts) - 1), key=lambda k: len(parts[k]) + len(parts[k + 1]))
        parts[i:i + 2] = [parts[i] + " " + parts[i + 1]]
    merged = []
    for p in parts:      # trozos muy cortos se unen al anterior
        if merged and len(p) < 6:
            merged[-1] += " " + p
        else:
            merged.append(p)
    return merged


t = 0.0
beats, cams, caps, tags, sfx, duck, tagged = [], [], [], [], [], [], set()
for b in G["beats"]:
    a = b["accion"]
    if a == "habla":
        v = VOZ[b["id"]]
        d = v["dur"] + float(b.get("pausa", 0.35))
    else:
        d = float(b.get("dur", DUR[a]))
    bb = dict(b, t0=round(t, 3), t1=round(t + d, 3))
    beats.append(bb)
    if a == "entran":
        cams.append(wide(t, t + d))
    elif a in ("ve", "habla", "reacciona", "salta", "sonido"):
        r = b["quien"]
        cams.append(mcu_cam(r, t, t + d))
        if r not in tagged:
            tagged.add(r); tags.append(dict(t0=t, d=min(1.0, d), texto=P[r]["nombre"].upper(), color=P[r]["etiqueta"]))
    elif a == "chocan_manos":
        q = b.get("quienes") or R[:2]
        cams.append(two(t, t + d, [X[q[0]], X[q[1]]], [cara(q[0]), cara(q[1])]))
    elif a == "celebran":
        w = max(SP * (n - 1) + 6, 8)
        hc = max(cara(r) for r in R)
        cams.append(dict(t0=t, t1=t + d, a=(0, -w * 1.55, 2.4), b=(0, -w * 1.85, 3.0), ta=(0, 0, hc + 0.3), tb=(0, 0, hc + 0.7),
                         lens=(22, 24), fstop=5.6))
    elif a in ("se_van", "pausa"):
        cams.append(wide(t, t + d))
    if a == "habla":
        parts = chunks(b["texto"]); L = sum(len(p) for p in parts); tt = t
        for k, p in enumerate(parts):
            dd = v["dur"] * len(p) / L
            caps.append(dict(t0=round(tt, 3), d=round(max(0.45, dd + (0.25 if k == len(parts) - 1 else 0)), 3),
                             texto=p.upper(), color="y" if k % 2 == 0 else "w"))
            tt += dd
        duck.append((t - 0.1, t + v["dur"] + 0.1))
        if b.get("emocion") == "risa":
            sfx += [dict(t=t + o, f=f, v=vol, d=dm, ms=ms) for o, f, vol, dm, ms in SFX["risa"]]
    if a == "reacciona" and b.get("emocion") == "risa":
        sfx += [dict(t=t + o, f=f, v=vol, d=dm, ms=ms) for o, f, vol, dm, ms in SFX["risa"]]
    if a == "entran" and G["hora"] != "dia":            # de tarde/noche: grillos en vez de pajaros
        if os.path.exists(os.path.join(C.REPERTORIO, "sonidos", "grillos.mp3")):
            sfx.append(dict(t=round(t, 3), f="grillos", v=0.3 if G["hora"] == "noche" else 0.15, d=None, ms=0))
    if a == "sonido":                                   # la mascota hace su sonido (ladrido, maullido, cuac...)
        sfx.append(dict(t=round(t + 0.05, 3), f=P[b["quien"]]["animal"]["sonido"], v=0.8, d=None, ms=0))
    if a == "celebran":                                 # las mascotas celebran con su sonido
        for k, r in enumerate(x for x in R if "animal" in P[x]):
            sfx.append(dict(t=round(t + 0.35 + 0.25 * k, 3), f=P[r]["animal"]["sonido"], v=0.6, d=None, ms=0))
    for o, f, vol, dm, ms in SFX.get(a, []):
        if f == "pajaros" and G["hora"] != "dia":
            continue
        if o < d + 1.0:
            sfx.append(dict(t=round(t + o, 3), f=f, v=vol, d=dm, ms=ms))
    t += d

END = round(t + 0.4, 3)
cams[-1]["t1"] = END
sfx.insert(0, dict(t=0.22, f="pop", v=0.7, d=None, ms=0))
# caps de subtitulos que se pisan: recorta
caps.sort(key=lambda c: c["t0"])
for i in range(len(caps) - 1):
    caps[i]["d"] = round(min(caps[i]["d"], caps[i + 1]["t0"] - caps[i]["t0"]), 3)
fin = G.get("texto_final")
plan = dict(slug=G["slug"], titulo=G.get("titulo", ""), texto_final=fin, escenario=G["escenario"], hora=G["hora"],
            musica=G.get("musica", "parque_alegre"), end=END, reparto=R,
            pos={r: [X[r], 0, 0] for r in R}, rest=REST, beats=beats, cams=cams, caps=caps, tags=tags, sfx=sfx,
            duck=duck, voz={k: dict(t=next(b["t0"] for b in beats if b["id"] == k), dur=v["dur"]) for k, v in VOZ.items()
                            if any(b["id"] == k for b in beats)})
json.dump(plan, open(os.path.join(W, "plan.json"), "w"), ensure_ascii=False, indent=1)
print(f"plan: {len(beats)} beats, {len(cams)} planos, {len(caps)} subtitulos, {len(sfx)} efectos, duracion {END:.1f}s")
