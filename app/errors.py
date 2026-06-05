"""Unified error codes and exception classes (matches FRONTEND_API.md §0.3)."""
from fastapi import HTTPException


class AppError(Exception):
    """Base application error."""
    def __init__(self, code: str, message: str, status_code: int = 400,
                 details: dict | None = None, retryable: bool = False):
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details or {}
        self.retryable = retryable
        super().__init__(message)


# ── Project / Chapter ──────────────────────────────────────────────────────
class ProjectNotFound(AppError):
    def __init__(self, project_id: str = ""):
        super().__init__("PROJECT_NOT_FOUND", f"Project not found: {project_id}", 404)


class ChapterNotFound(AppError):
    def __init__(self, chapter_id: str = ""):
        super().__init__("CHAPTER_NOT_FOUND", f"Chapter not found: {chapter_id}", 404)


class ChapterCountInsufficient(AppError):
    def __init__(self, current: int, required: int = 3):
        super().__init__(
            "CHAPTER_COUNT_INSUFFICIENT",
            f"At least {required} chapters required (current: {current})",
            409, {"current": current, "required": required}
        )


# ── Upload / Parse ─────────────────────────────────────────────────────────
class UploadFailed(AppError):
    def __init__(self, reason: str = ""):
        super().__init__("UPLOAD_FAILED", f"Upload failed: {reason}", 400, retryable=True)


class FileTooLarge(AppError):
    def __init__(self, size_mb: float, max_mb: int):
        super().__init__("FILE_TOO_LARGE", f"File {size_mb:.1f}MB exceeds {max_mb}MB limit", 413,
                         {"size_mb": size_mb, "max_mb": max_mb})


class UnsupportedEncoding(AppError):
    def __init__(self, encoding: str = ""):
        super().__init__("UNSUPPORTED_ENCODING", f"Unsupported file encoding: {encoding}", 400)


class ParseFailed(AppError):
    def __init__(self, reason: str = ""):
        super().__init__("PARSE_FAILED", f"Chapter parse failed: {reason}", 400, retryable=True)


# ── AI / Task ─────────────────────────────────────────────────────────────
class TaskFailed(AppError):
    def __init__(self, reason: str = ""):
        super().__init__("TASK_FAILED", f"AI task failed: {reason}", 500, retryable=True)


class ModelUnparseable(AppError):
    def __init__(self, reason: str = ""):
        super().__init__("MODEL_UNPARSEABLE", f"Model output could not be parsed: {reason}", 500,
                         retryable=True)


class LLMServiceUnavailable(AppError):
    def __init__(self):
        super().__init__(
            "LLM_SERVICE_UNAVAILABLE",
            "AI service is currently unavailable. Please try again later.",
            503, retryable=True
        )


class PreconditionFailed(AppError):
    def __init__(self, message: str = ""):
        super().__init__("PRECONDITION_FAILED", message or "Precondition not met", 409)


# ── YAML ──────────────────────────────────────────────────────────────────
class YamlInvalid(AppError):
    def __init__(self, issues: list | None = None):
        super().__init__("YAML_INVALID", "YAML validation failed", 422,
                         {"issues": issues or []})


class RepairFailed(AppError):
    def __init__(self, reason: str = ""):
        super().__init__("REPAIR_FAILED", f"YAML repair failed: {reason}", 422, retryable=True)


# ── Export / Schema ────────────────────────────────────────────────────────
class ExportFailed(AppError):
    def __init__(self, reason: str = ""):
        super().__init__("EXPORT_FAILED", f"Export failed: {reason}", 500, retryable=True)


class SchemaLoadFailed(AppError):
    def __init__(self):
        super().__init__("SCHEMA_LOAD_FAILED", "Failed to load schema document", 500, retryable=True)


# ── Conflict ─────────────────────────────────────────────────────────────
class ConflictError(AppError):
    def __init__(self, message: str = "Version conflict"):
        super().__init__("CONFLICT", message, 409)


class ValidationError(AppError):
    def __init__(self, message: str = "", details: dict | None = None):
        super().__init__("VALIDATION_ERROR", message or "Validation failed", 400, details)
