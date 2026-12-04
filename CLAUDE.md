# Instrucciones para Claude en este repositorio

El usuario habla español. Responde siempre en español.

## Cuando el usuario pegue un guion (o pida "haz un video de…")

Usa el estudio de `estudio/` (lee `estudio/README.md`). Flujo:

1. **Instalar si hace falta.** Si `~/.estudio/bvenv/bin/python` o `~/.estudio/qvenv/bin/python` no existen, corre
   `estudio/setup.sh` (~10 min). Mientras tanto, avanza con el paso 2.
2. **Pasar el guion a JSON.** Convierte el texto del usuario a `estudio/guiones/<slug>.json` con el formato del
   README.
   - Usa solo personajes de `repertorio/personajes.json`: hay 10 adultos/jóvenes, 10 niños y 5 mascotas. Si el guion pide uno que no existe, propón el más
     parecido o crea uno nuevo como explica el README, y díselo al usuario.
   - Usa solo las acciones, emociones y gestos soportados. Si algo no encaja, ofrece una alternativa o amplía
     `escena.py`.
   - Elige escenario (`calle`, `patio`, `parque`) y hora (`dia`, `tarde`, `noche`) según el guion. Si no lo dice,
     usa `parque` de día.
   - Respeta los diálogos del usuario palabra por palabra.
   - Muéstrale el guion convertido en pocas líneas (quién dice qué y qué pasa) y espera su OK, salvo que diga
     "hazlo directo".
3. **Voces, plan y fotos de control.**
   `python3 estudio/hacer_video.py estudio/guiones/<slug>.json --hasta stills`.
   - Revisa cada línea marcada con `REVISAR` y vuelve a generar esa voz si hace falta.
   - Mira `~/estudio_trabajo/<slug>/stills_tira.png` y corrige el encuadre o las poses si algo se ve mal: caras
     tapadas, personajes fuera de cuadro, colores repetidos.
   - Revisa la medición de pies que imprime. Si un beat pasa de ~1,5 cm/cuadro de media, o un pie se hunde más
     de ~10 cm, corrige ese movimiento con `estudio/andar.py`.
4. **Render completo en segundo plano.**
   `nohup python3 estudio/hacer_video.py estudio/guiones/<slug>.json > ~/estudio_trabajo/<slug>/hacer.log 2>&1 &`
   - Dile al usuario cuánto tardará: ~10 s por cuadro a `--pct 50`, 30 cuadros por segundo de video.
   - Espera con un bucle en segundo plano, sin `sleep` encadenados.
   - Si se corta, relanzar el mismo comando continúa desde el último cuadro.
5. **Entrega.**
   - Revisa algunos cuadros del MP4 final y transcribe el audio con Whisper para confirmar que las voces se
     entienden.
   - Envíale `~/estudio_trabajo/<slug>/<slug>.mp4` y dile que no puedes escuchar: tu revisión del audio es solo
     con mediciones.
   - Haz commit y push de: el guion, `videos/<slug>.mp4` y cualquier personaje, voz, sonido o música nuevos.

## Reglas
- Todo gratis: Qwen3-TTS, MusicGen, efectos CC0 o CC BY de Openverse, Blender. Sin claves de pago salvo que el
  usuario las pida.
- Personajes y escenarios originales: nada de avatares, logos, interfaz ni audio reales de Roblox.
- Los efectos CC BY se acreditan con las líneas de `repertorio/sonidos/CREDITOS.md`; recuérdaselo al entregar.
- Nunca publiques un video en redes. Solo entrégalo.
- Para videos de la línea @rblxanimates (formatos Blox City / In this town), usa `skills/rblx-animates/SKILL.md`.
