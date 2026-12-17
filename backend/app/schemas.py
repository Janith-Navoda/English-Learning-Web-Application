from typing import Literal

from pydantic import BaseModel, Field


class ExerciseOut(BaseModel):
    id: int
    difficulty: str
    words: list[str]


class AnswerIn(BaseModel):
    answer: str = Field(min_length=1, max_length=500)


class CheckResult(BaseModel):
    result: Literal["correct", "incorrect", "changed_meaning", "needs_review"]
    explanation: str
    correct_answer: str | None = None