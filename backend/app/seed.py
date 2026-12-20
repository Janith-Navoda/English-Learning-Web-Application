import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, TypeAdapter
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import engine
from app.models import AcceptedAnswer, Exercise, Scenario
from app.schemas import FillBlankItem

DATA_DIR = Path(__file__).parent.parent / "data"
Difficulty = Literal["easy", "medium", "hard"]


class SeedWordArrangement(BaseModel):
    difficulty: Difficulty
    answers: list[str] = Field(min_length=1)
    explanation: str
    tense: str
    word_order: str


class SeedFillBlank(FillBlankItem):
    difficulty: Difficulty


def load[T: BaseModel](filename: str, model: type[T]) -> list[T]:
    text = (DATA_DIR / filename).read_text(encoding="utf-8")
    return TypeAdapter(list[model]).validate_python(json.loads(text))


def new_answers(texts: list[str]) -> list[AcceptedAnswer]:
    return [
        AcceptedAnswer(text=text, is_primary=index == 0)
        for index, text in enumerate(texts)
    ]


def seed_word_arrangement(session: Session) -> tuple[int, int]:
    added = updated = 0
    for item in load("word_arrangement.json", SeedWordArrangement):
        exercise = session.scalar(
            select(Exercise)
            .join(Exercise.answers)
            .where(
                Exercise.type == "word_arrangement",
                AcceptedAnswer.text == item.answers[0],
                AcceptedAnswer.is_primary,
            )
        )
        if exercise is None:
            exercise = Exercise(type="word_arrangement", answers=new_answers(item.answers))
            session.add(exercise)
            added += 1
        else:
            updated += 1

        exercise.difficulty = item.difficulty
        exercise.explanation = item.explanation
        exercise.tense = item.tense
        exercise.word_order = item.word_order
    return added, updated


def seed_fill_blank(session: Session) -> tuple[int, int]:
    added = updated = 0
    for item in load("fill_blank.json", SeedFillBlank):
        exercise = session.scalar(
            select(Exercise).where(
                Exercise.type == "fill_blank", Exercise.prompt == item.prompt
            )
        )
        if exercise is None:
            exercise = Exercise(type="fill_blank", answers=new_answers(item.answers))
            session.add(exercise)
            added += 1
        else:
            updated += 1

        exercise.difficulty = item.difficulty
        exercise.prompt = item.prompt
        exercise.options = item.options
        exercise.explanation = item.explanation
        exercise.tense = item.tense
    return added, updated

class SeedScenario(BaseModel):
    slug: str
    title: str
    description: str


def seed_scenarios(session: Session) -> tuple[int, int]:
    added = updated = 0
    for item in load("scenarios.json", SeedScenario):
        scenario = session.scalar(select(Scenario).where(Scenario.slug == item.slug))
        if scenario is None:
            scenario = Scenario(slug=item.slug)
            session.add(scenario)
            added += 1
        else:
            updated += 1

        scenario.title = item.title
        scenario.description = item.description
    return added, updated

def seed() -> None:
    with Session(engine) as session, session.begin():
        for label, (added, updated) in [
            ("Word arrangement", seed_word_arrangement(session)),
            ("Fill in the blanks", seed_fill_blank(session)),
            ("Scenarios", seed_scenarios(session)),
        ]:
            print(f"{label}: added {added}, updated {updated}.")


if __name__ == "__main__":
    seed()