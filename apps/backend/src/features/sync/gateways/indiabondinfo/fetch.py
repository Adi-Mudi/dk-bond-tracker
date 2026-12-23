from backend.src.features.sync.gateways.engine import Pages, Session, pick
from backend.src.features.sync.rules import Subject

DETAIL_PAGES = ("instrument", "coupon", "ratings", "listing")


def fetch(subject: Subject, session: Session) -> Pages | None:
    pages = {"issuer": session.json("issuer", isin=subject.isin)}
    if pages["issuer"] is None or pick(pages, session.config, "isin") is None:
        return None
    for name in DETAIL_PAGES:
        pages[name] = session.json(name, isin=subject.isin)
    return pages
