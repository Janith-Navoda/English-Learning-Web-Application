import random
from collections.abc import Callable
from typing import Annotated, Literal

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ai import AnswerEvaluator, get_evaluator
from app.config import settings
from app.database import get_session
from app.evaluation import is_accepted, normalize, same_words
from app.generator import Difficulty, refill
from app.models import Exercise, ExerciseReport, Turn
from app.schemas import AnswerIn, CheckResult, ExerciseOut

router = APIRouter(prefix="/exercises", tags=["exercises"])

Activity = Literal["word-arrangement", "fill-blank"]
ACTIVITY_TYPES = {"word-arrangement": "word_arrangement", "fill-blank": "fill_blank"}
MAX_TYPED_WORDS = 3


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
    session: Session, exercise_type: str, difficulty: str | None, seen: list[int]
) -> Exercise | None:
    hidden = (
        select(ExerciseReport.exercise_id)
        .group_by(ExerciseReport.exercise_id)
        .having(func.count() >= settings.report_limit)
    )
    base = select(Exercise).where(
        Exercise.type == exercise_type,
        Exercise.id.not_in(hidden),
        Exercise.id.not_in(select(Turn.exercise_id)),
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


def needs_refill(
    session: Session, exercise_type: str, difficulty: str, seen: list[int]
) -> bool:
    pool = (
        select(func.count())
        .select_from(Exercise)
        .where(
            Exercise.type == exercise_type,
            Exercise.difficulty == difficulty,
            Exercise.id.not_in(select(Turn.exercise_id)),
        )
    )
    total = session.scalar(pool)
    unseen = session.scalar(pool.where(Exercise.id.not_in(seen)))
    return unseen < settings.refill_threshold and total < settings.max_per_difficulty


@router.get(
    "/{activity}/random", response_model=ExerciseOut, response_model_exclude_none=True
)

def random_exercise(
    activity: Activity,
    background_tasks: BackgroundTasks,
    seen: Annotated[list[int] | None, Query(max_length=300)] = None,
    difficulty: Difficulty | None = None,
    session: Session = Depends(get_session),
    refiller: Callable[..., None] = Depends(get_refiller),
) -> ExerciseOut:
    exercise_type = ACTIVITY_TYPES[activity]
    seen = seen or []
    exercise = pick_exercise(session, exercise_type, difficulty, seen)
    if exercise is None:
        raise HTTPException(404, "No exercises found")

    if needs_refill(session, exercise_type, exercise.difficulty, [*seen, exercise.id]):
        background_tasks.add_task(refiller, exercise_type, exercise.difficulty)

    details = {"id": exercise.id, "type": exercise_type, "difficulty": exercise.difficulty}

    if exercise_type == "fill_blank":
        options = exercise.options
        return ExerciseOut(
            **details,
            prompt=exercise.prompt,
            options=random.sample(options, len(options)) if options else None,
        )

    return ExerciseOut(**details, words=shuffled_words(primary_answer(exercise)))


def build_result(
    exercise: Exercise, result: str, mistake: str | None, target: str
) -> CheckResult:
    return CheckResult(
        result=result,
        explanation=exercise.explanation,
        tense=exercise.tense,
        word_order=exercise.word_order,
        mistake=mistake,
        correct_answer=None if result == "correct" else target,
    )


def check_arrangement(
    exercise: Exercise, answer: str, evaluator: AnswerEvaluator
) -> CheckResult:
    target = primary_answer(exercise)
    mistake = None

    if is_accepted(answer, [a.text for a in exercise.answers]):
        result = "correct"
    elif not same_words(answer, target):
        result = "incorrect"
        mistake = "Use every word from the exercise exactly once."
    else:
        verdict = evaluator.evaluate(target, answer)
        result = verdict.result
        mistake = None if result == "correct" else verdict.explanation

    return build_result(exercise, result, mistake, target)


def check_blank(
    exercise: Exercise, answer: str, evaluator: AnswerEvaluator
) -> CheckResult:
    target = primary_answer(exercise)
    mistake = None

    if is_accepted(answer, [a.text for a in exercise.answers]):
        result = "correct"
    elif exercise.options:
        result = "incorrect"
        verdict = evaluator.evaluate_blank(exercise.prompt, target, answer)
        mistake = (
            verdict.explanation
            if verdict.result == "incorrect"
            else "That choice does not fit the sentence."
        )
    elif len(normalize(answer).split()) > MAX_TYPED_WORDS:
        result = "incorrect"
        mistake = "Type only the missing word."
    else:
        verdict = evaluator.evaluate_blank(exercise.prompt, target, answer)
        result = verdict.result
        mistake = None if result == "correct" else verdict.explanation

    return build_result(exercise, result, mistake, target)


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

    if exercise.type == "fill_blank":
        return check_blank(exercise, body.answer, evaluator)
    return check_arrangement(exercise, body.answer, evaluator)


@router.post("/{exercise_id}/report", status_code=204)
def report_exercise(
    exercise_id: int, session: Session = Depends(get_session)
) -> None:
    if session.get(Exercise, exercise_id) is None:
        raise HTTPException(404, "Exercise not found")
    session.add(ExerciseReport(exercise_id=exercise_id))
    session.commit()