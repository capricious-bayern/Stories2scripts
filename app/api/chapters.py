"""Chapter endpoints including upload and parse."""
from fastapi import APIRouter, Depends, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.base import get_db
from app.db import repositories as repo
from app.schemas.common import ApiResponse
from app.schemas.chapter import ChapterCreate, ChapterUpdate, ChapterOut, ParseRequest, ParseResult, ParsedChapter
from app.services.chapter_service import parse_chapters, detect_and_decode, validate_file_size, count_words
from app.errors import ProjectNotFound, ChapterNotFound

router = APIRouter(prefix="/api/projects/{project_id}", tags=["chapters"])


@router.post("/chapters", status_code=201)
async def create_chapter(project_id: str, body: ChapterCreate,
                         db: AsyncSession = Depends(get_db)):
    proj = await repo.get_project(db, project_id)
    if not proj:
        raise ProjectNotFound(project_id)
    wc = count_words(body.content)
    ch = await repo.create_chapter(db, {
        "project_id": project_id,
        "title": body.title,
        "order": body.order,
        "content": body.content,
        "word_count": wc,
    })
    return ApiResponse.ok(ChapterOut.model_validate(ch))


@router.get("/chapters")
async def list_chapters(project_id: str, db: AsyncSession = Depends(get_db)):
    chapters = await repo.list_chapters(db, project_id)
    return ApiResponse.ok([ChapterOut.model_validate(c) for c in chapters])


@router.put("/chapters/{chapter_id}")
async def update_chapter(project_id: str, chapter_id: str, body: ChapterUpdate,
                         db: AsyncSession = Depends(get_db)):
    ch = await repo.get_chapter(db, chapter_id)
    if not ch or ch.project_id != project_id:
        raise ChapterNotFound(chapter_id)
    update_data = body.model_dump(exclude_none=True)
    if "content" in update_data:
        update_data["word_count"] = count_words(update_data["content"])
    updated = await repo.update_chapter(db, chapter_id, update_data)
    return ApiResponse.ok(ChapterOut.model_validate(updated))


@router.delete("/chapters/{chapter_id}", status_code=204)
async def delete_chapter(project_id: str, chapter_id: str, db: AsyncSession = Depends(get_db)):
    ch = await repo.get_chapter(db, chapter_id)
    if not ch or ch.project_id != project_id:
        raise ChapterNotFound(chapter_id)
    await repo.delete_chapter(db, chapter_id)


@router.post("/chapters/parse")
async def parse_text(project_id: str, body: ParseRequest, db: AsyncSession = Depends(get_db)):
    proj = await repo.get_project(db, project_id)
    if not proj:
        raise ProjectNotFound(project_id)
    chapters = parse_chapters(body.raw_text, body.strategy, body.hints)
    parsed = [ParsedChapter(
        temp_id=c["temp_id"], title=c["title"], order=c["order"],
        word_count=c["word_count"], preview=c["preview"]
    ) for c in chapters]
    return ApiResponse.ok(ParseResult(chapters=parsed, detected_count=len(parsed)))


@router.post("/upload-text")
async def upload_text(
    project_id: str,
    file: UploadFile = File(...),
    auto_parse: bool = Form(True),
    strategy: str = Form("auto"),
    db: AsyncSession = Depends(get_db),
):
    proj = await repo.get_project(db, project_id)
    if not proj:
        raise ProjectNotFound(project_id)

    raw = await file.read()
    validate_file_size(len(raw))
    text = detect_and_decode(raw)
    total_wc = count_words(text)

    result_data = {
        "file_name": file.filename,
        "encoding": "UTF-8",
        "total_word_count": total_wc,
        "raw_text_ref": None,
        "parsed": None,
    }

    if auto_parse:
        try:
            chapters = parse_chapters(text, strategy)
            result_data["parsed"] = {
                "chapters": [{
                    "temp_id": c["temp_id"],
                    "title": c["title"],
                    "order": c["order"],
                    "word_count": c["word_count"],
                    "preview": c["preview"],
                } for c in chapters],
                "detected_count": len(chapters),
            }
        except Exception:
            result_data["parsed"] = {"chapters": [], "detected_count": 0}

    return ApiResponse.ok(result_data)
