# Сборка рекламных картинок RuStore (телефон), 1080x1920. Запуск: python3 -I build_phone.py
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "phone")
OUT = os.path.join(HERE, "phone")
S = 2                       # рисуем в 2x
W, H = 1080 * S, 1920 * S
INK = (28, 28, 30)

def font(size, weight=b"Heavy"):
    f = ImageFont.truetype("/System/Library/Fonts/SFNS.ttf", size * S)
    try: f.set_variation_by_name(weight)
    except Exception: f.set_variation_by_name(b"Bold")
    return f

def background():
    # диагональный градиент #FFE066 -> #E8A400
    n = 256
    g = Image.linear_gradient("L").resize((n, n))
    g = g.rotate(45, expand=False).resize((W, H), Image.BICUBIC)
    # линейная диагональ без поворота: считаем по (x/W + y/H)
    import array
    row = Image.new("L", (W, H))
    small = Image.new("L", (n, n))
    small.putdata([int(255 * (x + y) / (2 * (n - 1))) for y in range(n) for x in range(n)])
    row = small.resize((W, H), Image.BICUBIC)
    bg = ImageChops.composite(Image.new("RGB", (W, H), (0xE8, 0xA4, 0x00)),
                              Image.new("RGB", (W, H), (0xFF, 0xE0, 0x66)), row)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for cx, cy, r, a in [(950, 330, 330, 55), (60, 1250, 260, 40), (780, 1700, 380, 38), (140, 90, 170, 45)]:
        d.ellipse([(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S], fill=(255, 255, 255, a))
    ov = ov.filter(ImageFilter.GaussianBlur(6 * S))
    return Image.alpha_composite(bg.convert("RGBA"), ov)

def rounded_mask(size, r):
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, size[0] - 1, size[1] - 1], r, fill=255)
    return m

def content_bottom(shot):
    # последняя строка ниже шапки с непустыми (не белыми) пикселями
    g = shot.convert("L").point(lambda v: 255 if v < 235 else 0)
    for y in range(shot.height - 1, 300, -1):
        if g.crop((0, y, shot.width, y + 1)).getbbox():
            return y
    return shot.height

def phone(shot, width, pad=70, fade=300):
    """Телефон шириной width (px канвы); экран обрезан по содержимому, низ растворяется в фон."""
    bz = 16 * S * width // 900
    pw = width * S
    sw = pw - 2 * bz
    k = sw / shot.width
    src_h = content_bottom(shot) + pad
    scr = shot.crop((0, 0, shot.width, src_h)).resize((sw, int(src_h * k)), Image.LANCZOS).convert("RGBA")
    ext = fade * S
    pad_img = Image.new("RGBA", (sw, scr.height + ext), (255, 255, 255, 255))
    pad_img.paste(scr, (0, 0))
    scr = pad_img
    ph = scr.height + bz
    body = Image.new("RGBA", (pw, ph + bz), (0, 0, 0, 0))
    cr = 74 * S * width // 900
    ImageDraw.Draw(body).rounded_rectangle([0, 0, pw - 1, ph + cr], cr, fill=(24, 24, 27, 255))
    edge = Image.new("RGBA", body.size, (0, 0, 0, 0))
    ImageDraw.Draw(edge).rounded_rectangle([1, 1, pw - 2, ph + cr], cr, outline=(120, 120, 128, 255), width=max(2, S))
    body = Image.alpha_composite(body, edge)
    m = Image.new("L", scr.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, scr.width - 1, scr.height + cr], cr - bz, fill=255)
    body.paste(scr, (bz, bz), m)
    d = ImageDraw.Draw(body)
    cx, cy, rr = pw // 2, bz + 34 * S * width // 900, 15 * S * width // 900
    d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=(10, 10, 12, 255))
    d.ellipse([cx - rr // 2, cy - rr // 2, cx + rr // 2, cy + rr // 2], fill=(28, 36, 60, 255))
    gl = Image.new("RGBA", body.size, (0, 0, 0, 0))
    ImageDraw.Draw(gl).polygon([(pw * 0.55, bz), (pw * 0.80, bz), (pw * 0.35, ph), (pw * 0.10, ph)], fill=(255, 255, 255, 22))
    gl.putalpha(ImageChops.multiply(gl.getchannel("A"), body.getchannel("A")))
    body = Image.alpha_composite(body, gl)
    # плавное растворение нижнего края
    ramp = Image.linear_gradient("L").rotate(180).resize((1, ext))  # 255 -> 0 сверху вниз
    mask = Image.new("L", body.size, 255)
    mask.paste(ramp.resize((body.width, ext)), (0, body.height - ext - bz))
    mask.paste(0, (0, body.height - bz, body.width, body.height))
    body.putalpha(ImageChops.multiply(body.getchannel("A"), mask))
    return body

def card(shot, box, width):
    """Плавающая карточка: реальный фрагмент скрина."""
    fr = shot.crop(box)
    w = width * S
    fr = fr.resize((w, int(fr.height * w / fr.width)), Image.LANCZOS).convert("RGBA")
    r = 34 * S
    out = Image.new("RGBA", (fr.width + 4 * S, fr.height + 4 * S), (0, 0, 0, 0))
    ImageDraw.Draw(out).rounded_rectangle([0, 0, out.width - 1, out.height - 1], r, fill=(255, 255, 255, 255), outline=(235, 200, 100, 255), width=S)
    out.paste(fr, (2 * S, 2 * S), rounded_mask(fr.size, r - 2 * S))
    return out

def place(canvas, ph, cx, top, angle=0):
    if angle:
        ph = ph.rotate(angle, resample=Image.BICUBIC, expand=True)
    x, y = int(cx * S - ph.width / 2), int(top * S)
    # мягкая тень
    sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    a = ph.getchannel("A").point(lambda v: int(v * 0.45))
    sh.paste((60, 30, 0, 255), (x + 10 * S, y + 28 * S), a)
    sh = sh.filter(ImageFilter.GaussianBlur(26 * S))
    canvas.alpha_composite(sh)
    canvas.alpha_composite(ph, (x, y)) if y >= 0 else canvas.alpha_composite(ph, (x, 0), (0, -y))

def text(canvas, lines, sub, y=110):
    d = ImageDraw.Draw(canvas)
    f = font(82)
    for ln in lines:
        w = d.textlength(ln, font=f)
        d.text(((W - w) / 2, y * S), ln, font=f, fill=INK)
        y += 98
    if sub:
        fs = font(38, b"Medium")
        w = d.textlength(sub, font=fs)
        d.text(((W - w) / 2, (y + 14) * S), sub, font=fs, fill=(28, 28, 30, 255) if False else (92, 62, 0))

def load(n): return Image.open(os.path.join(SRC, n)).convert("RGB")

def save(canvas, name):
    out = canvas.convert("RGB").resize((1080, 1920), Image.LANCZOS)
    out.save(os.path.join(OUT, name), optimize=True)

os.makedirs(OUT, exist_ok=True)
N, F, NT, CL = (load(n) for n in ("2-notes.png", "1-folders.png", "3-note.png", "4-checklist.png"))
CL_ROWS = (24, 405, 600, 795)   # пункты чек-листа
NOTE_ROW = (0, 255, 640, 420)   # строка заметки Groceries
FOLD_ROWS = (0, 425, 640, 770)  # папки Personal и Recipes

def base(lines, sub):
    c = background(); text(c, lines, sub, y=80); return c

# 1
c = base(["Все ваши заметки", "iCloud — на Android"], "Читайте и правьте с любого телефона")
place(c, phone(N, 980, fade=330), 540, 400)
place(c, card(CL, CL_ROWS, 520), 360, 1350, -4)
place(c, card(F, FOLD_ROWS, 440), 740, 1610, 3)
save(c, "promo-1.png")
# 2
c = base(["Папки и подпапки", "под рукой"], "Вся структура — как в iCloud")
place(c, phone(F, 640, fade=300), 330, 440, 4)
place(c, phone(N, 600, fade=420), 790, 640, 4)
place(c, card(CL, CL_ROWS, 480), 520, 1500, -3)
save(c, "promo-2.png")
# 3
c = base(["Красивый текст:", "заголовки и списки"], "Форматирование сохраняется")
place(c, phone(NT, 940, fade=330), 540, 420, -4)
place(c, card(CL, CL_ROWS, 520), 600, 1400, 4)
save(c, "promo-3.png")
# 4
c = base(["Чек-листы, которые", "синхронизируются"], "Отмечайте пункты — изменения уходят в iCloud")
place(c, phone(CL, 980, fade=420), 540, 400)
place(c, card(N, NOTE_ROW, 700), 520, 1500, -3)
save(c, "promo-4.png")
