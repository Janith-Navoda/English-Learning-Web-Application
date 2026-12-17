import argparse
from typing import Literal

from google import genai
from google.genai import types
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.database import engine
from app.evaluation import normalize
from app.models import AcceptedAnswer, Exercise

Difficulty = Literal["easy", "medium", "hard"]

LEVELS = {
    "easy": "5 to 7 words, present or past simple",
    "medium": "7 to 9 words, continuous, perfect or modal verbs",
    "hard": "9 to 12 words, conditionals, passive or relative clauses",
}

PROMPT = """Create {count} word arrangement exercises for English learners.
Difficulty: {difficulty} ({level}).

Rules:
- Natural, everyday English. No sensitive topics.
- answers: every correct order of the same words. Put the most natural first.
- explanation: one short, simple grammar rule.
- tense: the name of the tense or structure.
- word_order: the pattern, for example "Subject + verb + object + time".
- Do not repeat any of these sentences: {avoid}"""


class GeneratedExercise(BaseModel):
    answers: list[str] = Field(min_length=1)
    explanation: str
    tense: str = Field(max_length=50)
    word_order: str = Field(max_length=150)


class GeneratedBatch(BaseModel):
    exercises: list[GeneratedExercise]


def generate(difficulty: Difficulty, count: int, avoid: list[str]) -> list[GeneratedExercise]:
    prompt = PROMPT.format(
        count=count, difficulty=difficulty, level=LEVELS[difficulty], avoid=avoid
    )
    with genai.Client(
        api_key=settings.gemini_api_key,
        http_options=types.HttpOptions(timeout=60_000),
    ) as client:
        response = client.models.generate_content(
            model=settings.gemini_model,
            contents=prompt,
            config={
                "response_mime_type": "application/json",
                "response_json_schema": GeneratedBatch.model_json_schema(),
            },
        )
    return GeneratedBatch.model_validate_json(response.text).exercises


def primary_sentences(session: Session) -> list[str]:
    return list(
        session.scalars(select(AcceptedAnswer.text).where(AcceptedAnswer.is_primary))
    )


def save_exercises(
    session: Session, difficulty: Difficulty, items: list[GeneratedExercise]
) -> int:
    seen = {normalize(text) for text in primary_sentences(session)}
    added = 0

    for item in items:
        key = normalize(item.answers[0])
        if key in seen:
            continue
        seen.add(key)
        session.add(
            Exercise(
                type="word_arrangement",
                difficulty=difficulty,
                explanation=item.explanation,
                tense=item.tense,
                word_order=item.word_order,
                answers=[
                    AcceptedAnswer(text=text, is_primary=index == 0)
                    for index, text in enumerate(item.answers)
                ],
            )
        )
        added += 1

    session.commit()
    return added


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("difficulty", choices=list(LEVELS))
    parser.add_argument("count", type=int, nargs="?", default=10)
    args = parser.parse_args()

    with Session(engine) as session:
        avoid = primary_sentences(session)[-50:]
        items = generate(args.difficulty, args.count, avoid)
        added = save_exercises(session, args.difficulty, items)

    print(f"Added {added} of {len(items)} generated exercises.")


if __name__ == "__main__":
    main()