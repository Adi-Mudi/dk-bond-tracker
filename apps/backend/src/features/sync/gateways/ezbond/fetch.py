import re

from backend.src.features.sync.gateways.engine import Pages, Session
from backend.src.features.sync.rules import SourceFailed, Subject


def fetch(subject: Subject, session: Session) -> Pages | None:
    names = re.findall(session.config.field("names"), session.text("list") or "")
    if not names:
        raise SourceFailed("layout_changed", "list")
    name = next((one for one in names if one.endswith(f"-{subject.isin}")), None)
    return None if name is None else {"bond": session.text("bond", name=name)}
