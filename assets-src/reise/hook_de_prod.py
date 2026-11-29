"""Рилс Vinpearl Phu Quoc (reel_job 4fd920d7, шаблон 1 + хук «Разрыв бумаги») на немецком.

Запускается ВНУТРИ content_factory_backend на проде тем же кодом, что собирал оригинал:
assembly.build_reel (template_v1) и hooks.apply_hook (paper_phone). Отличия от оригинала:
- плашки на немецком (подменён только build_badge_texts, раскладка и шаблон те же);
- B-roll тот же клип из Drive, что у оригинала (broll_drive_file_id задачи);
- карточки менеджера нет, вместо неё та же пилюля слогана с текстом и призывом;
- ролик не кладётся в хранилище рилсов: save_reel_files подменён записью в /tmp.
В базу не пишет, ничего не публикует. Результат: /tmp/hook_de/paper_de.mp4.

    docker cp hook_de_prod.py content_factory_backend:/tmp/ && \
    docker exec -w /app -e PYTHONPATH=/app content_factory_backend python /tmp/hook_de_prod.py
"""
import os
import shutil
import subprocess
from uuid import UUID

import httpx

from sqlalchemy import select

from app.db.session import SyncSession
from app.models.reels import ReelConfig, ReelJob
from app.services.reels import assembly, hooks
from app.services.reels import fields as fields_mod

JOB = "4fd920d7-64e6-4556-a710-7d6f6f53eb20"
OUT = "/tmp/hook_de"
FILL = "#334155"  # цвет плашек оригинала (палитра тенанта)
BADGES = {
    "badge1": "**🇻🇳 Vietnam 🍜🥢 Phu Quoc**\n🔥 1.700 € p. P. mit Frühstück",
    "badge2": "🏝️ Vinpearl Resort Phu Quoc 5*\n**✈️ Abflug 28.10. ab Warschau und Chișinău 10 Nächte**",
    "stars": None,
}
SLOGAN = "Nur noch wenige Plätze in die Sonne 🌴\n**Jetzt anfragen**"


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    with SyncSession() as db:
        job = db.get(ReelJob, UUID(JOB))
        photos, clip_id = list(job.source_photos), job.broll_drive_file_id
        cfg = db.execute(select(ReelConfig).where(ReelConfig.tenant_id == job.tenant_id)).scalar_one()
        from app.tasks.reposting import _get_service_account_json
        sa = _get_service_account_json(db)
        parent = cfg.google_drive_parent_folder_id

    from app.services.google_drive import GoogleDriveService
    drive = GoogleDriveService(sa).service

    fields_mod.build_badge_texts = lambda *a, **k: dict(BADGES)
    assembly.pick_broll_clip = lambda vids, *a, **k: next(v for v in vids if v["id"] == clip_id)
    assembly.save_reel_files = lambda job_id, video, thumb: shutil.copy(video, f"{OUT}/reel_de.mp4")

    assembly.build_reel(
        job_id="de-landing", caption="", photos=photos, drive_service=drive,
        drive_parent_folder_id=parent, credentials={}, manager_card_url=None,
        template_key="template_v1", card_timing="whole", badge_fill=FILL,
        fields={"country": "Вєтнам", "city": "Фукуок"})
    reel = f"{OUT}/reel_de.mp4"

    # пилюля слогана там, где у оригинала стоял слоган над карточкой, последние 3,5 с
    tpl = assembly.templates_mod.get_template("template_v1")
    total = float(tpl["durations"]["total"])
    r = httpx.post(f"{assembly.TEMPLATE_RENDERER_URL}/render", json={
        "template_id": tpl["badges"]["blue_template"], "text": SLOGAN, "transparent": True,
        "overrides": {"position": {"anchor": {"h": "center", "v": "bottom"}, "margin_y": 330},
                      "pill": {"fill": FILL}}}, timeout=90)
    r.raise_for_status()
    open(f"{OUT}/slogan.png", "wb").write(r.content)
    assembly.apply_slogan_pill(reel, f"{OUT}/reel_de_sl.mp4", png=f"{OUT}/slogan.png",
                               enable=f"between(t,{total - 3.5:g},{total:g})")
    hooks.apply_hook(f"{OUT}/reel_de_sl.mp4", "paper_phone", f"{OUT}/paper_de.mp4")
    subprocess.run(["ls", "-la", OUT], check=False)


main()
