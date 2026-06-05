"""Project Pydantic schemas."""
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Literal


AdaptationType = Literal["movie", "series", "short_drama", "stage"]
ProjectStage = Literal[
    "draft", "input_ready", "analyzed", "analysis_confirmed",
    "script_ready", "yaml_validated", "visual_bible_ready",
    "visual_prompts_ready", "exported"
]


class ProjectSettings(BaseModel):
    default_language: Literal["zh", "en", "both"] = "zh"
    prompt_bilingual: bool = True
    auto_validate_yaml: bool = True
    polling_interval_ms: int = 2000


class ProjectFlags(BaseModel):
    analysis_confirmed: bool = False
    script_generated: bool = False
    yaml_valid: bool = False
    visual_bible_generated: bool = False
    visual_prompts_generated: bool = False
    visual_prompts_stale: bool = False
    script_stale: bool = False


class ProjectCreate(BaseModel):
    name: str = Field(..., max_length=120)
    source_title: str | None = Field(None, max_length=120)
    adaptation_type: AdaptationType = "series"
    target_episodes: int | None = Field(None, gt=0)
    target_duration_min: int | None = Field(None, gt=0)
    tone: str | None = Field(None, max_length=60)
    note: str | None = None
    settings: ProjectSettings = Field(default_factory=ProjectSettings)


class ProjectUpdate(BaseModel):
    name: str | None = Field(None, max_length=120)
    source_title: str | None = None
    adaptation_type: AdaptationType | None = None
    target_episodes: int | None = None
    target_duration_min: int | None = None
    tone: str | None = None
    note: str | None = None
    settings: ProjectSettings | None = None
    version: int | None = None  # optimistic lock


class TaskSummary(BaseModel):
    id: str
    type: str
    status: str
    progress: int
    stage: str | None = None
    stage_label: str | None = None


class ProjectOut(BaseModel):
    id: str
    name: str
    source_title: str | None
    adaptation_type: str
    target_episodes: int | None
    target_duration_min: int | None
    tone: str | None
    note: str | None
    stage: str
    stage_progress: int = 0
    settings: ProjectSettings
    flags: ProjectFlags
    chapter_count: int
    is_example: bool
    cover_image: str | None
    active_tasks: list[TaskSummary] = Field(default_factory=list)
    version: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ProjectListItem(BaseModel):
    id: str
    name: str
    adaptation_type: str
    stage: str
    stage_progress: int = 0
    chapter_count: int
    is_example: bool
    cover_image: str | None
    note: str | None = None
    active_task_status: str | None
    updated_at: datetime

    model_config = {"from_attributes": True}
