import datetime as dt
import json
import re
from typing import Any

from backend.src.features.sync.gateways.engine import Pages, Session, cell, find_companies, pick
from backend.src.features.sync.gateways.tables import named_rows, rows_of_bond
from backend.src.features.sync.rules import Subject, day


def squeezed(value: str) -> str:
    return re.sub(r"[^a-z0-9]", "", value.lower().replace("&", "and"))


def fetch(subject: Subject, session: Session) -> Pages | None:
    config = session.config

    def search(name: str) -> Any:
        answer = session.text("company", filters=json.dumps({config.field("company_filter"): name}))
        return pick(json.loads(answer), config, "companies") if answer and answer.strip() else []

    found = find_companies(subject, config, "company", search)
    if not found:
        return None
    own = [
        row for row in found if squeezed(cell(row, config, "file")).startswith(squeezed(cell(row, config, "company")))
    ]
    newest = sorted(own or found, key=lambda one: day(cell(one, config, "rated_on")) or dt.date.min, reverse=True)
    without_table = None
    for row in newest[: int(config.table("limits")["documents"])]:
        document = session.text("document", file=cell(row, config, "file"))
        if not document or subject.isin not in document:
            continue
        listed = list(named_rows(document, config.table("columns")))
        if rows_of_bond(listed, subject.isin):
            return {"row": row, "document": document}
        if not listed and without_table is None:
            without_table = {"row": row, "document": document}
    return without_table
