from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_session
from app.exercises import to_exercise_out
from app.generator import Difficulty
from app.models import Conversation, Scenario
from app.schemas import ConversationOut, ScenarioOut, TurnOut
from app.selection import pick_unseen

router = APIRouter(prefix="/scenarios", tags=["scenarios"])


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
    difficulty: Difficulty | None = None,
    seen: Annotated[list[int] | None, Query(max_length=100)] = None,
    session: Session = Depends(get_session),
) -> ConversationOut:
    scenario = session.scalar(select(Scenario).where(Scenario.slug == slug))
    if scenario is None:
        raise HTTPException(404, "Scenario not found")

    query = select(Conversation).where(Conversation.scenario_id == scenario.id)
    if difficulty:
        query = query.where(Conversation.difficulty == difficulty)

    conversation = pick_unseen(session, query, Conversation, seen or [])
    if conversation is None:
        raise HTTPException(404, "No conversations yet")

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