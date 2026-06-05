"""Task schemas."""
from pydantic import BaseModel
from datetime import datetime
from typing import Literal

TaskStatus = Literal["pending", "running", "succeeded", "failed", "canceled"]
TaskType = Literal[
    "analysis", "script_generate",
    "visual_bible_generate", "visual_prompts_generate", "yaml_repair"
]


class TaskOut(BaseModel):
    id: str
    project_id: str
    type: str
    status: str
    progress: int
    stage: str | None
    stage_label: str | None
    cancelable: bool
    result: dict | None
    error: dict | None
    started_at: datetime | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class TaskCreateResponse(BaseModel):
    task_id: str
    type: str
    status: str = "pending"
