from app.checks import blank_problem, structural_problem
from app.schemas import FillBlankItem, GeneratedExercise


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


def make_blank(**changes) -> FillBlankItem:
    data = {
        "prompt": "She ___ to school every day.",
        "options": ["go", "goes", "going", "gone"],
        "answers": ["goes"],
        "explanation": "A rule.",
        "tense": "Present simple",
    }
    return FillBlankItem(**{**data, **changes})


def test_valid_blank():
    assert blank_problem(make_blank(), "easy") is None


def test_blank_wrong_length():
    assert "words" in blank_problem(make_blank(prompt="He ___ ."), "easy")


def test_blank_needs_four_options():
    item = make_blank(options=["go", "goes"])

    assert "4 options" in blank_problem(item, "easy")


def test_blank_long_answer():
    item = make_blank(options=None, answers=["goes to school daily"])

    assert "too long" in blank_problem(item, "easy")