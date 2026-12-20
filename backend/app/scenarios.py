from collections.abc import Callable
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_session
from app.exercises import to_exercise_out
from app.generator import Difficulty
from app.models import Conversation, Scenario
from app.scenario_generator import refill_conversations
from app.schemas import ConversationOut, ScenarioOut, TurnOut
from app.selection import pick_unseen

router = APIRouter(prefix="/scenarios", tags=["scenarios"])


def get_conversation_refiller() -> Callable[..., None]:
    return refill_conversations


def conversations_need_refill(
    session: Session, scenario_id: int, difficulty: str, seen: list[int]
) -> bool:
    pool = (
        select(func.count())
        .select_from(Conversation)
        .where(
            Conversation.scenario_id == scenario_id,
            Conversation.difficulty == difficulty,
        )
    )
    total = session.scalar(pool)
    unseen = session.scalar(pool.where(Conversation.id.not_in(seen)))
    return (
        unseen < settings.conversation_refill_threshold
        and total < settings.max_conversations
    )


@router.get("", response_model=list[ScenarioOut])
def list_scenarios(session: Session = Depends(get_session)) -> list[Scenario]:
    return list(session.scalars(select(Scenario).order_by(Scenario.id)))


@router.get(
    "/{slug}/conversation",
    response_model=ConversationOut,
    response_model_exclude_none=True,
)
def random_conversation(
    slug: str,
    background_tasks: BackgroundTasks,
    difficulty: Difficulty | None = None,
    seen: Annotated[list[int] | None, Query(max_length=100)] = None,
    session: Session = Depends(get_session),
    refiller: Callable[..., None] = Depends(get_conversation_refiller),
) -> ConversationOut:
    seen = seen or []
    scenario = session.scalar(select(Scenario).where(Scenario.slug == slug))
    if scenario is None:
        raise HTTPException(404, "Scenario not found")

    query = select(Conversation).where(Conversation.scenario_id == scenario.id)
    if difficulty:
        query = query.where(Conversation.difficulty == difficulty)

    conversation = pick_unseen(session, query, Conversation, seen)
    if conversation is None:
        raise HTTPException(404, "No conversations yet")

    if conversations_need_refill(
        session, scenario.id, conversation.difficulty, [*seen, conversation.id]
    ):
        background_tasks.add_task(refiller, scenario.id, conversation.difficulty)

    return ConversationOut(
        id=conversation.id,
        title=conversation.title,
        difficulty=conversation.difficulty,
        turns=[
            TurnOut(
                position=turn.position,
                partner_line=turn.partner_line,
                exercise=to_exercise_out(turn.exercise),
            )
            for turn in conversation.turns
        ],
    )