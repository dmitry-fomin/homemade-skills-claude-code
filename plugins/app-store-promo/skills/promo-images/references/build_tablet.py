#!/usr/bin/env python3 -I
"""Генератор планшетных промо-картинок и баннера RuStore. Запуск: python3 -I build_tablet.py"""
import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
SHOTS = os.path.join(HERE, "..", "..", "screenshots")
ICON = os.path.join(HERE, "..", "icon-512.png")
OUT = os.path.join(HERE, "tablet")
os.makedirs(OUT, exist_ok=True)
FONT = "/System/Library/Fonts/HelveticaNeue.ttc"
S = 2  # supersampling
W, H = 1920, 1080
DARK = (28, 28, 30)


def font(size, idx=1):
    return ImageFont.truetype(FONT, int(size * S), index=idx)  # 1 bold, 0 regular, 10 medium


def background(w, h):
    """Диагональный градиент #FFE066 -> #E8A400 + мягкие белые круги."""
    w, h = w * S, h * S
    g = Image.linear_gradient("L").resize((256, 256))
    # диагональ: градиент по (x+y)
    small = Image.new("L", (w // 8, h // 8))
    px = small.load()
    sw, sh = small.size
    for y in range(sh):
        for x in range(sw):
            px[x, y] = int(255 * (x / sw * w + y / sh * h) / (w + h))
    mask = small.resize((w, h), Image.BICUBIC)
    bg = Image.composite(Image.new("RGB", (w, h), (0xE8, 0xA4, 0x00)),
                         Image.new("RGB", (w, h), (0xFF, 0xE0, 0x66)), mask).convert("RGBA")
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for cx, cy, r, a in [(0.08, 0.05, 0.42, 70), (0.95, 0.9, 0.38, 55), (0.62, -0.1, 0.22, 45), (0.02, 0.95, 0.16, 40)]:
        x, y, rr = cx * w, cy * h, r * h
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(255, 255, 255, a))
    ov = ov.filter(ImageFilter.GaussianBlur(6 * S))
    return Image.alpha_composite(bg, ov)


def rounded_mask(size, r):
    m = Image.new("L", (size[0] * 2, size[1] * 2), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, size[0] * 2 - 1, size[1] * 2 - 1], r * 2, fill=255)
    return m.resize(size, Image.LANCZOS)


def tablet(screen, sw, bezel=22, glare=True):
    """Экран шириной sw (в финальных px) в тёмном корпусе. Возвращает RGBA в масштабе S."""
    sw *= S
    bz = bezel * S
    sh = round(screen.height * sw / screen.width)
    scr = screen.convert("RGB").resize((sw, sh), Image.LANCZOS)
    bw, bh = sw + 2 * bz, sh + 2 * bz
    body = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    big = Image.new("L", (bw, bh), 0)
    outer_r = 54 * S
    body_mask = rounded_mask((bw, bh), outer_r)
    body.paste(Image.new("RGBA", (bw, bh), (18, 18, 20, 255)), (0, 0), body_mask)
    # тонкая светлая кромка корпуса
    rim = ImageChops.subtract(body_mask, rounded_mask((bw, bh), outer_r).filter(ImageFilter.MinFilter(5)))
    body.paste(Image.new("RGBA", (bw, bh), (90, 90, 96, 255)), (0, 0), rim)
    # экран со скруглением
    smask = rounded_mask((sw, sh), 34 * S)
    body.paste(scr, (bz, bz), smask)
    if glare:
        gl = Image.new("L", (bw, bh), 0)
        ImageDraw.Draw(gl).polygon([(bw * 0.55, 0), (bw * 0.78, 0), (bw * 0.38, bh), (bw * 0.15, bh)], fill=26)
        gl = gl.filter(ImageFilter.GaussianBlur(30 * S))
        gl = ImageChops.multiply(gl, body_mask)
        body.paste(Image.new("RGBA", (bw, bh), (255, 255, 255, 255)), (0, 0), gl)
    return body


def place(canvas, img, cx, cy, angle=0.0, shadow=(0, 28, 38, 120)):
    """Поворот, тень и вставка по центру (cx, cy) в финальных координатах."""
    if angle:
        img = img.rotate(angle, resample=Image.BICUBIC, expand=True)
    ox, oy, blur, alpha = shadow
    pad = blur * S * 3
    sh = Image.new("RGBA", (img.width + 2 * pad, img.height + 2 * pad), (0, 0, 0, 0))
    a = img.getchannel("A").point(lambda v: v * alpha // 255)
    sh.paste(Image.new("RGBA", img.size, (60, 30, 0, 255)), (pad, pad), a)
    sh = sh.filter(ImageFilter.GaussianBlur(blur * S))
    x, y = int(cx * S - img.width / 2), int(cy * S - img.height / 2)
    canvas.paste(sh, (x - pad + ox * S, y - pad + oy * S), sh)
    canvas.paste(img, (x, y), img)


def card(crop, scale, radius=26):
    """Вырезанный фрагмент интерфейса как плавающая карточка."""
    w, h = round(crop.width * scale * S), round(crop.height * scale * S)
    c = crop.convert("RGB").resize((w, h), Image.LANCZOS)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.paste(c, (0, 0), rounded_mask((w, h), radius * S))
    # белая рамка
    fr = Image.new("RGBA", (w + 12 * S, h + 12 * S), (0, 0, 0, 0))
    fr.paste(Image.new("RGBA", fr.size, (255, 255, 255, 255)), (0, 0), rounded_mask(fr.size, (radius + 6) * S))
    fr.paste(out, (6 * S, 6 * S), out)
    return fr


def wrap(d, text, f, maxw):
    lines, cur = [], ""
    for wd in text.split():
        t = (cur + " " + wd).strip()
        if d.textlength(t, font=f) <= maxw * S or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = wd
    return lines + [cur]


def title(canvas, text, x, y, size, maxw, sub=None):
    d = ImageDraw.Draw(canvas)
    while size > 66 and len(wrap(d, text, font(size), maxw)) > 1:
        size -= 2  # предпочитаем одну строку
    f = font(size)
    lines = wrap(d, text, f, maxw)
    assert len(lines) <= 2, text
    for i, ln in enumerate(lines):
        d.text((x * S, (y + i * size * 1.12) * S), ln, font=f, fill=DARK)
    return y + len(lines) * size * 1.12


def finish(canvas, name):
    p = os.path.join(OUT if name.startswith("promo") else HERE, name)
    canvas.convert("RGB").resize((canvas.width // S, canvas.height // S), Image.LANCZOS).save(p, optimize=True)
    print(p)


def shot(n):
    im = Image.open(os.path.join(SHOTS, n)).convert("RGB")
    return im.crop((0, 0, im.width, 1055))  # убираем полоску жеста снизу


SLIDES = [
    ("Три колонки на планшете", "1-three-columns.png", None),
    ("Мгновенный поиск по заголовкам и тексту", "4-search.png", ((1200, 0, 1590, 66), 1.25, (1225, 252))),
    ("Сортировка и группировка по дате", "5-list-menu.png", ((765, 60, 1140, 340), 1.2, (400, 800))),
    ("Свайп: перенести или удалить", "6-swipe-actions.png", ((590, 432, 846, 552), 1.55, (500, 840))),
]

for i, (ttl, fn, call) in enumerate(SLIDES, 1):
    cv = background(W, H)
    title(cv, ttl, 100, 62, 82, 1720)
    scr = shot(fn)
    t = tablet(scr, 1260)
    place(cv, t, 1010, 700, angle=2.2)
    if call:
        crop, sc, (cx, cy) = call
        place(cv, card(scr.crop(crop), sc), cx, cy, angle=-2.5, shadow=(0, 20, 28, 140))
    finish(cv, f"promo-{i}.png")

# Баннер 1024x500
BW, BH = 1024, 500
cv = background(BW, BH)
icon = Image.open(ICON).convert("RGBA").resize((150 * S, 150 * S), Image.LANCZOS)
ic = Image.new("RGBA", icon.size, (0, 0, 0, 0))
ic.paste(icon, (0, 0), rounded_mask(icon.size, 34 * S))
place(cv, ic, 120, 120, shadow=(0, 8, 12, 110))
d = ImageDraw.Draw(cv)
d.text((50 * S, 215 * S), "Заметки iCloud", font=font(46), fill=DARK)
f = font(27, 10)
for k, ln in enumerate(["Ваши заметки iCloud", "на Android"]):
    d.text((52 * S, (292 + k * 36) * S), ln, font=f, fill=(70, 50, 0))
place(cv, tablet(shot("1-three-columns.png"), 540, bezel=16), 790, 335, angle=3.5)
finish(cv, "banner-1024x500.png")
