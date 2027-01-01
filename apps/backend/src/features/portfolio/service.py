"""The reads and writes of the Portfolio, one public function for each operation of the contract."""

from collections.abc import Sequence
from dataclasses import dataclass

from backend.src.features.portfolio import repository
from backend.src.features.portfolio.repository import Payment
from backend.src.shared.db import Database
from backend.src.shared.errors import NotFound, ValidationFailed

LIMIT = 100


@dataclass(frozen=True)
class PaymentPage:
    rows: Sequence[Payment]
    cursor: str | None


class PortfolioService:
    def __init__(self, database: Database) -> None:
        self._database = database

    def get_payments(self, holding: str, cursor: str | None = None, limit: int = LIMIT) -> PaymentPage:
        """The saved payments of a bought bond, the oldest month first. The cursor is the last payment that was shown."""
        with self._database.read() as conn:
            if repository.holding_of(conn, holding) is None:
                raise NotFound("No bond with this id is in the Portfolio.")
            rows = repository.payments_of(conn, [holding])[holding]
        start = 0
        if cursor is not None:
            known = [one.row for one in rows]
            if cursor not in known:
                raise ValidationFailed(errors=[("query:cursor", "is no cursor of this list")])
            start = known.index(cursor) + 1
        page = rows[start : start + limit]
        return PaymentPage(page, page[-1].row if start + limit < len(rows) else None)
