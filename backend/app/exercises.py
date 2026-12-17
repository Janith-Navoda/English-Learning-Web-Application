import random

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_session
from app.evaluation import is_accepted
from app.models import Exercise
from app.schemas import AnswerIn, CheckResult, ExerciseOut

from app.ai import AnswerEvaluator, get_evaluator
from app.evaluation import is_accepted, same_words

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
    exercise_id: int,
    body: AnswerIn,
    session: Session = Depends(get_session),
    evaluator: AnswerEvaluator = Depends(get_evaluator),
) -> CheckResult:
    exercise = session.get(Exercise, exercise_id)
    if exercise is None:
        raise HTTPException(404, "Exercise not found")

    target = primary_answer(exercise)
    explanation = exercise.explanation

    if is_accepted(body.answer, [a.text for a in exercise.answers]):
        result = "correct"
    elif not same_words(body.answer, target):
        result = "incorrect"
    else:
        verdict = evaluator.evaluate(target, body.answer)
        result, explanation = verdict.result, verdict.explanation

    return CheckResult(
        result=result,
        explanation=explanation,
        correct_answer=None if result == "correct" else target,
    )