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


def seed() -> None:
    items = TypeAdapter(list[SeedExercise]).validate_python(
        json.loads(DATA_FILE.read_text(encoding="utf-8"))
    )
    added = 0

    with Session(engine) as session, session.begin():
        for item in items:
            exists = session.scalar(
                select(AcceptedAnswer.id).where(
                    AcceptedAnswer.text == item.answers[0],
                    AcceptedAnswer.is_primary,
                )
            )
            if exists:
                continue

            session.add(
                Exercise(
                    type="word_arrangement",
                    difficulty=item.difficulty,
                    explanation=item.explanation,
                    answers=[
                        AcceptedAnswer(text=text, is_primary=index == 0)
                        for index, text in enumerate(item.answers)
                    ],
                )
            )
            added += 1

    print(f"Added {added} exercises.")


if __name__ == "__main__":
    seed()