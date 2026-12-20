from sqlalchemy import Select, func
from sqlalchemy.orm import Session


def pick_unseen(session: Session, query: Select, model: type, seen: list[int]):
    """Pick a random item the learner hasn't seen. If all are seen, reuse the one seen longest ago."""
    unseen = query.where(model.id.not_in(seen)) if seen else query
    item = session.scalar(unseen.order_by(func.random()).limit(1))
    if item or not seen:
        return item

    existing = set(session.scalars(query.with_only_columns(model.id)))
    oldest = next((item_id for item_id in seen if item_id in existing), None)
    return session.get(model, oldest) if oldest else None