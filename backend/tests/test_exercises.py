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
from app.models import AcceptedAnswer, Exercise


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
            ]
        )
        session.commit()

    def override_session():
        with Session(engine) as session:
            yield session

    refills: list[str] = []
    app.dependency_overrides[get_session] = override_session
    app.dependency_overrides[get_refiller] = lambda: refills.append

    test_client = TestClient(app)
    test_client.refills = refills
    yield test_client
    app.dependency_overrides.clear()


def test_exercise_hides_answers(client):
    data = client.get("/exercises/word-arrangement/random").json()

    assert set(data) == {"id", "difficulty", "words"}
    assert len(data["words"]) == 6


def test_serves_unseen_first(client):
    response = client.get("/exercises/word-arrangement/random", params={"seen": [1]})

    assert response.json()["id"] == 2


def test_reuses_oldest_when_all_seen(client):
    response = client.get("/exercises/word-arrangement/random", params={"seen": [2, 1]})

    assert response.json()["id"] == 2


def test_refill_when_few_unseen(client):
    client.get("/exercises/word-arrangement/random")

    assert client.refills == ["easy"]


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