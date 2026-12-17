import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.database import Base, get_session
from app.main import app
from app.models import AcceptedAnswer, Exercise

from app.ai import AIVerdict, get_evaluator


@pytest.fixture
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        session.add(
            Exercise(
                id=1,
                type="word_arrangement",
                difficulty="easy",
                explanation="Present simple.",
                answers=[
                    AcceptedAnswer(text="She goes to school every day.", is_primary=True),
                    AcceptedAnswer(text="Every day she goes to school."),
                ],
            )
        )
        session.commit()

    def override_session():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = override_session
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_exercise_hides_answers(client):
    data = client.get("/exercises/word-arrangement/random").json()

    assert set(data) == {"id", "difficulty", "words"}
    assert len(data["words"]) == 6 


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

    assert response.json()["result"] == "needs_review"