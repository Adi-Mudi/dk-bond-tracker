"""The settings. Version 1 builds the two for the amounts first: the eye of the top bar (PF-A6, decision D-08)."""

from collections.abc import Mapping
from typing import Any

from backend.src.features.settings import repository
from backend.src.features.settings.rules import CHANGEABLE, Prefs
from backend.src.shared.db import Database, settings_row
from backend.src.shared.errors import PreconditionFailed, RuleViolated


class SettingsService:
    def __init__(self, database: Database) -> None:
        self._database = database

    def get_prefs(self) -> Prefs:
        with self._database.read() as conn:
            return repository.prefs(conn)

    def update_prefs(self, body: Mapping[str, Any], version: str | None) -> Prefs:
        """A setting whose feature is not built yet is refused: the app would show a switch that does nothing."""
        if other := sorted(body.keys() - set(CHANGEABLE)):
            raise RuleViolated(errors=[(f"/{name}", "cannot be changed yet") for name in other])
        with self._database.write() as conn:
            old = repository.prefs(conn)
            if version is not None and version != etag(old):
                raise PreconditionFailed
            hidden = body.get("hideAmounts", old.hide_amounts)
            settings_row.keep_amounts(conn, hidden, body.get("startupHideAmounts", old.startup_hide_amounts))
            return repository.prefs(conn)


def etag(one: Prefs) -> str:
    return f'"{one.version}"'
