from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.database import Base
from app.generator import GeneratedExercise, save_exercises


def test_save_skips_duplicates():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    item = GeneratedExercise(
        answers=["I like green tea."],
        explanation="Use the present simple for likes.",
        tense="Present simple",
        word_order="Subject + verb + object",
    )
    copy = item.model_copy(update={"answers": ["i like green tea"]})

    with Session(engine) as session:
        assert save_exercises(session, "easy", [item, copy]) == 1
        assert save_exercises(session, "easy", [item]) == 0