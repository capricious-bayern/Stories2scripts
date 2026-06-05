"""Seed script — creates a demo project with 3 chapters (~5000 words each) on first run."""
import asyncio
from app.db.base import AsyncSessionLocal, init_db
from app.db import repositories as repo
from app.seed_data import chapter1, chapter2, chapter3

DEMO_PROJECT_NAME = "聊斋志异·画皮"

CHAPTERS = [
    {"title": chapter1.TITLE, "order": 1, "content": chapter1.CONTENT},
    {"title": chapter2.TITLE, "order": 2, "content": chapter2.CONTENT},
    {"title": chapter3.TITLE, "order": 3, "content": chapter3.CONTENT},
]


def _count_words(text: str) -> int:
    import re
    chinese = len(re.findall(r"[\u4e00-\u9fff]", text))
    english = len(re.findall(r"\b[a-zA-Z]+\b", text))
    return chinese + english


async def seed():
    await init_db()
    async with AsyncSessionLocal() as db:
        items, _ = await repo.list_projects(db, q=DEMO_PROJECT_NAME, include_examples=False)
        if items:
            print(f"[seed] 演示项目已存在，跳过。")
            return

        proj = await repo.create_project(db, {
            "name": DEMO_PROJECT_NAME,
            "source_title": "聊斋志异",
            "adaptation_type": "movie",
            "tone": "古典/悬疑/奇幻",
            "note": "",
            "settings_json": {
                "default_language": "zh",
                "prompt_bilingual": True,
                "auto_validate_yaml": True,
            },
            "flags_json": {},
            "cover_image": None,
        })

        total_words = 0
        for ch in CHAPTERS:
            wc = _count_words(ch["content"])
            total_words += wc
            await repo.create_chapter(db, {
                "project_id": proj.id,
                "title": ch["title"],
                "order": ch["order"],
                "content": ch["content"],
                "word_count": wc,
            })

        print(f"[seed] 演示项目已创建：{proj.id}，共 {len(CHAPTERS)} 章，总字数约 {total_words}。")


if __name__ == "__main__":
    asyncio.run(seed())
