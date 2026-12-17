from app.checks import structural_problem
from app.schemas import GeneratedExercise


def make(*answers: str) -> GeneratedExercise:
    return GeneratedExercise(
        answers=list(answers),
        explanation="A rule.",
        tense="Present simple",
        word_order="Subject + verb + object",
    )


def test_valid_exercise():
    assert structural_problem(make("She likes green tea very much."), "easy") is None


def test_wrong_length():
    assert "words" in structural_problem(make("I like tea."), "easy")


def test_alternative_with_different_words():
    item = make("She goes home every day.", "Every day she went home.")

    assert "different words" in structural_problem(item, "easy")