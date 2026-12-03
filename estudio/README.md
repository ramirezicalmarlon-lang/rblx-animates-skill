# Estudio: guion → video

Pega un guion en el chat y Claude hace el video vertical (1080x1920) con personajes 3D estilo Roblox, voces en
español, música, efectos de sonido y subtítulos. Todo con herramientas gratuitas.

| Paso | Herramienta | Tiempo aprox. (servidor sin GPU) |
|---|---|---|
| Voces | Qwen3-TTS (voz fija por personaje, mejor de 3 tomas según Whisper) | 15–40 s por diálogo |
| Plan | `plan.py`: tiempos, cámaras, subtítulos, efectos | instantáneo |
| Fotos de control | Blender (`escena.py stills`) | ~2 min |
| Música | pista del repertorio, o MusicGen vía HyperFrames | 0–3 min |
| Animación | Blender (bpy 5.3, EEVEE) | ~7–10 s por cuadro → 20 s de video ≈ 1–1,5 h |
| Montaje | HyperFrames: textos animados + voces + música con ducking + efectos | ~1,5 min |

## Uso

```bash
estudio/setup.sh                                               # una vez por máquina/sesión nueva (~10 min)
python3 estudio/hacer_video.py estudio/guiones/mi_guion.json --hasta stills   # voces + plan + fotos de control
python3 estudio/hacer_video.py estudio/guiones/mi_guion.json                  # todo (el render es largo)
```

El trabajo queda en `~/estudio_trabajo/<slug>/` (voz/, plan.json, stills/, frames/, hf/, `<slug>.mp4`) y una copia
ligera en `videos/<slug>.mp4` del repositorio. Cada paso se salta si ya está hecho, así que se puede relanzar.
Para rehacer un paso: `--paso voces|plan|stills|musica|render|montaje`. Si cambia el guion después del render, borra
`frames/` de ese trabajo antes de volver a renderizar.

## Formato del guion (`estudio/guiones/*.json`)

```json
{
  "titulo": "RAI & ALE",                     // título animado al inicio ("" = sin título)
  "slug": "rai_ale_saludo",                  // nombre de archivos (opcional, sale del título)
  "escenario": "parque",                     // por ahora: parque
  "musica": "parque_alegre",                 // pista de repertorio/musica, o un prompt en inglés para MusicGen
  "texto_final": "¡AMIGOS|PARA SIEMPRE!",    // texto de cierre ( | = salto de línea), opcional
  "reparto": ["rai", "ale"],                 // 1 a 4 ids de repertorio/personajes.json, de izquierda a derecha
  "beats": [
    {"accion": "entran"},
    {"accion": "ve", "quien": "rai"},
    {"accion": "habla", "quien": "rai", "texto": "¡Ale! ¡Hola, amigo!", "emocion": "feliz", "gesto": "saludar"},
    {"accion": "chocan_manos", "quienes": ["rai", "ale"]},
    {"accion": "celebran"}
  ]
}
```

**Acciones:**
- `entran`: todos llegan caminando desde los lados, con un plano general.
- `ve`: sorpresa con un "!" sobre la cabeza.
- `habla`: diálogo con plano medio del que habla, labios, gesto y emoción.
- `reacciona`: emoción y gesto sin hablar; con `risa` suena una risa.
- `chocan_manos`: dos personajes vecinos corren y chocan las manos, con estrellitas.
- `salta`: un salto.
- `celebran`: miran a cámara, saltan y saludan, con confeti y ovación.
- `se_van`: salen caminando.
- `pausa`: un respiro con plano general.

Opcionales en cualquier beat: `dur` (segundos, menos en `habla`, que dura lo que la voz), `pausa` (silencio
tras un diálogo, por defecto 0,35), `tempo` (velocidad de la voz, p. ej. 1.1).

**Emociones:** `feliz`, `emocionado`, `sorpresa`, `triste`, `enojado`, `risa`, `duda`, `picaro`, `miedo`, `neutral`,
`orgulloso`, `carinoso`.

**Gestos:** `saludar`, `senalar`, `encoger`, `punos`, `pensar`, `manos_cabeza`, `cruzar`, `animar`, `ninguno`.

Guía de duración: cada diálogo dura ~1,5–2,5 s. Un video de 15–25 s suele tener 4–7 diálogos.

## Personajes, voces, música y efectos

Están en `repertorio/` (ver su README):
- **Personajes:** cuerpo, colores, estatura y voz de cada uno en `repertorio/personajes.json`.
- **Personaje nuevo:**
  1. Añade su ficha en `personajes.json` y su descripción de voz en `voces_qwen.json`.
  2. Genera su muestra con `~/.estudio/qvenv/bin/python repertorio/gen_voces.py`.
  3. Escucha la muestra y aprueba la voz antes de usarla.
- **Efectos:** en `repertorio/sonidos/`. Para uno nuevo, búscalo con el motor de HyperFrames (Openverse, solo CC0 o
  CC BY) y añade su crédito a `sonidos/CREDITOS.md`. Para que suene automáticamente, añádelo a la tabla `SFX` de
  `plan.py`.

## Ampliar

- **Nueva acción:** añádela en `common.ACCIONES`, en su duración y cámara en `plan.py`, y en su animación en
  `escena.py` (sección "acciones").
- **Nuevo escenario:** escribe una función en `escena.py` y regístrala en `ESCENARIOS`.
- **Cámaras:** los planos (`mcu_cam`, `wide`, `two`) están en `plan.py`.
