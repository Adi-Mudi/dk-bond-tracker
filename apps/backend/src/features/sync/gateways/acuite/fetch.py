from backend.src.features.sync.gateways.engine import Pages, Session, cell, find_companies
from backend.src.features.sync.names import without_legal_words
from backend.src.features.sync.rules import Subject


def fetch(subject: Subject, session: Session) -> Pages | None:
    config = session.config
    found = find_companies(
        subject, config, "company", lambda name: session.json("company", company=without_legal_words(name))
    )
    if not found:
        return None
    code = str(cell(found[0], config, "company_code"))
    return {"company": found[0], "instruments": session.text("instruments", code=code)}
