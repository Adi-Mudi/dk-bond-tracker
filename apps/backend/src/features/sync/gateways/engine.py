import json
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from backend.src.features.sync.gateways.client import Answer, Caller, Deadline
from backend.src.features.sync.gateways.config import SourceConfig
from backend.src.features.sync.names import company_key, spellings
from backend.src.features.sync.rules import SourceFacts, SourceFailed, Subject
from backend.src.shared import logging as log

Pages = Mapping[str, Any]


class Session:
    def __init__(self, config: SourceConfig, caller: Caller, deadline: Deadline | None = None) -> None:
        self.config = config
        self._caller = caller
        self._deadline = deadline or Deadline()

    def get(self, page: str, **values: str) -> Answer | None:
        if page not in self.config.pages:
            raise SourceFailed("config_error", f"pages.{page}")
        answer = self._caller.get(self.config, self.config.pages[page], values, self._deadline)
        return None if answer.status == self.config.not_found_status else answer

    def json(self, page: str, **values: str) -> Any:
        answer = self.get(page, **values)
        if answer is None:
            return None
        try:
            return json.loads(answer.body, parse_float=Decimal)
        except ValueError as error:
            raise SourceFailed("layout_changed", f"{page}: not json") from error

    def text(self, page: str, **values: str) -> str | None:
        answer = self.get(page, **values)
        return None if answer is None else answer.body.decode("utf-8-sig", "replace")

    def block(self, reason: str) -> None:
        self._caller.block(self.config, reason)


Fetch = Callable[[Subject, Session], Pages | None]
Read = Callable[[Pages, Subject, SourceConfig], SourceFacts | None]


@dataclass(frozen=True)
class Engine:
    config: SourceConfig
    fetch: Fetch
    read: Read

    def look_up(self, subject: Subject, caller: Caller, deadline: Deadline | None = None) -> SourceFacts | None:
        try:
            pages = self.fetch(subject, Session(self.config, caller, deadline))
            return None if pages is None else self.read(pages, subject, self.config)
        except SourceFailed as failure:
            self._report(failure)
            raise
        except Exception as error:
            unexpected = SourceFailed("layout_changed", type(error).__name__)
            self._report(unexpected)
            raise unexpected from error

    def _report(self, failure: SourceFailed) -> None:
        if failure.kind == "layout_changed":
            log.event("source_drift", source=self.config.code, selector=failure.field)


def pick(pages: Pages, config: SourceConfig, name: str) -> Any:
    path = config.field(name)
    found: Any = pages
    for step in path.split("."):
        if found is None:
            return None
        if not isinstance(found, Mapping) or step not in found:
            raise SourceFailed("layout_changed", path)
        found = found[step]
    return found


def cell(row: Mapping[str, Any], config: SourceConfig, name: str) -> Any:
    key = config.field(name)
    if key not in row:
        raise SourceFailed("layout_changed", key)
    return row[key]


def optional(row: Mapping[str, Any], config: SourceConfig, name: str) -> Any:
    """A value that may be missing on a page: a missing one is empty, never a failure."""
    return row.get(config.field(name))


def rows(pages: Pages, config: SourceConfig, name: str) -> list[Mapping[str, Any]]:
    found = pick(pages, config, name)
    if found is None:
        return []
    if not isinstance(found, list) or not all(isinstance(row, Mapping) for row in found):
        raise SourceFailed("layout_changed", config.field(name))
    return found


def find_companies(
    subject: Subject, config: SourceConfig, name: str, ask: Callable[[str], Any]
) -> list[Mapping[str, Any]]:
    wanted = subject.need_company()
    for words in spellings(wanted):
        answer = ask(words)
        if not isinstance(answer, list):
            raise SourceFailed("layout_changed", f"{name}: not a list")
        same = [row for row in answer if company_key(cell(row, config, name)) == company_key(wanted)]
        if same:
            return sorted(same, key=lambda row: len(str(cell(row, config, name))))
    return []


def issuer_type(kind: str, description: str) -> str | None:
    words = f"{kind} {description}".upper().replace("-", " ")
    if "SECURITISED" in words or "PASS THROUGH" in words:
        return "sdi"
    if "NON CONVERTIBLE" in words and "DEBENTURE" in words:
        return "ncd"
    return "corporate_bond" if "BOND" in words or "DEBENTURE" in words else None
