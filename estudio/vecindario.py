"""Escenarios del vecindario donde viven los personajes, cada uno de dia, tarde (atardecer) o noche.

    calle   - la calle del barrio: banqueta (donde actuan), jardines con cerca blanca, casas de colores, faroles.
    patio   - el patio trasero de una casa: pasto, cerca de madera, columpio, resbaladilla, arenero, caseta del perro.
    parque  - el parque del barrio (el de siempre), ahora tambien de tarde y de noche.

escenario(lugar, hora) construye todo y devuelve las luces de relleno para los personajes:
    dict(fill=(energia, color), rim=(energia, color))
Los personajes actuan en y=0 entre x=-8 y x=8; la camara mira hacia +Y."""
import math, random
from rbx import town as T
from rbx.core import box, sphere, cyl, poly_extrude, light, mat, hexc, empty, noise

HORAS = ("dia", "tarde", "noche")
LUGARES = ("calle", "patio", "parque")


def _m(hx, r=0.6, **kw):
    return mat("v_" + hx + str(r), hexc(hx), r, **kw)


def _glow(hx, s):
    return mat(f"vg_{hx}_{s}", hexc(hx), 0.4, emit=hexc(hx), estr=s)


# ------------------------------------------------------------------ cielo y luces por hora
def degradado(paradas, fuerza=1.0):
    """Cielo en degradado por altura (z de la direccion de vista): paradas = [(z, '#hex'), ...] de abajo a arriba."""
    import bpy
    w = bpy.data.worlds.new("CieloVecindario"); bpy.context.scene.world = w; w.use_nodes = True
    nt = w.node_tree; bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    cr = nt.nodes.new("ShaderNodeValToRGB"); el = cr.color_ramp.elements
    while len(el) < len(paradas):
        el.new(0.5)
    for e, (z, hx) in zip(el, paradas):
        e.position = z; e.color = (*hexc(hx), 1)
    nt.links.new(sep.outputs["Z"], cr.inputs[0]); nt.links.new(cr.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = fuerza


def cielo(hora, rnd):
    """Cielo, sol / luna y luces de relleno de los personajes segun la hora."""
    if hora == "dia":
        T.sky("day", strength=1.1)
        T.sun(strength=4.2, elev=40, azim=-30)
        return dict(fill=(1400, (1.0, 0.95, 0.9)), rim=(900, (1.0, 0.9, 0.75)), faroles=False, ventanas=0.0)
    if hora == "tarde":
        degradado([(0.0, "#ffb15e"), (0.08, "#ff8f7a"), (0.2, "#c46aa8"), (0.42, "#4a3f8f")], 1.0)
        T.sun(strength=3.2, color="#ff9a52", elev=9, azim=-62)
        sphere("sol_disco", 9, (-70, 160, 16), _glow("#ffb36b", 6), seg=24)
        for i in range(6):                                     # nubes rosadas
            x, z = rnd.uniform(-90, 90), rnd.uniform(35, 60)
            for k in range(3):
                sphere(f"nube{i}_{k}", rnd.uniform(5, 8), (x + k * 7, 170, z + rnd.uniform(-1, 1)),
                       _glow("#ff9fb0", 0.9), (1.6, 0.6, 0.55), seg=14)
        return dict(fill=(1100, (1.0, 0.84, 0.72)), rim=(1500, (1.0, 0.62, 0.38)), faroles=True, ventanas=0.45)
    # noche
    degradado([(0.0, "#2c3170"), (0.15, "#171c4a"), (0.45, "#070a22")], 1.0)
    T.sun(strength=0.7, color="#9fb4ff", elev=48, azim=25)        # luz de luna
    sphere("luna", 7, (55, 170, 70), _glow("#fff6d8", 4), seg=24)
    sm = _glow("#ffffff", 8)
    for i in range(160):
        a, e = rnd.uniform(-1.3, 1.3), rnd.uniform(0.18, 1.0)
        r = 190
        sphere(f"estrella{i}", rnd.uniform(0.25, 0.55), (r * math.sin(a) * math.cos(e), r * math.cos(a) * math.cos(e) + 40,
                                                           r * math.sin(e)), sm, seg=6)
    return dict(fill=(900, (0.78, 0.84, 1.0)), rim=(1300, (0.62, 0.72, 1.0)), faroles=True, ventanas=1.0)


def luciernagas(rnd, n=40, zona=(-24, 24, 3, 18)):
    m = _glow("#d8ff7a", 12)
    for i in range(n):
        b = sphere(f"luci{i}", 0.09, (rnd.uniform(zona[0], zona[1]), rnd.uniform(zona[2], zona[3]), rnd.uniform(0.6, 4)), m, seg=6)
        noise(b, "location", 0, 0.6, 50 + i); noise(b, "location", 2, 0.4, 40 + i); noise(b, "location", 1, 0.3, 60 + i)


# ------------------------------------------------------------------ piezas
def casa(name, x, y, w=11.0, color="#9fd3ff", techo="#d9534f", pisos=1, puerta="#ffd23a", luz=0.0, rnd=None, rot=0):
    """Casita de caricatura con techo de dos aguas, porche y ventanas. Frente hacia -Y."""
    rnd = rnd or random.Random(0)
    r = empty(name, (x, y, 0), rot=(0, 0, rot))
    d = 10.0
    H = 7.5 * pisos
    pared = _m(color, 0.75)
    blanco = _m("#fbf7ee", 0.5)
    box(name + "_muro", (w, d, H), (0, d / 2, H / 2), pared, 0.1, parent=r)
    box(name + "_zocalo", (w + 0.3, d + 0.3, 0.6), (0, d / 2, 0.3), _m("#e8e1d4", 0.8), 0.05, parent=r)
    oh = 0.9
    tm = _m(techo, 0.55)
    poly_extrude(name + "_techo", [(-oh, H - 0.3), (d + oh, H - 0.3), (d / 2, H + d * 0.42)], w + 1.2,
                 (-(w + 1.2) / 2, 0, 0), tm, rot=(90, 0, 90), parent=r, bev=0.06)
    poly_extrude(name + "_hastial", [(0.05, H - 0.31), (d - 0.05, H - 0.31), (d / 2, H + d * 0.42 - 0.6)], w - 0.1,
                 (-(w - 0.1) / 2, 0, 0), pared, rot=(90, 0, 90), parent=r)
    box(name + "_chimenea", (1.2, 1.2, 3.2), (w * 0.28, d * 0.62, H + d * 0.3), _m("#b5543c", 0.8), 0.05, parent=r)
    # ventanas (de noche se encienden)
    vid = _glow("#ffd890", 3.5) if luz > 0 else _m("#a9d8f0", 0.1, coat=0.8)
    def ventana(k, vx, vz, vw=2.4, vh=2.4):
        encendida = luz > 0 and rnd.random() < luz
        box(f"{name}_v{k}", (vw, 0.15, vh), (vx, -0.05, vz), vid if encendida else _m("#7fb6d6" if luz == 0 else "#33405e", 0.1, coat=0.8),
            0.02, parent=r)
        for s in (-1, 1):
            box(f"{name}_vf{k}{s}", (0.22, 0.3, vh + 0.2), (vx + s * vw / 2, -0.1, vz), blanco, 0.03, parent=r)
            box(f"{name}_vh{k}{s}", (vw + 0.2, 0.3, 0.22), (vx, -0.1, vz + s * vh / 2), blanco, 0.03, parent=r)
        box(f"{name}_vm{k}", (0.1, 0.25, vh), (vx, -0.1, vz), blanco, 0.0, parent=r)
        box(f"{name}_vs{k}", (vw + 0.5, 0.5, 0.18), (vx, -0.25, vz - vh / 2 - 0.1), blanco, 0.03, parent=r)
        if encendida and rnd.random() < 0.5:
            light(f"{name}_vl{k}", "POINT", (x + vx, y - 1.0, vz), 120, (1.0, 0.8, 0.5), 1.0, shadow=False)
    k = 0
    for p in range(pisos):
        zc = 3.9 + p * 7.5
        for vx in ((-w * 0.3, w * 0.3) if p == 0 else (-w * 0.3, 0, w * 0.3)):
            ventana(k, vx, zc + (0.2 if p else 0)); k += 1
    # puerta + porche
    box(name + "_puerta", (2.2, 0.25, 4.6), (0, -0.05, 2.9), _m(puerta, 0.45), 0.06, parent=r)
    sphere(name + "_pomo", 0.14, (0.75, -0.25, 2.9), _m("#d9a520", 0.25, metal=0.9), seg=10, parent=r)
    box(name + "_marco", (2.8, 0.3, 0.3), (0, -0.1, 5.3), blanco, 0.03, parent=r)
    box(name + "_escalon", (3.8, 1.6, 0.5), (0, -0.8, 0.25), _m("#d6cfc2", 0.85), 0.04, parent=r)
    box(name + "_tejadillo", (4.6, 1.8, 0.3), (0, -0.9, 6.0), tm, 0.05, rot=(-12, 0, 0), parent=r)
    lamp = _glow("#ffe2a0", 6 if luz > 0 else 0.3)
    sphere(name + "_farol", 0.28, (1.6, -0.3, 4.6), lamp, seg=10, parent=r)
    if luz > 0:
        light(name + "_porche", "POINT", (x + 1.6, y - 1.2, 4.6), 160, (1.0, 0.78, 0.48), 0.4, shadow=False)
    # arbustos al frente
    for s in (-1, 1):
        for j in range(2):
            sphere(f"{name}_arb{s}{j}", 0.9, (s * (w * 0.3 + j * 1.2 - 0.6), -1.0, 0.7), _m("#4c9a3a", 0.85),
                   (1.1, 0.9, 0.85), seg=14, parent=r)
    return r


def cerca(name, x0, x1, y, alto=1.6, color="#fbf7ee", paso=0.7, hueco=None):
    """Cerca de estacas (picket fence) a lo largo de x. hueco=(xa, xb) deja la entrada abierta."""
    m = _m(color, 0.55)
    n = int((x1 - x0) / paso)
    for i in range(n + 1):
        x = x0 + i * paso
        if hueco and hueco[0] < x < hueco[1]:
            continue
        poly_extrude(f"{name}_e{i}", [(-0.18, 0), (0.18, 0), (0.18, alto - 0.25), (0, alto), (-0.18, alto - 0.25)], 0.12,
                     (x, y, 0), m, rot=(90, 0, 0))
    for z in (0.45, alto - 0.5):
        tramos = [(x0, x1)] if not hueco else [(x0, hueco[0]), (hueco[1], x1)]
        for k, (a, b) in enumerate(tramos):
            box(f"{name}_t{z}{k}", (b - a, 0.1, 0.18), ((a + b) / 2, y + 0.08, z), m, 0.02)


def buzon(name, x, y, color="#e8452c"):
    cyl(name + "_poste", 0.1, 2.6, (x, y, 1.3), _m("#6b4a2e", 0.8), 8)
    box(name + "_caja", (0.7, 1.2, 0.7), (x, y, 2.85), _m(color, 0.35), 0.25)
    box(name + "_bandera", (0.06, 0.2, 0.6), (x + 0.38, y + 0.2, 3.1), _m("#ffd23a", 0.4), 0.02)


def arbusto_flores(name, x, y, rnd, cols=("#ff5c8a", "#ffd23a", "#ffffff", "#b07cff")):
    sphere(name, 1.1, (x, y, 0.8), _m("#58a83f", 0.85), (1.3, 1.0, 0.8), seg=14)
    for i in range(6):
        a = rnd.uniform(0, 6.28)
        sphere(f"{name}_f{i}", 0.2, (x + math.cos(a) * 1.1, y + math.sin(a) * 0.8, 1.2 + rnd.uniform(0, 0.4)),
               _m(rnd.choice(cols), 0.5), seg=8)


def faroles(xs, y, on):
    for i, x in enumerate(xs):
        T.street_lamp(f"farol{i}", (x, y, 0), on=on, power=2600)


# ------------------------------------------------------------------ lugares
CASAS = [("#9fd3ff", "#d9534f", 1, "#ffd23a"), ("#ffd6a5", "#5a7fc9", 2, "#2f6fd0"), ("#c8f0b4", "#8a4f9e", 1, "#e8452c"),
         ("#ffc2d6", "#3f8a5a", 2, "#ffffff"), ("#fff1a8", "#c9573a", 1, "#2f9e6e"), ("#d7c8ff", "#d98a2b", 2, "#ff7aa8"),
         ("#b8ecec", "#b5543c", 1, "#8a4f9e")]


def calle(hora, rnd, L):
    # suelo: banqueta donde actuan, calle al frente, jardines al fondo
    box("banqueta", (220, 6, 0.3), (0, 0, -0.15), _m("#d9d4ca", 0.85), 0.0)
    for i in range(-36, 37):
        box(f"junta{i}", (0.08, 6, 0.02), (i * 3.0, 0, 0.005), _m("#b9b3a8", 0.9), 0.0)
    box("bordillo", (220, 0.5, 0.45), (0, -3.2, -0.05), _m("#c4beb2", 0.8), 0.05)
    box("asfalto", (220, 16, 0.2), (0, -11.4, -0.4), _m("#4a4d55", 0.9), 0.0)
    for i in range(-14, 15):
        box(f"raya{i}", (3.2, 0.3, 0.02), (i * 7, -11.4, -0.29), _m("#f2efe6", 0.6), 0.0)
    box("pasto", (220, 120, 0.2), (0, 63, -0.12), _m("#6cc24a", 0.85), 0.0)
    xs = [-36, -24, -12, 0, 12, 24, 36]
    for i, x in enumerate(xs):
        col, tec, pisos, pu = CASAS[i % len(CASAS)]
        casa(f"casa{i}", x, 13.5 + (i % 2) * 0.8, 10.5, col, tec, pisos, pu, L["ventanas"], rnd)
        box(f"caminito{i}", (1.8, 10.2, 0.06), (x, 8.2, 0.0), _m("#e6cf9c", 0.8), 0.0)
        cerca(f"cerca{i}", x - 5.6, x + 5.6, 3.4, hueco=(x - 1.1, x + 1.1))
        buzon(f"buzon{i}", x + 2.0, 3.1, ["#e8452c", "#2f6fd0", "#2f9e6e", "#ffd23a"][i % 4])
        arbusto_flores(f"flores{i}", x - 3.5, 6.0, rnd)
    for i, (x, y, s) in enumerate([(-30, 10, 0.9), (-6, 9.5, 0.8), (6, 9.5, 0.85), (30, 10, 0.95), (-18, 28, 1.3),
                                   (0, 30, 1.4), (18, 28, 1.2), (-42, 26, 1.3), (42, 27, 1.4)]):
        T.tree(f"arbol{i}", (x, y, 0), s, seed=i + 3)
    for i, (x, y, s) in enumerate([(-60, 60, 18), (-15, 75, 24), (35, 70, 20), (75, 62, 17)]):   # colinas al fondo
        sphere(f"colina{i}", s, (x, y, -s * 0.55), _m("#7cc95a" if hora == "dia" else "#4f8a46", 0.9), (1.8, 1.0, 1.0), seg=32)
    faroles((-18, 18), -2.4, L["faroles"])
    for i in range(8):                                         # paso de cebra frente a los personajes
        box(f"cebra{i}", (1.2, 12, 0.02), (-34.7 + i * 2.2, -11.4, -0.29), _m("#f2efe6", 0.6), 0.0)
    cyl("alcantarilla", 1.0, 0.04, (11, -14, -0.28), _m("#6a6a6a", 0.5, metal=0.6), 24)
    for i, x in enumerate((-13, 13)):                          # senal de "ninos jugando"
        cyl(f"senal_p{i}", 0.1, 5.2, (x, -2.5, 2.6), _m("#9aa0a6", 0.3, metal=0.8), 8)
        box(f"senal{i}", (1.6, 0.1, 1.6), (x, -2.55, 5.2), _m("#ffd23a", 0.4), 0.05, rot=(0, 45, 0))
    T.car("auto1", (-26, -8, 0.0), rot=90, color="#ff6b5a")
    T.car("auto2", (30, -8, 0.0), rot=90, color="#4dabff")
    if hora == "noche":
        luciernagas(rnd, 30, (-30, 30, 4, 12))


def patio(hora, rnd, L):
    box("pasto", (200, 200, 0.2), (0, 40, -0.1), _m("#58ad3c", 0.85), 0.0)
    for i in range(9):                                         # caminito de piedras
        box(f"piedra{i}", (1.6, 1.3, 0.1), (rnd.uniform(-0.6, 0.6) + (i - 4) * 0.4, -3 - i * 2.6, 0.02), _m("#cfc6b6", 0.85), 0.3)
    fcols = ["#ff5c8a", "#ffd23a", "#ffffff", "#ff8a3c", "#b07cff"]
    for i in range(80):                                        # florecitas en el pasto
        x, y = rnd.uniform(-30, 30), rnd.uniform(-22, -2.5)
        sphere(f"fl{i}", 0.18, (x, y, 0.15), _m(fcols[i % 5], 0.5), (1, 1, 0.6), seg=8)
    for i in range(10):
        arbusto_flores(f"mata{i}", rnd.choice([-1, 1]) * rnd.uniform(9, 28), rnd.uniform(-16, -4), rnd)
    # cerca de madera alrededor
    madera = _m("#b07a4a", 0.8)
    for i in range(-40, 41):
        box(f"tabla{i}", (0.95, 0.25, 4.2 + (0.25 if i % 2 else 0)), (i * 1.0, 16, 2.1), madera, 0.04)
    for z in (1.0, 3.3):
        box(f"travesano{z}", (82, 0.2, 0.3), (0, 15.8, z), _m("#946338", 0.8), 0.02)
    # casas vecinas asomando detras de la cerca
    for i, x in enumerate((-30, -10, 12, 32)):
        col, tec, pisos, pu = CASAS[(i + 2) % len(CASAS)]
        casa(f"vecina{i}", x, 26, 12, col, tec, 2, pu, L["ventanas"], rnd)
    for i, (x, y, s) in enumerate([(-22, 21, 1.2), (2, 22, 1.3), (24, 21, 1.1), (-44, 30, 1.4), (46, 30, 1.4)]):
        T.tree(f"arbol{i}", (x, y, 0), s, seed=i + 7)
    T.tree("arbol_patio", (-15, 9, 0), 1.25, seed=2)
    # columpio
    hierro = _m("#e8452c", 0.4, metal=0.3)
    cx = 13
    for s in (-1, 1):
        for d in (-1, 1):
            cyl(f"col_pata{s}{d}", 0.16, 7.6, (cx + s * 3.6, 9 + d * 1.2, 3.6), hierro, 10, rot=(d * 9, 0, 0))
    cyl("col_barra", 0.18, 7.6, (cx, 9, 7.3), hierro, 10, rot=(0, 90, 0))
    for k, sx in enumerate((-1.6, 1.6)):
        for s in (-1, 1):
            cyl(f"col_cadena{k}{s}", 0.04, 5.0, (cx + sx + s * 0.5, 9, 4.8), _m("#9aa0a6", 0.3, metal=0.9), 6)
        box(f"col_asiento{k}", (1.3, 0.6, 0.15), (cx + sx, 9, 2.3), _m("#ffd23a", 0.4), 0.05)
    # resbaladilla
    rx = 21
    box("res_escalera", (1.4, 0.3, 4.4), (rx, 8.4, 2.2), _m("#2f6fd0", 0.4), 0.05, rot=(-12, 0, 0))
    box("res_plataforma", (1.8, 1.6, 0.3), (rx, 7.4, 4.3), _m("#2f6fd0", 0.4), 0.05)
    box("res_tobogan", (1.4, 6.5, 0.2), (rx, 4.4, 2.2), _m("#ffd23a", 0.3, coat=0.6), 0.05, rot=(38, 0, 0))
    # arenero
    box("arenero", (5.5, 4.0, 0.6), (-21, 2.5, 0.3), _m("#a8743e", 0.8), 0.08)
    box("arena", (5.0, 3.5, 0.2), (-21, 2.5, 0.55), _m("#f0d89a", 0.95), 0.05)
    box("cubeta", (0.6, 0.6, 0.6), (-20, 2.3, 0.9), _m("#ff5c8a", 0.4), 0.1)
    # caseta del perro
    k = empty("caseta", (-10, 6.5, 0), rot=(0, 0, 20))
    box("caseta_cuerpo", (3.2, 3.4, 2.6), (0, 0, 1.3), _m("#e8452c", 0.6), 0.08, parent=k)
    poly_extrude("caseta_techo", [(-2.0, 2.5), (2.0, 2.5), (0, 4.4)], 3.8, (-1.9, 0, 0), _m("#5a3a22", 0.7),
                 rot=(90, 0, 90), parent=k)
    box("caseta_hueco", (1.3, 0.1, 1.6), (0, -1.71, 0.9), _m("#2a1a14", 0.9), 0.3, parent=k)
    box("caseta_letrero", (1.4, 0.1, 0.4), (0, -1.75, 2.1), _m("#fbf7ee", 0.5), 0.05, parent=k)
    # flores junto a la cerca, pelota y mesa de jardin
    for i, x in enumerate(range(-36, 40, 6)):
        arbusto_flores(f"flores{i}", x + rnd.uniform(-1, 1), 14.6, rnd)
    sphere("pelota", 0.45, (5.5, 3.5, 0.45), _m("#4dabff", 0.35, coat=0.6), seg=16)
    cyl("mesa", 1.6, 0.15, (-27, 6, 2.4), _m("#fbf7ee", 0.5), 24)
    cyl("mesa_pata", 0.12, 2.4, (-27, 6, 1.2), _m("#fbf7ee", 0.5), 8)
    cyl("sombrilla", 3.0, 0.2, (-27, 6, 6.2), _m("#ff6b5a", 0.6), 24, r2=0.2)
    cyl("sombrilla_palo", 0.06, 4.0, (-27, 6, 4.3), _m("#fbf7ee", 0.5), 6)
    if L["faroles"]:                                           # guirnalda de foquitos sobre el patio
        foco = _glow("#ffd890", 8)
        for i in range(25):
            x = -24 + i * 2
            z = 7.2 - 1.2 * math.sin(math.pi * i / 24)
            sphere(f"foco{i}", 0.16, (x, 11, z), foco, seg=8)
        for i, x in enumerate((-16, 0, 16)):
            light(f"guirnalda{i}", "POINT", (x, 10.5, 6.3), 900, (1.0, 0.8, 0.5), 2.0, shadow=False)
    if hora == "noche":
        luciernagas(rnd, 45, (-30, 30, 1, 15))


def parque(hora, rnd, L):
    box("ground", (200, 200, 0.2), (0, 40, -0.1), _m("#6cc24a", 0.85), 0.0)
    box("path", (200, 5.0, 0.06), (0, 0, 0.03), _m("#e6cf9c", 0.8), 0.0)
    for sy in (-1, 1):
        box(f"edge{sy}", (200, 0.35, 0.18), (0, sy * 2.6, 0.09), _m("#cdb27a", 0.8), 0.04)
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
        sphere(f"fl{i}", 0.18, (x, y, 0.15), _m(fcols[i % 5], 0.5), (1, 1, 0.6), seg=8)
    if hora == "dia":
        for i, (x, y, c) in enumerate([(-12.2, 5.4, "#ff4d6d"), (-11.6, 5.8, "#4dabff"), (11.4, 5.6, "#ffd23a")]):
            b = sphere(f"balloon{i}", 0.75, (x, y, 6.2 + i * 0.4), mat("bal" + c, hexc(c), 0.25, coat=0.6), (1, 1, 1.18))
            cyl(f"bstr{i}", 0.02, 5.4, (x, y, 3.3 + i * 0.2), _m("#f4f4f4", 0.6), 6)
            noise(b, "location", 2, 0.15, 40); noise(b, "location", 0, 0.1, 50)
    if L["faroles"]:
        faroles((-16, 16), 4.0, True)
    if hora == "noche":
        luciernagas(rnd, 50, (-30, 30, -10, 16))


def escenario(lugar="parque", hora="dia", seed=4):
    rnd = random.Random(seed)
    L = cielo(hora, rnd)
    {"calle": calle, "patio": patio, "parque": parque}.get(lugar, parque)(hora, rnd, L)
    return L
