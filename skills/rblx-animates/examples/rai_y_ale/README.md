# Rai y Ale se saludan (19,5 s, 9:16)

Short de dos amigos que se encuentran en un parque, se saludan, chocan las manos y celebran.
Kit RBLX ANIMATES (personajes `host` = Rai, `bestie` = Ale, recoloreados), Blender 5.3 vía `pip install bpy`.

| Archivo | Qué hace |
|---|---|
| `scene.py` | Parque, personajes, actuación, cámaras. `python scene.py stills 50 t1,t2` (fotos QA) o `anim 50 0 585` |
| `render.sh` | Render que se reanuda si Blender se cae |
| `music.py` | Música original alegre (numpy) que sigue la historia |
| `mix.py` | Voces + música con ducking + efectos del kit (`kit/sfx`) + pajaritos sintetizados |
| `finish.py` | Escala a 1080x1920 y dibuja título, nombres, subtítulos y texto final |
| `rai_y_ale.mp4` | Video final |

Voces: Piper TTS en español (`es_MX-claude-high` para Rai, `es_MX-ald-medium` para Ale), subidas de tono con
`ffmpeg rubberband` (x1.17 y x1.27). Las rutas de trabajo (`/root/rai`, `/root/bvenv`) son las de la sesión en la nube.
En una máquina sin GPU (EEVEE por software) cada cuadro tardó ~10 s; con GPU son unos minutos en total.
