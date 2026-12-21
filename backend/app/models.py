from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text, func, JSON, UniqueConstraint

from app.database import Base


class Exercise(Base):
    __tablename__ = "exercises"

    id: Mapped[int] = mapped_column(primary_key=True)
    type: Mapped[str] = mapped_column(String(30), index=True)
    difficulty: Mapped[str] = mapped_column(String(10))
    explanation: Mapped[str] = mapped_column(Text)
    tense: Mapped[str | None] = mapped_column(String(50))
    word_order: Mapped[str | None] = mapped_column(String(150))
    prompt: Mapped[str | None] = mapped_column(Text)
    options: Mapped[list[str] | None] = mapped_column(JSON)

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


class ExerciseReport(Base):
    __tablename__ = "exercise_reports"

    id: Mapped[int] = mapped_column(primary_key=True)
    exercise_id: Mapped[int] = mapped_column(
        ForeignKey("exercises.id", ondelete="CASCADE"), index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class Scenario(Base):
    __tablename__ = "scenarios"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(50), unique=True)
    title: Mapped[str] = mapped_column(String(100))
    description: Mapped[str] = mapped_column(Text)


class Conversation(Base):
    __tablename__ = "conversations"

    id: Mapped[int] = mapped_column(primary_key=True)
    scenario_id: Mapped[int] = mapped_column(
        ForeignKey("scenarios.id", ondelete="CASCADE"), index=True
    )
    difficulty: Mapped[str] = mapped_column(String(10))
    title: Mapped[str] = mapped_column(String(150))

    turns: Mapped[list["Turn"]] = relationship(
        back_populates="conversation",
        order_by="Turn.position",
        cascade="all, delete-orphan",
    )


class Turn(Base):
    __tablename__ = "turns"
    __table_args__ = (UniqueConstraint("conversation_id", "position"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    conversation_id: Mapped[int] = mapped_column(
        ForeignKey("conversations.id", ondelete="CASCADE"), index=True
    )
    position: Mapped[int]
    partner_line: Mapped[str] = mapped_column(Text)
    exercise_id: Mapped[int] = mapped_column(ForeignKey("exercises.id"), unique=True)

    conversation: Mapped[Conversation] = relationship(back_populates="turns")
    exercise: Mapped[Exercise] = relationship()


class ConversationReport(Base):
    __tablename__ = "conversation_reports"

    id: Mapped[int] = mapped_column(primary_key=True)
    conversation_id: Mapped[int] = mapped_column(
        ForeignKey("conversations.id", ondelete="CASCADE"), index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )