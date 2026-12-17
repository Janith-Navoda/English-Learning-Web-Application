import random

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_session
from app.evaluation import is_accepted
from app.models import Exercise
from app.schemas import AnswerIn, CheckResult, ExerciseOut

router = APIRouter(prefix="/exercises", tags=["exercises"])


def primary_answer(exercise: Exercise) -> str:
    return next(a.text for a in exercise.answers if a.is_primary)


def shuffled_words(sentence: str) -> list[str]:
    original = [word.strip(".,?!") for word in sentence.split()]
    words = original.copy()
    while words == original and len(set(words)) > 1:
        random.shuffle(words)
    return words


@router.get("/word-arrangement/random", response_model=ExerciseOut)
def random_exercise(
    exclude_id: int | None = None, session: Session = Depends(get_session)
) -> ExerciseOut:
    query = select(Exercise).where(Exercise.type == "word_arrangement")
    if exclude_id is not None:
        query = query.where(Exercise.id != exclude_id)

    exercise = session.scalar(query.order_by(func.random()).limit(1))
    if exercise is None:
        raise HTTPException(404, "No exercises found")

    return ExerciseOut(
        id=exercise.id,
        difficulty=exercise.difficulty,
        words=shuffled_words(primary_answer(exercise)),
    )


@router.post("/{exercise_id}/check", response_model=CheckResult)
def check_answer(
    exercise_id: int, body: AnswerIn, session: Session = Depends(get_session)
) -> CheckResult:
    exercise = session.get(Exercise, exercise_id)
    if exercise is None:
        raise HTTPException(404, "Exercise not found")

    correct = is_accepted(body.answer, [a.text for a in exercise.answers])
    return CheckResult(
        result="correct" if correct else "incorrect",
        explanation=exercise.explanation,
        correct_answer=None if correct else primary_answer(exercise),
    )