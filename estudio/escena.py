"""Paso 3 - Animacion 3D en Blender a partir de plan.json (sin textos ni sonido: eso lo pone HyperFrames).
    ~/.estudio/bvenv/bin/python estudio/escena.py <trabajo>/plan.json stills [pct] [t1,t2,...]
    ~/.estudio/bvenv/bin/python estudio/escena.py <trabajo>/plan.json anim [pct] [f0] [f1]
    ~/.estudio/bvenv/bin/python estudio/escena.py <trabajo>/plan.json qa       (mide si los pies patinan o se hunden)
stills -> <trabajo>/stills/s_<t>.png (por defecto el medio de cada beat); anim -> <trabajo>/frames/f_####.png
Caminar, girar y saltar estan en andar.py (pies clavados al suelo)."""
import sys, os, math, random, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as C
sys.path.insert(0, C.KIT)
import bpy, rbx
rbx.ASSETS = os.path.join(C.KIT, "assets")
from rbx import cast, acting, town as T, story
from rbx.core import *
from mathutils import Vector
import andar, ninos, animales, vecindario

PLAN = json.load(open(sys.argv[1], encoding="utf-8"))
W = os.path.dirname(os.path.abspath(sys.argv[1]))
MODE = sys.argv[2] if len(sys.argv) > 2 else "stills"
PCT = int(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[3].isdigit() else 50
END = PLAN["end"]
P = C.personajes()
R = PLAN["reparto"]
X = {r: Vector(PLAN["pos"][r]) for r in R}
REST = PLAN["rest"]
rnd = random.Random(4)

reset()
setup_render(0, F(END), res=(1080, 1920), samples=10 if MODE == "anim" else 16, pct=PCT, blur=True)
sc = bpy.context.scene
sc.eevee.use_raytracing = False


# ------------------------------------------------------------------ escenarios
# calle | patio | parque, de dia, tarde o noche (estudio/vecindario.py). Devuelve las luces de relleno.
LUZ = vecindario.escenario(PLAN.get("escenario", "parque"), PLAN.get("hora", "dia"))


# ------------------------------------------------------------------ personajes
def recolor(ch, mapping):
    """Copia el material antes de teñirlo: dos personajes del mismo rol no se pisan los colores."""
    done = {}
    for ob in ch.coll.all_objects:
        for sl in getattr(ob, "material_slots", []):
            m = sl.material
            if not m:
                continue
            for k, hx in mapping.items():
                if k in m.name:
                    if m.name not in done:
                        m2 = m.copy(); m2.name = f"{ch.name}_{m.name}"
                        c = hexc(hx)
                        if m2.node_tree:
                            for nd in m2.node_tree.nodes:
                                if nd.type == "BSDF_PRINCIPLED":
                                    nd.inputs["Base Color"].default_value = (*c[:3], 1)
                                elif nd.type == "RGB":
                                    nd.outputs[0].default_value = (*c[:3], 1)
                                elif nd.type == "MIX":           # pelo: mezclas de color, conserva luces y sombras
                                    socks = [i for i in nd.inputs if i.type == "RGBA" and not i.is_linked]
                                    lum = lambda col: 0.3 * col[0] + 0.59 * col[1] + 0.11 * col[2]
                                    if socks:
                                        mean = sum(lum(i.default_value) for i in socks) / len(socks) or 1
                                        for i in socks:
                                            k = max(0.25, min(2.5, lum(i.default_value) / mean))
                                            i.default_value = (min(1, c[0] * k), min(1, c[1] * k), min(1, c[2] * k), 1)
                                elif nd.type == "VALTORGB":      # degradados: conserva luces y sombras
                                    els = nd.color_ramp.elements
                                    lum = lambda col: 0.3 * col[0] + 0.59 * col[1] + 0.11 * col[2]
                                    mean = sum(lum(e.color) for e in els) / len(els) or 1
                                    for e in els:
                                        k = max(0.25, min(2.5, lum(e.color) / mean))
                                        e.color = (min(1, c[0] * k), min(1, c[1] * k), min(1, c[2] * k), 1)
                        m2.diffuse_color = (*c[:3], 1)
                        done[m.name] = m2
                    sl.material = done[m.name]
                    break


def force_hidden(ob):
    ob.hide_render = True; ob.hide_viewport = True
    ad = ob.animation_data
    if ad and ad.action:
        for fc in fcurves(ad.action):
            if fc.data_path in ("hide_render", "hide_viewport"):
                for kp in fc.keyframe_points:
                    kp.co[1] = 1.0


def crear(r, loc, rot, kw):
    """Personaje del repertorio: nino (ninos.py), animal (animales.py) o rol del kit (cast.py)."""
    nombre = P[r]["nombre"].split()[0]
    if "nino" in P[r]:
        return cast.cine_finish(ninos.nino(P[r]["nino"], 0, END, "happy", name=nombre, loc=loc, rot=rot, **kw))
    if "animal" in P[r]:
        return animales.animal(P[r]["animal"], 0, END, name=nombre, loc=loc, rot=rot, **kw)
    return cast.make(P[r]["role"], 0, END, "happy", loc=loc, rot=rot, name=nombre, prop=False, cine=True, **kw)


first = PLAN["beats"][0]["accion"] if PLAN["beats"] else ""
ANI = lambda r: "animal" in P[r]
CARA = {r: (float(P[r]["animal"].get("altura_cara", 2.0)) * P[r].get("escala", 1.0) if "animal" in P[r]
            else 4.3 * P[r].get("escala", 1.0) * (1.15 if "nino" in P[r] else 1.0)) for r in R}   # = plan.cara
# expresiones del kit -> emociones de las mascotas
A_EMO = {"smile": "feliz", "happy": "feliz", "grin": "feliz", "joy": "risa", "toothy": "emocionado",
         "pop_shock": "sorpresa", "shock": "sorpresa", "gasp": "sorpresa", "worried": "triste", "angry": "enojado"}
CH, START = {}, {}
for r in R:
    x = X[r].x
    out = 1 if x > 0.1 else (-1 if x < -0.1 else 0)
    lento = ANI(r) and animales.ESPECIES[P[r]["animal"]["especie"]].get("lenta")   # la tortuga entra de cerca
    k = 0.45 if lento else 1.0
    START[r] = Vector((x + out * 6.5 * k, 0 if out else 7.0 * k, 0)) if first == "entran" else X[r].copy()
    kw = {"scale": P[r]["escala"]} if "escala" in P[r] else {}
    ch = crear(r, tuple(START[r]), REST[r], kw)
    CH[r] = ch
    if ANI(r):
        continue
    recolor(ch, P[r].get("colores", {}))
    for ob in list(ch.coll.all_objects):
        if any(k.lower() in ob.name.lower() for k in P[r].get("ocultar", [])):
            force_hidden(ob)
    # respiracion: cabeza y brazos se mecen; la cadera casi nada (si sube y baja, los pies flotan o se hunden)
    noise(ch.hip, "location", 2, 0.008, 18)
    noise(ch.neck, "rotation_euler", 2, 0.06, 22); noise(ch.neck, "rotation_euler", 0, 0.035, 26)
    noise(ch.shL, "rotation_euler", 0, 0.04, 30); noise(ch.shR, "rotation_euler", 0, 0.04, 33)
    acting.blink(ch, 0, END, seed=len(CH) * 3 + 1)


def E(ch, t, expr):
    if getattr(ch, "es_animal", False):
        animales.expresion(ch, t, A_EMO.get(expr, "feliz"), dur=0.8)
    else:
        acting.face(ch, t, expr)


def cam_arm(r):
    """Brazo del lado de camara (el que no tapa la cara al saludar)."""
    return "armR" if REST[r] >= 0 else "armL"


def wave(ch, t0, t1, arm):
    el = "elbow" + arm[-1]
    ch.pose(t0 - 0.12, **{arm: (5, 6), el: 10})
    ch.pose(t0 + 0.1, **{arm: (150, -50), el: 5})
    t, k = t0 + 0.1, 0
    while t < t1:
        ch.pose(t, **{arm: (150, -50 - (14 if k % 2 else -8)), el: 40 if k % 2 else 5})
        t += 0.17; k += 1
    ch.pose(t1 + 0.25, **{arm: (5, 6), el: 10})


GEST = {"senalar": "point", "encoger": "shrug", "punos": "fists", "pensar": "think", "manos_cabeza": "hands_head",
        "cruzar": "cross", "animar": "cheer"}


def gesture(r, t0, t1, g):
    ch = CH[r]
    if not g or g == "ninguno":
        return
    if ANI(r):                                     # las mascotas saludan con la pata; el resto lo hace la cara
        if g in ("saludar", "animar"):
            animales.pata_arriba(ch, t0 + 0.1, max(0.3, t1 - t0 - 0.5))
        return
    if g == "saludar":
        wave(ch, t0, t1 - 0.2, cam_arm(r)); return
    name = GEST[g]
    if g == "senalar" and REST[r] < 0:
        name = "point_l"
    acting.act(ch, t0, name, 0.75, antic=0)
    ch.pose(max(t0 + 0.4, t1 - 0.15), armL=(5, 6), armR=(5, 6), torso=(0, 0, 0), head=(0, 0, 0))


def bang(ch, t, name):
    Mt = mat("bang_y", hexc("#ffd23a"), 0.3, emit=hexc("#ffd23a"), estr=2.5)
    alto = (CARA[next(r for r in R if CH[r] is ch)] + 1.9) / ch.root.scale[2] if ch is not None else 7.0
    ob = text(name, "!", (0, 0, alto), 1.6, Mt, rot=(90, 0, 0), extrude=0.12,
              font=os.path.join(C.KIT, "assets/fonts/Bangers-Regular.ttf"), parent=ch.root)
    ob.rotation_euler = (math.radians(90), 0, -ch.root.rotation_euler[2])
    for tt, s in ((t - 0.04, 0.0), (t, 0.0), (t + 0.09, 1.4), (t + 0.18, 0.9), (t + 0.26, 1.0), (t + 0.85, 1.0),
                  (t + 0.95, 0.0)):
        ob.scale = (s, s, s); ob.keyframe_insert("scale", frame=F(tt))


def burst(name, loc, t, cols=("#ffd23a", "#ffffff", "#ff8a3c")):
    root = empty(name, loc)
    for i in range(10):
        a = i / 10 * math.tau; c = cols[i % len(cols)]
        s = sphere(f"{name}{i}", 0.22, (0, 0, 0), mat("bst" + c, hexc(c), 0.3, emit=hexc(c), estr=6), (1, 1, 1),
                   parent=root, seg=10)
        d = Vector((math.cos(a), 0, math.sin(a))) * rnd.uniform(1.6, 2.6)
        for tt, k, sz in ((t - 0.04, 0, 0), (t, 0.05, 1.0), (t + 0.35, 1.0, 0.7), (t + 0.55, 1.15, 0.0)):
            s.location = d * k; s.scale = (sz,) * 3
            s.keyframe_insert("location", frame=F(tt)); s.keyframe_insert("scale", frame=F(tt))


# ------------------------------------------------------------------ acciones
# Cada accion tiene version para personas (andar.py + acting) y para mascotas (animales.py).
AN = animales
for r in R:
    E(CH[r], 0.0, "smile")
for bi, b in enumerate(PLAN["beats"]):
    a, t0, t1 = b["accion"], b["t0"], b["t1"]
    d = t1 - t0
    if a == "entran":
        for r in R:
            ch = CH[r]
            if ANI(r):
                AN.mover(ch, t0, t0 + d - 0.7, tuple(START[r]), tuple(X[r]), girar_antes=False)
                AN.girar(ch, t0 + d - 0.7 + 0.45, REST[r])
            else:
                andar.andar(ch, t0, t0 + d - 0.6, tuple(START[r]), tuple(X[r]), girar_antes=False, mirar_final=REST[r])
    elif a == "ve":
        r = b["quien"]; ch = CH[r]
        bang(ch, t0 + 0.05, f"bang{bi}")
        if ANI(r):
            AN.expresion(ch, t0, "sorpresa", 0.4); AN.salto(ch, t0 + 0.08, alto=0.35, dur=0.3, ligero=True)
            AN.expresion(ch, t0 + 0.5, "feliz", 0.45)
        else:
            E(ch, t0, "pop_shock"); acting.act(ch, t0, "shock", 0.6)
            E(ch, t0 + 0.42, "joy"); ch.pose(t0 + 0.5, armL=(5, 6), armR=(5, 6), torso=(0, 0, 0), head=(0, 0, 0))
    elif a == "habla":
        r = b["quien"]; ch = CH[r]
        e0, e1 = C.EMOCIONES.get(b.get("emocion", "feliz"))
        vd = PLAN["voz"][b["id"]]["dur"]
        if ANI(r):
            AN.expresion(ch, t0 - 0.05, b.get("emocion", "feliz"), dur=vd)
            AN.hablar(ch, t0, t0 + vd)
        else:
            E(ch, t0 - 0.05, e0)
            acting.talk(ch, t0, t0 + vd, syll=0.11, rest="smile" if e1 in ("smile", "grin") else "flat")
            E(ch, t0 + vd + 0.02, e1)
            if b.get("emocion") == "risa":
                acting.nod(ch, t0 + 0.1, n=3, amp=8)
        gesture(r, t0, t0 + vd, b.get("gesto", "ninguno"))
        # los que escuchan: miran y reaccionan suave
        for o in R:
            if o != r:
                E(CH[o], t0 + 0.3, "smile")
    elif a == "reacciona":
        r = b["quien"]; ch = CH[r]
        emo = b.get("emocion", "feliz")
        e0, e1 = C.EMOCIONES.get(emo)
        if ANI(r):
            AN.expresion(ch, t0, emo, dur=d)
            if emo in ("risa", "emocionado", "feliz"):
                AN.salto(ch, t0 + 0.12, alto=0.3, dur=0.28, ligero=True)
            elif emo in ("sorpresa", "miedo"):
                AN.salto(ch, t0 + 0.06, alto=0.45, dur=0.3, ligero=True)
        else:
            E(ch, t0, e0)
            if emo == "risa":
                acting.nod(ch, t0 + 0.05, n=4, amp=10, rate=8)
                acting.act(ch, t0, "cheer", 0.35, antic=0); ch.pose(t1 - 0.1, armL=(5, 6), armR=(5, 6))
            elif emo in ("sorpresa", "miedo"):
                acting.act(ch, t0, "recoil" if emo == "miedo" else "shock", 0.7)
                ch.pose(t1 - 0.1, armL=(5, 6), armR=(5, 6), torso=(0, 0, 0), head=(0, 0, 0))
            E(ch, t1 - 0.05, e1)
        gesture(r, t0 + 0.1, t1, b.get("gesto", "ninguno"))
    elif a == "sonido":                                # la mascota ladra / maulla / hace cuac
        r = b["quien"]; AN.sonido(CH[r], t0 + 0.05, min(0.9, d - 0.15))
    elif a == "chocan_manos":
        q = b.get("quienes") or R[:2]
        q = sorted(q, key=lambda r: X[r].x)
        mid = (X[q[0]].x + X[q[1]].x) / 2
        HF = t0 + 1.05
        for r, s in ((q[0], -1), (q[1], 1)):
            ch = CH[r]
            otro = q[1] if s < 0 else q[0]
            if ANI(otro) and not ANI(r):           # nino + mascota: el nino espera y la mascota llega a el
                meet = tuple(X[r])
            elif ANI(r) and not ANI(otro):
                meet = (X[otro].x + s * 1.4, 0, 0)
            else:
                meet = (mid + s * (1.0 if ANI(r) else 1.15), 0, 0)
            ch.pose(t0, loc=tuple(X[r]))
            if ANI(r):                                  # la mascota trota, salta y choca con la pata
                AN.mover(ch, t0 + 0.34, HF - 0.36, tuple(X[r]), meet)
                AN.expresion(ch, t0 + 0.05, "emocionado", 1.4)
                AN.salto(ch, HF - 0.2, alto=0.6, dur=0.4, p0=meet, p1=meet)
                AN.pata_arriba(ch, HF - 0.06, 0.35)
                tl = AN.salto(ch, HF + 0.5, alto=0.4, dur=0.35, p0=meet, p1=tuple(X[r]), ligero=True)
                AN.girar(ch, tl + 0.05, REST[r])
                continue
            quieto = Vector(meet) == X[r]
            if quieto:                              # gira hacia la mascota y se agacha un poco para chocar abajo
                andar.girar(ch, t0 + 0.3, 30 if s < 0 else -30)
            else:
                andar.andar(ch, t0 + 0.34, HF - 0.22, tuple(X[r]), meet, modo="trotar", asentar=False)
            E(ch, t0 + 0.05, "toothy")
            if not quieto:
                ch.pose(HF - 0.1, legL=(0, 0), legR=(0, 0), kneeL=6, kneeR=6, hipz=0.0, torso=(0, 0, 0))
            arm = "armR" if s < 0 else "armL"
            alto = (150, 14) if not ANI(otro) else (75, 10)      # con una mascota, la mano va mas abajo
            ch.pose(HF - 0.14, **{arm: (alto[0] * 0.75, 8)}); ch.pose(HF, **{arm: alto}, torso=(0, 6, 0))
            ch.pose(HF + 0.3, **{arm: alto}); ch.pose(HF + 0.5, **{arm: (5, 6)}, torso=(0, 0, 0))
            E(ch, HF, "joy")
            # vuelven a su sitio de un saltito hacia atras (el cuerpo solo se mueve en el aire)
            if quieto:
                andar.girar(ch, HF + 0.55, REST[r])
            else:
                tl = andar.saltito(ch, HF + 0.32, meet, tuple(X[r]), dur=0.4, alto=0.5)
                andar.girar(ch, tl + 0.02, REST[r])
        burst(f"hf{bi}", (mid, -0.6, min(CARA[q[0]], CARA[q[1]]) + (1.2 if not (ANI(q[0]) or ANI(q[1])) else 0.2)), HF)
    elif a == "salta":
        r = b["quien"]; E(CH[r], t0, "toothy")
        if ANI(r):
            AN.salto(CH[r], t0 + 0.12, alto=1.0, dur=0.5, p0=tuple(X[r]))
        else:
            andar.salto(CH[r], t0 + 0.12, alto=1.8, dur=0.55, loc=tuple(X[r]))
    elif a == "celebran":
        for i, r in enumerate(R):
            ch = CH[r]
            if ANI(r):
                AN.girar(ch, t0 + 0.02, 0, 0.32)
                AN.expresion(ch, t0 + 0.05, "emocionado", d - 0.2)
                AN.sonido(ch, t0 + 0.35 + 0.25 * [x for x in R if ANI(x)].index(r), 0.5)
                AN.salto(ch, t0 + 0.95 + i * 0.08, alto=1.1, dur=0.5, p0=tuple(X[r]))
                AN.salto(ch, t0 + 1.75 + i * 0.08, alto=0.9, dur=0.45, p0=tuple(X[r]))
                AN.pata_arriba(ch, t0 + 2.55, max(0.4, END - t0 - 3.0))
                continue
            andar.girar(ch, t0 + 0.02, 0, dur=0.32)
            E(ch, t0 + 0.05, "joy")
            acting.act(ch, t0 + 0.3, "cheer", 1.0, antic=0)
            andar.salto(ch, t0 + 0.75 + i * 0.08, alto=1.8, dur=0.55, loc=tuple(X[r]), brazos=(170, 30))
            ch.pose(t0 + 1.5, armL=(170, 30), armR=(170, 30))
            andar.salto(ch, t0 + 1.62 + i * 0.08, alto=1.4, dur=0.5, loc=tuple(X[r]), brazos=(170, 30))
            ch.pose(t0 + 2.35, armL=(5, 6), armR=(5, 6))
            wave(ch, t0 + 2.45, max(t0 + 2.6, END - 0.3), "armR" if X[r].x <= 0 else "armL")
            E(ch, t0 + 2.45, "toothy")
        story.confetti(f"cf{bi}", (0, 0, 13), (9, 3, 3), t0 + 0.3, dur=3.6, n=90, seed=2, fall=13)
    elif a == "se_van":
        for r in R:
            ch = CH[r]
            if ANI(r):
                lejos = 5 if AN.ESPECIES[P[r]["animal"]["especie"]].get("lenta") else 16
                AN.mover(ch, t0 + 0.3, t1 + 1.5, tuple(X[r]), (X[r].x + lejos, 0, 0))
                AN.expresion(ch, t0, "feliz", d)
            else:
                andar.andar(ch, t0 + 0.25, t1 + 1.5, tuple(X[r]), (X[r].x + 16, 0, 0), prep=0.25, asentar=False)
                E(ch, t0, "smile")
for r in R:
    if ANI(r):
        AN.cerrar_parpadeos(CH[r])


# ------------------------------------------------------------------ poses sostenidas
def sostener(min_gap=18, lead=7):
    """Entre dos claves muy separadas, Bezier arrastra el valor durante segundos (la cadera se hunde poco a poco,
    la cabeza gira en camara lenta). Se inserta una copia de la clave anterior `lead` cuadros antes de la
    siguiente: la pose se mantiene y la transicion dura ~0,25 s. El ruido de respiracion sigue encima."""
    n = 0
    for r in R:
        for ob in CH[r].coll.all_objects:
            ad = ob.animation_data
            if not (ad and ad.action):
                continue
            for fc in fcurves(ad.action):
                if fc.data_path not in ("location", "rotation_euler", "scale"):
                    continue
                ks = sorted((k.co[0], k.co[1]) for k in fc.keyframe_points)
                for (fa, va), (fb, vb) in zip(ks, ks[1:]):
                    if fb - fa >= min_gap and abs(vb - va) > 1e-4:
                        fc.keyframe_points.insert(fb - lead, va, options={"FAST"}); n += 1
                fc.update()
    print("poses sostenidas:", n)


sostener()


# ------------------------------------------------------------------ camaras (cortes con marcadores)
CUTS = []
for i, c in enumerate(PLAN["cams"]):
    cam = Cam(f"C{i}", c["lens"][0])
    cam.key(float(c["t0"]), tuple(c["a"]), tuple(c["ta"]), lens=c["lens"][0], fstop=c["fstop"], focus=tuple(c["ta"]))
    cam.key(float(c["t1"]), tuple(c["b"]), tuple(c["tb"]), lens=c["lens"][1], fstop=c["fstop"], focus=tuple(c["tb"]))
    for fc in fcurves(cam.ob.animation_data.action):
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER"; kp.easing = "EASE_IN_OUT"
    CUTS.append((c["t0"], cam.ob))
sc.timeline_markers.clear()
for t0, ob in CUTS:
    m = sc.timeline_markers.new(f"cut{t0}", frame=F(t0)); m.camera = ob
sc.camera = CUTS[0][1]
light("fill", "AREA", (0, -14, 9), LUZ["fill"][0], LUZ["fill"][1], size=10, target=(0, 0, 4))
light("rim", "AREA", (0, 10, 10), LUZ["rim"][0], LUZ["rim"][1], size=8, target=(0, 0, 4))

# ------------------------------------------------------------------ QA de pies (sin render)
def foot_qa(t0=0.0, t1=None):
    """Por personaje y beat: deslizamiento del centro de la suela del pie apoyado (cm por cuadro) y cuanto se
    hunde o flota el pie mas bajo (cm). Un pie esta apoyado si es el mas bajo y esta a <5 cm del suelo."""
    t1 = END if t1 is None else t1
    sole = {}
    RH = [r for r in R if not ANI(r)]
    for r in RH:
        for lado, obs in andar.suelas(CH[r]).items():
            for o in obs:
                zs = min(v.co.z for v in o.data.vertices)        # suela en coordenadas propias de la malla
                sole[(r, lado, o.name)] = [v.index for v in o.data.vertices if v.co.z < zs + 0.02]
    prev, res, alt = {}, {}, {}
    for f in range(F(t0), F(t1) + 1):
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        t = f / FPS
        bt = next((b for b in PLAN["beats"] if b["t0"] <= t < b["t1"]), PLAN["beats"][-1])
        for r in RH:
            pies = []
            for lado in "LR":
                zmin, cen = 9, None
                for (rr, ll, name), ids in sole.items():
                    if rr != r or ll != lado:
                        continue
                    e = bpy.data.objects[name].evaluated_get(dg); M = e.matrix_world
                    zmin = min(zmin, min((M @ v.co).z for v in e.data.vertices))
                    if name.endswith("_lo"):                 # centro de la suela: pierna baja
                        cen = sum((M @ e.data.vertices[i].co for i in ids), Vector()) / len(ids)
                pies.append((zmin, lado, cen))
            z, lado, cen = min(pies)
            alt.setdefault((r, bt["accion"]), []).append(z * 100)
            if r in prev and prev[r][1] == lado and z < 0.05 and prev[r][0] < 0.05:
                dd = (Vector((cen.x, cen.y)) - prev[r][2]).length * 100
                res.setdefault((r, bt["accion"]), []).append(dd)
                if dd > 8 and os.environ.get("QA_VERBOSE"):
                    print(f"    cuadro {f} {r} {bt['accion']} desliz {dd:.1f} cm (pie {lado}, z {z*100:.1f} cm)")
            prev[r] = (z, lado, Vector((cen.x, cen.y)))
    tot = []
    for k in sorted(alt):
        v = res.get(k, [0]); tot += v; zz = alt[k]
        print(f"  pies {k[0]:6s} {k[1]:13s} desliz medio {sum(v)/len(v):5.2f} cm/cuadro  max {max(v):5.2f} | "
              f"pie mas bajo: se hunde hasta {-min(zz):5.1f} cm")
    if tot:
        print(f"  TOTAL desliz medio {sum(tot)/len(tot):.2f} cm/cuadro, max {max(tot):.2f}")
    patas_qa(t0, t1)


def patas_qa(t0, t1):
    """Igual que foot_qa para las mascotas: cada pata cuenta como apoyada si su punto mas bajo esta a <4 cm del suelo."""
    RA = [r for r in R if ANI(r)]
    if not RA:
        return
    patas = {}
    for r in RA:
        for i, lg in enumerate(CH[r].legs):
            patas[(r, i)] = [o.name for o in lg["knee"].children_recursive if o.type == "MESH"]
    prev, res, alt, tot = {}, {}, {}, []
    for f in range(F(t0), F(t1) + 1):
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        t = f / FPS
        bt = next((b for b in PLAN["beats"] if b["t0"] <= t < b["t1"]), PLAN["beats"][-1])
        for (r, i), names in patas.items():
            pts = []
            for n in names:
                e = bpy.data.objects[n].evaluated_get(dg); M = e.matrix_world
                pts += [M @ v.co for v in e.data.vertices]
            z = min(p.z for p in pts)
            low = [p for p in pts if p.z < z + 0.03]
            c = Vector((sum(p.x for p in low) / len(low), sum(p.y for p in low) / len(low)))
            k = (r, bt["accion"])
            alt.setdefault(k, []).append(z * 100)
            if (r, i) in prev and z < 0.04 and prev[(r, i)][0] < 0.04:
                dd = (c - prev[(r, i)][1]).length * 100
                res.setdefault(k, []).append(dd)
                if dd > 8 and os.environ.get("QA_VERBOSE"):
                    print(f"    cuadro {f} {r} pata {i} {bt['accion']} desliz {dd:.1f} cm z {z*100:.1f}")
            prev[(r, i)] = (z, c)
    for k in sorted(alt):
        v = res.get(k, [0]); tot += v; zz = alt[k]
        print(f"  patas {k[0]:6s} {k[1]:13s} desliz medio {sum(v)/len(v):5.2f} cm/cuadro  max {max(v):5.2f} | "
              f"pata mas baja: se hunde hasta {-min(zz):5.1f} cm")
    print(f"  TOTAL patas desliz medio {sum(tot)/len(tot):.2f} cm/cuadro, max {max(tot):.2f}")


# ------------------------------------------------------------------ render
if MODE == "qa":
    foot_qa()
elif MODE == "traza":                       # traza <quien> <t0> <t1>: suelas cuadro a cuadro (depurar pasos)
    r, ta, tb = sys.argv[3], float(sys.argv[4]), float(sys.argv[5])
    for f in range(F(ta), F(tb) + 1):
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); out = []
        for lado, obs in andar.suelas(CH[r]).items():
            pts = [x.evaluated_get(dg).matrix_world @ v.co for x in obs for v in x.evaluated_get(dg).data.vertices]
            z = min(p.z for p in pts); lo = [p for p in pts if p.z < z + 0.03]; c = sum(lo, Vector()) / len(lo)
            out.append(f"pie {lado}: x{c.x:+.3f} y{c.y:+.3f} z{z:+.3f}")
        print(f, " | ".join(out))
elif MODE == "stills":
    out = os.path.join(W, "stills"); os.makedirs(out, exist_ok=True)
    ts = [float(a) for a in sys.argv[4].split(",")] if len(sys.argv) > 4 else \
        [round((b["t0"] + b["t1"]) / 2, 2) for b in PLAN["beats"]]
    for t in ts:
        sc.frame_set(F(t))
        sc.camera = [ob for t0, ob in CUTS if t0 <= t + 1e-6][-1]
        sc.render.filepath = os.path.join(out, f"s_{t:06.2f}.png")
        if os.path.exists(sc.render.filepath):              # ya hecha (se relanza tras un fallo de Blender)
            continue
        bpy.ops.render.render(write_still=True)
else:
    out = os.path.join(W, "frames"); os.makedirs(out, exist_ok=True)
    sc.frame_start = int(sys.argv[4]) if len(sys.argv) > 4 else 0
    sc.frame_end = int(sys.argv[5]) if len(sys.argv) > 5 else F(END)
    sc.render.filepath = os.path.join(out, "f_")
    sc.render.use_overwrite = False
    bpy.ops.render.render(animation=True)
