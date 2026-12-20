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
    tense: str | None = None
    word_order: str | None = None
    mistake: str | None = None
    correct_answer: str | None = None


class GeneratedExercise(BaseModel):
    answers: list[str] = Field(min_length=1)
    explanation: str
    tense: str = Field(max_length=50)
    word_order: str = Field(max_length=150)


class GeneratedBatch(BaseModel):
    exercises: list[GeneratedExercise]