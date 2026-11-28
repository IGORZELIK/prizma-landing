"""Немецкая версия витрины «Reisebüro» из украинских материалов Antoniv, без генераций.

Исходники лежат в public/cases/reise (украинские, не трогаем). Скрипт кладёт в OUT:
- de/slide-1..5.webp: карусель Mirage Bay с немецкими плашками, на обложке вместо
  менеджера чистое фото из слайда 4 и плашка «Jetzt anfragen»;
- cover.png: обложка хука (Vinpearl Phu Quoc) с немецкими плашками, 1080x1920;
- sub_*.png, pill.png, mask.png, cta.png: слои для montage.sh.
Старые плашки закрываются «матовыми»: блюр под плашкой + тёмная заливка, поэтому
украинский текст под ними не читается.

Запуск: python3 -I reise_de.py <public/cases/reise> <scratch dir>
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

SRC, TMP = Path(sys.argv[1]), Path(sys.argv[2])
DE = SRC / "de"
DE.mkdir(exist_ok=True)
TMP.mkdir(parents=True, exist_ok=True)

AV = "/System/Library/Fonts/Avenir Next.ttc"


def font(size: int, weight: str = "bold") -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(AV, size, index={"bold": 0, "demi": 2, "medium": 5}[weight])


PLATE = (30, 36, 48)
YELLOW = (255, 214, 10)


def frosted(im: Image.Image, box: tuple[int, int, int, int], radius: int = 22, alpha: float = 0.8) -> None:
    """Матовая плашка: размытие того, что под ней, и тёмная заливка со скруглением."""
    x0, y0, x1, y1 = box
    region = im.crop(box).filter(ImageFilter.GaussianBlur(16))
    tint = Image.new("RGB", region.size, PLATE)
    region = Image.blend(region, tint, alpha)
    mask = Image.new("L", region.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, x1 - x0 - 1, y1 - y0 - 1], radius, fill=255)
    im.paste(region, (x0, y0), mask)


def lines_center(im: Image.Image, box: tuple[int, int, int, int], lines: list[tuple[str, ImageFont.FreeTypeFont]],
                 gap: int = 6, fill=(255, 255, 255)) -> None:
    """Строки по центру прямоугольника."""
    d = ImageDraw.Draw(im)
    heights = [f.getbbox("ÄgyH")[3] - f.getbbox("ÄgyH")[1] for _, f in lines]
    total = sum(heights) + gap * (len(lines) - 1)
    y = (box[1] + box[3] - total) / 2
    for (txt, f), h in zip(lines, heights):
        w = d.textlength(txt, font=f)
        top = f.getbbox("ÄgyH")[1]
        d.text(((box[0] + box[2] - w) / 2, y - top), txt, font=f, fill=fill)
        y += h + gap


def wrap(txt: str, f: ImageFont.FreeTypeFont, width: int) -> list[str]:
    words, out, cur = txt.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if f.getlength(t) <= width:
            cur = t
        else:
            out.append(cur)
            cur = w
    out.append(cur)
    return out


# ---------- карусель ----------
slides = {i: Image.open(SRC / f"slide-{i}.webp").convert("RGB") for i in range(1, 6)}
TEXTS = {
    2: "Erste Strandlinie mit Sandstrand: eigene Lagune mit flachem Einstieg, ideal für Familien, Pools unter freiem Himmel",
    3: "Aquapark mit beheiztem Wasser: Rutschen für Kinder und Erwachsene, große Anlage mit mehreren Pools, Animation",
    4: "All Inclusive: Frühstück, Mittag- und Abendessen vom Buffet, Snackbar am Tag, Getränke an den Bars ohne Aufpreis",
    5: "Grüne Anlage an der Lagune: Spaziergänge unter Palmen, ruhige Atmosphäre, Erholung für Paare und Familien",
}
PLATE_BOX = {2: (44, 366, 676, 534), 3: (44, 366, 676, 534), 4: (44, 366, 676, 534), 5: (44, 366, 676, 534)}
f_slide = font(27, "demi")
for i, txt in TEXTS.items():
    im = slides[i].copy()
    box = PLATE_BOX[i]
    frosted(im, box, radius=26, alpha=0.84)
    ls = wrap(txt, f_slide, box[2] - box[0] - 56)
    lines_center(im, box, [(t, f_slide) for t in ls], gap=9)
    im.save(DE / f"slide-{i}.webp", quality=88)

# обложка: левый нижний тайл (менеджер) меняем на сад из слайда 4
cov = slides[1].copy()
garden = slides[4].crop((300, 0, 300 + 290, 362)).resize((358, 447), Image.LANCZOS)
cov.paste(garden, (0, 453))
frosted(cov, (52, 378, 668, 522), radius=26, alpha=0.84)
lines_center(cov, (52, 378, 668, 522), [
    ("Ägypten · Hurghada · ab 749 €", font(34, "bold")),
    ("Mirage Bay Resort & Aquapark", font(25, "demi")),
    ("29.10.–09.11. · All Inclusive", font(25, "demi")),
], gap=10)
frosted(cov, (14, 812, 344, 888), radius=20, alpha=0.84)
lines_center(cov, (14, 812, 344, 888), [("Jetzt anfragen", font(26, "bold")), ("per WhatsApp oder im Büro", font(18, "medium"))], gap=7)
d = ImageDraw.Draw(cov)
d.rounded_rectangle([414, 862, 716, 900], 12, fill=(255, 255, 255))
lines_center(cov, (414, 862, 716, 900), [("Stand: 27.10., 11:36", font(21, "bold"))], fill=(20, 20, 20))
cov.save(DE / "slide-1.webp", quality=88)

# ---------- обложка хука ----------
hook = Image.open(TMP / "p_7.0.png").convert("RGB").resize((1080, 1920), Image.LANCZOS)
k = 2
frosted(hook, (8 * k, 254 * k, 532 * k, 350 * k), radius=40, alpha=0.86)
lines_center(hook, (8 * k, 254 * k, 532 * k, 350 * k), [
    ("Vietnam · Phu Quoc", font(46, "bold")),
    ("ab 1.690 € p. P. · Übernachtung mit Frühstück", font(34, "demi")),
], gap=14)
frosted(hook, (40 * k, 575 * k, 500 * k, 703 * k), radius=40, alpha=0.86)
lines_center(hook, (40 * k, 575 * k, 500 * k, 703 * k), [
    ("Vinpearl Resort Phu Quoc 5*", font(40, "demi")),
    ("Abflug am 28.10.", font(44, "bold")),
    ("10 Nächte", font(44, "bold")),
], gap=12)
hook.save(TMP / "cover.png")

# ---------- слои видео (540x960) ----------
SUBS = [
    ("Das muss man gesehen haben!", "gesehen"),
    ("Schau mal, wie schön!", "schön!"),
    ("Und das sind nicht die Malediven.", "Malediven."),
    ("Riesige Seekühe!", "Seekühe!"),
    ("Das willst du mit Freunden teilen.", "Freunden"),
    ("Und das ist erst der Anfang.", "Anfang."),
]
BOX = (34, 408, 506, 476)  # матовая полоса поверх старых субтитров
mask = Image.new("L", (BOX[2] - BOX[0], BOX[3] - BOX[1]), 0)
ImageDraw.Draw(mask).rounded_rectangle([0, 0, mask.width - 1, mask.height - 1], 22, fill=255)
mask.save(TMP / "mask.png")
tint = Image.new("RGBA", mask.size, PLATE + (0,))
tint.putalpha(mask.point(lambda v: int(v * 0.78)))
tint.save(TMP / "tint.png")
fs = font(29, "bold")
for n, (txt, hl) in enumerate(SUBS):
    im = Image.new("RGBA", mask.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    w = d.textlength(txt, font=fs)
    x = (im.width - w) / 2
    top = fs.getbbox("ÄgyH")[1]
    h = fs.getbbox("ÄgyH")[3] - top
    y = (im.height - h) / 2 - top
    for word in txt.split(" "):
        d.text((x, y), word, font=fs, fill=YELLOW if word == hl else (255, 255, 255))
        x += d.textlength(word + " ", font=fs)
    im.save(TMP / f"sub_{n}.png")

pill = Image.new("RGBA", (248, 50), (0, 0, 0, 0))
ImageDraw.Draw(pill).rounded_rectangle([0, 0, 247, 49], 25, fill=YELLOW + (255,))
lines_center(pill, (0, 0, 248, 50), [("Rotes Meer · Ägypten", font(22, "bold"))], fill=(15, 15, 15))
pill.save(TMP / "pill.png")

# финальная плашка хука вместо карточки менеджера
cta = Image.new("RGBA", (540, 960), (0, 0, 0, 0))
d = ImageDraw.Draw(cta)
for yy in range(560, 960):
    d.line([(0, yy), (540, yy)], fill=(0, 0, 0, int(150 * min(1, (yy - 560) / 260))))
box = (40, 720, 500, 860)
d.rounded_rectangle(box, 28, fill=PLATE + (225,))
lines_center(cta, box, [
    ("Letzte Plätze", font(40, "bold")),
    ("für Tropenwärme im Winter", font(26, "demi")),
    ("Jetzt im Reisebüro anfragen", font(22, "medium")),
], gap=9)
cta.save(TMP / "cta.png")
print("ok")
