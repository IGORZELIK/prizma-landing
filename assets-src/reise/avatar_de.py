"""Рилс «Египет с аватаром v4» Antoniv на немецком, 1:1 с клиентской версией, без звука.

Те же исходники, что у клиента: чистый монтаж Тараса без субтитров и аватар Julia M на зелёном
фоне (deliverables/2026-10-21-egypt-voiceover/avatar/julia_chast1.mp4). Аватар собирается как в
avatar/build_avatar.py: chromakey + despill, «кипящая» белая обводка, левый нижний угол, высота 720.
Субтитры тем же стилем (картинками: в локальном ffmpeg нет libass) (Montserrat Bold, белые с обводкой, звучащее слово жёлтым), фразы и тайминги
по украинскому оригиналу; голоса нет, поэтому жёлтое слово идёт равномерно по фразе.
Жёлтая пилюля на месте телефона клиента: «Jetzt anfragen».

Запуск: python3 -I avatar_de.py <чистый монтаж.mp4> <julia_chast1.mp4> <tmp> <out.mp4>
"""
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

CLIP, JULIA, TMP, OUT = (Path(a) for a in sys.argv[1:5])
TMP.mkdir(parents=True, exist_ok=True)
FONTS = Path("/Users/igorzelikovsky/Work/Digitalkin/projects/prizma/staging/template-renderer/fonts")
TOTAL, LAG = 12.0, 0.023
H_SMALL, X_SMALL = 720, 24

# фраза, начало, конец: по украинским фразам v4 («Це варто побачити!», «Дивіться,», «яка краса!» ...)
PHRASES = [
    ("Das musst du", 0.45, 1.4),
    ("mit eigenen Augen sehen!", 1.4, 2.5),
    ("Schau mal,", 2.5, 3.0),
    ("wie traumhaft!", 3.0, 4.5),
    ("Nein, das sind", 4.5, 5.25),
    ("nicht die Malediven.", 5.25, 6.0),
    ("Hier leben", 6.0, 7.0),
    ("riesige Seekühe!", 7.0, 8.0),
    ("Das willst du sofort", 8.0, 9.0),
    ("mit Freunden teilen.", 9.0, 10.5),
    ("Und hier entstehen", 10.5, 11.4),
    ("einmalige Unterwasserfotos.", 11.4, 12.0),
]
YELLOW = (232, 204, 10)
SUB_BOTTOM = 910  # нижний край строки субтитров, как MarginV 1010 в клиентском .ass


def subtitle_frames() -> list[tuple[Path, float, float]]:
    """PNG 1080x1920 на каждое звучащее слово: вся фраза белым с обводкой, текущее слово жёлтым."""
    f = ImageFont.truetype(str(FONTS / "Montserrat-Bold.ttf"), 58)
    out = []
    for n, (text, a, b) in enumerate(PHRASES):
        words = text.split()
        weights = [len(w) + 2 for w in words]
        t = a
        for i in range(len(words)):
            e = b if i == len(words) - 1 else t + (b - a) * weights[i] / sum(weights)
            im = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
            d = ImageDraw.Draw(im)
            space = d.textlength(" ", font=f)
            total = sum(d.textlength(w, font=f) for w in words) + space * (len(words) - 1)
            x = (1080 - total) / 2
            y = SUB_BOTTOM - f.getbbox("ÄgyH")[3]
            for j, w in enumerate(words):  # тень
                d.text((x + 2, y + 3), w, font=f, fill=(0, 0, 0, 100), stroke_width=5, stroke_fill=(0, 0, 0, 100))
                x += d.textlength(w, font=f) + space
            x = (1080 - total) / 2
            for j, w in enumerate(words):
                d.text((x, y), w, font=f, fill=YELLOW if j == i else (255, 255, 255), stroke_width=5,
                       stroke_fill=(20, 20, 20))
                x += d.textlength(w, font=f) + space
            p = TMP / f"sub_{n:02d}_{i}.png"
            im.save(p)
            out.append((p, t, e))
            t = e
    return out


def write_pill() -> Path:
    """Жёлтая пилюля как у телефона клиента: x 446-889, y 1768-1821 на кадре 1080x1920."""
    w, h = 444, 54
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], h // 2, fill=(253, 212, 8, 255))
    f = ImageFont.truetype(str(FONTS / "Montserrat-Bold.ttf"), 46)
    txt = "Jetzt anfragen"
    bb = d.textbbox((0, 0), txt, font=f)
    d.text(((w - (bb[2] - bb[0])) / 2 - bb[0], (h - (bb[3] - bb[1])) / 2 - bb[1]), txt, font=f, fill=(15, 15, 15))
    p = TMP / "pill_de.png"
    im.save(p)
    return p


def main() -> None:
    subs, pill = subtitle_frames(), write_pill()
    h, w = H_SMALL, H_SMALL * 9 // 16
    flt = [
        f"[1:v]trim=start={LAG},setpts=PTS-STARTPTS,fps=30,trim=end={TOTAL},format=rgba[av]",
        "[av]chromakey=0x09af4d:0.13:0.06,despill=type=green:mix=0.6:expand=0.1[k]",
        "[k]split[k1][k2]",
        "[k2]alphaextract,gblur=sigma=34,format=gray[soft]",
        f"nullsrc=s=24x42:r=8,geq=lum='random(1)*255':cb=128:cr=128,scale=1080:1920:flags=bicubic,"
        f"fps=30,format=gray,trim=duration={TOTAL}[nz]",
        "[soft][nz]blend=all_expr='clip(A+(B-128)*0.14\\,0\\,255)',gblur=sigma=3,"
        "lut=y='if(gt(val\\,60)\\,255\\,0)',gblur=sigma=1.2[ol_a]",
        f"color=c=white:s=1080x1920:r=30:d={TOTAL}[white]",
        "[white][ol_a]alphamerge[ol]",
        "[ol][k1]overlay=0:0:format=auto[av2]",
        f"[av2]scale={w}:{h}:flags=bicubic[avs]",
        f"[0:v]trim=end={TOTAL},setpts=PTS-STARTPTS,fps=30,format=yuv420p[base]",
        f"[base][avs]overlay=x={X_SMALL}:y={1920 - h}:format=auto[comp]",
        "[comp][2:v]overlay=446:1768[s0]",
    ]
    for k, (_, a, b) in enumerate(subs):
        flt.append(f"[s{k}][{k + 3}:v]overlay=0:0:enable='between(t,{a:.3f},{b - 0.001:.3f})'[s{k + 1}]")
    flt.append(f"[s{len(subs)}]scale=540:960:flags=lanczos,format=yuv420p[v]")
    inputs = [x for p, _, _ in subs for x in ("-i", str(p))]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(CLIP), "-i", str(JULIA), "-i", str(pill), *inputs,
                    "-filter_complex", ";".join(flt), "-map", "[v]", "-an", "-c:v", "libx264", "-crf", "22",
                    "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-t", str(TOTAL),
                    str(OUT)], check=True)
    print(OUT)


if __name__ == "__main__":
    main()
