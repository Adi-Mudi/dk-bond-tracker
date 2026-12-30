"""What was worked out of a bond stays in memory for the list, as long as its stored rows and the day are the same.

The rows are read from the database for every list, so a write shows at once and nothing has to be emptied. The clock
of the phone may be set back: another day is another day."""

import datetime as dt
from collections.abc import Callable

MOST_KEPT = 1_000  # bonds


class Kept[Rows, Worked]:
    def __init__(self, work: Callable[[Rows, dt.date], Worked]) -> None:
        """`work` may use nothing but the rows and the day, and nobody changes what it gives."""
        self._work = work
        self._kept: tuple[dt.date | None, dict[str, tuple[Rows, Worked]]] = (None, {})

    def of(self, isin: str, rows: Rows, day: dt.date) -> Worked:
        """Two threads may work out the same bond at once: both get the same, and one of them stays."""
        day_kept, kept = self._kept
        if day_kept != day:
            kept = {}
            self._kept = (day, kept)
        found = kept.get(isin)
        if found is None or found[0] != rows:
            if len(kept) >= MOST_KEPT:
                kept.clear()
            found = (rows, self._work(rows, day))
            kept[isin] = found
        return found[1]
