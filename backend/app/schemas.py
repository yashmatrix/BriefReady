from __future__ import annotations

from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ProjectType(str, Enum):
    auto = "auto"
    website = "website"
    app = "app"
    design = "design"
    content = "content"


class Status(str, Enum):
    confirmed = "Confirmed"
    unclear = "Unclear"
    missing = "Missing"


class Polarity(str, Enum):
    required = "required"
    excluded = "excluded"
    undecided = "undecided"


class ReviewFlag(BaseModel):
    type: Literal["negation", "condition", "conflict", "tension", "fuzzy", "ai_review"]
    message: str


class ClientQuestion(BaseModel):
    key: str
    text: str
    why: str
    suggested_default: str
    priority: int = Field(ge=1, le=3)


class EvidenceItem(BaseModel):
    model_config = ConfigDict(validate_assignment=True)

    id: str
    key: str | None = None
    label: str
    kind: Literal["deliverable", "feature", "number", "vague", "decision", "missing", "constraint"]
    status: Status
    polarity: Polarity = Polarity.required
    quote: str | None = None
    start: int | None = None
    end: int | None = None
    source: str = "Request"
    reason: str
    flags: list[ReviewFlag] = Field(default_factory=list)
    questions: list[ClientQuestion] = Field(default_factory=list)
    suggested_reading: Polarity | None = None
    group_id: str | None = None
    condition: str | None = None
    edited: bool = False
    team_note: str | None = None


class ClarityScore(BaseModel):
    confirmed: int
    total: int
    vague_terms: int
    conflicts: int
    flagged: int
    undecided: int
    risk: Literal["Low", "Medium", "High"]


class AnalyzeRequest(BaseModel):
    text: str = Field(min_length=1, max_length=4000)
    project_type: ProjectType = ProjectType.auto

    @field_validator("text")
    @classmethod
    def text_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Paste a project request before analyzing it.")
        return value


class AnalyzeResponse(BaseModel):
    original_text: str
    project_type: ProjectType
    items: list[EvidenceItem]
    questions: list[ClientQuestion]
    score: ClarityScore
    quote_gate: str
    engine: str
    ai_used: bool = False
    notice: str | None = None


class ReplyRequest(BaseModel):
    original_text: str = Field(min_length=1, max_length=4000)
    project_type: ProjectType
    items: list[EvidenceItem]
    reply_text: str = Field(min_length=1, max_length=3000)

    @field_validator("reply_text")
    @classmethod
    def reply_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Paste the client's reply before applying it.")
        return value


class ReplyChange(BaseModel):
    item_id: str
    label: str
    before: str
    after: str
    previous_value: str | None = None
    new_value: str | None = None


class ReplyResponse(BaseModel):
    items: list[EvidenceItem]
    questions: list[ClientQuestion]
    before_score: ClarityScore
    after_score: ClarityScore
    changes: list[ReplyChange]
    matched_count: int
    message: str
