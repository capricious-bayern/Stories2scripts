"""Script and YAML schemas."""
from pydantic import BaseModel, Field
from datetime import datetime


class ScriptGenerateRequest(BaseModel):
    structure: str = "three_act"
    episode_count: int | None = None
    language: str = "zh"
    include_quality_report: bool = True


class YamlSaveRequest(BaseModel):
    yaml: str
    version: int
    do_validate: bool = True  # renamed from 'validate' to avoid shadowing BaseModel.validate


class YamlValidateRequest(BaseModel):
    use_stored: bool = True
    yaml: str | None = None


class ValidationIssueOut(BaseModel):
    code: str
    severity: str
    path: str | None
    line: int | None
    column: int | None
    message: str
    suggestion: str | None


class YamlValidationOut(BaseModel):
    valid: bool
    issues: list[ValidationIssueOut] = Field(default_factory=list)
    summary: dict = Field(default_factory=dict)


class RepairRequest(BaseModel):
    use_stored: bool = True
    scope: list[str] = Field(default_factory=lambda: ["syntax", "schema", "refs"])


class ScriptOut(BaseModel):
    id: str
    project_id: str
    version: int
    yaml: str
    document: dict
    quality_report: dict | None
    validation: YamlValidationOut | None
    yaml_dirty: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
