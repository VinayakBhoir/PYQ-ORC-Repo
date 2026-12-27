from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Paper(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    id: str | None = Field(None, pattern=r"^[A-Z0-9-]+$")
    exam: str = Field(min_length=1)
    stage: str | None = None
    year: int = Field(ge=1900, le=2100)
    exam_date: date | None = None
    name: str = Field(min_length=1)
    booklet_set: str | None = None
    shift: str | None = None
    mode: Literal["omr", "cbt", "descriptive"] | None = None
    duration_mins: int | None = Field(None, gt=0)
    total_questions: int | None = Field(None, gt=0)
    total_marks: float | None = Field(None, gt=0)
    marks_per_question: float | None = Field(None, ge=0)
    negative_marks: float | None = Field(None, ge=0)
    is_qualifying: bool = False
    source_file: str | None = None
    source_url: str | None = None

    @model_validator(mode="before")
    @classmethod
    def blank_to_none(cls, data):
        """HTML forms send '' for empty boxes."""
        return {k: v for k, v in data.items() if str(v).strip() != ""}