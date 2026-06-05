"""Chapter service — text upload, parsing, CRUD."""
import re
import uuid
import chardet
from app.config import get_settings
from app.errors import FileTooLarge, UnsupportedEncoding, ParseFailed

settings = get_settings()

CHAPTER_PATTERNS = [
    r"^第[零一二三四五六七八九十百千0-9]+[章回节]",
    r"^Chapter\s+\d+",
    r"^CHAPTER\s+\d+",
    r"^[（(]?\d+[）)][\s\.]",
    r"^序[章幕]",
    r"^尾[声章]",
]


def count_words(text: str) -> int:
    """Count Chinese characters + words."""
    chinese = len(re.findall(r"[\u4e00-\u9fff]", text))
    english = len(re.findall(r"\b[a-zA-Z]+\b", text))
    return chinese + english


def detect_and_decode(raw: bytes) -> str:
    """Detect encoding and decode bytes."""
    detected = chardet.detect(raw)
    encoding = (detected.get("encoding") or "utf-8").lower()
    # Prefer utf-8 family
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        pass
    try:
        return raw.decode(encoding)
    except (UnicodeDecodeError, LookupError) as exc:
        raise UnsupportedEncoding(encoding) from exc


def validate_file_size(size_bytes: int) -> None:
    max_bytes = settings.upload_max_size_mb * 1024 * 1024
    if size_bytes > max_bytes:
        raise FileTooLarge(size_bytes / (1024 * 1024), settings.upload_max_size_mb)


def parse_chapters(raw_text: str, strategy: str = "auto",
                   hints: dict | None = None) -> list[dict]:
    """Split raw text into chapter candidates."""
    hints = hints or {}
    custom_pattern = hints.get("headingPattern")

    if custom_pattern:
        patterns = [custom_pattern]
    elif strategy == "auto":
        patterns = CHAPTER_PATTERNS
    else:
        patterns = CHAPTER_PATTERNS

    combined = "|".join(f"({p})" for p in patterns)

    lines = raw_text.splitlines()
    chapter_starts: list[tuple[int, str]] = []

    for i, line in enumerate(lines):
        stripped = line.strip()
        if stripped and re.match(combined, stripped, re.MULTILINE):
            chapter_starts.append((i, stripped))

    if not chapter_starts:
        # No headings found — single block
        raise ParseFailed("未能识别章节标题，请手动添加章节或提供自定义标题模式")

    results: list[dict] = []
    for idx, (start_line, title) in enumerate(chapter_starts):
        end_line = chapter_starts[idx + 1][0] if idx + 1 < len(chapter_starts) else len(lines)
        content = "\n".join(lines[start_line + 1:end_line]).strip()
        wc = count_words(content)
        preview = content[:120].replace("\n", " ")
        results.append({
            "temp_id": f"tmp_{uuid.uuid4().hex[:8]}",
            "title": title,
            "order": idx + 1,
            "word_count": wc,
            "preview": preview,
            "content": content,
        })

    return results
