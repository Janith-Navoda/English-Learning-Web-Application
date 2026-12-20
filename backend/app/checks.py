import json
from collections import Counter
from collections.abc import Callable

from pydantic import BaseModel, ValidationError

from app.ai import ask_gemini
from app.evaluation import normalize
from app.schemas import FillBlankItem, GeneratedExercise, RawFillBlank

WORD_RANGES = {"easy": (5, 7), "medium": (7, 9), "hard": (9, 12)}
FILL_WORD_RANGES = {"easy": (5, 8), "medium": (7, 10), "hard": (9, 13)}

REVIEW_PROMPT = """You are a strict English grammar reviewer for a learning app.
Approve an exercise only if ALL of these are true:
- every answer is grammatical, natural and has the same meaning
- the tense and word order labels match the first answer
- the explanation is correct and simple
Give a short reason for every exercise.

Exercises (JSON): {exercises}"""

BLANK_REVIEW_PROMPT = """You are a strict English grammar reviewer for a learning app.
Each exercise is a sentence with one blank (___), optional multiple-choice options, and accepted answers.
Approve an exercise only if ALL of these are true:
- filling the blank with any accepted answer gives a grammatical, natural sentence
- no other option (or, when there are no options, no other common word) also gives a correct sentence, unless it is an accepted answer
- the grammar label and the explanation are correct and simple
Give a short reason for every exercise.

Exercises (JSON): {exercises}"""


class Review(BaseModel):
    index: int
    approved: bool
    reason: str


class ReviewBatch(BaseModel):
    reviews: list[Review]


def words_of(sentence: str) -> list[str]:
    return normalize(sentence).split()


def structural_problem(item: GeneratedExercise, difficulty: str) -> str | None:
    first = words_of(item.answers[0])
    low, high = WORD_RANGES[difficulty]
    if not low <= len(first) <= high:
        return f"{len(first)} words, expected {low} to {high}"
    for answer in item.answers[1:]:
        if Counter(words_of(answer)) != Counter(first):
            return f"different words in alternative: {answer}"
    if not item.explanation.strip():
        return "empty explanation"
    return None


def blank_problem(item: FillBlankItem, difficulty: str) -> str | None:
    count = len(words_of(item.prompt))
    low, high = FILL_WORD_RANGES[difficulty]
    if not low <= count <= high:
        return f"{count} words, expected {low} to {high}"
    if item.options is not None:
        if len(item.options) != 4:
            return "multiple choice needs exactly 4 options"
        if len({normalize(option) for option in item.options}) != len(item.options):
            return "duplicate options"
    if any(len(words_of(answer)) > 2 for answer in item.answers):
        return "answer is too long"
    if not item.explanation.strip():
        return "empty explanation"
    return None


def review_with_ai(
    items: list[BaseModel], template: str = REVIEW_PROMPT
) -> dict[int, Review]:
    payload = json.dumps(
        [{"index": i, **item.model_dump()} for i, item in enumerate(items)],
        ensure_ascii=False,
    )
    prompt = template.format(exercises=payload)
    batch = ReviewBatch.model_validate_json(ask_gemini(prompt, ReviewBatch, 60_000, attempts=3))
    return {review.index: review for review in batch.reviews}


def apply_review(
    candidates: list, template: str, label: Callable
) -> tuple[list, list[str]]:
    approved: list = []
    rejected: list[str] = []
    reviews = review_with_ai(candidates, template) if candidates else {}

    for index, item in enumerate(candidates):
        review = reviews.get(index)
        if review and review.approved:
            approved.append(item)
        else:
            reason = review.reason if review else "not reviewed"
            rejected.append(f"{label(item)} ({reason})")

    return approved, rejected


def filter_items(
    items: list[GeneratedExercise], difficulty: str
) -> tuple[list[GeneratedExercise], list[str]]:
    rejected: list[str] = []
    candidates: list[GeneratedExercise] = []

    for item in items:
        problem = structural_problem(item, difficulty)
        if problem:
            rejected.append(f"{item.answers[0]} ({problem})")
        else:
            candidates.append(item)

    approved, review_rejected = apply_review(
        candidates, REVIEW_PROMPT, lambda item: item.answers[0]
    )
    return approved, rejected + review_rejected


def filter_blank_items(
    raw_items: list[RawFillBlank], difficulty: str
) -> tuple[list[FillBlankItem], list[str]]:
    rejected: list[str] = []
    candidates: list[FillBlankItem] = []

    for raw in raw_items:
        try:
            item = FillBlankItem.model_validate(raw.model_dump())
        except ValidationError as error:
            rejected.append(f"{raw.prompt} ({error.errors()[0]['msg']})")
            continue

        problem = blank_problem(item, difficulty)
        if problem:
            rejected.append(f"{item.prompt} ({problem})")
        else:
            candidates.append(item)

    approved, review_rejected = apply_review(
        candidates, BLANK_REVIEW_PROMPT, lambda item: item.prompt
    )
    return approved, rejected + review_rejected