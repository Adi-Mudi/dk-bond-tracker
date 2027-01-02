"""One log file of JSON lines, on the phone only (design S9-L4-6.2, field dictionary in errors-detail.json).

A record is an event name plus named fields. Free text is not accepted, and every value is masked before it is written."""

import hashlib
import json
import logging
import logging.handlers
import re
import time
import traceback
from contextvars import ContextVar
from datetime import UTC, datetime
from pathlib import Path

FILE_BYTES, OLD_FILES = 1_000_000, 3  # 4 MB, and 1 MB for the app's own shell.jsonl
KEEP_DAYS, STACK_CHARS = 7, 8000
NEVER = {
    "amount",
    "isin",
    "nonce",
    "token",
    "email",
    "body",
    "query_values",
    "code_verifier",
    "state",
    "password",
    "authorization",
}
# A whole word, with the rest of the address if it is one, and of every address that hangs on it. Each letter is read
# once (++ gives none back), so a name of any length is found and the work grows only with the length of the text.
# Every sign from \x80 on counts as a letter, so the app (shell_log.dart) and the engine cut at the same places.
WORDS = re.compile(r"[\w.+'\x80-\U0010ffff-]++(@[\w\x80-\U0010ffff-]++\.[\w.\x80-\U0010ffff-]++)*+", re.ASCII)
# An ISIN, one of India also when it touches a number or a word, and the one key of Google. Our own ids (ULID) hold no I,
# so they stay readable. (?=(…)) also finds one that begins inside another private value.
KEYS = re.compile(r"(?=(\b[A-Z]{2}[A-Z0-9]{9}[0-9]\b|IN[A-Z0-9]{9}[0-9]|1//[\w\x80-\U0010ffff-]+))", re.ASCII)
# The other key of Google, with every dot in it. Not in KEYS: there each "ya29." would read the same letters again.
TOKENS = re.compile(r"ya29\.[\w.\x80-\U0010ffff-]+", re.ASCII)
SEVERITY = {"DEBUG": 5, "INFO": 9, "WARNING": 13, "ERROR": 17, "CRITICAL": 21}
# The rest of a number that touches a hidden place, in front of it or behind it, goes too.
NUMBERS = re.compile(r"(?<=\*\*\*)[\d,.]*\d|\d[\d,.]*(?:\d|(?=\*\*\*))")
# The events in use, with the level and the fields of the design (errors-detail.json event_catalog). A test compares them.
EVENTS = {
    "engine_started": ("INFO", {"appVersion", "buildType", "schemaVersion", "buildCommit", "buildTime"}),
    "startup_failed": ("CRITICAL", {"key", "excType", "stack"}),
    "db_open_failed": ("CRITICAL", {"excType"}),
    "request_summary": ("INFO", {"operationId", "status", "code", "durationMs"}),
    "validation_rejected": ("INFO", {"operationId", "fields"}),
    "internal_error": ("ERROR", {"operationId", "excType", "stack", "fingerprint"}),
    "auth_failed": ("WARNING", {"operationId", "reason"}),
    "outbound_call": (
        "INFO (WARNING on failure)",
        {"source", "host", "pathTemplate", "status", "durationMs", "attempt", "breaker", "vendorRequestId"},
    ),
    "settings_changed": ("INFO", {"setting"}),
    "source_blocked": ("WARNING", {"source", "reason"}),
    "source_drift": ("WARNING", {"source", "selector"}),
    "data_rejected": ("WARNING", {"source", "field", "rule"}),
    "job_failed": ("ERROR", {"jobId", "jobType", "attempt", "code", "excType", "stack"}),
    "job_postponed": ("INFO", {"jobType"}),
    "job_timeout": ("WARNING", {"jobId", "jobType"}),
    "job_finished": ("INFO", {"jobId", "jobType", "durationMs", "counts"}),
}
request_id: ContextVar[str | None] = ContextVar("request_id", default=None)
_log = logging.getLogger("engine")


def private_places(text: str) -> list[tuple[int, int]]:
    """Start and end of each ISIN, mail address and key, in the order of the text; they can lie over each other.
    All look at the text as it came: an address that is taken out first would leave a half of the key beside it."""
    addresses = [word.span() for word in WORDS.finditer(text) if word[1]]
    tokens = [token.span() for token in TOKENS.finditer(text)]
    return sorted(addresses + tokens + [key.span(1) for key in KEYS.finditer(text)])


def _hide(text: str) -> str:
    kept, done = [], 0
    for start, end in private_places(text):
        if start >= done:
            kept += [text[done:start], "***"]
        done = max(done, end)
    return "".join(kept) + text[done:]


def clean(value: object) -> object:
    if isinstance(value, str):
        return _hide(value)
    if isinstance(value, dict):
        return {k: clean(v) for k, v in value.items() if k.lower() not in NEVER}
    if isinstance(value, (list, tuple)):
        return [clean(v) for v in value]
    return value


class JsonLines(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        now = datetime.fromtimestamp(record.created, UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")
        row = {
            "ts": now,
            "level": record.levelname,
            "severityNumber": SEVERITY[record.levelname],
            "event": record.getMessage(),
            "service": "engine",
            "logSchema": 1,
        }
        if request_id.get():
            row["requestId"] = request_id.get()
        row.update(getattr(record, "fields", {}))
        return json.dumps(clean(row), ensure_ascii=False)


def start(data_dir: Path, level: str) -> None:
    folder = data_dir / "logs"
    folder.mkdir(mode=0o700, exist_ok=True)
    oldest = time.time() - KEEP_DAYS * 86400
    for file in folder.glob("engine.jsonl*"):
        if file.stat().st_mtime < oldest:
            file.unlink()
    handler = logging.handlers.RotatingFileHandler(
        folder / "engine.jsonl", maxBytes=FILE_BYTES, backupCount=OLD_FILES, encoding="utf-8"
    )
    handler.setFormatter(JsonLines())
    stop()
    _log.addHandler(handler)
    _log.setLevel(level)
    _log.propagate = False


def stop() -> None:
    for h in list(_log.handlers):
        _log.removeHandler(h)
        h.close()


def event(name: str, **fields: object) -> None:
    """Writes one event. A field the design does not name is left out; an unknown event keeps only its name."""
    level, known = EVENTS.get(name, ("WARNING", set()))
    level = "WARNING" if fields.get("failed") else level.split(" (")[0]
    allowed = {k: v for k, v in fields.items() if k in known or k == "requestId"}
    _log.log(logging.getLevelNamesMapping()[level], name, extra={"fields": allowed})


def error_fields(error: BaseException) -> dict[str, str]:
    """Class, message and call places of an error. The message can repeat what the owner typed, so its numbers are hidden too."""
    # A foreign ISIN that touched a number stands alone only when the number is out, so the mask looks again.
    text = _hide(NUMBERS.sub("#", _hide(str(error))))
    places = [f"{f.name} {Path(f.filename).name}:{f.lineno}" for f in traceback.extract_tb(error.__traceback__)]
    return {
        "excType": type(error).__name__,
        "stack": " < ".join([text, *reversed(places)])[:STACK_CHARS],
    }


def fingerprint(error: BaseException, operation_id: str | None) -> str:
    """The same fault gets the same short mark, so faults can be counted: class, innermost place in our code, operation."""
    ours = [
        f"{f.filename.rsplit('backend/src/', 1)[1]}:{f.name}"
        for f in traceback.extract_tb(error.__traceback__)
        if "backend/src/" in f.filename
    ]
    text = "|".join([type(error).__name__, ours[-1] if ours else "", operation_id or ""])
    return hashlib.sha256(text.encode()).hexdigest()[:12]
