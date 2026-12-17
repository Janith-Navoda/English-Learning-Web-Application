from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Exercise(Base):
    __tablename__ = "exercises"

    id: Mapped[int] = mapped_column(primary_key=True)
    type: Mapped[str] = mapped_column(String(30), index=True)
    difficulty: Mapped[str] = mapped_column(String(10))
    explanation: Mapped[str] = mapped_column(Text)
    tense: Mapped[str | None] = mapped_column(String(50))
    word_order: Mapped[str | None] = mapped_column(String(150))

    answers: Mapped[list["AcceptedAnswer"]] = relationship(
        back_populates="exercise", cascade="all, delete-orphan"
    )


class AcceptedAnswer(Base):
    __tablename__ = "accepted_answers"

    id: Mapped[int] = mapped_column(primary_key=True)
    exercise_id: Mapped[int] = mapped_column(
        ForeignKey("exercises.id", ondelete="CASCADE"), index=True
    )
    text: Mapped[str] = mapped_column(Text)
    is_primary: Mapped[bool] = mapped_column(default=False)

    exercise: Mapped[Exercise] = relationship(back_populates="answers")