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
import andar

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
def parque():
    T.sky("day", strength=1.1)
    T.sun(strength=4.2, elev=40, azim=-30)
    box("ground", (200, 200, 0.2), (0, 40, -0.1), mat("grass", hexc("#6cc24a"), 0.85), 0.0)
    box("path", (200, 5.0, 0.06), (0, 0, 0.03), mat("path", hexc("#e6cf9c"), 0.8), 0.0)
    for sy in (-1, 1):
        box(f"edge{sy}", (200, 0.35, 0.18), (0, sy * 2.6, 0.09), mat("edge", hexc("#cdb27a"), 0.8), 0.04)
    for i, (x, y, s) in enumerate([(-22, 14, 1.2), (-9, 22, 1.4), (6, 16, 1.1), (19, 24, 1.5), (30, 12, 1.2),
                                   (-34, 26, 1.5), (-16, 34, 1.3), (12, 38, 1.6), (-28, 8, 1.0), (24, 6, 0.9)]):
        T.tree(f"tree{i}", (x, y, 0), s, seed=i)
    T.bench("bench1", (-11, 4.6, 0), rot=180)
    T.bench("bench2", (11, 4.6, 0), rot=180)
    for i, x in enumerate((-18, -4, 4, 18)):
        T.planter(f"pl{i}", (x, 4.2, 0), s=0.9, seed=i)
    fcols = ["#ff5c8a", "#ffd23a", "#ffffff", "#ff8a3c", "#b07cff"]
    for i in range(70):
        x, y = rnd.uniform(-30, 30), rnd.choice([rnd.uniform(-14, -3.5), rnd.uniform(3.5, 14)])
        sphere(f"fl{i}", 0.18, (x, y, 0.15), mat("fl" + fcols[i % 5], hexc(fcols[i % 5]), 0.5), (1, 1, 0.6), seg=8)
    for i, (x, y, c) in enumerate([(-12.2, 5.4, "#ff4d6d"), (-11.6, 5.8, "#4dabff"), (11.4, 5.6, "#ffd23a")]):
        b = sphere(f"balloon{i}", 0.75, (x, y, 6.2 + i * 0.4), mat("bal" + c, hexc(c), 0.25, coat=0.6), (1, 1, 1.18))
        cyl(f"bstr{i}", 0.02, 5.4, (x, y, 3.3 + i * 0.2), mat("str", hexc("#f4f4f4"), 0.6), 6)
        noise(b, "location", 2, 0.15, 40); noise(b, "location", 0, 0.1, 50)


ESCENARIOS = {"parque": parque}     # para un escenario nuevo: escribe una funcion y registrala aqui
ESCENARIOS.get(PLAN["escenario"], parque)()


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


first = PLAN["beats"][0]["accion"] if PLAN["beats"] else ""
CH, START = {}, {}
for r in R:
    x = X[r].x
    out = 1 if x > 0.1 else (-1 if x < -0.1 else 0)
    START[r] = Vector((x + out * 6.5, 0 if out else 7.0, 0)) if first == "entran" else X[r].copy()
    kw = {"scale": P[r]["escala"]} if "escala" in P[r] else {}
    ch = cast.make(P[r]["role"], 0, END, "happy", loc=tuple(START[r]), rot=REST[r], name=P[r]["nombre"].split()[0],
                   prop=False, cine=True, **kw)
    recolor(ch, P[r].get("colores", {}))
    for ob in list(ch.coll.all_objects):
        if any(k.lower() in ob.name.lower() for k in P[r].get("ocultar", [])):
            force_hidden(ob)
    # respiracion: cabeza y brazos se mecen; la cadera casi nada (si sube y baja, los pies flotan o se hunden)
    noise(ch.hip, "location", 2, 0.008, 18)
    noise(ch.neck, "rotation_euler", 2, 0.06, 22); noise(ch.neck, "rotation_euler", 0, 0.035, 26)
    noise(ch.shL, "rotation_euler", 0, 0.04, 30); noise(ch.shR, "rotation_euler", 0, 0.04, 33)
    acting.blink(ch, 0, END, seed=len(CH) * 3 + 1)
    CH[r] = ch


def E(ch, t, expr):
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
    if g == "saludar":
        wave(ch, t0, t1 - 0.2, cam_arm(r)); return
    name = GEST[g]
    if g == "senalar" and REST[r] < 0:
        name = "point_l"
    acting.act(ch, t0, name, 0.75, antic=0)
    ch.pose(max(t0 + 0.4, t1 - 0.15), armL=(5, 6), armR=(5, 6), torso=(0, 0, 0), head=(0, 0, 0))


def bang(ch, t, name):
    Mt = mat("bang_y", hexc("#ffd23a"), 0.3, emit=hexc("#ffd23a"), estr=2.5)
    ob = text(name, "!", (0, 0, 7.0), 1.6, Mt, rot=(90, 0, 0), extrude=0.12,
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
for r in R:
    E(CH[r], 0.0, "smile")
for bi, b in enumerate(PLAN["beats"]):
    a, t0, t1 = b["accion"], b["t0"], b["t1"]
    d = t1 - t0
    if a == "entran":
        for r in R:
            ch = CH[r]
            andar.andar(ch, t0, t0 + d - 0.6, tuple(START[r]), tuple(X[r]), girar_antes=False, mirar_final=REST[r])
    elif a == "ve":
        r = b["quien"]; ch = CH[r]
        E(ch, t0, "pop_shock"); acting.act(ch, t0, "shock", 0.6); bang(ch, t0 + 0.05, f"bang{bi}")
        E(ch, t0 + 0.42, "joy"); ch.pose(t0 + 0.5, armL=(5, 6), armR=(5, 6), torso=(0, 0, 0), head=(0, 0, 0))
    elif a == "habla":
        r = b["quien"]; ch = CH[r]
        e0, e1 = C.EMOCIONES.get(b.get("emocion", "feliz"))
        vd = PLAN["voz"][b["id"]]["dur"]
        E(ch, t0 - 0.05, e0)
        acting.talk(ch, t0, t0 + vd, syll=0.11, rest="smile" if e1 in ("smile", "grin") else "flat")
        E(ch, t0 + vd + 0.02, e1)
        gesture(r, t0, t0 + vd, b.get("gesto", "ninguno"))
        if b.get("emocion") == "risa":
            acting.nod(ch, t0 + 0.1, n=3, amp=8)
        # los que escuchan: miran y reaccionan suave
        for o in R:
            if o != r:
                E(CH[o], t0 + 0.3, "smile")
    elif a == "reacciona":
        r = b["quien"]; ch = CH[r]
        e0, e1 = C.EMOCIONES.get(b.get("emocion", "feliz"))
        E(ch, t0, e0)
        if b.get("emocion") == "risa":
            acting.nod(ch, t0 + 0.05, n=4, amp=10, rate=8)
            acting.act(ch, t0, "cheer", 0.35, antic=0); ch.pose(t1 - 0.1, armL=(5, 6), armR=(5, 6))
        elif b.get("emocion") in ("sorpresa", "miedo"):
            acting.act(ch, t0, "recoil" if b["emocion"] == "miedo" else "shock", 0.7)
            ch.pose(t1 - 0.1, armL=(5, 6), armR=(5, 6), torso=(0, 0, 0), head=(0, 0, 0))
        gesture(r, t0 + 0.1, t1, b.get("gesto", "ninguno"))
        E(ch, t1 - 0.05, e1)
    elif a == "chocan_manos":
        q = b.get("quienes") or R[:2]
        q = sorted(q, key=lambda r: X[r].x)
        L, Rr = CH[q[0]], CH[q[1]]
        mid = (X[q[0]].x + X[q[1]].x) / 2
        HF = t0 + 1.05
        for ch, r, s in ((L, q[0], -1), (Rr, q[1], 1)):
            meet = (mid + s * 1.15, 0, 0)
            ch.pose(t0, loc=tuple(X[r]))
            andar.andar(ch, t0 + 0.34, HF - 0.22, tuple(X[r]), meet, modo="trotar", asentar=False)
            E(ch, t0 + 0.05, "toothy")
            ch.pose(HF - 0.1, legL=(0, 0), legR=(0, 0), kneeL=6, kneeR=6, hipz=0.0, torso=(0, 0, 0))
            arm = "armR" if s < 0 else "armL"
            ch.pose(HF - 0.14, **{arm: (110, 8)}); ch.pose(HF, **{arm: (150, 14)}, torso=(0, 6, 0))
            ch.pose(HF + 0.3, **{arm: (150, 14)}); ch.pose(HF + 0.5, **{arm: (5, 6)}, torso=(0, 0, 0))
            E(ch, HF, "joy")
            # vuelven a su sitio de un saltito hacia atras (el cuerpo solo se mueve en el aire)
            tl = andar.saltito(ch, HF + 0.32, meet, tuple(X[r]), dur=0.4, alto=0.5)
            andar.girar(ch, tl + 0.02, REST[r])
        burst(f"hf{bi}", (mid, -0.6, 6.0), HF)
    elif a == "salta":
        r = b["quien"]; E(CH[r], t0, "toothy")
        andar.salto(CH[r], t0 + 0.12, alto=1.8, dur=0.55, loc=tuple(X[r]))
    elif a == "celebran":
        for i, r in enumerate(R):
            ch = CH[r]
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
            andar.andar(ch, t0 + 0.25, t1 + 1.5, tuple(X[r]), (X[r].x + 16, 0, 0), prep=0.25, asentar=False)
            E(ch, t0, "smile")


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
light("fill", "AREA", (0, -14, 9), 1400, (1.0, 0.95, 0.9), size=10, target=(0, 0, 4))
light("rim", "AREA", (0, 10, 10), 900, (1.0, 0.9, 0.75), size=8, target=(0, 0, 4))

# ------------------------------------------------------------------ QA de pies (sin render)
def foot_qa(t0=0.0, t1=None):
    """Por personaje y beat: deslizamiento del centro de la suela del pie apoyado (cm por cuadro) y cuanto se
    hunde o flota el pie mas bajo (cm). Un pie esta apoyado si es el mas bajo y esta a <5 cm del suelo."""
    t1 = END if t1 is None else t1
    sole = {}
    for r in R:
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
        for r in R:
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
    print(f"  TOTAL desliz medio {sum(tot)/len(tot):.2f} cm/cuadro, max {max(tot):.2f}")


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
        bpy.ops.render.render(write_still=True)
else:
    out = os.path.join(W, "frames"); os.makedirs(out, exist_ok=True)
    sc.frame_start = int(sys.argv[4]) if len(sys.argv) > 4 else 0
    sc.frame_end = int(sys.argv[5]) if len(sys.argv) > 5 else F(END)
    sc.render.filepath = os.path.join(out, "f_")
    sc.render.use_overwrite = False
    bpy.ops.render.render(animation=True)
