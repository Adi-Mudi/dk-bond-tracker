from backend.src.features.sync.gateways.engine import Pages, Session
from backend.src.features.sync.rules import Subject


def fetch(subject: Subject, session: Session) -> Pages | None:
    summary = session.text("summary", isin=subject.isin)
    return {"summary": summary, "details": session.text("details", isin=subject.isin)}
