import argparse
from typing import Literal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai import ask_gemini
from app.checks import WORD_RANGES, filter_items
from app.database import engine
from app.evaluation import normalize
from app.models import AcceptedAnswer, Exercise
from app.schemas import GeneratedBatch, GeneratedExercise

import logging
import threading
import time

from app.config import settings

Difficulty = Literal["easy", "medium", "hard"]

logger = logging.getLogger(__name__)
COOLDOWN_SECONDS = 300
_lock = threading.Lock()
_last_attempt: dict[str, float] = {}

GRAMMAR = {
    "easy": "present or past simple",
    "medium": "continuous, perfect or modal verbs",
    "hard": "conditionals, passive or relative clauses",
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


def generate(difficulty: Difficulty, count: int, avoid: list[str]) -> list[GeneratedExercise]:
    low, high = WORD_RANGES[difficulty]
    prompt = PROMPT.format(
        count=count,
        difficulty=difficulty,
        level=f"{low} to {high} words, {GRAMMAR[difficulty]}",
        avoid=avoid,
    )
    return GeneratedBatch.model_validate_json(
        ask_gemini(prompt, GeneratedBatch, 60_000)
    ).exercises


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

def refill(difficulty: Difficulty) -> None:
    last = _last_attempt.get(difficulty)
    if last is not None and time.monotonic() - last < COOLDOWN_SECONDS:
        return
    if not settings.gemini_api_key or not _lock.acquire(blocking=False):
        return

    try:
        _last_attempt[difficulty] = time.monotonic()
        with Session(engine) as session:
            avoid = primary_sentences(session)[-50:]
            items = generate(difficulty, settings.refill_batch_size, avoid)
            approved, _ = filter_items(items, difficulty)
            save_exercises(session, difficulty, approved)
    except Exception:
        logger.exception("Refill failed")
    finally:
        _lock.release()

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("difficulty", choices=list(GRAMMAR))
    parser.add_argument("count", type=int, nargs="?", default=10)
    args = parser.parse_args()

    with Session(engine) as session:
        avoid = primary_sentences(session)[-50:]
        items = generate(args.difficulty, args.count, avoid)
        approved, rejected = filter_items(items, args.difficulty)
        added = save_exercises(session, args.difficulty, approved)

    print(f"Generated {len(items)}, approved {len(approved)}, saved {added}.")
    for line in rejected:
        print("Rejected:", line)


if __name__ == "__main__":
    main()