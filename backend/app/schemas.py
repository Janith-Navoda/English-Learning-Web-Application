from typing import Literal

from pydantic import BaseModel, Field, ConfigDict

from typing import Literal, Self

from pydantic import BaseModel, Field, model_validator

from app.evaluation import normalize


class ExerciseOut(BaseModel):
    id: int
    type: str
    difficulty: str
    words: list[str] | None = None
    prompt: str | None = None
    options: list[str] | None = None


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

BLANK = "___"


class FillBlankItem(BaseModel):
    prompt: str
    options: list[str] | None = None
    answers: list[str] = Field(min_length=1)
    explanation: str
    tense: str = Field(max_length=50)

    @model_validator(mode="after")
    def check_blank_and_options(self) -> Self:
        if self.prompt.count(BLANK) != 1:
            raise ValueError("prompt needs exactly one ___")
        if self.options is not None:
            accepted = {normalize(answer) for answer in self.answers}
            correct = [o for o in self.options if normalize(o) in accepted]
            if len(self.options) < 2 or len(correct) != 1:
                raise ValueError("options need exactly one correct choice")
        return self


class RawFillBlank(BaseModel):
    prompt: str
    options: list[str] | None
    answers: list[str]
    explanation: str
    tense: str


class RawFillBlankBatch(BaseModel):
    exercises: list[RawFillBlank]

class ScenarioOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    slug: str
    title: str
    description: str


class TurnOut(BaseModel):
    position: int
    partner_line: str
    exercise: ExerciseOut


class ConversationOut(BaseModel):
    id: int
    title: str
    difficulty: str
    turns: list[TurnOut]