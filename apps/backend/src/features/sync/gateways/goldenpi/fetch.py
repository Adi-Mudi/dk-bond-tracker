from backend.src.features.sync.gateways.engine import Pages, Session
from backend.src.features.sync.gateways.tables import read_words
from backend.src.features.sync.rules import Subject


def fetch(subject: Subject, session: Session) -> Pages | None:
    page = session.text("bond", isin=subject.isin)
    if page is None or session.config.field("unknown") in read_words(page):
        return None
    return {"bond": page}
