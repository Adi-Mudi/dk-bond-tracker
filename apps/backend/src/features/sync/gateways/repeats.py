"""How often a website that did not answer is asked again."""

import threading
from collections.abc import Callable

from backend.src.shared.config import WEBSITES

REPEATS_IN_RESERVE: int = WEBSITES["repeats_in_reserve"]
CALLS_FOR_A_REPEAT: int = WEBSITES["calls_for_a_repeat"]  # so the repeats add at most 10 % to the calls of a website


class Repeats:
    """The repeats that one website has left: two in reserve, and each ten calls earn one more, never above two.

    `earned` is what an earlier start of the app left, and `note` keeps a repeat before it goes out: a repeat that
    cannot be noted is not made."""

    def __init__(self, earned: int | None = None, note: Callable[[], bool] = lambda: True) -> None:
        self._guard = threading.Lock()
        self._most = REPEATS_IN_RESERVE * CALLS_FOR_A_REPEAT
        self._earned = self._most if earned is None else min(self._most, earned)
        self._note = note

    def earn(self) -> None:
        """For each call that is no repeat."""
        with self._guard:
            self._earned = min(self._most, self._earned + 1)

    def take(self) -> bool:
        """A website that is down for long is not asked again and again: then only the next tap asks it."""
        with self._guard:
            may = self._earned >= CALLS_FOR_A_REPEAT
            self._earned -= CALLS_FOR_A_REPEAT * may
            return may and self._note()

    def use_up(self) -> None:
        """Nothing is left: only ten calls earn the next repeat."""
        with self._guard:
            self._earned = 0
