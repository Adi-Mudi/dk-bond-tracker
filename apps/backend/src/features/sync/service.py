from collections.abc import Mapping

from backend.src.features.sync.gateways.client import Caller, Deadline
from backend.src.features.sync.gateways.engine import Engine
from backend.src.features.sync.rules import SourceFacts, SourceFailed, Subject


class SyncService:
    def __init__(self, engines: Mapping[str, Engine], caller: Caller) -> None:
        self._engines = engines
        self._caller = caller

    def ask(self, name: str, subject: Subject, deadline: Deadline | None = None) -> SourceFacts | None:
        if name not in self._engines:
            raise SourceFailed("config_error", name)
        return self._engines[name].look_up(subject, self._caller, deadline)
