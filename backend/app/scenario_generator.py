import argparse
import json
from typing import Literal

from pydantic import BaseModel, ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai import ask_gemini
from app.checks import FILL_WORD_RANGES, WORD_RANGES, blank_problem, structural_problem
from app.database import engine
from app.evaluation import normalize
from app.generator import GRAMMAR, Difficulty
from app.models import AcceptedAnswer, Conversation, Exercise, Scenario, Turn
from app.schemas import FillBlankItem, GeneratedExercise

import logging
import threading
import time

from app.config import settings

MIN_TURNS, MAX_TURNS = 10, 20
logger = logging.getLogger(__name__)
COOLDOWN_SECONDS = 600
_lock = threading.Lock()
_last_attempt: dict[tuple[int, str], float] = {}

PROMPT = """Create one conversation for an English learning app.
Scenario: {title} ({description})
Difficulty: {difficulty}. Grammar to use: {grammar}.
The conversation has exactly {turns} turns. In each turn the other person says a line, then the learner replies.

Rules:
- Natural, everyday English that fits the scenario. No sensitive topics. Each reply answers the line before it, and the conversation flows from start to finish.
- partner_line: what the other person says. The first turn starts the conversation.
- The learner's reply is an exercise. Use type "word_arrangement" for about two thirds of the turns and "fill_blank" for the rest.
- word_arrangement: answers = every correct order of the learner's reply, most natural first. Replies are {wa_low} to {wa_high} words. prompt and options are null.
- fill_blank: prompt = the learner's reply with exactly one blank written as ___ ({fb_low} to {fb_high} words counting the blank). Prefer verb forms, auxiliaries, articles and prepositions, where only one word is correct. Either give exactly 4 options with one correct and three plausible wrong ones, or set options to null for a typed answer. answers = every acceptable word, most natural first. word_order is null.
- explanation: one short, simple grammar rule. tense: the tense or grammar point, for example "Present perfect". word_order (word_arrangement only): the pattern, for example "Subject + verb + object".
- Do not reuse these conversation titles or situations: {avoid}"""

REVIEW_PROMPT = """You are a strict reviewer for an English learning app.
Below is a conversation: the other person's lines, and the learner's replies as exercises.
Approve only if ALL of these are true:
- the conversation is natural and coherent: each reply answers the previous line and fits the scenario
- every learner reply is grammatical and natural. For word_arrangement, all accepted orders are correct and mean the same thing. For fill_blank, the accepted answers fit and no other option (or common word, when there are no options) also fits.
- the grammar labels and explanations are correct and simple
- nothing is sensitive or inappropriate
Give a short reason.

Scenario: {scenario}
Conversation (JSON): {conversation}"""


class RawTurn(BaseModel):
    partner_line: str
    type: Literal["word_arrangement", "fill_blank"]
    answers: list[str]
    prompt: str | None
    options: list[str] | None
    explanation: str
    tense: str
    word_order: str | None


class RawConversation(BaseModel):
    title: str
    turns: list[RawTurn]


class ConversationReview(BaseModel):
    approved: bool
    reason: str


def generate_conversation(
    scenario: Scenario, difficulty: Difficulty, turns: int, avoid: list[str]
) -> RawConversation:
    wa_low, wa_high = WORD_RANGES[difficulty]
    fb_low, fb_high = FILL_WORD_RANGES[difficulty]
    prompt = PROMPT.format(
        title=scenario.title,
        description=scenario.description,
        difficulty=difficulty,
        grammar=GRAMMAR[difficulty],
        turns=turns,
        wa_low=wa_low,
        wa_high=wa_high,
        fb_low=fb_low,
        fb_high=fb_high,
        avoid=avoid,
    )
    return RawConversation.model_validate_json(
        ask_gemini(prompt, RawConversation, 90_000, attempts=3)
    )


def conversation_problem(conversation: RawConversation, difficulty: str) -> str | None:
    if not conversation.title.strip():
        return "empty title"
    count = len(conversation.turns)
    if not MIN_TURNS <= count <= MAX_TURNS:
        return f"{count} turns, expected {MIN_TURNS} to {MAX_TURNS}"

    replies: set[str] = set()
    for number, turn in enumerate(conversation.turns, start=1):
        if not turn.partner_line.strip():
            return f"turn {number}: empty line"
        try:
            if turn.type == "word_arrangement":
                item = GeneratedExercise.model_validate(
                    {
                        "answers": turn.answers,
                        "explanation": turn.explanation,
                        "tense": turn.tense,
                        "word_order": turn.word_order,
                    }
                )
                problem = structural_problem(item, difficulty)
                reply = item.answers[0]
            else:
                blank = FillBlankItem.model_validate(
                    {
                        "prompt": turn.prompt,
                        "options": turn.options,
                        "answers": turn.answers,
                        "explanation": turn.explanation,
                        "tense": turn.tense,
                    }
                )
                problem = blank_problem(blank, difficulty)
                reply = blank.prompt
        except ValidationError as error:
            return f"turn {number}: {error.errors()[0]['msg']}"

        if problem:
            return f"turn {number}: {problem}"
        if normalize(reply) in replies:
            return f"turn {number}: repeated reply"
        replies.add(normalize(reply))

    return None


def review_conversation(scenario: Scenario, conversation: RawConversation) -> ConversationReview:
    prompt = REVIEW_PROMPT.format(
        scenario=scenario.title,
        conversation=json.dumps(conversation.model_dump(), ensure_ascii=False),
    )
    return ConversationReview.model_validate_json(
        ask_gemini(prompt, ConversationReview, 90_000, attempts=3)
    )


def save_conversation(
    session: Session, scenario: Scenario, difficulty: str, conversation: RawConversation
) -> None:
    turns = []
    for position, turn in enumerate(conversation.turns, start=1):
        is_blank = turn.type == "fill_blank"
        exercise = Exercise(
            type=turn.type,
            difficulty=difficulty,
            explanation=turn.explanation,
            tense=turn.tense,
            word_order=None if is_blank else turn.word_order,
            prompt=turn.prompt if is_blank else None,
            options=turn.options if is_blank else None,
            answers=[
                AcceptedAnswer(text=text, is_primary=index == 0)
                for index, text in enumerate(turn.answers)
            ],
        )
        turns.append(
            Turn(position=position, partner_line=turn.partner_line, exercise=exercise)
        )

    session.add(
        Conversation(
            scenario_id=scenario.id,
            difficulty=difficulty,
            title=conversation.title.strip(),
            turns=turns,
        )
    )
    session.commit()


def existing_titles(session: Session, scenario_id: int) -> list[str]:
    return list(
        session.scalars(
            select(Conversation.title).where(Conversation.scenario_id == scenario_id)
        )
    )


def create_conversations(
    session: Session, scenario: Scenario, difficulty: Difficulty, count: int, turns: int
) -> tuple[int, list[str]]:
    saved = 0
    rejected: list[str] = []

    for _ in range(count):
        avoid = existing_titles(session, scenario.id)
        conversation = generate_conversation(scenario, difficulty, turns, avoid)

        problem = conversation_problem(conversation, difficulty)
        if problem:
            rejected.append(f"{conversation.title} ({problem})")
            continue

        review = review_conversation(scenario, conversation)
        if not review.approved:
            rejected.append(f"{conversation.title} ({review.reason})")
            continue

        save_conversation(session, scenario, difficulty, conversation)
        saved += 1

    return saved, rejected

def refill_conversations(scenario_id: int, difficulty: Difficulty) -> None:
    key = (scenario_id, difficulty)
    last = _last_attempt.get(key)
    if last is not None and time.monotonic() - last < COOLDOWN_SECONDS:
        return
    if not settings.gemini_api_key or not _lock.acquire(blocking=False):
        return

    try:
        _last_attempt[key] = time.monotonic()
        with Session(engine) as session:
            scenario = session.get(Scenario, scenario_id)
            if scenario is not None:
                create_conversations(
                    session,
                    scenario,
                    difficulty,
                    settings.conversation_batch_size,
                    settings.conversation_turns,
                )
    except Exception:
        logger.exception("Conversation refill failed")
    finally:
        _lock.release()

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("scenario", help="scenario slug, for example phone-call")
    parser.add_argument("difficulty", choices=list(GRAMMAR))
    parser.add_argument("count", type=int, nargs="?", default=1)
    parser.add_argument("--turns", type=int, default=12)
    args = parser.parse_args()
    if not MIN_TURNS <= args.turns <= MAX_TURNS:
        parser.error(f"--turns must be between {MIN_TURNS} and {MAX_TURNS}")

    with Session(engine) as session:
        scenario = session.scalar(select(Scenario).where(Scenario.slug == args.scenario))
        if scenario is None:
            parser.error(f"unknown scenario: {args.scenario}")
        saved, rejected = create_conversations(
            session, scenario, args.difficulty, args.count, args.turns
        )

    print(f"Saved {saved} of {args.count} conversations.")
    for line in rejected:
        print("Rejected:", line)


if __name__ == "__main__":
    main()