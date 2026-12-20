from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.database import Base
from app.models import Conversation, Scenario
from app.scenario_generator import (
    RawConversation,
    RawTurn,
    conversation_problem,
    save_conversation,
)

REPLIES = [
    "I would like a table.",
    "We need it at seven.",
    "My name is Anna Silva.",
    "Do you have a menu?",
    "I want some orange juice.",
    "Can I pay by card?",
    "Thank you very much today.",
    "The food was really good.",
    "I will come again soon.",
]


def wa_turn(reply: str) -> RawTurn:
    return RawTurn(
        partner_line="Hello.",
        type="word_arrangement",
        answers=[reply],
        prompt=None,
        options=None,
        explanation="A rule.",
        tense="Present simple",
        word_order="Subject + verb",
    )


def blank_turn() -> RawTurn:
    return RawTurn(
        partner_line="Anything else?",
        type="fill_blank",
        answers=["goes"],
        prompt="She ___ to school every day.",
        options=["go", "goes", "going", "gone"],
        explanation="A rule.",
        tense="Present simple",
        word_order=None,
    )


def make() -> RawConversation:
    turns = [wa_turn(reply) for reply in REPLIES] + [blank_turn()]
    return RawConversation(title="Booking a table", turns=turns)


def test_valid_conversation():
    assert conversation_problem(make(), "easy") is None


def test_too_few_turns():
    conversation = make()
    conversation.turns = conversation.turns[:5]

    assert "turns" in conversation_problem(conversation, "easy")


def test_bad_turn_is_reported_with_its_number():
    conversation = make()
    conversation.turns[0] = wa_turn("Yes.")

    assert conversation_problem(conversation, "easy").startswith("turn 1")


def test_repeated_reply():
    conversation = make()
    conversation.turns[1] = conversation.turns[0].model_copy()

    assert "repeated reply" in conversation_problem(conversation, "easy")


def test_save_conversation_creates_turns_and_exercises():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        scenario = Scenario(slug="restaurant", title="Restaurant", description="Order food.")
        session.add(scenario)
        session.commit()

        save_conversation(session, scenario, "easy", make())

        conversation = session.scalar(select(Conversation))
        assert [turn.position for turn in conversation.turns] == list(range(1, 11))
        assert conversation.turns[-1].exercise.type == "fill_blank"
        assert conversation.turns[-1].exercise.options == ["go", "goes", "going", "gone"]