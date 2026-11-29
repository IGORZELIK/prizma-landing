"""Альбом Mirage Bay (reposting_job 35bb3802, 27.10.2026) на немецком: тем же кодом конвейера.

Запускается ВНУТРИ content_factory_backend на проде, только читает и считает:
фото берёт по публичным адресам задачи, коллаж 2x2 и парные слайды строит функциями
quad_2x2_vertical и paired_slides, плашку и штамп даты рендерит template_renderer с теми же
шаблонами и настройками тенанта (c475569-4x5, вес 500, вторая строка полужирная; штамп
link-comment-red, светлая панель). В базу не пишет, никуда не загружает. Карточки менеджера нет.
Результат: /tmp/album_de/slide-1..5.png.

    docker cp album_de_prod.py content_factory_backend:/tmp/ && \
    docker exec content_factory_backend python /tmp/album_de_prod.py
"""
import asyncio
import base64
import io
import os

import httpx
from PIL import Image

from app.services.reposting_pipeline.processors import paired_slides as ps
from app.services.reposting_pipeline.processors import quad_2x2_vertical as qv

R = os.environ.get("TEMPLATE_RENDERER_URL", "http://template_renderer:8765")
B = "https://app.prizma.to/api/v1/reposting/media/"
PHOTOS = [B + f for f in (
    "50b0425e4ef34ad1aa12960b793f8a66.jpg", "0d29602ace1a44829e101bf2718a0a07.jpg",
    "8cd23ed3b8884fbbb2e50862f4dd5c95.jpg", "768a56eaf42740858f28ad07e8b1446c.jpg",
    "945957ffa4a741d89ead3d92d47e40f5.jpg", "238b69c69a384bfaaa1c2befab8fd8b2.jpg",
    "4d0b3177c43b4b3498e8cd4373c86040.jpg")]
PLAQUE = "430 € p. P. 🇪🇬 Ägypten 🏨🍹 ab Kattowitz und Chișinău\n**✈️ 29.10.–09.11. 🌴 All Inclusive**"
STAMP = "Stand: 27. Oktober, 11:36 Uhr"
FEATURES = [
    "Direkt am Sandstrand – eigene Lagune mit flachem Einstieg ins Meer, ideal für Familien, Pools unter freiem Himmel",
    "Aquapark mit beheizten Becken – Rutschen für Kinder und Erwachsene, weitläufige Anlage mit mehreren Pools, Animationsprogramm",
    "All Inclusive – Frühstück, Mittag- und Abendessen in Buffetform, Snackbar über den Tag, Getränke an den Bars ohne Aufpreis",
    "Grüne Anlage an der Lagune – Spaziergänge unter Palmen, ruhige Atmosphäre, Erholung für Paare und Familien, alles bequem erreichbar",
]
PAIRS = [[0, 1], [2, 3], [4, 5], [6, 0]]
OUT = "/tmp/album_de"


def data_url(im: Image.Image) -> str:
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def quad(photos: list[bytes]) -> Image.Image:
    """Как quad_2x2_vertical.run: TL 537x672, TR 538x672, BL 537x673, BR 538x673, швы 5 px."""
    sep, w, h = 5, qv.CANVAS_W, qv.CANVAS_H
    lw, rw = (w - sep) // 2, w - sep - (w - sep) // 2
    th, bh = (h - sep) // 2, h - sep - (h - sep) // 2
    c = Image.new("RGB", (w, h), (255, 255, 255))
    c.paste(qv._crop_cover(photos[0], lw, th), (0, 0))
    c.paste(qv._crop_cover(photos[1], rw, th), (lw + sep, 0))
    c.paste(qv._crop_cover(photos[2], lw, bh), (0, th + sep))
    c.paste(qv._crop_cover(photos[3], rw, bh), (lw + sep, th + sep))
    return c


async def render(client: httpx.AsyncClient, body: dict) -> Image.Image:
    r = await client.post(f"{R}/render", json=body)
    r.raise_for_status()
    return Image.open(io.BytesIO(r.content)).convert("RGB")


async def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    async with httpx.AsyncClient(timeout=90) as client:
        photos = [(await client.get(u)).content for u in PHOTOS]
        cover = quad(photos[:4])
        cover = await render(client, {"template_id": "c475569-4x5", "text": PLAQUE,
                                      "background_image_url": data_url(cover),
                                      "overrides": {"font": {"weight": 500}}})
        cover = await render(client, {
            "template_id": "link-comment-red", "text": STAMP, "background_image_url": data_url(cover),
            "overrides": {"position": {"anchor": {"h": "right", "v": "bottom"}, "margin_x": 0, "margin_y": 0},
                          "pill": {"fill": "rgba(249,245,242,0.69)", "text_fill": "#000000",
                                   "emoji_tint": "#000000"}}})
        cover.save(f"{OUT}/slide-1.png")
        for i, ((a, b), text) in enumerate(zip(PAIRS, FEATURES), start=2):
            ps._draw_pill(ps._build_paired_canvas(photos[a], photos[b]), text).save(f"{OUT}/slide-{i}.png")
    print("ok", sorted(os.listdir(OUT)))


asyncio.run(main())
