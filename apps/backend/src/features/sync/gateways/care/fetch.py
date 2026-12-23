from backend.src.features.sync.gateways.engine import Pages, Session, find_companies, pick
from backend.src.features.sync.rules import Subject, without_legal_words


def fetch(subject: Subject, session: Session) -> Pages | None:
    config = session.config

    def search(name: str) -> object:
        return pick({"ratings": session.json("ratings", company=without_legal_words(name))}, config, "ratings")

    found = find_companies(subject, config, "company", search)
    return {"companies": found} if found else None
