from backend.src.features.sync.gateways.engine import Pages, Session, cell, find_companies
from backend.src.features.sync.names import without_legal_words
from backend.src.features.sync.rules import Subject


def fetch(subject: Subject, session: Session) -> Pages | None:
    config = session.config
    found = find_companies(
        subject, config, "company", lambda name: session.json("companies", company=without_legal_words(name))
    )
    if not found:
        return None
    number, label = str(cell(found[0], config, "company_id")), str(cell(found[0], config, "company"))
    return {"company": found[0], "page": session.text("company", id=number, company=label)}
