import pytest
from pydantic import ValidationError

from app.schemas import FillBlankItem


def make(**changes) -> FillBlankItem:
    data = {
        "prompt": "She ___ to school.",
        "options": ["go", "goes"],
        "answers": ["goes"],
        "explanation": "A rule.",
        "tense": "Present simple",
    }
    return FillBlankItem(**{**data, **changes})


def test_valid_item():
    assert make().answers == ["goes"]


def test_needs_exactly_one_blank():
    with pytest.raises(ValidationError):
        make(prompt="She goes to school.")


@pytest.mark.parametrize("options", [["go", "going"], ["goes", "Goes"]])
def test_needs_exactly_one_correct_option(options):
    with pytest.raises(ValidationError):
        make(options=options)