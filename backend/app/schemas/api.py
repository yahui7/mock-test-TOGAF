from typing import Literal

from pydantic import BaseModel, Field


class PracticeAnswerRequest(BaseModel):
    question_id: str
    selected_options: list[str] = Field(default_factory=list)


class ProgressUpdateRequest(BaseModel):
    mastery: Literal["unknown", "weak", "uncertain", "mastered"]


class BookmarkRequest(BaseModel):
    bookmarked: bool


class ExamAttemptCreateRequest(BaseModel):
    exam_set_id: str


class ExamAnswerRequest(BaseModel):
    selected_options: list[str] = Field(default_factory=list)
    marked: bool = False
    elapsed_seconds: int = Field(default=0, ge=0)


class ExamSubmitRequest(BaseModel):
    elapsed_seconds: int = Field(default=0, ge=0)

