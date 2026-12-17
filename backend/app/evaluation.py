import re


def normalize(text: str) -> str:
    """Ignore case, punctuation and extra spaces."""
    text = re.sub(r"[^\w\s']", "", text.lower())
    return " ".join(text.split())


def is_accepted(answer: str, accepted: list[str]) -> bool:
    return normalize(answer) in {normalize(item) for item in accepted}