"""How often a website that did not answer is asked again."""

import threading
from collections.abc import Callable

from backend.src.shared.config import WEBSITES

REPEATS_IN_RESERVE: int = WEBSITES["repeats_in_reserve"]
CALLS_FOR_A_REPEAT: int = WEBSITES["calls_for_a_repeat"]  # so the repeats add at most 10 % to the calls of a website


class Repeats:
    """The repeats that one website has left: two in reserve, and each ten calls earn one more, never above two.

    `used` says that an earlier start of the app has asked again: then nothing is left. `note` keeps that before the
    repeat goes out, and takes it back when the reserve is whole again. A repeat that cannot be noted is not made."""

    def __init__(self, used: bool = False, note: Callable[[bool], bool] = lambda used: True) -> None:
        self._guard = threading.Lock()
        self._most = REPEATS_IN_RESERVE * CALLS_FOR_A_REPEAT
        self._earned = 0 if used else self._most
        self._noted = used
        self._note = note

    def earn(self) -> None:
        """For the first address of a call that is no repeat, and only when the website is really asked."""
        with self._guard:
            self._earned = min(self._most, self._earned + 1)
            if self._noted and self._earned == self._most:
                self._noted = not self._note(False)

    def take(self) -> bool:
        """A website that is down for long is not asked again and again: then only the next tap asks it."""
        with self._guard:
            if self._earned < CALLS_FOR_A_REPEAT:
                return False
            self._noted = self._noted or self._note(True)
            self._earned -= CALLS_FOR_A_REPEAT * self._noted
            return self._noted

    def pay(self) -> None:
        """A repeat that is sent on to one more address asks once more. What is owed is earned first."""
        with self._guard:
            self._earned -= CALLS_FOR_A_REPEAT

    def use_up(self) -> None:
        """Nothing is left: only ten calls earn the next repeat."""
        with self._guard:
            self._earned = 0
