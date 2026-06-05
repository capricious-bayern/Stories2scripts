"""Visual Bible and Prompt schemas."""
from pydantic import BaseModel, Field
from datetime import datetime


class VisualBibleGenerateRequest(BaseModel):
    language: str = "zh"
    regenerate: bool = False
    preserve_locked: bool = True


class CharacterDesignUpdate(BaseModel):
    appearance: dict | None = None
    visual_anchor: list[str] | None = None
    consistency_prompt: str | None = None
    negative_prompt: str | None = None
    prompt_zh: str | None = None
    prompt_en: str | None = None
    variants: list[dict] | None = None
    version: int | None = None


class LockRequest(BaseModel):
    fields: list[str] | None = None


class UnlockRequest(BaseModel):
    confirm: bool = False


class VisualBibleOut(BaseModel):
    id: str
    project_id: str
    status: str
    data: dict
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class VisualPromptsGenerateRequest(BaseModel):
    language: str = "both"
    scope: str = "all"
    scene_ids: list[str] | None = None
    keyframes_per_scene: int = 3
    use_locked_consistency: bool = True


class RegenerateSceneRequest(BaseModel):
    regenerate_cover: bool = True
    regenerate_keyframes: bool = True
    language: str = "both"


class RegenerateKeyframeRequest(BaseModel):
    language: str = "both"
    variant_ids: list[str] = Field(default_factory=list)


class VisualPromptOut(BaseModel):
    scene_id: str
    scene_title: str
    referenced_characters: list[str]
    referenced_locations: list[str]
    scene_cover: dict
    keyframes: list[dict]
    stale: bool
    generated_at: datetime | None
