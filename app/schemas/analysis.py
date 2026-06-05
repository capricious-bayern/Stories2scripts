"""Analysis schemas."""
from pydantic import BaseModel, Field
from datetime import datetime


class CharacterOut(BaseModel):
    id: str
    name: str
    aliases: list[str] = Field(default_factory=list)
    role: str | None = None
    description: str | None = None
    first_appear_chapter: int | None = None


class RelationshipOut(BaseModel):
    id: str
    from_character_id: str = ""
    to_character_id: str = ""
    type: str
    description: str | None = None
    bidirectional: bool = True

    model_config = {"from_attributes": True, "populate_by_name": True}

    @classmethod
    def model_validate(cls, obj, **kwargs):
        if isinstance(obj, dict):
            obj = dict(obj)
            if "from" in obj and "from_character_id" not in obj:
                obj["from_character_id"] = obj.pop("from")
            if "to" in obj and "to_character_id" not in obj:
                obj["to_character_id"] = obj.pop("to")
        return super().model_validate(obj, **kwargs)


class KeyEventOut(BaseModel):
    id: str
    title: str
    chapter: int
    order: int
    summary: str
    involved_character_ids: list[str] = Field(default_factory=list)


class SceneCandidateOut(BaseModel):
    id: str
    title: str
    source_chapter: int
    summary: str
    character_ids: list[str] = Field(default_factory=list)
    score: float | None = None
    included: bool = True


class AnalysisOut(BaseModel):
    id: str
    project_id: str
    status: str
    summary: str
    characters: list[CharacterOut] = Field(default_factory=list)
    relationships: list[RelationshipOut] = Field(default_factory=list)
    key_events: list[KeyEventOut] = Field(default_factory=list)
    scene_candidates: list[SceneCandidateOut] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class AnalysisConfirmRequest(BaseModel):
    edits: dict = Field(default_factory=dict)
