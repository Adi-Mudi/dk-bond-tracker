import datetime as dt
from collections.abc import Callable
from typing import Any

from backend.src.features.sync.gateways.engine import Pages, Session, cell
from backend.src.features.sync.rules import SourceFailed, Subject, day


def newest_file(session: Session) -> str:
    config = session.config
    groups = session.json("reports")
    found = [
        (day(cell(row, config, "report_date")) or dt.date.min, cell(row, config, "report_folder"), row)
        for group in groups.values()
        if isinstance(group, list)
        for row in group
        if cell(row, config, "report_key") == config.field("bond_report")
    ]
    if not found:
        raise SourceFailed("layout_changed", config.field("bond_report"))
    _, folder, row = max(found, key=lambda one: one[0])
    base = config.pages["bonds"].base_url + "/"
    folder = folder.rstrip("/") + "/"
    if not folder.startswith(base):
        raise SourceFailed("config_error", "address not approved")
    return str(folder.removeprefix(base) + cell(row, config, "report_file"))


def page_or_failure(ask: Callable[[], Any]) -> Any:
    try:
        return ask()
    except SourceFailed as failure:
        return failure
    except (AttributeError, KeyError, TypeError) as error:
        return SourceFailed("layout_changed", type(error).__name__)


def fetch(subject: Subject, session: Session) -> Pages | None:
    return {
        "bonds": page_or_failure(lambda: session.text("bonds", file_path=newest_file(session))),
        "ratings": page_or_failure(lambda: session.json("ratings", isin=subject.isin)),
    }
