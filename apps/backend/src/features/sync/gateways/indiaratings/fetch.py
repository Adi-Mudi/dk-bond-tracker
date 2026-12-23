import datetime as dt
from collections.abc import Mapping
from typing import Any

from backend.src.features.sync.gateways.config import SourceConfig
from backend.src.features.sync.gateways.engine import Pages, Session, cell, find_companies, pick
from backend.src.features.sync.rules import Subject, without_legal_words


def released_on(release: Mapping[str, Any], config: SourceConfig) -> dt.date:
    written = str(cell(release, config, "release_date")).split(" ")[0]
    return dt.datetime.strptime(written, "%m/%d/%Y").replace(tzinfo=dt.UTC).date()


def fetch(subject: Subject, session: Session) -> Pages | None:
    config, limits = session.config, session.config.table("limits")

    def search(name: str) -> object:
        return pick(session.json("search", company=without_legal_words(name)), config, "issuers")

    releases = []
    for issuer in find_companies(subject, config, "issuer_name", search)[: int(limits["issuers"])]:
        found = session.json("releases", issuer=str(cell(issuer, config, "issuer_id"))) or []
        releases += [
            (released_on(release, config), str(cell(release, config, "release_id")), issuer) for release in found
        ]
    releases.sort(key=lambda one: one[0], reverse=True)
    for date, number, issuer in releases[: int(limits["releases"])]:
        bonds = cell(session.json("release", release=number)[0], config, "bonds")
        if subject.isin in str(bonds):
            return {"issuer": issuer, "bonds": bonds, "released_on": date}
    return None
