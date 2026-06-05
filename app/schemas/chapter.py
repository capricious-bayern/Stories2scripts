"""Chapter schemas."""
from pydantic import BaseModel, Field
from datetime import datetime


class ChapterCreate(BaseModel):
    title: str = Field(..., max_length=200)
    content: str = ""
    order: int = Field(0, ge=0)


class ChapterUpdate(BaseModel):
    title: str | None = Field(None, max_length=200)
    content: str | None = None
    order: int | None = Field(None, ge=0)


class ChapterOut(BaseModel):
    id: str
    project_id: str
    title: str
    order: int
    word_count: int
    content: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ParsedChapter(BaseModel):
    temp_id: str
    title: str
    order: int
    word_count: int
    preview: str


class ParseRequest(BaseModel):
    raw_text: str
    strategy: str = "auto"
    hints: dict = Field(default_factory=dict)


class ParseResult(BaseModel):
    chapters: list[ParsedChapter]
    detected_count: int
