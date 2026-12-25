from backend.src.features.sync.gateways.engine import Pages, Session, cell, rows
from backend.src.features.sync.rules import SourceFailed, Subject


def fetch(subject: Subject, session: Session) -> Pages | None:
    search = {"search": session.json("search", isin=subject.isin)}
    names = [str(cell(row, session.config, "page_name")) for row in rows(search, session.config, "found")]
    name = next((one for one in names if one.startswith(subject.isin)), None)
    if name is None:
        return None
    page = session.text("bond", name=name)
    if page is None:
        raise SourceFailed("layout_changed", "bond")
    if session.config.field("sign_in") in page:
        session.block("sign-in page")
    return {"bond": page}
