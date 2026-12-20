import random
from collections.abc import Callable
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ai import AnswerEvaluator, get_evaluator
from app.config import settings
from app.database import get_session
from app.evaluation import is_accepted, same_words
from app.generator import Difficulty, refill
from app.models import Exercise, ExerciseReport
from app.schemas import AnswerIn, CheckResult, ExerciseOut

router = APIRouter(prefix="/exercises", tags=["exercises"])


def get_refiller() -> Callable[..., None]:
    return refill


def primary_answer(exercise: Exercise) -> str:
    return next(a.text for a in exercise.answers if a.is_primary)


def shuffled_words(sentence: str) -> list[str]:
    original = [word.strip(".,?!") for word in sentence.split()]
    words = original.copy()
    while words == original and len(set(words)) > 1:
        random.shuffle(words)
    return words


def pick_exercise(
    session: Session, difficulty: str | None, seen: list[int]
) -> Exercise | None:
    hidden = (
        select(ExerciseReport.exercise_id)
        .group_by(ExerciseReport.exercise_id)
        .having(func.count() >= settings.report_limit)
    )
    base = select(Exercise).where(
        Exercise.type == "word_arrangement", Exercise.id.not_in(hidden)
    )
    if difficulty:
        base = base.where(Exercise.difficulty == difficulty)

    unseen = base.where(Exercise.id.not_in(seen)) if seen else base
    exercise = session.scalar(unseen.order_by(func.random()).limit(1))
    if exercise or not seen:
        return exercise

    # Everything has been seen: reuse the one seen longest ago.
    existing = set(session.scalars(base.with_only_columns(Exercise.id)))
    oldest = next((item for item in seen if item in existing), None)
    return session.get(Exercise, oldest) if oldest else None


def needs_refill(session: Session, difficulty: str, seen: list[int]) -> bool:
    pool = (
        select(func.count())
        .select_from(Exercise)
        .where(Exercise.type == "word_arrangement", Exercise.difficulty == difficulty)
    )
    total = session.scalar(pool)
    unseen = session.scalar(pool.where(Exercise.id.not_in(seen)))
    return unseen < settings.refill_threshold and total < settings.max_per_difficulty


@router.get("/word-arrangement/random", response_model=ExerciseOut)
def random_exercise(
    background_tasks: BackgroundTasks,
    seen: Annotated[list[int] | None, Query(max_length=300)] = None,
    difficulty: Difficulty | None = None,
    session: Session = Depends(get_session),
    refiller: Callable[..., None] = Depends(get_refiller),
) -> ExerciseOut:
    seen = seen or []
    exercise = pick_exercise(session, difficulty, seen)
    if exercise is None:
        raise HTTPException(404, "No exercises found")

    if needs_refill(session, exercise.difficulty, [*seen, exercise.id]):
        background_tasks.add_task(refiller, exercise.difficulty)

    return ExerciseOut(
        id=exercise.id,
        difficulty=exercise.difficulty,
        words=shuffled_words(primary_answer(exercise)),
    )


@router.post("/{exercise_id}/check", response_model=CheckResult)
def check_answer(
    exercise_id: int,
    body: AnswerIn,
    session: Session = Depends(get_session),
    evaluator: AnswerEvaluator = Depends(get_evaluator),
) -> CheckResult:
    exercise = session.get(Exercise, exercise_id)
    if exercise is None:
        raise HTTPException(404, "Exercise not found")

    target = primary_answer(exercise)
    mistake = None

    if is_accepted(body.answer, [a.text for a in exercise.answers]):
        result = "correct"
    elif not same_words(body.answer, target):
        result = "incorrect"
        mistake = "Use every word from the exercise exactly once."
    else:
        verdict = evaluator.evaluate(target, body.answer)
        result = verdict.result
        mistake = None if result == "correct" else verdict.explanation

    return CheckResult(
        result=result,
        explanation=exercise.explanation,
        tense=exercise.tense,
        word_order=exercise.word_order,
        mistake=mistake,
        correct_answer=None if result == "correct" else target,
    )


@router.post("/{exercise_id}/report", status_code=204)
def report_exercise(
    exercise_id: int, session: Session = Depends(get_session)
) -> None:
    if session.get(Exercise, exercise_id) is None:
        raise HTTPException(404, "Exercise not found")
    session.add(ExerciseReport(exercise_id=exercise_id))
    session.commit()