"""Sync this bond: one Fetch at the wish of the owner (FEAT-114). It writes the facts of the websites, nothing else."""

import time
from collections.abc import Callable
from typing import TYPE_CHECKING

from backend.src.shared.errors import NoInternet, RateLimited

if TYPE_CHECKING:
    from backend.src.features.sync.rules import BondFacts

WAIT_S = 30
clock = time.monotonic


class Refreshes:
    """In memory: after a new start of the engine nobody has to wait. One thread at a time asks."""

    def __init__(self, look_up: "Callable[[str], BondFacts | None]") -> None:
        self._look_up = look_up
        self._ended: dict[str, float] = {}  # only the bonds that still wait

    def ask(self, row: str, isin: str) -> None:
        """Asks the websites for one bond; the next tap on it waits 30 seconds.

        Without internet no website was asked, so the next tap may come at once."""
        now = clock()
        self._ended = {one: ended for one, ended in self._ended.items() if ended + WAIT_S > now}
        if row in self._ended:
            left = self._ended[row] + WAIT_S - now
            raise RateLimited(int(left) + (left > int(left)))
        try:
            self._look_up(isin)
        except NoInternet:
            raise
        except BaseException:
            self._ended[row] = clock()
            raise
        self._ended[row] = clock()
