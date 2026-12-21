import pytest

from app import limits


@pytest.fixture(autouse=True)
def fresh_limits():
    limits.reset_all()
    yield