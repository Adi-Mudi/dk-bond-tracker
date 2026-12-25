from backend.src.features.sync.gateways.engine import Pages, Session
from backend.src.features.sync.rules import Subject


def fetch(subject: Subject, session: Session) -> Pages | None:
    return {"search": session.json("search", isin=subject.isin)}
