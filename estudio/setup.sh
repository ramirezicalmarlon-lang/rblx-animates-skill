#!/usr/bin/env bash
# Instala el estudio (Linux, sin GPU). Idempotente: se puede volver a correr. ~10 min la primera vez.
#   bvenv: Blender (bpy 5.3) + numpy/pillow/scipy + faster-whisper   -> animacion, acabado, oidos
#   qvenv: Python 3.12 + torch CPU + qwen-tts + transformers         -> voces (Qwen3-TTS) y musica (MusicGen)
#   hyperframes: repo de HeyGen (CLI + motor de audio)               -> efectos (Openverse) y montaje final
set -euo pipefail
E="${ESTUDIO_HOME:-$HOME/.estudio}"; mkdir -p "$E"
echo "== paquetes del sistema"
if command -v apt-get >/dev/null; then
  (apt-get update -q >/dev/null 2>&1 || true)
  apt-get install -y -q ffmpeg sox libegl1 libegl-mesa0 libgl1-mesa-dri libgles2 libvulkan1 mesa-vulkan-drivers >/dev/null 2>&1 || echo "  ! apt fallo: instala ffmpeg, sox y mesa (EGL) a mano"
fi
command -v uv >/dev/null || (curl -LsSf https://astral.sh/uv/install.sh | sh && export PATH="$HOME/.local/bin:$PATH")
echo "== bvenv (Blender bpy)"
[ -x "$E/bvenv/bin/python" ] || uv venv -q -p 3.13 "$E/bvenv"
VIRTUAL_ENV="$E/bvenv" uv pip install -q bpy==5.3.0 numpy pillow scipy soundfile faster-whisper
echo "== qvenv (Qwen3-TTS + MusicGen)"
[ -x "$E/qvenv/bin/python" ] || uv venv -q -p 3.12 "$E/qvenv"
VIRTUAL_ENV="$E/qvenv" uv pip install -q --index-strategy unsafe-best-match --extra-index-url https://download.pytorch.org/whl/cpu \
  torch torchaudio qwen-tts soundfile transformers numpy scipy faster-whisper
echo "== HyperFrames"
[ -d "$E/hyperframes" ] || git clone -q --depth 1 https://github.com/heygen-com/hyperframes.git "$E/hyperframes"
echo "== comprobacion"
"$E/bvenv/bin/python" -c "import bpy; print('  blender', bpy.app.version_string)"
"$E/qvenv/bin/python" -c "import qwen_tts, torch; print('  qwen-tts ok, torch', torch.__version__)" 2>/dev/null | grep -v Warn
node -v >/dev/null && echo "  node $(node -v)"
echo "Listo. Modelos (Qwen ~8 GB, Whisper, MusicGen) se descargan solos la primera vez que se usan."
