from backend.src.features.sync.gateways.engine import Pages, Session
from backend.src.features.sync.rules import Subject


def fetch(_: Subject, session: Session) -> Pages | None:
    return {"news": session.text("news")}
