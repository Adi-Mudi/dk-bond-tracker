import datetime as dt
from collections.abc import Mapping
from typing import Any

from backend.src.features.sync.gateways.config import SourceConfig
from backend.src.features.sync.gateways.engine import Pages, Session, cell, find_companies, pick
from backend.src.features.sync.gateways.tables import named_rows, rows_of_bond
from backend.src.features.sync.names import without_legal_words
from backend.src.features.sync.rules import NO_END_YEAR, SourceFailed, Subject


def released_on(release: Mapping[str, Any], config: SourceConfig) -> dt.date | None:
    written = str(cell(release, config, "release_date") or "").split(" ")[0]
    try:
        on = dt.datetime.strptime(written, "%m/%d/%Y").replace(tzinfo=dt.UTC).date()
    except ValueError:
        return None
    return None if on.year == NO_END_YEAR else on


def fetch(subject: Subject, session: Session) -> Pages | None:
    config, limits = session.config, session.config.table("limits")

    def search(name: str) -> object:
        return pick(session.json("search", company=without_legal_words(name)), config, "issuers")

    releases = []
    for issuer in find_companies(subject, config, "issuer_name", search)[: int(limits["issuers"])]:
        found = session.json("releases", issuer=str(cell(issuer, config, "issuer_id"))) or []
        dated = [(released_on(release, config), str(cell(release, config, "release_id"))) for release in found]
        if found and not any(date for date, _ in dated):
            raise SourceFailed("layout_changed", config.field("release_date"))
        releases += [(date, number, issuer) for date, number in dated if date]
    releases.sort(key=lambda one: one[0], reverse=True)
    for date, number, issuer in releases[: int(limits["releases"])]:
        bonds = cell(session.json("release", release=number)[0], config, "bonds")
        if subject.isin not in str(bonds):
            continue
        listed = list(named_rows(bonds, config.table("columns")))
        if not listed or rows_of_bond(listed, subject.isin):
            return {"issuer": issuer, "bonds": bonds, "released_on": date}
    return None
