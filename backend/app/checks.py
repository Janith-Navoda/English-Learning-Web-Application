import json
from collections import Counter

from pydantic import BaseModel

from app.ai import ask_gemini
from app.evaluation import normalize
from app.schemas import GeneratedExercise

WORD_RANGES = {"easy": (5, 7), "medium": (7, 9), "hard": (9, 12)}

REVIEW_PROMPT = """You are a strict English grammar reviewer for a learning app.
Approve an exercise only if ALL of these are true:
- every answer is grammatical, natural and has the same meaning
- the tense and word order labels match the first answer
- the explanation is correct and simple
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


def review_with_ai(items: list[GeneratedExercise]) -> dict[int, Review]:
    payload = json.dumps(
        [{"index": i, **item.model_dump()} for i, item in enumerate(items)],
        ensure_ascii=False,
    )
    prompt = REVIEW_PROMPT.format(exercises=payload)
    batch = ReviewBatch.model_validate_json(ask_gemini(prompt, ReviewBatch, 60_000))
    return {review.index: review for review in batch.reviews}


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

    approved: list[GeneratedExercise] = []
    if candidates:
        reviews = review_with_ai(candidates)
        for index, item in enumerate(candidates):
            review = reviews.get(index)
            if review and review.approved:
                approved.append(item)
            else:
                reason = review.reason if review else "not reviewed"
                rejected.append(f"{item.answers[0]} ({reason})")

    return approved, rejected