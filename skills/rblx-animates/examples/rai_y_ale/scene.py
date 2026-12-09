"""Rai y Ale se saludan - escena Blender (kit RBLX ANIMATES). 9:16, 30 fps.
Uso: python scene.py [stills|anim] [pct]"""
import sys, os, math, random
K = "/home/user/rblx-animates-skill/kit"
sys.path.insert(0, K)
import bpy, rbx
rbx.ASSETS = K + "/assets"
from rbx import cast, acting, town as T, story, sets
from rbx.core import *
from mathutils import Vector

MODE = sys.argv[1] if len(sys.argv) > 1 else "stills"
PCT = int(sys.argv[2]) if len(sys.argv) > 2 else 50
END = 19.5

reset()
setup_render(0, F(END), res=(1080, 1920), samples=10 if MODE == "anim" else 16, pct=PCT, blur=True)
sc = bpy.context.scene
sc.eevee.use_raytracing = False

# ------------------------------------------------------------------ set: parque soleado
T.sky("day", strength=1.1)
T.sun(strength=4.2, elev=40, azim=-30)
grass = mat("grass", hexc("#6cc24a"), 0.85)
path = mat("path", hexc("#e6cf9c"), 0.8)
box("ground", (200, 200, 0.2), (0, 40, -0.1), grass, 0.0)
box("path", (200, 5.0, 0.06), (0, 0, 0.03), path, 0.0)
edge = mat("edge", hexc("#cdb27a"), 0.8)
for sy in (-1, 1):
    box(f"edge{sy}", (200, 0.35, 0.18), (0, sy * 2.6, 0.09), edge, 0.04)
rnd = random.Random(4)
for i, (x, y, s) in enumerate([(-22, 14, 1.2), (-9, 22, 1.4), (6, 16, 1.1), (19, 24, 1.5), (30, 12, 1.2),
                               (-34, 26, 1.5), (-16, 34, 1.3), (12, 38, 1.6), (-28, 8, 1.0), (24, 6, 0.9)]):
    T.tree(f"tree{i}", (x, y, 0), s, seed=i)
T.bench("bench1", (-11, 4.6, 0), rot=180)
T.bench("bench2", (11, 4.6, 0), rot=180)
for i, x in enumerate((-18, -4, 4, 18)):
    T.planter(f"pl{i}", (x, 4.2, 0), s=0.9, seed=i)
# flores sueltas en el pasto
fcols = ["#ff5c8a", "#ffd23a", "#ffffff", "#ff8a3c", "#b07cff"]
for i in range(70):
    x, y = rnd.uniform(-30, 30), rnd.choice([rnd.uniform(-14, -3.5), rnd.uniform(3.5, 14)])
    sphere(f"fl{i}", 0.18, (x, y, 0.15), mat("fl" + fcols[i % 5], hexc(fcols[i % 5]), 0.5), (1, 1, 0.6), seg=8)
# globos (color, alegria)
for i, (x, y, c) in enumerate([(-12.2, 5.4, "#ff4d6d"), (-11.6, 5.8, "#4dabff"), (11.4, 5.6, "#ffd23a")]):
    b = sphere(f"balloon{i}", 0.75, (x, y, 6.2 + i * 0.4), mat("bal" + c, hexc(c), 0.25, coat=0.6), (1, 1, 1.18))
    cyl(f"bstr{i}", 0.02, 5.4, (x, y, 3.3 + i * 0.2), mat("str", hexc("#f4f4f4"), 0.6), 6)
    noise(b, "location", 2, 0.15, 40); noise(b, "location", 0, 0.1, 50)

# ------------------------------------------------------------------ personajes
cast._hair_mat("harry", "#2a1a12", band=(0.62, 0.86))
rai = cast.make("host", 0, END, "happy", loc=(-7.5, 0, 0), rot=90, name="Rai", prop=False, cine=True)
ale = cast.make("bestie", 0, END, "happy", loc=(7.5, 0, 0), rot=-90, name="Ale", prop=False, cine=True)


def recolor(ch, mapping):
    for ob in ch.coll.all_objects:
        for sl in getattr(ob, "material_slots", []):
            m = sl.material
            if not m:
                continue
            for k, hx in mapping.items():
                if k in m.name:
                    c = hexc(hx)
                    if m.use_nodes:
                        for n in m.node_tree.nodes:
                            if n.type == "BSDF_PRINCIPLED":
                                n.inputs["Base Color"].default_value = (*c[:3], 1)
                            elif n.type == "RGB":
                                n.outputs[0].default_value = (*c[:3], 1)
                    m.diffuse_color = (*c[:3], 1)


for ob in list(rai.coll.all_objects):
    if any(k in ob.name.lower() for k in ("patch", "_snap", "prop", "book", "folder", "binder")):
        ob.hide_render = True
recolor(rai, {"harry_jacket": "#d93a3a", "harry_rib": "#a82424", "harry_snap": "#d93a3a"})   # Rai: chaqueta roja
recolor(ale, {"ty_navy": "#2f8fe0", "ty_navy2": "#1f6fb4"})                                  # Ale: chaqueta azul


def E(ch, t, expr):
    acting.face(ch, t, expr)


def talk(ch, t0, t1):
    acting.talk(ch, t0, t1, syll=0.11, rest="smile")


def wave(ch, t0, t1, arm="armR"):
    el = "elbow" + arm[-1]
    ch.pose(t0 - 0.12, **{arm: (5, 6), el: 10})
    ch.pose(t0 + 0.1, **{arm: (150, -50), el: 5})
    t, k = t0 + 0.1, 0
    while t < t1:
        ch.pose(t, **{arm: (150, -50 - (14 if k % 2 else -8)), el: 40 if k % 2 else 5})
        t += 0.17; k += 1
    ch.pose(t1 + 0.25, **{arm: (5, 6), el: 10})


def bang(ch, t, name):
    """'!' amarillo que aparece sobre la cabeza (pop con rebote) y se va."""
    Mt = mat("bang_y", hexc("#ffd23a"), 0.3, emit=hexc("#ffd23a"), estr=2.5)
    ob = text(name, "!", (0, 0, 7.0), 1.6, Mt, rot=(90, 0, 0), extrude=0.12,
              font=K + "/assets/fonts/Bangers-Regular.ttf", parent=ch.root)
    ob.rotation_euler = (math.radians(90), 0, -ch.root.rotation_euler[2] + 0)  # mira a camara
    for tt, s in ((t - 0.04, 0.0), (t, 0.0), (t + 0.09, 1.4), (t + 0.18, 0.9), (t + 0.26, 1.0), (t + 0.95, 1.0),
                  (t + 1.05, 0.0)):
        ob.scale = (s, s, s); ob.keyframe_insert("scale", frame=F(tt))


def burst(name, loc, t, cols=("#ffd23a", "#ffffff", "#ff8a3c")):
    """Estrellas de impacto del choque de manos."""
    root = empty(name, loc)
    for i in range(10):
        a = i / 10 * math.tau
        c = cols[i % len(cols)]
        s = sphere(f"{name}{i}", 0.22, (0, 0, 0), mat("bst" + c, hexc(c), 0.3, emit=hexc(c), estr=6), (1, 1, 1),
                   parent=root, seg=10)
        d = Vector((math.cos(a), 0, math.sin(a))) * rnd.uniform(1.6, 2.6)
        for tt, k, sz in ((t - 0.04, 0, 0), (t, 0.05, 1.0), (t + 0.35, 1.0, 0.7), (t + 0.55, 1.15, 0.0)):
            s.location = d * k; s.scale = (sz,) * 3
            s.keyframe_insert("location", frame=F(tt)); s.keyframe_insert("scale", frame=F(tt))
    flash = sphere(name + "_fl", 1.0, (0, 0, 0), mat("flash", hexc("#fff6c8"), 0.3, emit=hexc("#fff6c8"), estr=9),
                   parent=root, seg=16)
    for tt, sz in ((t - 0.04, 0), (t, 0.0)):
        flash.scale = (sz,) * 3; flash.keyframe_insert("scale", frame=F(tt))


for ch in (rai, ale):
    acting.breathe(ch, 0.8)
    acting.blink(ch, 0, END, seed=7 if ch is rai else 3)

# 0.0 - 3.6  caminan por el parque
rai.walk(0.0, 3.4, (-7.5, 0, 0), (-4.5, 0, 0), rate=1.8)
ale.walk(0.0, 4.2, (7.5, 0, 0), (4.5, 0, 0), rate=1.8)
E(rai, 0.0, "smile"); E(ale, 0.0, "smile")
# 3.4 Rai ve a Ale
E(rai, 3.45, "pop_shock"); acting.act(rai, 3.45, "shock", 0.6); bang(rai, 3.5, "bangR")
E(rai, 3.85, "joy"); rai.pose(3.9, armL=(5, 6), armR=(5, 6), torso=(0, 0, 0), head=(0, 0, 0))
# 4.3 Ale ve a Rai
E(ale, 4.3, "pop_shock"); acting.act(ale, 4.3, "shock", 0.6); bang(ale, 4.35, "bangA")
E(ale, 4.75, "joy"); ale.pose(4.8, armL=(5, 6), armR=(5, 6), torso=(0, 0, 0), head=(0, 0, 0))

# se giran 3/4 hacia camara mientras hablan (cheat de camara)
rai.pose(3.45, rot=90); rai.pose(3.75, rot=55); rai.pose(8.6, rot=55); rai.pose(8.78, rot=90)
ale.pose(4.3, rot=-90); ale.pose(4.6, rot=-55); ale.pose(8.6, rot=-55); ale.pose(8.78, rot=-90)
# 5.2 RAI: "¡Ale! ¡Hola, amigo!"
E(rai, 5.15, "happy"); talk(rai, 5.2, 6.9); wave(rai, 5.2, 6.9, "armR"); E(rai, 6.95, "grin")
# 7.1 ALE: "¡Rai! ¡Qué gusto verte!"
E(ale, 7.05, "happy"); talk(ale, 7.1, 8.6); wave(ale, 7.1, 8.6, "armL"); E(ale, 8.65, "grin")

# 8.8 corren y chocan las manos a 9.85
HF = 9.85
rai.pose(8.75, loc=(-4.5, 0, 0)); ale.pose(8.75, loc=(4.5, 0, 0))
acting.run(rai, 8.8, HF - 0.3, (-4.5, 0, 0), (-1.15, 0, 0), rate=3.4)
acting.run(ale, 8.8, HF - 0.3, (4.5, 0, 0), (1.15, 0, 0), rate=3.4)
E(rai, 8.8, "toothy"); E(ale, 8.8, "toothy")
rai.pose(HF - 0.3, torso=(0, 0, 0)); ale.pose(HF - 0.3, torso=(0, 0, 0))
rai.pose(HF - 0.14, armR=(110, 8)); ale.pose(HF - 0.14, armL=(110, 8))
rai.pose(HF, armR=(150, 14), torso=(0, 6, 0)); ale.pose(HF, armL=(150, 14), torso=(0, 6, 0))
rai.pose(HF + 0.35, armR=(150, 14)); ale.pose(HF + 0.35, armL=(150, 14))
rai.pose(HF + 0.6, armR=(5, 6), torso=(0, 0, 0)); ale.pose(HF + 0.6, armL=(5, 6), torso=(0, 0, 0))
E(rai, HF, "joy"); E(ale, HF, "joy")
burst("hf", (0, -0.6, 6.0), HF)

# 10.4 RAI: "¿Cómo estás?"
E(rai, 10.35, "happy"); talk(rai, 10.4, 11.05); E(rai, 11.1, "smile")
acting.act(rai, 10.4, "shrug", 0.5, antic=0); rai.pose(11.2, armL=(5, 6), armR=(5, 6), head=(0, 0, 0))
# 11.4 ALE: "¡Súper bien! ¿Jugamos un rato?"
E(ale, 11.35, "happy"); talk(ale, 11.4, 13.6); E(ale, 13.65, "grin")
acting.act(ale, 11.4, "fists", 0.7, antic=0); ale.pose(12.3, armL=(5, 6), armR=(5, 6))
acting.act(ale, 12.4, "point_l", 0.6, antic=0); ale.pose(13.6, armL=(5, 6), armR=(5, 6))
# 13.9 RAI: "¡Claro que sí! ¡Vamos!"
E(rai, 13.85, "happy"); talk(rai, 13.9, 15.35); acting.nod(rai, 13.9, n=2)
acting.act(rai, 14.6, "fists", 0.8, antic=0)

# 15.5 celebran: miran a camara, saltan, confeti
for ch, x in ((rai, -1.6), (ale, 1.6)):
    ch.pose(15.45, rot=90 if ch is rai else -90, loc=(x * 0.85, 0, 0))
    ch.pose(15.75, rot=0, loc=(x, 0, 0))
    E(ch, 15.5, "joy")
    acting.act(ch, 15.75, "cheer", 1.0, antic=0)
    acting.jump(ch, 16.2 + (0.08 if ch is ale else 0), height=1.8, dur=0.55, loc=(x, 0, 0))
    ch.pose(16.95, armL=(170, 30), armR=(170, 30))
    acting.jump(ch, 17.05 + (0.08 if ch is ale else 0), height=1.4, dur=0.5, loc=(x, 0, 0))
    ch.pose(17.8, armL=(5, 6), armR=(5, 6))
wave(rai, 17.9, END - 0.3); wave(ale, 17.9, END - 0.3, "armL")
E(rai, 17.9, "toothy"); E(ale, 17.9, "toothy")
story.confetti("cf", (0, 0, 13), (9, 3, 3), 15.75, dur=3.6, n=90, seed=2, fall=13)

# ------------------------------------------------------------------ camaras (cortes con marcadores)
CUTS = []


def shot(t0, t1, a, b, ta, tb, lens=(40, 40), name=None, shake=0.0, fstop=4.0):
    c = Cam(name or f"C{len(CUTS)}", lens[0])
    c.key(float(t0), a, ta, lens=lens[0], fstop=fstop, focus=ta)
    c.key(float(t1), b, tb, lens=lens[1], fstop=fstop, focus=tb)
    for fc in fcurves(c.ob.animation_data.action):
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER"; kp.easing = "EASE_IN_OUT"
    if shake:
        c.shake(shake, 8)
    CUTS.append((t0, c.ob))
    return c


H = 4.3   # altura de la cara
shot(0.0, 3.4, (0, -27, 5.0), (0, -22, 4.6), (0, 4, 3.4), (0, 3, 3.4), (19, 20))                    # gran plano
shot(3.4, 4.3, (-0.5, -10.5, 5.0), (-1.0, -9.6, 4.9), (-4.5, 0, H), (-4.5, 0, H), (32, 35), fstop=2.8)   # Rai ve
shot(4.3, 5.2, (0.5, -10.5, 5.0), (1.0, -9.6, 4.9), (4.5, 0, H), (4.5, 0, H), (32, 35), fstop=2.8)       # Ale ve
shot(5.2, 7.05, (-0.2, -11, 5.0), (-1.0, -9.6, 4.9), (-4.5, 0, H - 0.3), (-4.5, 0, H), (30, 34), fstop=2.8)  # Rai habla
shot(7.05, 8.75, (0.2, -11, 5.0), (1.0, -9.6, 4.9), (4.5, 0, H - 0.3), (4.5, 0, H), (30, 34), fstop=2.8)     # Ale habla
c = shot(8.75, 10.35, (0, -19, 3.6), (0, -14, 4.0), (0, 0, 3.6), (0, 0, 4.2), (28, 30))             # carrera + choque
shot(10.35, 11.3, (0, -14, 5.0), (0, -13, 4.9), (0, 0, 3.8), (0, 0, 3.8), (30, 31), fstop=4.0)      # dos
shot(11.3, 13.8, (-4.6, -8.2, 5.3), (-4.2, -7.6, 5.2), (1.15, 0, H - 0.2), (1.15, 0, H - 0.2), (32, 35), fstop=2.8)   # sobre hombro -> Ale
shot(13.8, 15.45, (4.6, -8.2, 5.3), (4.2, -7.6, 5.2), (-1.15, 0, H - 0.2), (-1.15, 0, H - 0.2), (32, 35), fstop=2.8)  # sobre hombro -> Rai
shot(15.45, END + 0.2, (0, -13, 2.4), (0, -16, 3.0), (0, 0, 4.6), (0, 0, 5.0), (22, 24), fstop=5.6)  # celebracion
# sacudida de camara en el choque de manos
co = c.ob
for i in range(3):
    fc = co.animation_data.action
for k, (dt, amt) in enumerate(((0, 0), (0.04, 0.05), (0.08, -0.04), (0.12, 0.03), (0.17, -0.015), (0.24, 0))):
    pass
sc.timeline_markers.clear()
for t0, ob in CUTS:
    m = sc.timeline_markers.new(f"cut{t0}", frame=F(t0)); m.camera = ob
sc.camera = CUTS[0][1]

# luz de relleno suave para las caras
light("fill", "AREA", (0, -14, 9), 1400, (1.0, 0.95, 0.9), size=10, target=(0, 0, 4))
light("rim", "AREA", (0, 10, 10), 900, (1.0, 0.9, 0.75), size=8, target=(0, 0, 4))


# ------------------------------------------------------------------ render
OUT = "/root/rai/frames"
STILLS = os.environ.get("STILLS", "/root/rai/stills")
os.makedirs(OUT, exist_ok=True)
if MODE == "stills":
    os.makedirs(STILLS, exist_ok=True)
    for t in [float(a) for a in sys.argv[3].split(",")] if len(sys.argv) > 3 else (1.5, 3.7, 4.6, 6.0, 7.8, 9.3, 9.95, 10.8, 12.5, 14.5, 16.4, 18.6):
        sc.frame_set(F(t))
        cam = [ob for t0, ob in CUTS if t0 <= t][-1]
        sc.camera = cam
        sc.render.filepath = f"{STILLS}/s_{t:05.2f}.png"
        bpy.ops.render.render(write_still=True)
else:
    f0 = int(sys.argv[3]) if len(sys.argv) > 3 else 0
    f1 = int(sys.argv[4]) if len(sys.argv) > 4 else F(END)
    sc.frame_start, sc.frame_end = f0, f1
    sc.render.filepath = OUT + "/f_"
    sc.render.use_overwrite = False
    bpy.ops.render.render(animation=True)
