from backend.src.features.sync.gateways.engine import Pages, Session
from backend.src.features.sync.rules import Subject


def fetch(subject: Subject, session: Session) -> Pages | None:
    page = session.text("bond", isin=subject.isin)
    return None if page is None else {"bond": page}
