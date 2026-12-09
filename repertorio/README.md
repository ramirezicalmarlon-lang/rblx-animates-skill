# Repertorio de personajes y voces (gratis)

Escucha `repertorio_voces.mp3`: los 10 personajes se presentan uno detrás de otro.

## Voces: Qwen3-TTS (Apache 2.0, gratis, corre en CPU)

Cada voz se **diseña con una descripción en texto** (modelo `Qwen3-TTS-12Hz-1.7B-VoiceDesign`) y después se
**clona** desde su muestra para que el personaje suene siempre igual (modelo `Qwen3-TTS-12Hz-1.7B-Base`).

| id | Personaje | Voz (resumen de la descripción) |
|---|---|---|
| `rai` | Rai | niño de 12, agudo, alegre, rápido |
| `ale` | Ale | niño de 12, relajado y amable |
| `luna` | Luna | niña de 12, segura y sarcástica |
| `vale` | Vale | niña de 8, muy aguda y curiosa |
| `tono` | Toño | niño de 10, travieso |
| `mama` | Mamá Rosa | mujer de 38, cálida y firme |
| `papa` | Papá Ricardo | hombre de 42, grave y despistado |
| `abuelo` | Abuelo Otto | 75 años, grave, despacio |
| `abuela` | Abuela Perla | 72 años, dulce, algo temblorosa |
| `alcalde` | Alcalde Bigotes | 55 años, muy grave, pomposo |

Las descripciones completas y las frases de muestra están en `voces_qwen.json`. Las muestras están en `voces/`.

```bash
# instalar (una vez): Python 3.12 + torch CPU + qwen-tts
uv venv -p 3.12 qvenv && VIRTUAL_ENV=qvenv uv pip install --extra-index-url https://download.pytorch.org/whl/cpu torch torchaudio qwen-tts soundfile
# nuevo personaje: añádelo a voces_qwen.json y genera su muestra
qvenv/bin/python gen_voces.py
# dialogos con la voz fija de cada personaje
qvenv/bin/python hablar.py lineas.json salida/      # [{"id":"r1","quien":"rai","texto":"¡Hola!"}]
```

En CPU (4 núcleos): unos 40 s por muestra y unos 12 s por frase corta. Conviene generar 2–3 tomas de cada frase y
quedarse con la que Whisper transcribe bien (así se eligieron las de `examples/rai_y_ale`).

## Efectos de sonido (`sonidos/`) y música (`musica/`)

- **Efectos:** se buscaron con el motor de audio de HyperFrames, que busca en Openverse (Freesound) solo sonidos con
  licencia CC0 o CC BY. Están normalizados a -18 LUFS. Los CC BY hay que acreditarlos: ver `sonidos/CREDITOS.md`.
- **Música:** `parque_alegre.mp3` se generó con MusicGen (`facebook/musicgen-small`, gratis y local) a través de
  HyperFrames (unos 2 minutos en CPU). Prompt: "happy playful cartoon music for kids, ukulele, xylophone, whistling
  melody, bouncy bass, light claps, upbeat, sunny park, 120 bpm, major key".

## Cuerpos

Los cuerpos 3D son los personajes del kit (`kit/rbx/cast.py`): `host` → Rai, `bestie` → Ale/Toño,
`crush` → Luna/Vale, `mom`, `dad`, `grandpa`, `grandma`, `mayor`, recoloreados como en
`skills/rblx-animates/examples/rai_y_ale/scene.py`.
