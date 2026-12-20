import argparse
import logging
import threading
import time
from typing import Literal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai import ask_gemini
from app.checks import FILL_WORD_RANGES, WORD_RANGES, filter_blank_items, filter_items
from app.config import settings
from app.database import engine
from app.evaluation import normalize
from app.models import AcceptedAnswer, Exercise
from app.schemas import (
    FillBlankItem,
    GeneratedBatch,
    GeneratedExercise,
    RawFillBlank,
    RawFillBlankBatch,
)

Difficulty = Literal["easy", "medium", "hard"]

logger = logging.getLogger(__name__)
COOLDOWN_SECONDS = 300
_lock = threading.Lock()
_last_attempt: dict[tuple[str, str], float] = {}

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
- Count the words: every first answer must have exactly the stated number of words.
- Do not repeat any of these sentences: {avoid}"""

BLANK_PROMPT = """Create {count} fill in the blank exercises for English learners.
Difficulty: {difficulty} (sentences of {low} to {high} words, counting the blank; {grammar}).

Rules:
- prompt: one natural, everyday sentence with exactly one blank written as ___ . No sensitive topics.
- Test one clear grammar point. Prefer verb forms, auxiliaries, articles, prepositions and comparatives, where only one word is correct.
- Make about half of the exercises multiple choice: exactly 4 options, one correct, and three plausible but clearly wrong distractors. For the others, set options to null (the learner types the word).
- answers: every acceptable word for the blank, the most natural first. For multiple choice, only one option may match an answer.
- explanation: one short, simple grammar rule.
- tense: the name of the grammar point, for example "Present perfect" or "Articles".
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
        ask_gemini(prompt, GeneratedBatch, 60_000, attempts=3)
    ).exercises


def generate_blanks(difficulty: Difficulty, count: int, avoid: list[str]) -> list[RawFillBlank]:
    low, high = FILL_WORD_RANGES[difficulty]
    prompt = BLANK_PROMPT.format(
        count=count,
        difficulty=difficulty,
        low=low,
        high=high,
        grammar=GRAMMAR[difficulty],
        avoid=avoid,
    )
    return RawFillBlankBatch.model_validate_json(
        ask_gemini(prompt, RawFillBlankBatch, 60_000, attempts=3)
    ).exercises


def primary_sentences(session: Session) -> list[str]:
    return list(
        session.scalars(
            select(AcceptedAnswer.text)
            .join(Exercise)
            .where(AcceptedAnswer.is_primary, Exercise.type == "word_arrangement")
        )
    )


def existing_prompts(session: Session) -> list[str]:
    return list(
        session.scalars(
            select(Exercise.prompt)
            .where(Exercise.type == "fill_blank")
            .order_by(Exercise.id)
        )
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


def save_blank_exercises(
    session: Session, difficulty: Difficulty, items: list[FillBlankItem]
) -> int:
    seen = {normalize(prompt) for prompt in existing_prompts(session)}
    added = 0

    for item in items:
        key = normalize(item.prompt)
        if key in seen:
            continue
        seen.add(key)
        session.add(
            Exercise(
                type="fill_blank",
                difficulty=difficulty,
                prompt=item.prompt,
                options=item.options,
                explanation=item.explanation,
                tense=item.tense,
                answers=[
                    AcceptedAnswer(text=text, is_primary=index == 0)
                    for index, text in enumerate(item.answers)
                ],
            )
        )
        added += 1

    session.commit()
    return added


def refill(exercise_type: str, difficulty: Difficulty) -> None:
    key = (exercise_type, difficulty)
    last = _last_attempt.get(key)
    if last is not None and time.monotonic() - last < COOLDOWN_SECONDS:
        return
    if not settings.gemini_api_key or not _lock.acquire(blocking=False):
        return

    try:
        _last_attempt[key] = time.monotonic()
        with Session(engine) as session:
            if exercise_type == "fill_blank":
                avoid = existing_prompts(session)[-50:]
                raw = generate_blanks(difficulty, settings.refill_batch_size, avoid)
                approved, _ = filter_blank_items(raw, difficulty)
                save_blank_exercises(session, difficulty, approved)
            else:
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
    parser.add_argument(
        "--activity",
        choices=["word-arrangement", "fill-blank"],
        default="word-arrangement",
    )
    args = parser.parse_args()

    with Session(engine) as session:
        if args.activity == "fill-blank":
            avoid = existing_prompts(session)[-50:]
            items = generate_blanks(args.difficulty, args.count, avoid)
            approved, rejected = filter_blank_items(items, args.difficulty)
            added = save_blank_exercises(session, args.difficulty, approved)
        else:
            avoid = primary_sentences(session)[-50:]
            items = generate(args.difficulty, args.count, avoid)
            approved, rejected = filter_items(items, args.difficulty)
            added = save_exercises(session, args.difficulty, approved)

    print(f"Generated {len(items)}, approved {len(approved)}, saved {added}.")
    for line in rejected:
        print("Rejected:", line)


if __name__ == "__main__":
    main()