import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.ai import AIVerdict, get_evaluator
from app.config import settings
from app.database import Base, get_session
from app.exercises import get_refiller
from app.main import app
from app.models import AcceptedAnswer, Exercise, Conversation, Scenario, Turn

from app.scenarios import get_conversation_refiller
from app import limits


def make_exercise(exercise_id: int, *answers: str) -> Exercise:
    return Exercise(
        id=exercise_id,
        type="word_arrangement",
        difficulty="easy",
        explanation="Present simple.",
        tense="Present simple",
        word_order="Subject + verb + place + time",
        answers=[
            AcceptedAnswer(text=text, is_primary=index == 0)
            for index, text in enumerate(answers)
        ],
    )


def make_blank(
    exercise_id: int, prompt: str, answers: list[str], options: list[str] | None = None
) -> Exercise:
    return Exercise(
        id=exercise_id,
        type="fill_blank",
        difficulty="easy",
        explanation="A rule.",
        tense="Present simple",
        prompt=prompt,
        options=options,
        answers=[
            AcceptedAnswer(text=text, is_primary=index == 0)
            for index, text in enumerate(answers)
        ],
    )

class OfflineEvaluator:
    """Default for tests, so they never call Gemini."""

    def evaluate(self, target, answer):
        return AIVerdict(result="needs_review", explanation="Offline.")

    def evaluate_blank(self, sentence, expected, answer):
        return AIVerdict(result="needs_review", explanation="Offline.")

@pytest.fixture
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        session.add_all(
            [
                make_exercise(
                    1, "She goes to school every day.", "Every day she goes to school."
                ),
                make_exercise(2, "He drinks hot tea every morning."),
                                make_blank(
                    3, "She ___ to school every day.", ["goes"],
                    ["go", "goes", "going", "gone"],
                ),
                make_blank(4, "The letter was written ___ my father.", ["by"]),
                make_exercise(5, "I would like a table for two."),
                Scenario(id=1, slug="restaurant", title="Restaurant", description="Order food."),
                Conversation(
                    id=1,
                    scenario_id=1,
                    difficulty="easy",
                    title="Booking a table",
                    turns=[
                        Turn(position=1, partner_line="How can I help?", exercise_id=5)
                    ],
                ),
            ]
        )
        session.commit()

    def override_session():
        with Session(engine) as session:
            yield session

    refills: list[str] = []
    conversation_refills: list[tuple] = []
    app.dependency_overrides[get_session] = override_session
    app.dependency_overrides[get_refiller] = lambda: (lambda *args: refills.append(args))
    app.dependency_overrides[get_evaluator] = OfflineEvaluator
    app.dependency_overrides[get_conversation_refiller] = lambda: (
        lambda *args: conversation_refills.append(args)
    )

    test_client = TestClient(app)
    test_client.refills = refills
    test_client.conversation_refills = conversation_refills
    yield test_client
    app.dependency_overrides.clear()


def test_exercise_hides_answers(client):
    data = client.get("/exercises/word-arrangement/random").json()

    assert set(data) == {"id", "type", "difficulty", "words"}
    assert len(data["words"]) == 6


def test_serves_unseen_first(client):
    response = client.get("/exercises/word-arrangement/random", params={"seen": [1]})

    assert response.json()["id"] == 2


def test_reuses_oldest_when_all_seen(client):
    response = client.get("/exercises/word-arrangement/random", params={"seen": [2, 1]})

    assert response.json()["id"] == 2


def test_refill_when_few_unseen(client):
    client.get("/exercises/word-arrangement/random")

    assert client.refills == [("word_arrangement", "easy")]


def test_no_refill_at_maximum(client, monkeypatch):
    monkeypatch.setattr(settings, "max_per_difficulty", 2)

    client.get("/exercises/word-arrangement/random")

    assert client.refills == []


@pytest.mark.parametrize(
    "answer, expected",
    [
        ("She goes to school every day", "correct"),
        ("every day she goes to school", "correct"),
        ("She go to school every day", "incorrect"),
    ],
)
def test_check_answer(client, answer, expected):
    response = client.post("/exercises/1/check", json={"answer": answer})

    assert response.json()["result"] == expected


def test_unknown_exercise(client):
    response = client.post("/exercises/99/check", json={"answer": "Hello"})

    assert response.status_code == 404


def test_unlisted_order_goes_to_ai(client):
    class FakeEvaluator:
        def evaluate(self, target, answer):
            return AIVerdict(result="needs_review", explanation="Fake.")

    app.dependency_overrides[get_evaluator] = FakeEvaluator

    response = client.post(
        "/exercises/1/check", json={"answer": "To school she goes every day"}
    )

    data = response.json()
    assert data["result"] == "needs_review"
    assert data["mistake"] == "Fake."



def test_feedback_fields(client):
    data = client.post(
        "/exercises/1/check", json={"answer": "She goes to school every day"}
    ).json()

    assert data["tense"] == "Present simple"
    assert data["word_order"] == "Subject + verb + place + time"
    assert data["mistake"] is None


def test_reported_exercise_is_hidden(client):
    for _ in range(3):
        assert client.post("/exercises/1/report").status_code == 204

    for _ in range(5):
        assert client.get("/exercises/word-arrangement/random").json()["id"] == 2


def test_report_unknown_exercise(client):
    assert client.post("/exercises/99/report").status_code == 404

def test_fill_blank_choice_hides_answer(client):
    data = client.get("/exercises/fill-blank/random", params={"seen": [4]}).json()

    assert data["id"] == 3
    assert data["prompt"] == "She ___ to school every day."
    assert sorted(data["options"]) == ["go", "goes", "going", "gone"]
    assert "answers" not in data


def test_fill_blank_typing_has_no_options(client):
    data = client.get("/exercises/fill-blank/random", params={"seen": [3]}).json()

    assert data["id"] == 4
    assert "options" not in data


@pytest.mark.parametrize("answer, expected", [("goes", "correct"), ("go", "incorrect")])
def test_fill_blank_choice_check(client, answer, expected):
    data = client.post("/exercises/3/check", json={"answer": answer}).json()

    assert data["result"] == expected
    if expected == "incorrect":
        assert data["correct_answer"] == "goes"
        assert data["mistake"]


def test_fill_blank_typing_listed_answer(client):
    data = client.post("/exercises/4/check", json={"answer": " By "}).json()

    assert data["result"] == "correct"
    assert data["tense"] == "Present simple"
    assert data["word_order"] is None


def test_fill_blank_typing_long_answer_is_rejected(client):
    data = client.post(
        "/exercises/4/check", json={"answer": "by the people of town"}
    ).json()

    assert data["result"] == "incorrect"
    assert data["mistake"] == "Type only the missing word."


def test_fill_blank_typing_unlisted_word_goes_to_ai(client):
    class FakeEvaluator:
        def evaluate_blank(self, sentence, expected, answer):
            return AIVerdict(result="needs_review", explanation="Fake.")

    app.dependency_overrides[get_evaluator] = FakeEvaluator

    data = client.post("/exercises/4/check", json={"answer": "from"}).json()

    assert data["result"] == "needs_review"
    assert data["mistake"] == "Fake."


def test_activities_stay_separate(client):
    for _ in range(5):
        assert client.get("/exercises/word-arrangement/random").json()["id"] in (1, 2)


def test_fill_blank_refills_its_own_pool(client):
    client.get("/exercises/fill-blank/random")

    assert client.refills == [("fill_blank", "easy")]


def test_wrong_choice_uses_ai_explanation(client):
    class FakeEvaluator:
        def evaluate_blank(self, sentence, expected, answer):
            return AIVerdict(result="incorrect", explanation="Fake reason.")

    app.dependency_overrides[get_evaluator] = FakeEvaluator

    data = client.post("/exercises/3/check", json={"answer": "go"}).json()

    assert data["result"] == "incorrect"
    assert data["mistake"] == "Fake reason."


def test_unknown_activity(client):
    assert client.get("/exercises/unknown/random").status_code == 422

def test_scenario_exercises_stay_out_of_practice(client):
    for _ in range(20):
        assert client.get("/exercises/word-arrangement/random").json()["id"] in (1, 2)


def test_list_scenarios(client):
    assert client.get("/scenarios").json() == [
        {"id": 1, "slug": "restaurant", "title": "Restaurant", "description": "Order food."}
    ]


def test_conversation_has_turns_without_answers(client):
    data = client.get("/scenarios/restaurant/conversation").json()

    assert data["title"] == "Booking a table"
    assert len(data["turns"]) == 1
    turn = data["turns"][0]
    assert turn["partner_line"] == "How can I help?"
    assert set(turn["exercise"]) == {"id", "type", "difficulty", "words"}
    assert sorted(turn["exercise"]["words"]) == sorted(
        ["I", "would", "like", "a", "table", "for", "two"]
    )


def test_unknown_scenario(client):
    assert client.get("/scenarios/unknown/conversation").status_code == 404


def test_conversation_is_reused_when_all_seen(client):
    data = client.get("/scenarios/restaurant/conversation", params={"seen": [1]}).json()

    assert data["id"] == 1


def test_conversation_answers_use_the_normal_check(client):
    data = client.post(
        "/exercises/5/check", json={"answer": "I would like a table for two"}
    ).json()

    assert data["result"] == "correct"

def test_conversation_refill_when_few_unseen(client):
    client.get("/scenarios/restaurant/conversation")

    assert client.conversation_refills == [(1, "easy")]


def test_no_conversation_refill_at_maximum(client, monkeypatch):
    monkeypatch.setattr(settings, "max_conversations", 1)

    client.get("/scenarios/restaurant/conversation")

    assert client.conversation_refills == []


def test_reported_conversation_is_hidden(client):
    for _ in range(3):
        assert client.post("/scenarios/conversations/1/report").status_code == 204

    assert client.get("/scenarios/restaurant/conversation").status_code == 404


def test_report_unknown_conversation(client):
    assert client.post("/scenarios/conversations/99/report").status_code == 404

def test_too_many_requests_are_rejected(client, monkeypatch):
    monkeypatch.setattr(limits.general_limiter, "limit", 3)

    for _ in range(3):
        assert client.get("/exercises/word-arrangement/random").status_code == 200
    response = client.get("/exercises/word-arrangement/random")

    assert response.status_code == 429
    assert "Too many requests" in response.json()["detail"]


def test_checks_have_a_stricter_limit(client, monkeypatch):
    monkeypatch.setattr(limits.ai_limiter, "limit", 2)
    body = {"answer": "She goes to school every day"}

    assert client.post("/exercises/1/check", json=body).status_code == 200
    assert client.post("/exercises/1/check", json=body).status_code == 200
    assert client.post("/exercises/1/check", json=body).status_code == 429


def test_clients_behind_a_proxy_are_counted_separately(client, monkeypatch):
    monkeypatch.setattr(limits.general_limiter, "limit", 1)
    url = "/exercises/word-arrangement/random"

    assert client.get(url, headers={"X-Forwarded-For": "1.1.1.1"}).status_code == 200
    assert client.get(url, headers={"X-Forwarded-For": "1.1.1.1"}).status_code == 429
    assert client.get(url, headers={"X-Forwarded-For": "2.2.2.2"}).status_code == 200