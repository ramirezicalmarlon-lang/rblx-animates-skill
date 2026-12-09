"""MASCOTAS para videos infantiles: perro, gato, conejo, pato y tortuga (estilo bloques, como los ninos).

Cada animal tiene un esqueleto propio y animaciones con la misma idea que andar.py (nada patina):
  - patas de 2 tramos con rodilla; la pata apoyada se calcula por IK para que su almohadilla quede clavada;
    marcha al trote (patas en diagonal), el conejo avanza a saltos y el pato contonea sobre 2 patas;
  - cabeza con mandibula (habla y hace su sonido), parpados (parpadeo y expresiones), orejas y cola vivas;
  - expresiones: feliz, sorpresa, triste, enojado, duda... (parpados, pupilas, orejas, cola y cabeza).
Ficha (repertorio/personajes.json, clave "animal"):
  {"especie": "perro", "color": "#c98a4a", "color2": "#f4e6d0", "altura_cara": 2.1, "sonido": "perro_ladrido"}
"""
import math, random
from mathutils import Vector, Euler, Matrix
from rbx.core import box, cyl, sphere, poly_extrude, empty, collection, mat, hexc, F, FPS, noise, set_interp, fcurves
import andar

R = math.radians


def _m(nm, hx, rough=0.6, **kw):
    return mat("ani_" + nm, hexc(hx), rough, **kw)


# ------------------------------------------------------------------ especies
# medidas en unidades del kit (un nino de 7 anos mide ~4,5). piernas: (x, y) de la cadera respecto al cuerpo,
# largo muslo/espinilla, radio. delante = -Y (como los personajes).
ESPECIES = {
    "perro": dict(cuerpo=(1.25, 2.1, 1.05), alto=1.05, cabeza=(1.15, 1.0, 1.0), hocico=(0.62, 0.5, 0.42),
                  patas=[(-0.42, -0.72, "D"), (0.42, -0.72, "D"), (-0.42, 0.72, "T"), (0.42, 0.72, "T")],
                  pierna=(0.52, 0.5, 0.2), orejas="caidas", cola="arriba", paso=0.55, color="#c98a4a",
                  color2="#f4e6d0", nariz="#1a1414", altura_cara=2.55),
    "gato": dict(cuerpo=(1.05, 1.95, 0.9), alto=1.0, cabeza=(1.05, 0.9, 0.92), hocico=(0.42, 0.28, 0.26),
                 patas=[(-0.34, -0.68, "D"), (0.34, -0.68, "D"), (-0.34, 0.68, "T"), (0.34, 0.68, "T")],
                 pierna=(0.5, 0.48, 0.16), orejas="punta", cola="larga", paso=0.55, color="#f0a040",
                 color2="#fff2dc", nariz="#ff8fa3", altura_cara=2.4, bigotes=True),
    "conejo": dict(cuerpo=(1.15, 1.35, 1.1), alto=0.75, cabeza=(1.0, 0.9, 0.95), hocico=(0.4, 0.22, 0.26),
                   patas=[(-0.3, -0.45, "D"), (0.3, -0.45, "D"), (-0.42, 0.42, "T"), (0.42, 0.42, "T")],
                   pierna=(0.38, 0.38, 0.17), orejas="largas", cola="pompon", paso=0.5, color="#f4f1ec",
                   color2="#ffc4d0", nariz="#ff7f9a", altura_cara=2.25, salta=True),
    "pato": dict(cuerpo=(1.15, 1.35, 1.05), alto=0.85, cabeza=(0.9, 0.85, 0.85), hocico=(0.5, 0.42, 0.16),
                 patas=[(-0.32, 0.05, "B"), (0.32, 0.05, "B")], pierna=(0.45, 0.42, 0.1), orejas=None,
                 cola="plumas", paso=0.42, color="#ffd23a", color2="#ff9a1f", nariz="#ff9a1f", altura_cara=2.6,
                 pico=True, alas=True),
    "tortuga": dict(cuerpo=(1.3, 1.7, 0.6), alto=0.55, cabeza=(0.72, 0.72, 0.68), hocico=(0.3, 0.2, 0.2),
                    patas=[(-0.55, -0.6, "D"), (0.55, -0.6, "D"), (-0.55, 0.6, "T"), (0.55, 0.6, "T")],
                    pierna=(0.3, 0.3, 0.2), orejas=None, cola="corta", paso=0.32, color="#7ccf5a", color2="#3f8a3a",
                    nariz="#2a4a22", altura_cara=1.5, caparazon=True, lenta=True),
}


PAD = 1.0625     # del tobillo al suelo, en radios de pata (rp)


class Animal:
    """Rig del animal. root (suelo) -> cuerpo (altura, cabeceo, balanceo) -> cuello -> cabeza -> mandibula;
    patas: cadera -> rodilla -> almohadilla."""
    es_animal = True

    def __init__(self, name, sp, c1, c2, nariz, scale=1.0, loc=(0, 0, 0), rot=0):
        self.name, self.sp = name, sp
        self.coll = collection("AN_" + name)
        n = name
        self.root = empty(n + "_root", loc, None, self.coll)
        self.root.scale = (scale,) * 3
        self.root.rotation_euler[2] = R(rot)
        cx, cy, cz = sp["cuerpo"]
        L1, L2, rp = sp["pierna"]
        self.L1, self.L2, self.rp = L1, L2, rp
        self.Lp = L1 + L2 + rp                                       # cadera -> suelo con la pata recta
        self.z0 = self.Lp + cz * 0.35                                # altura del centro del cuerpo en reposo
        self.body = empty(n + "_cuerpo", (0, 0, self.z0), self.root, self.coll)
        M1, M2 = _m(n + "_1", c1, 0.7), _m(n + "_2", c2, 0.7)
        Mn = _m(n + "_nariz", nariz, 0.35, coat=0.3)
        self.M1, self.M2 = M1, M2
        # --- cuerpo
        if sp.get("caparazon"):
            sphere(n + "_vientre", 1.0, (0, 0, -0.05), _m(n + "_vientre", "#e9e1a6", 0.7), (cx * 0.5, cy * 0.5, cz * 0.45),
                   parent=self.body, coll=self.coll, seg=24)
            sphere(n + "_capa", 1.0, (0, 0, cz * 0.25), M2, (cx * 0.62, cy * 0.6, cz * 1.05), parent=self.body,
                   coll=self.coll, seg=32)
            for i, (px, py) in enumerate(((0, 0), (-0.38, -0.42), (0.38, -0.42), (-0.38, 0.42), (0.38, 0.42),
                                          (0, -0.75), (0, 0.75))):
                sphere(f"{n}_placa{i}", 0.24, (px, py, cz * 0.25 + 0.55 - 0.18 * (abs(px) + abs(py))),
                       _m(n + "_placa", "#2f6e2c", 0.65), (1, 1, 0.35), parent=self.body, coll=self.coll, seg=16)
        elif sp is ESPECIES["pato"] or sp.get("pico"):
            sphere(n + "_torso", 1.0, (0, 0, 0), M1, (cx * 0.55, cy * 0.55, cz * 0.55), parent=self.body,
                   coll=self.coll, seg=28)
        else:
            box(n + "_torso", (cx, cy, cz), (0, 0, 0), M1, min(cx, cz) * 0.42, parent=self.body, coll=self.coll)
            box(n + "_panza", (cx * 0.8, cy * 0.75, 0.1), (0, -0.02, -cz * 0.47), M2, 0.05, parent=self.body,
                coll=self.coll)
        # --- cuello y cabeza (delante y arriba)
        hx, hy, hz = sp["cabeza"]
        ny = -cy * 0.5 + (0.05 if sp.get("pico") else 0.1)
        nz = cz * 0.25 if not sp.get("pico") else cz * 0.35
        self.neck = empty(n + "_cuello", (0, ny, nz), self.body, self.coll)
        hpos = (0, -hy * 0.25, hz * 0.55) if not sp.get("caparazon") else (0, -hy * 0.6, 0.05)
        self.head = empty(n + "_cabeza", hpos, self.neck, self.coll)
        if sp.get("pico"):
            sphere(n + "_craneo", 1.0, (0, 0, 0), M1, (hx * 0.55, hy * 0.55, hz * 0.55), parent=self.head,
                   coll=self.coll, seg=28)
        elif sp.get("caparazon"):
            sphere(n + "_craneo", 1.0, (0, 0, 0), M1, (hx * 0.55, hy * 0.6, hz * 0.55), parent=self.head,
                   coll=self.coll, seg=24)
            cyl(n + "_cuellom", 0.24, 0.7, (0, 0.38, -0.05), M1, 16, rot=(90, 0, 0), parent=self.head, coll=self.coll)
        else:
            box(n + "_craneo", (hx, hy, hz), (0, 0, 0), M1, min(hx, hz) * 0.4, parent=self.head, coll=self.coll)
        fy = -hy * 0.5                                               # frente de la cara
        sx_, sy_, sz_ = sp["hocico"]
        mz = -hz * 0.2
        if sp.get("pico"):
            box(n + "_pico", (sx_, sy_, sz_ * 0.6), (0, fy - sy_ * 0.35, mz + 0.06), Mn, 0.06, parent=self.head,
                coll=self.coll)
        else:
            box(n + "_hocico", (sx_, sy_, sz_), (0, fy - sy_ * 0.3, mz + sz_ * 0.15), M2 if not sp.get("caparazon") else M1,
                min(sx_, sz_) * 0.4, parent=self.head, coll=self.coll)
            sphere(n + "_nariz", 0.09 + sx_ * 0.08, (0, fy - sy_ * 0.78, mz + sz_ * 0.45), Mn, (1.2, 0.8, 0.85),
                   parent=self.head, coll=self.coll, seg=14)
        # boca: interior oscuro + mandibula que abre
        box(n + "_bocain", (sx_ * 0.8, sy_ * 0.6, 0.12), (0, fy - sy_ * 0.25, mz - sz_ * 0.3), _m("boca", "#5a1a22", 0.5),
            0.04, parent=self.head, coll=self.coll)
        self.jaw = empty(n + "_mandibula", (0, fy + 0.1, mz - sz_ * 0.3), self.head, self.coll)
        if sp.get("pico"):
            box(n + "_picob", (sx_ * 0.92, sy_ * 0.9, sz_ * 0.45), (0, -sy_ * 0.42, -0.04), Mn, 0.05, parent=self.jaw,
                coll=self.coll)
        else:
            box(n + "_quijada", (sx_ * 0.85, sy_ * 0.85, 0.14), (0, -sy_ * 0.45, -0.05), M2 if not sp.get("caparazon") else M1,
                0.06, parent=self.jaw, coll=self.coll)
            box(n + "_lengua", (sx_ * 0.5, sy_ * 0.5, 0.05), (0, -sy_ * 0.45, 0.04), _m("lengua", "#ff6f86", 0.4),
                0.02, parent=self.jaw, coll=self.coll)
        # ojos grandes con brillo + parpados del color del pelaje
        er = 0.15 + hx * 0.04
        self.lids, self.pupils = [], []
        for s in (-1, 1):
            ex, ez = s * hx * 0.27, hz * 0.16
            ey = fy - 0.02 if not sp.get("pico") else fy * 0.92
            sphere(f"{n}_ojo{s}", er, (ex, ey, ez), _m("ojo", "#ffffff", 0.2, coat=0.6), parent=self.head,
                   coll=self.coll, seg=18)
            p = sphere(f"{n}_pupila{s}", er * 0.62, (ex, ey - er * 0.8, ez), _m("pupila", "#151218", 0.15, coat=0.8),
                       (1, 0.4, 1.1), parent=self.head, coll=self.coll, seg=16)
            sphere(f"{n}_brillo{s}", er * 0.2, (ex + er * 0.22, ey - er * 1.08, ez + er * 0.3), _m("brillo", "#ffffff", 0.1),
                   parent=self.head, coll=self.coll, seg=10)
            lid = sphere(f"{n}_parpado{s}", er * 1.1, (ex, ey, ez + er * 0.98), M1, (1, 1, 0.08), parent=self.head,
                         coll=self.coll, seg=18)
            self.lids.append((lid, ez, er)); self.pupils.append(p)
        # cejas: gesto de enojo / tristeza
        self.brows = []
        for s in (-1, 1):
            b = box(f"{n}_ceja{s}", (er * 1.2, 0.04, 0.045), (s * hx * 0.27, fy - 0.06, hz * 0.16 + er * 1.6),
                    _m("ceja", "#3a2618", 0.6), 0.02, parent=self.head, coll=self.coll)
            self.brows.append((b, s))
        # mejillas rosadas
        for s in (-1, 1):
            sphere(f"{n}_mejilla{s}", 0.1, (s * hx * 0.38, fy - 0.01, -hz * 0.05), _m("mejilla", "#ff9fb2", 0.6),
                   (1.3, 0.3, 0.8), parent=self.head, coll=self.coll, seg=12)
        # --- orejas
        self.ears = []
        kind = sp.get("orejas")
        for s in (-1, 1):
            if kind is None:
                break
            if kind == "caidas":
                piv = empty(f"{n}_orejap{s}", (s * hx * 0.5, 0.05, hz * 0.38), self.head, self.coll)
                oscuro = "#%02x%02x%02x" % tuple(int(int(c1[k:k + 2], 16) * 0.62) for k in (1, 3, 5))
                sphere(f"{n}_oreja{s}", 1.0, (s * 0.05, 0.0, -0.36), _m(n + "_oreja", oscuro, 0.7), (0.17, 0.3, 0.46),
                       parent=piv, coll=self.coll, seg=18, rot=(0, s * 12, 0))
                self.ears.append((piv, s, (R(0), R(-4 * s))))
            elif kind == "punta":
                piv = empty(f"{n}_orejap{s}", (s * hx * 0.3, 0.05, hz * 0.45), self.head, self.coll)
                poly_extrude(f"{n}_oreja{s}", [(-0.2, 0), (0.2, 0), (0.02, 0.42)], 0.12, (0, 0, 0), M1, rot=(90, 0, 0),
                             parent=piv, coll=self.coll, bev=0.03)
                poly_extrude(f"{n}_orejai{s}", [(-0.11, 0.03), (0.11, 0.03), (0.01, 0.28)], 0.04, (0, -0.07, 0),
                             _m("oreja_in", "#ffb3c2", 0.6), rot=(90, 0, 0), parent=piv, coll=self.coll)
                self.ears.append((piv, s, (R(0), R(0))))
            else:                                                     # largas (conejo)
                piv = empty(f"{n}_orejap{s}", (s * hx * 0.22, 0.05, hz * 0.45), self.head, self.coll)
                box(f"{n}_oreja{s}", (0.24, 0.12, 1.05), (0, 0, 0.5), M1, 0.1, parent=piv, coll=self.coll)
                box(f"{n}_orejai{s}", (0.13, 0.04, 0.82), (0, -0.065, 0.5), _m("oreja_in", "#ffb3c2", 0.6), 0.04,
                    parent=piv, coll=self.coll)
                self.ears.append((piv, s, (R(0), R(8 * s))))
        # --- cola
        self.tail = empty(n + "_colap", (0, cy * 0.5 - 0.05, cz * 0.2), self.body, self.coll)
        tk = sp.get("cola")
        if tk == "arriba":
            cyl(n + "_cola", 0.11, 0.75, (0, 0.18, 0.32), M1, 12, rot=(-35, 0, 0), parent=self.tail, coll=self.coll)
            sphere(n + "_colap2", 0.13, (0, 0.38, 0.62), M2, parent=self.tail, coll=self.coll, seg=12)
        elif tk == "larga":
            cyl(n + "_cola", 0.1, 0.9, (0, 0.3, 0.3), M1, 12, rot=(-50, 0, 0), parent=self.tail, coll=self.coll)
            cyl(n + "_cola2", 0.1, 0.7, (0, 0.55, 0.95), M1, 12, rot=(-5, 0, 0), parent=self.tail, coll=self.coll)
            sphere(n + "_punta", 0.11, (0, 0.56, 1.3), M2, parent=self.tail, coll=self.coll, seg=12)
        elif tk == "pompon":
            sphere(n + "_cola", 0.26, (0, 0.12, 0.05), _m("pompon", "#ffffff", 0.9), parent=self.tail, coll=self.coll, seg=16)
        elif tk == "plumas":
            for i, a in enumerate((-20, 0, 20)):
                box(f"{n}_pluma{i}", (0.14, 0.35, 0.1), (math.sin(R(a)) * 0.15, 0.15, 0.15), M1, 0.05, rot=(-30, 0, a),
                    parent=self.tail, coll=self.coll)
        else:
            cyl(n + "_cola", 0.08, 0.3, (0, 0.12, -0.05), M1, 10, rot=(-70, 0, 0), parent=self.tail, coll=self.coll)
        # --- alas (pato)
        self.wings = []
        if sp.get("alas"):
            for s in (-1, 1):
                piv = empty(f"{n}_alap{s}", (s * cx * 0.5, 0.0, cz * 0.18), self.body, self.coll)
                sphere(f"{n}_ala{s}", 1.0, (s * 0.06, 0.12, -0.22), M1, (0.12, 0.42, 0.34), parent=piv, coll=self.coll,
                       seg=16)
                self.wings.append((piv, s))
        # bigotes (gato)
        if sp.get("bigotes"):
            for s in (-1, 1):
                for k in (-1, 1):
                    box(f"{n}_bigote{s}{k}", (0.42, 0.015, 0.015), (s * 0.38, fy - 0.2, mz + 0.06 + k * 0.05),
                        _m("bigote", "#3a2a22", 0.5), 0.0, rot=(0, k * s * 8, 0), parent=self.head, coll=self.coll)
        # --- patas
        self.legs = []
        Mp = _m(n + "_pata", nariz if sp.get("pico") else c1, 0.7)
        Mal = _m(n + "_almoh", c2 if not sp.get("pico") else nariz, 0.6)
        for i, (lx, ly, kind) in enumerate(sp["patas"]):
            hip = empty(f"{n}_cadera{i}", (lx, ly, -cz * 0.35), self.body, self.coll)
            cyl(f"{n}_muslo{i}", rp * 1.12, L1 + 0.1, (0, 0, -L1 / 2 + 0.03), Mp, 14, parent=hip, coll=self.coll)
            knee = empty(f"{n}_rodilla{i}", (0, 0, -L1), hip, self.coll)
            cyl(f"{n}_canilla{i}", rp, L2 + 0.04, (0, 0, -L2 / 2), Mp, 14, parent=knee, coll=self.coll)
            ankle = empty(f"{n}_tobillo{i}", (0, 0, -L2), knee, self.coll)   # se mantiene nivelado (pie plano)
            if sp.get("pico"):                                        # pata palmeada
                poly_extrude(f"{n}_pie{i}", [(-0.2, -0.32), (0.2, -0.32), (0.06, 0.08), (-0.06, 0.08)], 0.06,
                             (0, 0, -rp * PAD), Mal, rot=(0, 0, 0), parent=ankle, coll=self.coll)
            else:
                sphere(f"{n}_almoh{i}", rp * 1.25, (0, -rp * 0.25, -rp * (PAD - 1.0625)), Mal, (1, 1.25, 0.85),
                       parent=ankle, coll=self.coll, seg=14)
            self.legs.append(dict(hip=hip, knee=knee, ankle=ankle, x=lx, y=ly, kind=kind))
        self.scale = scale
        self._eye_state = 0.08
        self._blinks = []

    # -------------------------------------------------------------- claves basicas
    def _key(self, ob, path, t, idx=None, interp="BEZIER"):
        f = F(t)
        if idx is None:
            ob.keyframe_insert(path, frame=f)
        else:
            ob.keyframe_insert(path, index=idx, frame=f)
        set_interp(ob, path, f, interp)

    def pose(self, t, interp="BEZIER", loc=None, rot=None, cuerpo_z=None, cuerpo_rot=None, cabeza=None, boca=None,
             cola=None, **_):
        if loc is not None:
            self.root.location = loc; self._key(self.root, "location", t, interp=interp)
        if rot is not None:
            self.root.rotation_euler[2] = R(rot); self._key(self.root, "rotation_euler", t, 2, interp)
        if cuerpo_z is not None:
            self.body.location[2] = self.z0 + cuerpo_z; self._key(self.body, "location", t, 2, interp)
        if cuerpo_rot is not None:                                      # (cabeceo, balanceo) en grados
            self.body.rotation_euler = (R(cuerpo_rot[0]), R(cuerpo_rot[1]), 0)
            self._key(self.body, "rotation_euler", t, interp=interp)
        if cabeza is not None:                                          # (giro, inclinacion abajo, ladeo)
            y, p, r_ = cabeza
            self.neck.rotation_euler = (R(-p), R(r_), R(y)); self._key(self.neck, "rotation_euler", t, interp=interp)
        if boca is not None:
            self.jaw.rotation_euler[0] = R(boca); self._key(self.jaw, "rotation_euler", t, 0, interp)
        if cola is not None:                                            # (lado, arriba)
            self.tail.rotation_euler = (R(-cola[1]), 0, R(cola[0])); self._key(self.tail, "rotation_euler", t, interp=interp)
        return self

    def pata(self, t, i, muslo, rodilla, interp="BEZIER", lado=0.0, cuerpo=(0.0, 0.0)):
        """muslo/rodilla en grados (adelante +); lado: giro lateral de la cadera (rad); cuerpo: (cabeceo, balanceo)
        del cuerpo en grados, para que el tobillo deje la almohadilla plana sobre el suelo."""
        lg = self.legs[i]
        lg["hip"].rotation_euler = (R(-muslo), lado, 0); self._key(lg["hip"], "rotation_euler", t, interp=interp)
        lg["knee"].rotation_euler[0] = R(rodilla); self._key(lg["knee"], "rotation_euler", t, 0, interp)
        M = (Euler((R(cuerpo[0]), R(cuerpo[1]), 0)).to_matrix() @ Euler((R(-muslo), lado, 0)).to_matrix()
             @ Matrix.Rotation(R(rodilla), 3, "X"))
        lg["ankle"].rotation_euler = M.inverted().to_euler("XYZ")
        self._key(lg["ankle"], "rotation_euler", t, interp=interp)

    def ojos(self, t, cierre, pupila=1.0):
        """cierre: 0 abierto ... 1 cerrado. pupila: tamano relativo (sorpresa > 1)."""
        for lid, ez, er in self.lids:
            c = max(0.06, cierre)
            lid.scale[2] = 0.08 + 0.95 * c
            lid.location[2] = ez + er * (0.98 - 0.98 * c)
            self._key(lid, "scale", t, 2, "BEZIER"); self._key(lid, "location", t, 2, "BEZIER")
        for p in self.pupils:
            p.scale = (pupila, 0.4, 1.1 * pupila); self._key(p, "scale", t)
        self._eye_state = cierre

    def cejas(self, t, gesto=0.0):
        """gesto: 0 normal, >0 enojo (hacia el centro y abajo), <0 tristeza (puntas interiores arriba)."""
        for b, s in self.brows:
            b.rotation_euler[1] = R(-s * 22 * gesto); self._key(b, "rotation_euler", t, 1)

    def orejas(self, t, arriba=0.0):
        """arriba: 1 alerta, 0 normal, -1 caidas (triste)."""
        for piv, s, (bx, by) in self.ears:
            k = self.sp.get("orejas")
            if k == "caidas":
                piv.rotation_euler = (R(-15 * arriba), by + R(-18 * s * arriba), 0)
            elif k == "largas":
                piv.rotation_euler = (R(25 * min(0, arriba) * -1), by + R(s * (10 - 25 * min(0, arriba))), 0)
            else:
                piv.rotation_euler = (R(-20 * min(0, arriba) * -1), R(s * (-25 * min(0, arriba))), 0)
            self._key(piv, "rotation_euler", t)

    def alas(self, t, abre=0.0):
        for piv, s in self.wings:
            piv.rotation_euler[1] = R(s * 70 * abre); self._key(piv, "rotation_euler", t, 1)


# ------------------------------------------------------------------ construir
def animal(spec, t0, t1, name="Toby", loc=(0, 0, 0), rot=0, scale=1.0, **_):
    sp = dict(ESPECIES[spec["especie"]])
    a = Animal(name, sp, spec.get("color", sp["color"]), spec.get("color2", sp["color2"]),
               spec.get("nariz", sp["nariz"]), scale=scale, loc=loc, rot=rot)
    a.spec = spec
    _reposo(a, t0 - 1.0)
    vida(a, t0, t1)
    return a


def _reposo(a, t):
    a.pose(t, loc=tuple(a.root.location), rot=math.degrees(a.root.rotation_euler[2]), cuerpo_z=0, cuerpo_rot=(0, 0),
           cabeza=(0, 0, 0), boca=0, cola=(0, 0))
    for i in range(len(a.legs)):
        a.pata(t, i, 0, 0)
    a.ojos(t, 0.03); a.cejas(t, 0); a.orejas(t, 0); a.alas(t, 0)


def vida(a, t0, t1, seed=None):
    """Respiracion, cabeza y orejas que se mueven solas, cola que se menea suave, parpadeos."""
    rnd = random.Random(seed if seed is not None else sum(map(ord, a.name)))
    noise(a.body, "location", 2, 0.005, 20)
    noise(a.neck, "rotation_euler", 2, 0.05, 28); noise(a.neck, "rotation_euler", 0, 0.03, 34)
    noise(a.tail, "rotation_euler", 2, 0.15 if a.sp.get("cola") in ("arriba", "larga") else 0.05, 9)
    for piv, s, _ in a.ears:
        noise(piv, "rotation_euler", 1, 0.06, 24 + s * 3)
    t = t0 + rnd.uniform(0.4, 1.6)
    while t < t1 - 0.3:
        a._blinks.append(t)
        t += rnd.uniform(2.0, 4.2)


def cerrar_parpadeos(a):
    """Inserta los parpadeos sin pisar la expresion vigente (se llama al final, despues de todas las acciones)."""
    for t in a._blinks:
        lid = a.lids[0][0]
        f = F(t)
        prev = lid.animation_data.action if lid.animation_data else None
        cur = None
        if prev:
            for fc in fcurves(prev):
                if fc.data_path == "scale" and fc.array_index == 2:
                    cur = fc.evaluate(f)
        c = 0.08 if cur is None else max(0.0, (cur - 0.08) / 0.95)
        if c > 0.7:
            continue
        a.ojos(t - 0.04, c); a.ojos(t + 0.03, 1.0); a.ojos(t + 0.12, c)


# ------------------------------------------------------------------ expresiones y voz
EXPR = {   # cierre de parpado, pupila, cejas, orejas, cola (meneo hz, alto), cabeza (giro, abajo, ladeo)
    "feliz": (0.04, 1.05, 0, 0.4, (3.0, 25), (0, -4, 0)),
    "emocionado": (0.0, 1.15, 0, 1.0, (5.0, 35), (0, -8, 0)),
    "risa": (0.55, 1.0, 0, 0.6, (4.5, 30), (0, -10, 6)),
    "carinoso": (0.3, 1.05, -0.3, 0.2, (2.0, 20), (0, 4, 10)),
    "orgulloso": (0.15, 1.0, 0, 0.6, (2.0, 35), (0, -12, 0)),
    "sorpresa": (0.0, 1.3, -0.4, 1.0, (0, 30), (0, -6, 0)),
    "miedo": (0.0, 1.25, -0.8, -1.0, (0, -20), (0, 10, 0)),
    "triste": (0.45, 0.95, -0.9, -1.0, (0, -25), (0, 14, 0)),
    "enojado": (0.4, 0.85, 1.0, -0.3, (0, 0), (0, 8, 0)),
    "duda": (0.2, 1.0, 0.3, 0.2, (0, 5), (0, 0, 16)),
    "picaro": (0.4, 0.9, 0.5, 0.3, (1.5, 15), (0, 0, -10)),
    "neutral": (0.03, 1.0, 0, 0, (0, 5), (0, 0, 0)),
}


def expresion(a, t, emo, dur=1.2):
    c, p, ce, o, (hz, alto), cab = EXPR.get(emo, EXPR["neutral"])
    a.ojos(t, c, p); a.cejas(t, ce); a.orejas(t, o)
    a.pose(t, cabeza=cab)
    if hz > 0:
        menear(a, t, t + dur, hz, 30 if a.sp.get("cola") in ("arriba", "larga") else 18, alto)
    else:
        a.pose(t, cola=(0, alto))


def menear(a, t0, t1, hz=3.0, amp=30, alto=20):
    """Cola que se menea de lado a lado (con el cuerpo acompanando un poco)."""
    n = max(1, int((t1 - t0) * hz * 2))
    for k in range(n + 1):
        t = t0 + k / (hz * 2)
        if t > t1:
            break
        s = 1 if k % 2 == 0 else -1
        a.pose(t, cola=(s * amp * (1 if 0 < k < n else 0.4), alto))
    a.pose(t1 + 0.2, cola=(0, alto * 0.6))


def hablar(a, t0, t1, silaba=0.11):
    """Mandibula que abre y cierra por silabas, con un leve cabeceo."""
    t, k = t0, 0
    abre = 26 if not a.sp.get("pico") else 30
    while t < t1 - 0.05:
        a.pose(t, boca=abre * (0.65 + 0.35 * ((k * 7) % 3) / 2))
        a.pose(t + silaba * 0.55, boca=3)
        if k % 4 == 0:
            a.pose(t, cabeza=(0, -6, 3 * (1 if k % 8 == 0 else -1)))
        t += silaba; k += 1
    a.pose(t1, boca=0, cabeza=(0, 0, 0))


def sonido(a, t, dur=0.8):
    """Ladrido / maullido / cuac: anticipa, levanta la cabeza, boca muy abierta, rebote y cola."""
    a.pose(t - 0.12, cabeza=(0, 8, 0), boca=0, cuerpo_z=-0.04)
    a.pose(t, cabeza=(0, -18, 0), boca=34, cuerpo_z=0.06)
    a.pose(t + 0.14, boca=6)
    if dur > 0.5:
        a.pose(t + 0.26, boca=30, cabeza=(0, -14, 0))
        a.pose(t + 0.42, boca=4)
    a.pose(t + dur, cabeza=(0, 0, 0), boca=0, cuerpo_z=0)
    a.orejas(t, 1.0); a.orejas(t + dur, 0.3)
    a.ojos(t, 0.0, 1.1); a.ojos(t + dur, 0.2)
    if a.wings:
        for k in range(3):
            a.alas(t + k * 0.12, 0.8); a.alas(t + k * 0.12 + 0.06, 0.1)
    menear(a, t, t + dur, 5.0, 35, 30)


# ------------------------------------------------------------------ moverse sin patinar
def _yaw(d):
    return math.degrees(math.atan2(d.x, -d.y))


def _patas_ik(a, H, rel, sube, i, cuerpo=(0.0, 0.0), pie=None):
    """Angulos (muslo, rodilla, lado) para poner el tobillo de la pata i sobre su punto de apoyo.
    H: altura de las caderas en reposo (mundo); rel: cuanto adelante de su cadera (mundo); sube: altura del pie;
    cuerpo: (cabeceo, balanceo) del cuerpo en grados, que se compensa; pie: (x, y) del apoyo en coordenadas del
    animal (sin escala) en lugar de rel. Las traseras doblan la rodilla al reves (corvejon)."""
    sc = a.scale
    lg = a.legs[i]
    cz = a.sp["cuerpo"][2]
    Rb = Euler((R(cuerpo[0]), R(cuerpo[1]), 0)).to_matrix()
    cadera = Vector((0, 0, H / sc + cz * 0.35)) + Rb @ Vector((lg["x"], lg["y"], -cz * 0.35))
    fx, fy = pie if pie is not None else (lg["x"], lg["y"] - rel / sc)
    v = Rb.transposed() @ (Vector((fx, fy, sube / sc + a.rp * PAD)) - cadera)
    f, l, d = -v.y, v.x, -v.z
    lado = math.atan2(-l, d)
    dd = math.hypot(l, d)
    trasera = lg["kind"] == "T"
    th, kn = andar._ik(-f if trasera else f, max(0.05, dd), a.L1, a.L2)
    th, kn = math.degrees(th), math.degrees(kn)
    return ((-th, -kn) if trasera else (th, kn)) + (lado,)


def _poner_pata(a, t, i, H, rel, sube, cuerpo=(0.0, 0.0), pie=None, interp="BEZIER"):
    m, k, lado = _patas_ik(a, H, rel, sube, i, cuerpo, pie)
    a.pata(t, i, m, k, interp, lado, cuerpo)


def mover(a, t0, t1, p0, p1, girar_antes=True, energia=1.0):
    """Lleva al animal de p0 a p1 entre t0 y t1. Perro/gato/tortuga: trote (patas en diagonal); pato: contoneo;
    conejo: saltitos. Las patas apoyadas quedan clavadas."""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    D = d.length
    if D < 1e-3:
        return
    u = d / D
    yaw = _yaw(d)
    if girar_antes:
        y0 = andar._estado(a, t0)[1]
        dg = 0.3 + abs((yaw - y0 + 180) % 360 - 180) / 300
        girar(a, t0 - dg - 0.02, yaw, dg)
    else:
        a.pose(t0 - 0.02, rot=yaw)
    if a.sp.get("salta"):
        return _saltitos(a, t0, t1, p0, p1, yaw)
    T = t1 - t0
    s_of, vmax = andar._perfil(D, T, 0.3 if not a.sp.get("lenta") else 0.5)
    Lp = a.Lp * a.scale
    S = min(a.sp["paso"] * Lp * 1.6, max(0.35 * Lp, vmax / 3.2))
    S = max(S, vmax / (6.0 if len(a.legs) == 2 else 5.0))              # sin patitas a velocidad imposible
    n = max(1, round(D / S)); S = D / n
    H0 = (a.L1 + a.L2 + a.rp * PAD) * a.scale * 0.93               # caderas un poco flexionadas
    biped = len(a.legs) == 2
    offs = [0.5, 1.5] if biped else [0.5 if (lg["kind"] == "D") == (lg["x"] < 0) else 1.5 for lg in a.legs]
    clear = 0.18 * Lp
    for f in range(F(t0), F(t1) + 1):
        t = f / FPS
        s = s_of(t - t0)
        v = (s_of(t - t0 + 0.5 / FPS) - s_of(t - t0 - 0.5 / FPS)) * FPS
        amp = min(1.0, v / max(vmax, 1e-6) * 1.6)
        phi = s / S
        bob = 0.025 * Lp * abs(math.sin(math.pi * phi)) * amp
        H = H0 - bob
        roll = (6 if biped else 2) * math.sin(math.pi * phi) * amp * (1 if int(phi) % 2 == 0 else -1)
        cuerpo = (-2 * amp, roll)
        for i, off in enumerate(offs):
            c = (phi + off) % 2.0
            if c < 1.0:
                rel, sube = S * (0.5 - c), 0.0
            else:
                w = c - 1.0
                rel = -S / 2 + 2 * S * andar._smooth(w) - S * w
                sube = clear * math.sin(math.pi * w) * (0.5 + 0.5 * amp)
            _poner_pata(a, t, i, H, rel, sube, cuerpo)
        a.pose(t, interp="LINEAR", loc=tuple(p0 + u * s))
        a.pose(t, cuerpo_z=(H - (a.L1 + a.L2 + a.rp * PAD) * a.scale) / a.scale, cuerpo_rot=cuerpo,
               cabeza=(0, -3 * amp, -roll * 0.6))
        if a.wings and f % 6 == 0:
            a.alas(t, 0.25 * amp)
    a.pose(t1, rot=yaw)
    asentar(a, t1)


def asentar(a, t):
    a.pose(t + 0.18, cuerpo_z=-0.04, cuerpo_rot=(0, 0), cabeza=(0, 0, 0))
    a.pose(t + 0.4, cuerpo_z=0)
    H = (a.L1 + a.L2 + a.rp * PAD) * a.scale
    for i in range(len(a.legs)):
        _poner_pata(a, t + 0.18, i, H - 0.04 * a.scale, 0.0, 0.0)
        _poner_pata(a, t + 0.4, i, H, 0.0, 0.0)


def _saltitos(a, t0, t1, p0, p1, yaw):
    """El conejo avanza a saltos: en el suelo no se mueve; solo avanza en el aire."""
    D = (p1 - p0).length
    Lp = a.Lp * a.scale
    n = max(1, min(round((t1 - t0) / 0.48), math.ceil(D / (2.2 * Lp))))     # saltos de ~0.5 s, largo <= 2.2 patas
    dt = (t1 - t0) / n
    for k in range(n):
        ta = t0 + k * dt
        pa = p0 + (p1 - p0) * (k / n); pb = p0 + (p1 - p0) * ((k + 1) / n)
        salto(a, ta + 0.08, alto=0.5 * Lp, dur=max(0.15, dt - 0.26), p0=pa, p1=pb, ligero=True, rapido=True)
    a.pose(t1, rot=yaw)


def girar(a, t, yaw1, dur=0.35):
    """Gira en el sitio con pasitos: cada pata se queda clavada en el suelo y cambia de sitio en su turno mientras
    el cuerpo rota (sin patinar)."""
    yaw0 = andar._estado(a, t)[1]
    while yaw1 - yaw0 > 180:
        yaw1 -= 360
    while yaw1 - yaw0 < -180:
        yaw1 += 360
    if abs(yaw1 - yaw0) < 2:
        return t
    dur = max(dur, 0.3 + abs(yaw1 - yaw0) / 300)
    a.pose(t - 0.02, rot=yaw0, cabeza=(0, 0, 0))
    a.pose(t + 0.04, cabeza=(max(-35, min(35, (yaw1 - yaw0) * 0.5)), 0, 0))
    f0, f1 = F(t), F(t + dur)
    H = (a.L1 + a.L2 + a.rp * PAD) * a.scale * 0.97
    nl = len(a.legs)

    def rest(i, yaw):                         # punto de apoyo de la pata i (coordenadas del animal, giradas a yaw)
        c, s_ = math.cos(R(yaw)), math.sin(R(yaw))
        x, y = a.legs[i]["x"], a.legs[i]["y"]
        return Vector((c * x - s_ * y, s_ * x + c * y))
    for f in range(f0, f1 + 1):
        w = (f - f0) / max(1, f1 - f0)
        yw = yaw0 + (yaw1 - yaw0) * andar._smooth(w)
        a.pose(f / FPS, rot=yw, interp="LINEAR")
        for i in range(nl):
            fase = ((i % 2) * 0.5 if nl > 2 else i * 0.5)
            ww = max(0.0, min(1.0, (w - fase) * 2))
            pw = rest(i, yaw0).lerp(rest(i, yaw1), andar._smooth(ww))   # pie en el mundo (relativo a la raiz)
            c, s_ = math.cos(R(-yw)), math.sin(R(-yw))
            pie = (c * pw.x - s_ * pw.y, s_ * pw.x + c * pw.y)
            sube = 0.14 * H * math.sin(math.pi * ww) if 0 < ww < 1 else 0.0
            _poner_pata(a, f / FPS, i, H, 0.0, sube, pie=pie)
    a.pose(t + dur + 0.12, cabeza=(0, 0, 0))
    return t + dur


def salto(a, t, alto=1.0, dur=0.5, p0=None, p1=None, ligero=False, rapido=False):
    """Salto: se agacha (anticipacion), despega, recoge las patas en el aire y aterriza amortiguando.
    Si p1 != p0 avanza solo durante el vuelo (las patas no patinan)."""
    p0 = Vector(p0) if p0 is not None else andar._estado(a, t - 0.2)[0]      # donde esta en ese momento
    p1 = Vector(p1) if p1 is not None else p0
    H = (a.L1 + a.L2 + a.rp * PAD) * a.scale
    agache = 0.22 * H if not ligero else 0.16 * H
    pre, desp, rec1, rec2 = (0.06, 0.04, 0.06, 0.12) if rapido else (0.14, 0.06, 0.08, 0.26)

    def patas(tt, h_cadera, sube=0.0, recoge=0.0, cuerpo=(0.0, 0.0)):
        for i in range(len(a.legs)):
            m, k, lado = _patas_ik(a, h_cadera, 0.0, sube, i, cuerpo if not recoge else (0.0, 0.0))
            sgn = -1 if a.legs[i]["kind"] == "T" else 1
            a.pata(tt, i, m + sgn * 25 * recoge, k + sgn * 40 * recoge, lado=lado, cuerpo=cuerpo)
    ta = t - pre
    a.pose(ta, loc=tuple(p0), cuerpo_z=0, interp="LINEAR"); patas(ta, H * 0.97)
    a.pose(t, loc=tuple(p0), cuerpo_z=-agache / a.scale, cuerpo_rot=(4, 0), interp="LINEAR"); patas(t, H - agache, cuerpo=(4, 0))
    td = t + desp
    a.pose(td, loc=tuple(p0), cuerpo_z=0.0, cuerpo_rot=(-8, 0), interp="LINEAR"); patas(td, H, cuerpo=(-8, 0))
    air = dur
    mid = p0 + (p1 - p0) * 0.5 + Vector((0, 0, alto))
    a.pose(td + air * 0.5, loc=tuple(mid), cuerpo_rot=(0, 0)); patas(td + air * 0.5, H, recoge=1.0)
    tl = td + air
    a.pose(tl, loc=tuple(p1), cuerpo_z=0, cuerpo_rot=(6, 0), interp="LINEAR"); patas(tl, H, cuerpo=(6, 0))
    a.pose(tl + rec1, loc=tuple(p1), cuerpo_z=-agache * 0.7 / a.scale, cuerpo_rot=(3, 0), interp="LINEAR")
    patas(tl + rec1, H - agache * 0.7, cuerpo=(3, 0))
    a.pose(tl + rec2, loc=tuple(p1), cuerpo_z=0, cuerpo_rot=(0, 0)); patas(tl + rec2, H)
    if not ligero:
        a.orejas(t, 1.0); a.orejas(tl + 0.3, 0.3)
    return tl + rec2


def pata_arriba(a, t, dur=0.6):
    """Levanta una pata delantera (para chocar la mano / saludar)."""
    i = next((k for k, lg in enumerate(a.legs) if lg["kind"] in ("D", "B")), 0)
    H = (a.L1 + a.L2 + a.rp * PAD) * a.scale
    a.pata(t, i, 95, 20)                                  # sube desde la pose que tenga (sin clave recta antes)
    a.pata(t + dur, i, 95, 20)
    _poner_pata(a, t + dur + 0.2, i, H, 0.0, 0.0)
    return i
