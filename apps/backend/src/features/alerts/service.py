from collections.abc import Sequence
from dataclasses import dataclass

from backend.src.features.alerts import repository
from backend.src.features.alerts.repository import Alert
from backend.src.features.sync import storing
from backend.src.shared.db import Database, alert_rows
from backend.src.shared.errors import NotFound, ValidationFailed

LIMIT = 100


@dataclass(frozen=True)
class AlertPage:
    rows: Sequence[Alert]
    cursor: str | None
    counts: dict[str, int]


class AlertsService:
    def __init__(self, database: Database) -> None:
        self._database = database

    def get_alerts(self, severity: str | None = None, cursor: str | None = None, limit: int = LIMIT) -> AlertPage:
        """The cursor is the last alert that was shown. When it was dismissed since, the app reads from the start."""
        with self._database.read() as conn:
            every = repository.feed(conn)
        counts = {name: sum(one.severity == name for one in every) for name in ("Danger", "Mismatch", "Reminder")}
        rows = [one for one in every if severity in (None, one.severity)]
        start = 0
        if cursor is not None:
            known = [one.row for one in rows]
            if cursor not in known:
                raise ValidationFailed(errors=[("query:cursor", "is no cursor of this list")])
            start = known.index(cursor) + 1
        page = rows[start : start + limit]
        more = start + limit < len(rows)
        return AlertPage(page, page[-1].row if more else None, counts)

    def dismiss_alert(self, row: str) -> None:
        with self._database.write() as conn:
            if not alert_rows.dismiss(conn, row, storing.in_ms(storing.now())):
                raise NotFound("No alert with this id exists.")
