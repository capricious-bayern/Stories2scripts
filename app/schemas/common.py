"""Common response envelope and error schema."""
from typing import TypeVar, Generic
from pydantic import BaseModel, Field
from datetime import datetime, timezone
import uuid

T = TypeVar("T")


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class ApiError(BaseModel):
    code: str
    message: str
    details: dict = Field(default_factory=dict)
    retryable: bool = False


class ApiResponse(BaseModel, Generic[T]):
    success: bool
    data: T | None = None
    error: ApiError | None = None
    request_id: str = Field(default_factory=lambda: f"req_{uuid.uuid4().hex[:12]}")
    timestamp: str = Field(default_factory=_now_iso)

    @classmethod
    def ok(cls, data: T) -> "ApiResponse[T]":
        return cls(success=True, data=data)

    @classmethod
    def fail(cls, code: str, message: str, details: dict | None = None,
             retryable: bool = False) -> "ApiResponse":
        return cls(
            success=False,
            error=ApiError(code=code, message=message,
                           details=details or {}, retryable=retryable)
        )


class PaginatedData(BaseModel, Generic[T]):
    items: list[T]
    page: int
    page_size: int
    total: int
