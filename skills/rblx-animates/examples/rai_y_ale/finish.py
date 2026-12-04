"""Acabado: escala a 1080x1920 y dibuja titulo, nombres, subtitulos y texto final (estilo shorts: amarillo/blanco con
borde negro grueso, entrada con 'pop')."""
import os, glob, sys
from PIL import Image, ImageDraw, ImageFont

FPS = 30
FONT = "/home/user/rblx-animates-skill/kit/assets/fonts/Bangers-Regular.ttf"
SRC, DST = "/root/rai/frames", "/root/rai/final_frames"
os.makedirs(DST, exist_ok=True)
W, H = 1080, 1920

# (inicio, fin, texto, color, y, tamano)
CAPS = [
    (5.2, 6.0, "¡ALE!", "#ffd23a", 1380, 120),
    (6.0, 7.0, "¡HOLA, AMIGO!", "#ffffff", 1380, 110),
    (7.1, 7.75, "¡RAI!", "#ffd23a", 1380, 120),
    (7.75, 8.7, "¡QUÉ GUSTO VERTE!", "#ffffff", 1380, 100),
    (10.4, 11.15, "¿CÓMO ESTÁS?", "#ffffff", 1380, 110),
    (11.4, 12.35, "¡SÚPER BIEN!", "#ffd23a", 1380, 115),
    (12.35, 13.7, "¿JUGAMOS UN RATO?", "#ffffff", 1380, 100),
    (13.9, 14.75, "¡CLARO QUE SÍ!", "#ffd23a", 1380, 110),
    (14.75, 15.45, "¡VAMOS!", "#ffffff", 1380, 130),
]
TAGS = [(3.45, 4.3, "RAI", "#ff5a5a"), (4.3, 5.2, "ALE", "#4dabff")]
TITLE = (0.25, 3.35, ["RAI & ALE"], "#ffd23a", 330, 190)
END = (15.7, 19.5, ["¡AMIGOS", "PARA SIEMPRE!"], "#ffd23a", 300, 150)

_fc = {}


def font(sz):
    if sz not in _fc:
        _fc[sz] = ImageFont.truetype(FONT, sz)
    return _fc[sz]


def pop(t, t0):
    """Escala de entrada con rebote."""
    k = (t - t0) / 0.18
    if k >= 1: return 1.0
    if k < 0: return 0.0
    return 0.5 + 0.75 * k - 0.25 * k * k + 0.15 * (k * (1 - k)) * 4


def draw_text(im, lines, color, y, size, scale=1.0, stroke=None):
    sz = max(8, int(size * scale))
    f = font(sz)
    d = ImageDraw.Draw(im)
    st = stroke or max(4, sz // 9)
    yy = y
    for ln in lines:
        bb = d.textbbox((0, 0), ln, font=f, stroke_width=st)
        w = bb[2] - bb[0]
        x = (W - w) // 2 - bb[0]
        d.text((x + 6, yy + 8), ln, font=f, fill=(0, 0, 0, 140), stroke_width=st, stroke_fill=(0, 0, 0))
        d.text((x, yy), ln, font=f, fill=color, stroke_width=st, stroke_fill=(10, 10, 10))
        yy += int(sz * 1.05)


def tag(im, text, color, t, t0):
    s = pop(t, t0)
    f = font(int(80 * s) or 8)
    d = ImageDraw.Draw(im)
    bb = d.textbbox((0, 0), text, font=f)
    w, h = bb[2] - bb[0], bb[3] - bb[1]
    x0, y0 = 80, 1480
    d.rounded_rectangle((x0 - 24, y0 - 18, x0 + w + 28, y0 + h + 34), 22, fill=color, outline=(10, 10, 10), width=6)
    d.text((x0 - bb[0], y0 - bb[1] + 4), text, font=f, fill="#ffffff", stroke_width=5, stroke_fill=(10, 10, 10))


files = sorted(glob.glob(SRC + "/f_*.png"))
a = int(sys.argv[1]) if len(sys.argv) > 1 else 0
for p in files[a:]:
    i = int(os.path.basename(p)[2:6])
    out = os.path.join(DST, f"o_{i:04d}.png")
    t = i / FPS
    im = Image.open(p).convert("RGB").resize((W, H), Image.LANCZOS)
    t0, t1, lines, col, y, sz = TITLE
    if t0 <= t < t1:
        draw_text(im, lines, col, y, sz, pop(t, t0))
    for t0, t1, txt, col in TAGS:
        if t0 <= t < t1:
            tag(im, txt, col, t, t0)
    for t0, t1, txt, col, y, sz in CAPS:
        if t0 <= t < t1:
            draw_text(im, [txt], col, y, sz, pop(t, t0))
    t0, t1, lines, col, y, sz = END
    if t0 <= t < t1:
        draw_text(im, lines, col, y, sz, pop(t, t0))
    im.save(out, compress_level=1)
print("ok", len(files))
