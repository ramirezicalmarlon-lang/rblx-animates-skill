"""Caminar y correr sin patinar (pie clavado).

En vez de balancear las piernas con un ritmo fijo mientras el cuerpo se desliza, aqui la fase de cada pierna sale de
la DISTANCIA recorrida: mientras un pie apoya, su angulo se calcula para que la suela quede quieta en el suelo
(theta = asin(x / L)), y la cadera baja lo justo (sqrt(L^2 - x^2) - L) para que no flote ni se hunda. Ademas:
  - velocidad con arranque y frenada suaves (perfil trapezoidal), asi el paso se acorta al empezar y al parar;
  - antes de arrancar: la cabeza mira hacia donde va, luego gira el cuerpo, y el primer pie se levanta;
  - al llegar: el pie en el aire se posa, el cuerpo se asienta con un pequeno rebote;
  - brazos en contra de las piernas, giro del torso, cabeza estabilizada.
Todo con claves por cuadro (Bezier), asi que no cambia el tiempo de render."""
import math
from mathutils import Vector
from rbx.core import F, FPS


def _yaw(d):
    return math.degrees(math.atan2(d.x, -d.y))


def _unwrap(prev, y):
    while y - prev > 180:
        y -= 360
    while y - prev < -180:
        y += 360
    return y


def _rot_now(ch, t):
    import bpy
    sc = bpy.context.scene
    f0 = sc.frame_current
    sc.frame_set(F(t))
    y = math.degrees(ch.root.rotation_euler[2])
    sc.frame_set(f0)
    return y


def suelas(ch):
    """Mallas de la pierna baja (rodilla -> pie) de cada lado."""
    return {lado: [o for o in ch.coll.all_objects if o.type == "MESH" and o.parent is not None
                   and o.parent.name.endswith("knee" + lado)] for lado in "LR"}


def geometria(ch, t):
    """Mide, con la pierna recta en el instante t: R = cadera -> suela y a = medio largo del pie (mundo)."""
    if hasattr(ch, "_geo"):
        return ch._geo
    import bpy
    sc = bpy.context.scene
    f0 = sc.frame_current
    sc.frame_set(F(t))
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in suelas(ch)["L"]:
        e = o.evaluated_get(dg)
        pts += [e.matrix_world @ v.co for v in e.data.vertices]
    hp = ch.hpL.matrix_world.translation
    yaw = ch.root.matrix_world.to_euler().z
    fw = Vector((math.sin(yaw), -math.cos(yaw), 0))
    z = min(p.z for p in pts)
    lo = [p for p in pts if p.z < z + 0.03]
    proj = [(p - hp).dot(fw) for p in lo]
    kn = next(o for o in ch.coll.all_objects if o.name.endswith("_kneeL")).matrix_world.translation
    ch._geo = (hp.z - z, max(0.05, (max(proj) - min(proj)) / 2), ch.root.matrix_world.to_scale().z, hp.z - kn.z)
    sc.frame_set(f0)
    return ch._geo


def _perfil(D, T, ta):
    """Distancia recorrida s(t) con velocidad trapezoidal: acelera ta, crucero, frena ta."""
    ta = min(ta, T / 2.2)
    v = D / (T - ta)                    # area del trapecio = v * (T - ta)

    def s(t):
        if t <= 0:
            return 0.0
        if t >= T:
            return D
        if t < ta:                      # aceleracion suave (cuadratica)
            return 0.5 * v / ta * t * t
        if t > T - ta:
            r = T - t
            return D - 0.5 * v / ta * r * r
        return 0.5 * v * ta + v * (t - ta)
    return s, v


def _ik(x, y, l1, l2):
    """Pierna de 2 tramos: muslo l1 (cadera->rodilla) y espinilla+pie l2 (rodilla->suela). Suela a x adelante y y
    debajo de la cadera. Devuelve (muslo, rodilla) en radianes: muslo desde la vertical (+ adelante), rodilla
    doblada hacia atras (+)."""
    D = max(abs(l1 - l2) + 1e-4, min(l1 + l2 - 1e-5, math.hypot(x, y)))
    ck = max(-1.0, min(1.0, (D * D - l1 * l1 - l2 * l2) / (2 * l1 * l2)))
    k = math.acos(ck)
    th = math.atan2(x, y) + math.atan2(l2 * math.sin(k), l1 + l2 * math.cos(k))
    return th, k


def _pie_arriba(rel, H, sube, A, l1, L, margen=0.0):
    """IK de la pierna en el aire: la suela a `rel` adelante de la cadera y `sube` sobre el suelo, subiendo lo
    minimo extra para que la punta/talon del pie (bloque de medio largo A, cabeceado th - rodilla) no toque."""
    h = sube
    while True:
        th, kn = _ik(rel, H - h, l1, L - l1)
        if h >= sube + A * abs(math.sin(th - kn)) + margen or h > L * 0.5:
            return th, kn
        h += 0.003


def _smooth(u):
    return (1 - math.cos(math.pi * u)) / 2


def andar(ch, t0, t1, p0, p1, modo="caminar", girar_antes=True, prep=0.22, asentar=True, mirar_final=None,
          paso=None, ta=None):
    """Lleva a ch de p0 a p1 entre t0 y t1 (s) con pies clavados. modo: caminar | trotar | correr.
    mirar_final: yaw (grados) al que gira al llegar, o None para quedarse mirando en la direccion de marcha."""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    D = d.length
    if D < 1e-3:
        return
    u = d / D
    ch.pose(t0 - 0.2, legL=(0, 0), legR=(0, 0), kneeL=0, kneeR=0, hipz=0.0, torso=(0, 0, 0))
    L, A, esc, l1 = geometria(ch, t0 - 0.2)
    T = t1 - t0
    cfg = dict(caminar=dict(k=0.52, clear=0.07, knee=64, arm=1.0, elbow=22, lean=3, bob=1.0, twist=7, ta=0.42),
               trotar=dict(k=0.7, clear=0.1, knee=78, arm=1.2, elbow=55, lean=8, bob=1.0, twist=6, ta=0.3),
               correr=dict(k=0.8, clear=0.13, knee=90, arm=1.5, elbow=75, lean=13, bob=1.0, twist=5, ta=0.25))[modo]
    clear = cfg["clear"] * L
    s_of, vmax = _perfil(D, T, ta if ta is not None else cfg["ta"])
    # largo de paso: el mayor que permita la pierna, ajustado a un numero entero de pasos
    S = paso or min(cfg["k"] * L, max(0.4 * L, vmax / 2.5))
    n = max(1, round(D / S))
    S = D / n
    yaw0 = _rot_now(ch, t0)
    yaw = _unwrap(yaw0, _yaw(d))
    # --- preparacion: gira dando pasitos (la cabeza mira primero)
    if girar_antes and abs(yaw - yaw0) > 3:
        g = max(0.3, min(0.5, abs(yaw - yaw0) / 220))
        girar(ch, t0 - g - 0.02, yaw, dur=g)
    else:
        ch.pose(t0 - 0.02, rot=yaw)
    f0, f1 = F(t0), F(t1)
    ks = {}
    for f in range(f0, f1 + 1):
        t = f / FPS
        s = s_of(t - t0)
        v = (s_of(t - t0 + 0.5 / FPS) - s_of(t - t0 - 0.5 / FPS)) * FPS
        amp = min(1.0, v / max(vmax, 1e-6) * 1.6)          # brazos/torso crecen con la velocidad
        lean = cfg["lean"] * amp
        phi = s / S
        legs = {}
        hip_drop = 9.0
        stance, swing = [], []
        for leg, off in (("legL", 0.5), ("legR", 1.5)):
            c = (phi + off) % 2.0
            (stance if c < 1.0 else swing).append((leg, c))
        for leg, c in stance:                         # apoyo: pierna recta, suela quieta
            rel = S * (0.5 - c)
            th = math.asin(max(-0.95, min(0.95, rel / L)))
            # la cadera bajaria L(1 - cos), pero el pie es un bloque sin tobillo: con la pierna adelante apoya el
            # talon y atras la punta, A sen mas abajo. Asi, en el doble apoyo talon y punta tocan a la vez
            hip_drop = min(hip_drop, L * (math.cos(th) - 1) + A * abs(math.sin(th)))
            legs[leg] = (math.degrees(th) + lean, 0.0)
        H = L + (0.0 if hip_drop > 8 else hip_drop)   # altura de la cadera sobre el suelo (mundo)
        for leg, c in swing:                          # vuelo: la suela sigue un arco; rodilla y muslo por IK
            w = c - 1.0
            # posicion del pie en el MUNDO con arranque y llegada suaves (velocidad 0 respecto al suelo al despegar y
            # al tocar); la cadera avanza S * w en el mismo tiempo
            rel = -S / 2 + 2 * S * _smooth(w) - S * w
            sube = clear * math.sin(math.pi * w) * (0.6 + 0.4 * amp)
            # la suela sube lo minimo para que la punta/talon (A sen del cabeceo del pie) no toque el suelo
            th, kn = _pie_arriba(rel, H, sube, A, l1, L, 0.012 * math.sin(math.pi * w))
            legs[leg] = (math.degrees(th) + lean, math.degrees(kn))
        lf, rf = legs["legL"][0] - lean, legs["legR"][0] - lean     # angulo visto en el mundo (para los brazos)
        pos = p0 + u * s
        k = dict(loc=tuple(pos), legL=(legs["legL"][0], 0), legR=(legs["legR"][0], 0), kneeL=legs["legL"][1], kneeR=legs["legR"][1],
                 armL=(-lf * cfg["arm"] * 0.9, -2), armR=(-rf * cfg["arm"] * 0.9, -2),
                 elbowL=cfg["elbow"] * (0.5 + 0.5 * amp), elbowR=cfg["elbow"] * (0.5 + 0.5 * amp),
                 torso=(0, lean, 0),                      # sin giro: giraria los pies apoyados
                 head=((lf - rf) * 0.06 * amp, -lean * 0.6, -(lf - rf) * 0.04 * amp),
                 hipz=(H - L) / esc)          # hipz va en unidades locales del personaje
        ks[f] = k
    for f, k in ks.items():
        loc = k.pop("loc")
        ch.pose(f / FPS, interp="LINEAR", loc=loc)
        ch.pose(f / FPS, **k)
    ch.pose(t1, rot=yaw)
    # --- llegada: el pie en el aire se posa, el cuerpo se asienta
    if asentar:
        ch.pose(t1 + 0.12, legL=(0, 0), legR=(0, 0), kneeL=6, kneeR=6, hipz=0.0, torso=(0, 0, 0), head=(0, 0, 0),
                armL=(6, -2), armR=(6, -2), elbowL=18, elbowR=18)
        ch.pose(t1 + 0.32, kneeL=3, kneeR=3, armL=(2, -2), armR=(4, -2),
                elbowL=12, elbowR=12)
    if mirar_final is not None:
        girar(ch, t1 + 0.34, mirar_final)
    return S, n


def saltito(ch, t, p0, p1, dur=0.42, alto=0.45):
    """Salto corto de p0 a p1 (hacia atras o al lado): agacharse, despegar, aterrizar flexionando. El cuerpo solo
    se mueve en el aire, asi que los pies no patinan."""
    p0, p1 = Vector(p0), Vector(p1)
    crouch, air = 0.1, dur - 0.1
    fw = _adelante(ch, t)
    geometria(ch, t - 0.3)
    sentadilla(ch, t - 0.04, t + crouch, 0.0, 0.1, p0, fw, extra=dict(armL=(-20, -4), armR=(-20, -4)))
    ta = t + crouch + 0.05
    ch.pose(ta, loc=tuple(p0), hipz=0.0, kneeL=4, kneeR=4, legL=(0, 0), legR=(0, 0), torso=(0, 0, 0),
            armL=(40, 8), armR=(40, 8), interp="LINEAR")
    ch.pose(ta + air / 2, hipz=alto, kneeL=30, kneeR=30)
    tl = ta + air
    ch.pose(tl, loc=tuple(p1), hipz=0.0, kneeL=6, kneeR=6, legL=(0, 0), legR=(0, 0), interp="LINEAR")
    sentadilla(ch, tl + 1 / FPS, tl + 0.08, 0.0, 0.08, p1, fw, extra=dict(armL=(10, -2), armR=(10, -2)))
    sentadilla(ch, tl + 0.08 + 1 / FPS, tl + 0.26, 0.08, 0.0, p1, fw, extra=dict(armL=(2, -2), armR=(4, -2)))
    return tl + 0.26


def agachar(ch, d, t_medida=0.0, inclinar=10):
    """Sentadilla para bajar la cadera d metros (mundo) con los pies planos y quietos: espinilla vertical
    (rodilla = muslo), cadera hacia atras y torso inclinado adelante. El pie es un bloque sin tobillo: si la
    espinilla se inclinara, la punta se clavaria en el suelo. Devuelve (pose, atras): `atras` son los metros que
    la raiz debe ir hacia atras para que el pie no se mueva."""
    L, A, esc, l1 = geometria(ch, t_medida)
    d = max(0.0, min(d, l1 * 0.5))
    a = math.acos(1 - d / l1)
    fa, p = math.degrees(a), inclinar * min(1.0, d / 0.15)
    # el torso es la cadera: inclinarlo gira tambien las piernas, se compensa sumando p al muslo
    return dict(legL=(fa + p, 0), legR=(fa + p, 0), kneeL=fa, kneeR=fa, hipz=-d / esc, torso=(0, p, 0)), \
        l1 * math.sin(a)


def _adelante(ch, t):
    y = math.radians(_rot_now(ch, t))
    return Vector((math.sin(y), -math.cos(y), 0))


def salto(ch, t, alto=1.6, dur=0.55, loc=None, brazos=(150, 30)):
    """Salto en el sitio: sentadilla de anticipacion (cadera atras, pies planos), despega estirando, recoge las
    piernas en el aire, aterriza amortiguando y se asienta. Los pies no atraviesan el suelo ni patinan."""
    base = Vector(loc) if loc else Vector(ch.root.location)
    L, A, esc, l1 = geometria(ch, t - 0.3)
    fw = _adelante(ch, t)
    sentadilla(ch, t - 0.2, t, 0.0, 0.14, base, fw, extra=dict(armL=(-25, 12), armR=(-25, 12), head=(0, -8, 0)))
    td = t + dur * 0.16                                   # despegue: todo estirado
    ch.pose(td, loc=tuple(base), hipz=0.0, kneeL=2, kneeR=2, legL=(0, 0), legR=(0, 0), torso=(0, -4, 0),
            armL=(brazos[0] * 0.8, brazos[1]), armR=(brazos[0] * 0.8, brazos[1]), interp="LINEAR")
    air = dur * 0.84
    ch.pose(td + air * 0.5, loc=tuple(base + Vector((0, 0, alto))), kneeL=40, kneeR=34, legL=(22, 0),
            legR=(12, 0), armL=brazos, armR=brazos, torso=(0, 0, 0), head=(0, 4, 0))
    tl = td + air
    ch.pose(tl, loc=tuple(base), hipz=0.0, kneeL=4, kneeR=4, legL=(0, 0), legR=(0, 0), torso=(0, 0, 0),
            interp="LINEAR")
    sentadilla(ch, tl + 1 / FPS, tl + 0.09, 0.0, 0.1, base, fw, extra=dict(armL=(40, 30), armR=(40, 30), head=(0, -4, 0)))
    sentadilla(ch, tl + 0.09 + 1 / FPS, tl + 0.3, 0.1, 0.0, base, fw, extra=dict(head=(0, 0, 0), armL=(5, 6), armR=(5, 6)))
    return tl + 0.3


def _estado(ch, t):
    """(posicion de la raiz, yaw en grados) evaluados en el instante t."""
    import bpy
    sc = bpy.context.scene
    f0 = sc.frame_current
    sc.frame_set(F(t))
    loc, yaw = Vector(ch.root.location), math.degrees(ch.root.rotation_euler[2])
    sc.frame_set(f0)
    return loc, yaw


def _rotz(v, deg):
    a = math.radians(deg)
    return Vector((v.x * math.cos(a) - v.y * math.sin(a), v.x * math.sin(a) + v.y * math.cos(a), v.z))


def girar(ch, t, yaw1, dur=None, cabeza=True):
    """Gira en el sitio hasta yaw1 dando dos pasitos: primero pivota sobre un pie mientras el otro se levanta,
    luego al reves. Como la raiz se mueve alrededor del pie apoyado, ese pie no se arrastra. La cabeza se adelanta
    unos cuadros (mira antes de girar). Devuelve el instante final."""
    loc0, yaw0 = _estado(ch, t)
    yaw1 = _unwrap(yaw0, yaw1)
    dy = yaw1 - yaw0
    if abs(dy) < 2:
        return t
    dur = dur or max(0.3, min(0.6, abs(dy) / 220))
    L, A, esc, l1 = geometria(ch, t)
    lat = ch.hpL.location.x * esc                    # el pie izquierdo esta en +x local
    primero = "L" if dy > 0 else "R"                  # pivota sobre el pie del lado hacia el que gira
    orden = (primero, "R" if primero == "L" else "L")
    if cabeza:
        ch.pose(t - 0.1, head=(0, 0, 0))
        ch.pose(t + 0.04, head=(max(-40, min(40, dy * 0.45)), 0, 0))
        ch.pose(t + dur + 0.1, head=(0, 0, 0))
    ch.pose(t - 0.02, loc=tuple(loc0), rot=yaw0, kneeL=0, kneeR=0, legL=(0, 0), legR=(0, 0), hipz=0.0, torso=(0, 0, 0))
    f0, f1 = F(t), F(t + dur)
    piv = {"L": loc0 + _rotz(Vector((lat, 0, 0)), yaw0), "R": loc0 + _rotz(Vector((-lat, 0, 0)), yaw0)}
    yaw_mid = yaw0 + dy / 2
    for f in range(f0, f1 + 1):
        u = (f - f0) / max(1, f1 - f0)
        fase = 0 if u < 0.5 else 1
        w = u * 2 - fase                              # 0..1 dentro de cada pasito
        ya = yaw0 if fase == 0 else yaw_mid
        y = ya + (dy / 2) * _smooth(w)
        apoyo = orden[fase]
        off = Vector((lat if apoyo == "L" else -lat, 0, 0))
        root = piv[apoyo] - _rotz(off, y)
        alza = "R" if apoyo == "L" else "L"
        th, kn = _pie_arriba(0.0, L, 0.06 * L * math.sin(math.pi * w), A, l1, L)
        k = {"knee" + alza: math.degrees(kn), "knee" + apoyo: 0, "leg" + alza: (math.degrees(th), 0), "leg" + apoyo: (0, 0)}
        ch.pose(f / FPS, interp="LINEAR", loc=tuple(root), rot=y)
        ch.pose(f / FPS, **k)
        if fase == 0 and f < f1:
            # donde se posa el pie que se levanto: su nueva posicion tras la primera mitad
            otro = orden[1]
            offo = Vector((lat if otro == "L" else -lat, 0, 0))
            piv[otro] = (piv[apoyo] - _rotz(off, yaw_mid)) + _rotz(offo, yaw_mid)
    return t + dur


def sentadilla(ch, ta, tb, d0, d1, base, fw, extra=None):
    """Pasa de una sentadilla de profundidad d0 a d1 (m) entre ta y tb con claves por cuadro, moviendo la raiz
    hacia atras lo justo para que los pies no se muevan."""
    f0, f1 = F(ta), F(tb)
    for f in range(f0, f1 + 1):
        u = _smooth((f - f0) / max(1, f1 - f0))
        ag, atras = agachar(ch, d0 + (d1 - d0) * u)
        ch.pose(f / FPS, interp="LINEAR", loc=tuple(Vector(base) - fw * atras))
        ch.pose(f / FPS, **ag)
    if extra:
        ch.pose(tb, **extra)
