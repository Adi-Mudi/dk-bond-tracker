from backend.src.features.sync.gateways.engine import Pages, Session
from backend.src.features.sync.rules import Subject


def fetch(subject: Subject, session: Session) -> Pages | None:
    found = session.json("security", isin=subject.isin)
    return None if found is None else {"security": found}
