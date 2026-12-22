"""SecretStore: get, put and delete by name (design D6-4). The secrets live in the phone's Keystore storage, which the app shell owns.

The engine asks the shell over the in-process byte channel of the embedded Python (ADR-BE-0008); nothing goes over HTTP,
into a file or into the log."""

import itertools
import json
import queue
import re
from collections.abc import Callable
from typing import Protocol

from backend.src.shared.errors import UpstreamFailed

NAME = re.compile(r"[a-z][a-z0-9_]{0,39}")
LIMIT_SECONDS = 5.0


class SecretStoreUnavailable(UpstreamFailed):
    """There is no fallback to another storage."""

    text = "The safe storage of the phone did not answer. Nothing was changed; try again."


class SecretStore(Protocol):
    def get(self, name: str) -> str | None: ...
    def put(self, name: str, value: str) -> None: ...
    def delete(self, name: str) -> None: ...


class Bridge(Protocol):
    """The two calls of the module `dart_bridge`, which exists only inside the app."""

    def send_bytes(self, port: int, payload: bytes, /) -> object: ...
    def set_enqueue_handler_func(self, port: int, handler: Callable[[bytes], None], /) -> object: ...


class ShellSecretStore:
    def __init__(self, bridge: Bridge, port: int, limit: float = LIMIT_SECONDS) -> None:
        self._bridge, self._port, self._limit = bridge, port, limit
        self._numbers = itertools.count(1)
        self._waiting: dict[int, queue.SimpleQueue[dict[str, object]]] = {}
        bridge.set_enqueue_handler_func(port, self._answered)

    def get(self, name: str) -> str | None:
        value = self._ask("get", name)
        return value if isinstance(value, str) else None

    def put(self, name: str, value: str) -> None:
        self._ask("put", name, value)

    def delete(self, name: str) -> None:
        self._ask("delete", name)

    def _answered(self, payload: bytes) -> None:
        """Runs on the thread of the app: it only hands the answer over."""
        answer = json.loads(bytes(payload))
        if box := self._waiting.get(answer["id"]):
            box.put(answer)

    def _ask(self, action: str, name: str, value: str | None = None) -> object:
        if not NAME.fullmatch(name):
            raise ValueError("wrong secret name")
        number = next(self._numbers)
        box = self._waiting[number] = queue.SimpleQueue()
        try:
            self._bridge.send_bytes(
                self._port, json.dumps({"id": number, "do": action, "name": name, "value": value}).encode()
            )
            answer = box.get(timeout=self._limit)
        except queue.Empty:
            raise SecretStoreUnavailable from None
        finally:
            del self._waiting[number]
        if answer.get("ok") is not True:
            raise SecretStoreUnavailable
        return answer.get("value")
