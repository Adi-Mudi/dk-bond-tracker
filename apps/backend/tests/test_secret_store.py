"""The engine's side of the SecretStore: right answers to the right question, and never a fallback."""

import json
import sys
import threading
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from backend.src.shared.secrets import SecretStoreUnavailable, ShellSecretStore


class Shell:
    """Plays the app: answers on another thread, in the opposite order when it holds two questions."""

    def __init__(self, hold=1, silent=False, ok=True):
        self.kept, self.asked, self.held, self.hold, self.silent, self.ok = {}, [], [], hold, silent, ok

    def set_enqueue_handler_func(self, port, handler):
        self.port, self.handler = port, handler

    def send_bytes(self, port, payload):
        assert port == self.port
        self.asked.append(json.loads(payload))
        self.held.append(self.asked[-1])
        if not self.silent and len(self.held) >= self.hold:
            held, self.held = self.held[::-1], []
            threading.Thread(target=lambda: [self.answer(q) for q in held]).start()

    def answer(self, q):
        value = None
        if q["do"] == "put":
            self.kept[q["name"]] = q["value"]
        elif q["do"] == "delete":
            self.kept.pop(q["name"], None)
        else:
            value = self.kept.get(q["name"])
        self.handler(json.dumps({"id": q["id"], "ok": self.ok, "value": value}).encode())


def test_put_get_delete():
    store = ShellSecretStore(Shell(), 7)
    assert store.get("google_token") is None
    store.put("google_token", "ключ ₹")
    assert store.get("google_token") == "ключ ₹"
    store.delete("google_token")
    assert store.get("google_token") is None


def test_two_threads_get_their_own_answers():
    shell = Shell(hold=2)
    shell.kept = {"one": "1", "two": "2"}
    store, got = ShellSecretStore(shell, 7), {}
    threads = [threading.Thread(target=lambda n=n: got.update({n: store.get(n)})) for n in ("one", "two")]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert got == {"one": "1", "two": "2"}


@pytest.mark.parametrize("shell", [Shell(silent=True), Shell(ok=False)])
def test_no_answer_or_a_refusal_is_an_error(shell):
    store = ShellSecretStore(shell, 7, limit=0.05)
    with pytest.raises(SecretStoreUnavailable) as e:
        store.put("google_token", "private-value")
    assert e.value.status == 502 and "private-value" not in str(e.value)
    shell.handler(b'{"id": 1, "ok": true, "value": null}')  # an answer that comes too late is dropped


@pytest.mark.parametrize("name", ["", "Google", "a b", "../x", "a" * 41])
def test_wrong_names_are_not_sent(name):
    shell = Shell()
    with pytest.raises(ValueError):
        ShellSecretStore(shell, 7).get(name)
    assert shell.asked == []
