import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, TypeAdapter
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import engine
from app.models import AcceptedAnswer, Exercise

DATA_FILE = Path(__file__).parent.parent / "data" / "word_arrangement.json"


class SeedExercise(BaseModel):
    difficulty: Literal["easy", "medium", "hard"]
    answers: list[str] = Field(min_length=1)
    explanation: str
    tense: str
    word_order: str


def seed() -> None:
    items = TypeAdapter(list[SeedExercise]).validate_python(
        json.loads(DATA_FILE.read_text(encoding="utf-8"))
    )
    added = updated = 0

    with Session(engine) as session, session.begin():
        for item in items:
            exercise = session.scalar(
                select(Exercise)
                .join(Exercise.answers)
                .where(
                    AcceptedAnswer.text == item.answers[0],
                    AcceptedAnswer.is_primary,
                )
            )
            if exercise is None:
                exercise = Exercise(
                    type="word_arrangement",
                    answers=[
                        AcceptedAnswer(text=text, is_primary=index == 0)
                        for index, text in enumerate(item.answers)
                    ],
                )
                session.add(exercise)
                added += 1
            else:
                updated += 1

            exercise.difficulty = item.difficulty
            exercise.explanation = item.explanation
            exercise.tense = item.tense
            exercise.word_order = item.word_order

    print(f"Added {added}, updated {updated} exercises.")


if __name__ == "__main__":
    seed()