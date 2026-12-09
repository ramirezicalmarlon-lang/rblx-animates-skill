"""Rutas y utilidades compartidas del estudio."""
import json, os, re, subprocess

ESTUDIO = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(ESTUDIO)
REPERTORIO = os.path.join(REPO, "repertorio")
KIT = os.path.join(REPO, "kit")
HOME_E = os.environ.get("ESTUDIO_HOME", os.path.expanduser("~/.estudio"))
BPY = os.path.join(HOME_E, "bvenv", "bin", "python")
QPY = os.path.join(HOME_E, "qvenv", "bin", "python")
HF = os.path.join(HOME_E, "hyperframes")
TRABAJO = os.environ.get("ESTUDIO_TRABAJO", os.path.expanduser("~/estudio_trabajo"))
FPS = 30

ACCIONES = ("entran", "ve", "habla", "reacciona", "chocan_manos", "salta", "celebran", "se_van", "pausa", "sonido")
EMOCIONES = {  # emocion del guion -> (expresion al empezar, expresion de reposo) de rbx/acting.py
    "feliz": ("happy", "smile"), "emocionado": ("toothy", "grin"), "sorpresa": ("pop_shock", "gasp"),
    "triste": ("worried", "worried"), "enojado": ("angry", "angry"), "risa": ("joy", "grin"),
    "duda": ("confused", "confused"), "picaro": ("smug", "smug"), "miedo": ("scared", "worried"),
    "neutral": ("neutral", "neutral"), "orgulloso": ("smug_up", "smile"), "carinoso": ("content", "smile"),
}
LUGARES = ("calle", "patio", "parque")      # estudio/vecindario.py
HORAS = ("dia", "tarde", "noche")
GESTOS = ("saludar", "senalar", "encoger", "punos", "pensar", "manos_cabeza", "cruzar", "animar", "ninguno")


def personajes():
    d = json.load(open(os.path.join(REPERTORIO, "personajes.json"), encoding="utf-8"))
    return {k: v for k, v in d.items() if not k.startswith("_")}


def _plain(s):
    s = s.lower()
    for a, b in zip("áéíóúñ", "aeioun"):
        s = s.replace(a, b)
    return s


def load_guion(path):
    """Lee y valida el guion; da id a cada beat y normaliza nombres (sin tildes)."""
    g = json.load(open(path, encoding="utf-8"))
    P = personajes()
    err = []
    g.setdefault("slug", re.sub(r"[^a-z0-9]+", "_", _plain(g.get("titulo", "video"))).strip("_"))
    g.setdefault("escenario", "parque")
    # escenario: calle | patio | parque, con hora dia | tarde | noche ("calle_noche" o "hora": "noche")
    e = _plain(g["escenario"]).replace(" ", "_")
    lugar, _, hora = e.partition("_")
    g["escenario"], g["hora"] = lugar, _plain(g.get("hora") or hora or "dia")
    if lugar not in LUGARES:
        err.append(f"escenario '{lugar}' ({', '.join(LUGARES)})")
    if g["hora"] not in HORAS:
        err.append(f"hora '{g['hora']}' ({', '.join(HORAS)})")
    g["reparto"] = [_plain(r) for r in g["reparto"]]
    for r in g["reparto"]:
        if r not in P:
            err.append(f"personaje '{r}' no esta en repertorio/personajes.json")
    if not 1 <= len(g["reparto"]) <= 4:
        err.append("reparto: de 1 a 4 personajes")
    n = 0
    for i, b in enumerate(g["beats"]):
        b["accion"] = _plain(b["accion"])
        if b["accion"] not in ACCIONES:
            err.append(f"beat {i}: accion '{b['accion']}' no soportada ({', '.join(ACCIONES)})")
        for k in ("quien", "con", "mira_a"):
            if k in b:
                b[k] = _plain(b[k])
                if b[k] not in g["reparto"]:
                    err.append(f"beat {i}: '{b[k]}' no esta en el reparto")
        if "quienes" in b:
            b["quienes"] = [_plain(q) for q in b["quienes"]]
        if "emocion" in b:
            b["emocion"] = _plain(b["emocion"])
            if b["emocion"] not in EMOCIONES:
                err.append(f"beat {i}: emocion '{b['emocion']}' ({', '.join(EMOCIONES)})")
        if "gesto" in b:
            b["gesto"] = _plain(b["gesto"]).replace(" ", "_")
            if b["gesto"] not in GESTOS:
                err.append(f"beat {i}: gesto '{b['gesto']}' ({', '.join(GESTOS)})")
        if b["accion"] == "sonido" and "animal" not in P.get(b.get("quien", ""), {}):
            err.append(f"beat {i}: 'sonido' (ladrar, maullar...) es para mascotas; '{b.get('quien')}' no es una")
        if b["accion"] == "habla":
            if not b.get("texto") or "quien" not in b:
                err.append(f"beat {i}: 'habla' necesita quien y texto")
            n += 1
            b.setdefault("id", f"l{n:02d}")
        b.setdefault("id", f"b{i:02d}")
    if err:
        raise SystemExit("GUION CON ERRORES:\n  - " + "\n  - ".join(err))
    return g


def workdir(g):
    d = os.path.join(TRABAJO, g["slug"])
    os.makedirs(d, exist_ok=True)
    return d


def dur(path):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                                          "csv=p=0", path]).decode().strip())
