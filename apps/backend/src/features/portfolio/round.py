"""Sync this bond: one Fetch at the wish of the owner (FEAT-114). It writes the facts of the websites, nothing else."""

import threading
import time
from collections.abc import Callable
from typing import TYPE_CHECKING

from backend.src.shared.errors import NoInternet, RateLimited

if TYPE_CHECKING:
    from backend.src.features.sync.rules import BondFacts

WAIT_S = 30
clock = time.monotonic


class Refreshes:
    """In memory: after a new start of the engine nobody has to wait."""

    def __init__(self, look_up: "Callable[[str], BondFacts | None]") -> None:
        self._look_up = look_up
        self._guard = threading.Lock()
        self._last: dict[str, tuple[str, float]] = {}

    def ask(self, row: str, isin: str, key: str) -> bool:
        """Whether the websites were asked now. The same tap (`key`) never asks twice; another one waits 30 seconds.

        A second tap stands still until the first one has its answer. Without internet no website was asked, so the
        next tap may come at once."""
        with self._guard:
            last, ended = self._last.get(row, ("", 0.0))
            if last == key:
                return False
            left = ended + WAIT_S - clock()
            if last and left > 0:
                raise RateLimited(int(left) + (left > int(left)))
            try:
                self._look_up(isin)
            except NoInternet:
                raise
            except BaseException:
                self._last[row] = ("failed", clock())
                raise
            self._last[row] = (key, clock())
            return True
