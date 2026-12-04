"""Constructor de NIÑOS a partir de una ficha (repertorio/personajes.json, clave "nino").

Mismo cuerpo de bloques del kit (piernas con rodilla, brazos con codo, cara de 2 capas con expresiones), pero en
proporcion infantil: mas bajitos y con la cabeza un poco mas grande. Todo sale de datos:

  "nino": {
    "cara": "tyler" | "harry" | "anime_azul" | "anime_verde" | "anime_ambar" | "anime_cafe" | "anime_violeta" | "luna",
    "piel": "#f1c9a5",
    "pelo": "despeinado" | "fleco" | "rizado" | "coletas" | "cola" | "largo" | "chongo" | "dos_chongos" | "rapado",
    "pelo_color": "#5a3520",
    "arriba": "camiseta" | "rayas" | "sudadera" | "sueter" | "vestido" | "overol",
    "color1": "#...",  "color2": "#...",          # prenda principal y detalle (rayas, cuello, playera bajo el overol)
    "abajo": "pantalon" | "shorts" | "falda",  "color_abajo": "#...",
    "zapatos": "#...",
    "estampado": "estrella" | "corazon" | "rayo" | "flor" | "ninguno",
    "accesorios": ["gafas:#303030", "gorra:#d33", "mono:#ff6fa8", "diadema:#ffd23a", "mochila"]
  }
"""
import math
import bmesh
from mathutils import Vector
from rbx import chars, cast
from rbx.core import box, cyl, sphere, poly_extrude, D
from rbx.cast import Hair, HT, HF, _cube_head, _hair_mat, _glasses, _finish

CABEZA = 1.1          # cabeza un poco mas grande que la de los adolescentes del kit (mas tierno)


def _m(ch, nm, hx, rough=0.6, **kw):
    return cast._m(f"{ch.name}_{nm}", hx, rough, **kw)


def _B(ch, nm, size, loc, M, bev=0.05, rot=(0, 0, 0)):
    return box(f"{ch.name}_{nm}", size, loc, M, bev, parent=ch.hip, coll=ch.coll, rot=rot)


def _H(ch, nm, size, loc, M, bev=0.05, rot=(0, 0, 0)):
    return box(f"{ch.name}_{nm}", size, loc, M, bev, parent=ch.head, coll=ch.coll, rot=rot)


def _leg(ch, nm, size, loc, M, bev=0.05):
    for leg in ("legL", "legR"):
        box(f"{ch.name}_{nm}_{leg}", size, loc, M, bev, parent=ch.piv(leg), coll=ch.coll)


# ------------------------------------------------------------------ pelo
def _fleco(Hh, ancho=0.44, z_fin=0.36, n=5, r=0.21):
    for k in range(n):
        x = -ancho + 2 * ancho * k / (n - 1)
        Hh.clump([(x * 0.85, -0.15, 0.72), (x, -0.63, 0.62), (x * 1.02, -0.66, z_fin + abs(x) * 0.08)], r,
                 flat=0.35, bulge=0.12, power=1.1, tip=0.06)


def pelo(ch, estilo, color, lazo="#ff6fa8"):
    Hh = Hair()
    extras = []
    if estilo == "rapado":
        Hh.shell((0, 0.04, 0.16), (0.66, 0.645, 0.48), front_z=0.46, side_z=0.08, back_z=-0.3)
    elif estilo == "despeinado":
        Hh.shell((0, 0.03, 0.14), (0.675, 0.655, 0.52), front_z=0.4, side_z=0.0, back_z=-0.32)
        for k, x in enumerate((-0.42, -0.2, 0.02, 0.24, 0.44)):           # mechones hacia adelante, desordenados
            Hh.clump([(x * 0.7, -0.15, 0.7), (x + 0.04 * (-1) ** k, -0.62, 0.66), (x * 1.08 + 0.06 * (-1) ** k, -0.7,
                      0.42 + 0.06 * (k % 2))], 0.2, flat=0.4, power=1.0, tip=0.05)
        for yaw, ln in ((-40, 0.42), (35, 0.4), (-120, 0.36), (120, 0.38), (180, 0.4), (0, 0.34)):
            ya = math.radians(yaw)
            d = Vector((math.sin(ya) * 0.75, -math.cos(ya) * 0.75 + 0.1, 0.7)).normalized()
            root = Vector((math.sin(ya) * 0.28, -math.cos(ya) * 0.28 + 0.05, 0.62))
            Hh.clump([tuple(root), tuple(root + d * ln * 0.6), tuple(root + d * ln)], 0.26, flat=0.4, power=1.0,
                     tip=0.04, up=(math.sin(ya), -math.cos(ya), 0.8))
    elif estilo == "fleco":                                                 # corte de hongo
        Hh.shell((0, 0.04, 0.12), (0.7, 0.68, 0.56), front_z=0.34, side_z=-0.12, back_z=-0.36)
        _fleco(Hh, 0.46, 0.3, 6, 0.2)
        for sx in (-1, 1):
            Hh.clump([(sx * 0.45, -0.2, 0.6), (sx * 0.74, -0.2, 0.2), (sx * 0.76, -0.1, -0.12)], 0.26, flat=0.45,
                     power=0.8, tip=0.08, up=(sx, 0, 0.2))
    elif estilo == "rizado":
        Hh.shell((0, 0.05, 0.16), (0.7, 0.69, 0.56), front_z=0.4, side_z=-0.05, back_z=-0.35)
        rizos = [(x, y, z) for z, n, rad in ((0.78, 5, 0.42), (0.6, 8, 0.66), (0.3, 9, 0.74), (0.0, 7, 0.76))
                 for x, y in ((math.sin(a) * rad, math.cos(a) * rad * 0.95 + 0.06)
                              for a in (2 * math.pi * (i + 0.5 * (z > 0.5)) / n for i in range(n)))]
        for i, (x, y, z) in enumerate(rizos):
            if y < -0.45 and z < 0.5:                                       # despeja la cara
                continue
            r = 0.2 + 0.04 * ((i * 7) % 3)
            Hh.ball((x, y, z), (r, r, r * 0.92), 14)
        Hh.ball((0, 0.05, 0.86), (0.36, 0.36, 0.2), 16)
    elif estilo in ("coletas", "cola", "largo", "dos_chongos", "chongo"):
        Hh.shell((0, 0.04, 0.12), (0.69, 0.67, 0.56), front_z=0.38, side_z=-0.05, back_z=-0.36)
        _fleco(Hh, 0.42, 0.4 if estilo != "largo" else 0.34, 5, 0.2)
        if estilo == "coletas":
            for sx in (-1, 1):
                Hh.clump([(sx * 0.62, 0.12, 0.3), (sx * 0.98, 0.25, 0.0), (sx * 1.02, 0.3, -0.45), (sx * 0.92, 0.32, -0.78)],
                         0.25, flat=0.85, bulge=0.25, power=0.8, tip=0.08, up=(sx, 0, 0.3))
                extras.append(("lazo", (sx * 0.74, 0.14, 0.28)))
        elif estilo == "cola":
            Hh.clump([(0, 0.45, 0.62), (0, 0.9, 0.42), (0, 1.0, -0.1), (0, 0.92, -0.62)], 0.27, flat=0.8, bulge=0.2,
                     power=0.8, tip=0.08, up=(0, 1, 0.2))
            extras.append(("lazo", (0, 0.66, 0.6)))
        elif estilo == "largo":
            for sx in (-1, 1):
                Hh.clump([(sx * 0.5, -0.22, 0.64), (sx * 0.8, -0.4, 0.1), (sx * 0.74, -0.5, -0.5), (sx * 0.78, -0.48, -0.86)],
                         0.3, flat=0.42, bulge=0.12, power=0.75, tip=0.07, up=(sx * 0.35, -1, 0.2))
                Hh.ball((sx * 0.66, -0.05, 0.0), (0.14, 0.42, 0.5), 16)
            for x in (-0.4, 0.0, 0.4):
                Hh.clump([(x * 0.9, 0.45, 0.5), (x * 1.05, 0.72, -0.2), (x * 1.08, 0.78, -0.88)], 0.4, flat=0.36,
                         bulge=0.08, power=0.5, tip=0.07, up=(0, 1, 0))
        elif estilo == "dos_chongos":
            for sx in (-1, 1):
                Hh.ball((sx * 0.46, 0.12, 0.8), (0.3, 0.3, 0.28), 18)
                extras.append(("lazo", (sx * 0.4, 0.1, 0.58)))
        else:                                                               # chongo alto (afro puff)
            Hh.ball((0, 0.12, 0.98), (0.5, 0.48, 0.42), 20)
            for i in range(9):
                a = 2 * math.pi * i / 9
                Hh.ball((math.sin(a) * 0.4, 0.12 + math.cos(a) * 0.38, 1.0 + 0.08 * (i % 2)), (0.18, 0.18, 0.18), 12)
            extras.append(("banda", (0, 0.12, 0.66)))
    else:
        raise ValueError(f"peinado desconocido: {estilo}")
    ch.hair = Hh.build(ch, "hair", _hair_mat(ch.name, color, shine=0.16, band=(0.45, 0.72)), ch.head)
    Ml = _m(ch, "lazo", lazo, 0.45, coat=0.2)
    for kind, p in extras:
        if kind == "lazo":
            sphere(f"{ch.name}_ln{p[0]:.2f}", 0.09, p, Ml, parent=ch.head, coll=ch.coll, seg=12)
            for s in (-1, 1):
                sphere(f"{ch.name}_la{p[0]:.2f}{s}", 0.13, (p[0] + s * 0.06 * (1 if p[0] >= 0 else -1), p[1] + s * 0.12,
                       p[2] + 0.06), Ml, (0.55, 1.0, 0.7), parent=ch.head, coll=ch.coll, seg=12)
        else:
            cyl(f"{ch.name}_banda", 0.36, 0.1, p, Ml, 24, parent=ch.head, coll=ch.coll)


# ------------------------------------------------------------------ accesorios y estampados
def _estampado(ch, kind, color):
    if kind in (None, "", "ninguno"):
        return
    M = _m(ch, "estampa", color, 0.5)
    p = (0, -0.53, 1.2)
    if kind == "estrella":
        pts = [(math.sin(math.radians(i * 36)) * (0.34 if i % 2 == 0 else 0.15),
                math.cos(math.radians(i * 36)) * (0.34 if i % 2 == 0 else 0.15)) for i in range(10)]
    elif kind == "corazon":
        pts = [(16 * math.sin(t) ** 3 * 0.019, (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t)
                - math.cos(4 * t)) * 0.019) for t in (i / 24 * 2 * math.pi for i in range(24))]
    elif kind == "rayo":
        pts = [(x * 0.55, y * 0.55) for x, y in chars.BOLT]
    elif kind == "flor":
        for i in range(5):
            a = math.radians(i * 72)
            cyl(f"{ch.name}_pet{i}", 0.13, 0.04, (math.sin(a) * 0.18, -0.53, 1.2 + math.cos(a) * 0.18), M, 16,
                rot=(90, 0, 0), parent=ch.hip, coll=ch.coll)
        cyl(f"{ch.name}_fc", 0.1, 0.05, (0, -0.54, 1.2), _m(ch, "flor_c", "#ffd23a", 0.5), 16, rot=(90, 0, 0),
            parent=ch.hip, coll=ch.coll)
        return
    else:
        return
    poly_extrude(f"{ch.name}_estampa", pts, 0.04, p, M, rot=(90, 0, 0), parent=ch.hip, coll=ch.coll, bev=0.01)


def _accesorio(ch, spec):
    nombre, _, color = spec.partition(":")
    color = color or "#d33a3a"
    if nombre == "gafas":
        _glasses(ch, "gl", _m(ch, "gafas", color, 0.3, coat=0.5), "round", lens_z=0.04)
    elif nombre == "gorra":
        M = _m(ch, "gorra", color, 0.55)
        sphere(f"{ch.name}_gorra", 0.74, (0, 0.06, 0.42), M, (1.02, 1.03, 0.62), parent=ch.head, coll=ch.coll, seg=32)
        sphere(f"{ch.name}_visera", 0.56, (0, -0.62, 0.48), M, (1.0, 0.66, 0.1), parent=ch.head, coll=ch.coll, seg=24)
        sphere(f"{ch.name}_boton", 0.08, (0, 0.06, 0.88), _m(ch, "gorra_b", "#ffffff", 0.5), parent=ch.head,
               coll=ch.coll, seg=10)
    elif nombre == "mono":
        M = _m(ch, "mono", color, 0.45, coat=0.2)
        p = (0.44, -0.2, 0.86)
        sphere(f"{ch.name}_mono_n", 0.1, p, M, parent=ch.head, coll=ch.coll, seg=12)
        for s in (-1, 1):
            sphere(f"{ch.name}_mono{s}", 0.17, (p[0] + s * 0.2, p[1], p[2] + 0.04), M, (1.0, 0.45, 0.72),
                   parent=ch.head, coll=ch.coll, seg=14)
    elif nombre == "diadema":
        rx, rz, cz = 0.72, 0.6, 0.12
        b = Hair()
        b.clump([(-rx, -0.14, cz), (-rx, -0.14, cz + rz * 4 / 3), (rx, -0.14, cz + rz * 4 / 3), (rx, -0.14, cz)], 0.075,
                flat=0.5, bulge=0.0, power=0.01, tip=0.06, up=(0, 0, 1))
        b.build(ch, "diadema", _m(ch, "diadema", color, 0.45, coat=0.2), ch.head, voxel=0.012, smooth=(0.5, 2))
    elif nombre == "mochila":
        M = _m(ch, "mochila", color if color != "#d33a3a" else "#ff8a3c", 0.55)
        _B(ch, "mochila", (1.5, 0.6, 1.5), (0, 0.85, 1.05), M, 0.14)
        _B(ch, "mochila_p", (1.1, 0.22, 0.7), (0, 1.2, 0.75), M, 0.1)
        for sx in (-1, 1):
            _B(ch, f"tirante{sx}", (0.2, 0.07, 1.8), (sx * 0.55, -0.53, 1.05), _m(ch, "tirante", "#5a3a2a", 0.6), 0.03)


# ------------------------------------------------------------------ cuerpo
def nino(spec, t0, t1, expr="happy", name="Nino", loc=(0, 0, 0), rot=0, scale=0.8, rim=True, live=True, **_):
    s = dict(spec)
    piel = s.get("piel", "#f1c9a5")
    arriba, abajo = s.get("arriba", "camiseta"), s.get("abajo", "pantalon")
    c1, c2 = s.get("color1", "#3f8fe0"), s.get("color2", "#ffffff")
    cab = s.get("color_abajo", "#3a4a7a")
    piernas_piel = abajo in ("shorts", "falda") or arriba == "vestido"
    if arriba == "overol" and abajo == "pantalon":
        cab = c1
    shirt = c2 if arriba == "overol" else c1
    mangas = "long" if arriba in ("sudadera", "sueter") else "short"
    ch = chars.Char(name, skin=piel, shirt=shirt, pants=piel if piernas_piel else cab, hair="none",
                    face="v3_" + s.get("cara", "tyler"), sleeves=mangas, scale=scale)
    _cube_head(ch)
    ch.hair = ch.hair_long = None
    lazo = next((a.partition(":")[2] for a in s.get("accesorios", []) if a.startswith("lazo:")), c1)
    if s.get("pelo", "despeinado") != "ninguno":
        pelo(ch, s.get("pelo", "despeinado"), s.get("pelo_color", "#4a2c1a"), lazo)
    # --- arriba
    if arriba == "rayas":
        for k, z in enumerate((0.3, 0.78, 1.26, 1.74)):
            _B(ch, f"raya{k}", (2.03, 1.03, 0.2), (0, 0, z), _m(ch, "raya", c2, 0.7), 0.02)
        for arm in ("armL", "armR"):
            box(f"{ch.name}_rayam_{arm}", (1.03, 1.03, 0.16), (0, 0, -0.2), _m(ch, "raya", c2, 0.7), 0.02,
                parent=ch.piv(arm), coll=ch.coll)
    elif arriba == "sudadera":
        Mc = _m(ch, "sud", c1, 0.75)
        _B(ch, "capucha", (1.6, 0.5, 0.42), (0, 0.44, 2.02), Mc, 0.18)
        _B(ch, "bolsa", (1.3, 0.07, 0.55), (0, -0.53, 0.45), _m(ch, "sud2", c2, 0.75), 0.05)
        _B(ch, "hem", (2.06, 1.1, 0.16), (0, 0, 0.08), _m(ch, "sud2", c2, 0.75), 0.05)
        for sx in (-1, 1):
            cyl(f"{ch.name}_cord{sx}", 0.035, 0.5, (sx * 0.16, -0.56, 1.72), _m(ch, "cord", "#f2f0ea", 0.6), 10,
                parent=ch.hip, coll=ch.coll)
    elif arriba == "sueter":
        for sx in (-1, 1):
            poly_extrude(f"{ch.name}_cuello{sx}", [(0, 0), (sx * 0.4, 0.03), (sx * 0.14, -0.3)], 0.05, (sx * 0.02, -0.52, 1.99),
                         _m(ch, "cuello", c2, 0.6), rot=(90, 0, 0), parent=ch.hip, coll=ch.coll, bev=0.01)
        _B(ch, "hem", (2.06, 1.1, 0.18), (0, 0, 0.09), _m(ch, "rib", c2, 0.8), 0.05)
    elif arriba == "vestido":
        Mv = _m(ch, "vestido", c1, 0.65)
        _B(ch, "falda_v", (2.3, 1.22, 0.95), (0, 0, -0.36), Mv, 0.12)
        _B(ch, "cinta", (2.05, 1.06, 0.18), (0, 0, 0.12), _m(ch, "cinta", c2, 0.5), 0.04)
        _B(ch, "cuello_v", (1.0, 0.06, 0.18), (0, -0.52, 1.9), _m(ch, "cinta", c2, 0.5), 0.04)
    elif arriba == "overol":
        Mo = _m(ch, "overol", c1, 0.75)
        _B(ch, "peto", (1.3, 0.07, 1.0), (0, -0.52, 0.85), Mo, 0.05)
        _B(ch, "cintura", (2.05, 1.06, 0.38), (0, 0, 0.17), Mo, 0.05)
        _B(ch, "bolsillo", (0.55, 0.05, 0.38), (0, -0.565, 0.95), _m(ch, "overol2", c1, 0.9), 0.04)
        for sx in (-1, 1):
            _B(ch, f"tira{sx}", (0.22, 1.08, 0.12), (sx * 0.5, 0, 1.96), Mo, 0.03)
            _B(ch, f"tiraf{sx}", (0.22, 0.06, 0.62), (sx * 0.5, -0.53, 1.62), Mo, 0.03)
            cyl(f"{ch.name}_btn{sx}", 0.07, 0.05, (sx * 0.5, -0.57, 1.36), _m(ch, "boton", "#ffd23a", 0.3), 14,
                rot=(90, 0, 0), parent=ch.hip, coll=ch.coll)
    _estampado(ch, s.get("estampado"), s.get("color_estampa", c2))
    # --- abajo
    if abajo == "shorts":
        _leg(ch, "short", (1.05, 1.1, 0.78), (0, 0, -0.38), _m(ch, "short", cab, 0.75), 0.06)
    elif abajo == "falda" and arriba != "vestido":
        _B(ch, "falda", (2.26, 1.2, 0.9), (0, 0, -0.33), _m(ch, "falda", cab, 0.65), 0.1)
    if piernas_piel:
        _leg(ch, "calceta", (1.04, 1.1, 0.36), (0, 0, -1.55), _m(ch, "calceta", s.get("calcetas", "#ffffff"), 0.8), 0.04)
    cast._shoes(ch, f"{ch.name}_zap", s.get("zapatos", "#2a2a30"), s.get("suela", "#f4f1ea"), 0.34)
    for a in s.get("accesorios", []):
        if not a.startswith("lazo:"):
            _accesorio(ch, a)
    ch.prop = None
    _finish(ch, t0, t1, expr, loc, rot, rim, live, c1)
    ch.neck.scale = (CABEZA,) * 3
    return ch
