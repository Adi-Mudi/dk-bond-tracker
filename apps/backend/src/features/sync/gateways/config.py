from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from backend.src.features.sync.rules import SourceFailed
from backend.src.shared import packed
from backend.src.shared.config import WEBSITES

KINDS = {"json", "html", "xml", "file"}
ROLES = ("facts", "ratings", "news")
MAX_BYTES: int = WEBSITES["most_page_bytes"]
MAX_READ_S: int = WEBSITES["most_read_s"]
MAX_FILE_BYTES: int = WEBSITES["most_file_bytes"]
MAX_CUT_PAUSE_MINUTES: int = WEBSITES["most_cut_pause_minutes"]
MAX_PARALLEL: int = WEBSITES["most_parallel"]
MAX_CONNECT_S: int = WEBSITES["most_connect_s"]
APPROVED_HOSTS = frozenset(packed.read_json(packed.SOURCE / "features/sync/gateways/approved-hosts.json")["hosts"])


@dataclass(frozen=True)
class Page:
    path: str
    query: Mapping[str, str]
    kind: str
    base_url: str
    read_timeout_s: float
    max_bytes: int
    keep_minutes: int


@dataclass(frozen=True)
class Waits:
    """Seconds: to connect, before a second try, after a 429 without a time, and after a refusal."""

    connect: float
    retry: float
    unknown: int
    blocked: int


@dataclass(frozen=True)
class SourceConfig:
    code: str
    name: str
    enabled: bool
    priority: int
    role: str
    last_checked: str
    headers: Mapping[str, str]
    requests_per_minute: int
    parallel: int
    waits: Waits
    cut_pause_minutes: int
    not_found_status: int
    not_found_text: str
    pages: Mapping[str, Page]
    fields: Mapping[str, str]
    tables: Mapping[str, Mapping[str, str]]
    check: Mapping[str, Any]

    def field(self, name: str) -> str:
        if name not in self.fields:
            raise SourceFailed("config_error", f"fields.{name}")
        return self.fields[name]

    def table(self, name: str) -> Mapping[str, str]:
        if name not in self.tables:
            raise SourceFailed("config_error", f"tables.{name}")
        return self.tables[name]


def choose(table: Mapping[str, str], value: object) -> str | None:
    wanted = str(value).strip().lower()
    return next((name for word, name in table.items() if word.lower() == wanted), None)


def need(row: Mapping[str, Any], key: str, kind: type | tuple[type, ...]) -> Any:
    value = row.get(key)
    if not isinstance(value, kind) or (isinstance(value, bool) and kind is not bool) or value == "":
        raise SourceFailed("config_error", key)
    return value


def page(name: str, row: Mapping[str, Any], base_url: str) -> Page:
    kind = need(row, "kind", str)
    base = str(row.get("base_url", base_url))
    path = need(row, "path", str)
    if kind not in KINDS or not base.startswith("https://") or not path.startswith("/"):
        raise SourceFailed("config_error", f"pages.{name}")
    is_file = kind == "file"
    given = row.get("read_timeout_s")
    read_timeout_s = float(given) if isinstance(given, (int, float)) else 0.0
    if not 0 < read_timeout_s <= MAX_READ_S:
        raise SourceFailed("config_error", f"pages.{name}.read_timeout_s")
    return Page(
        path,
        {str(k): str(v) for k, v in row.get("query", {}).items()},
        kind,
        base.rstrip("/"),
        read_timeout_s,
        min(int(row.get("max_bytes", MAX_FILE_BYTES if is_file else MAX_BYTES)), MAX_FILE_BYTES),
        int(row.get("keep_minutes", 0)),
    )


def waits(row: Mapping[str, Any]) -> Waits:
    numbers = (int, float)
    found = Waits(
        float(need(row, "connect", numbers)),
        float(need(row, "retry", numbers)),
        need(row, "unknown", int),
        need(row, "blocked", int),
    )
    if not 0 < found.connect <= MAX_CONNECT_S or found.retry <= 0 or not 0 < found.unknown <= found.blocked:
        raise SourceFailed("config_error", "waits_s")
    return found


def parse(row: Mapping[str, Any]) -> SourceConfig:
    limit = need(row, "requests_per_minute", int)
    if not 1 <= limit <= 600:
        raise SourceFailed("config_error", "requests_per_minute")
    parallel = need(row, "parallel", int)
    if not 1 <= parallel <= MAX_PARALLEL:
        raise SourceFailed("config_error", "parallel")
    cut_pause = need({"cut_pause_minutes": 0, **row}, "cut_pause_minutes", int)
    if not 0 <= cut_pause <= MAX_CUT_PAUSE_MINUTES:
        raise SourceFailed("config_error", "cut_pause_minutes")
    role = need(row, "role", str)
    if role not in ROLES:
        raise SourceFailed("config_error", "role")
    base_url = need(row, "base_url", str)
    not_found = row.get("not_found", {})
    return SourceConfig(
        code=need(row, "code", str),
        name=need(row, "name", str),
        enabled=need(row, "enabled", bool),
        priority=need(row, "priority", int),
        role=role,
        last_checked=need(row, "last_checked", str),
        headers={str(k): str(v) for k, v in need(row, "headers", dict).items()},
        requests_per_minute=limit,
        parallel=parallel,
        waits=waits(need(row, "waits_s", dict)),
        cut_pause_minutes=cut_pause,
        not_found_status=int(not_found.get("status", 0)),
        not_found_text=str(not_found.get("text", "")),
        pages={name: page(name, one, base_url) for name, one in need(row, "pages", dict).items()},
        fields={str(k): str(v) for k, v in need(row, "fields", dict).items()},
        tables={str(k): {str(a): str(b) for a, b in v.items()} for k, v in row.get("tables", {}).items()},
        check=need(row, "check", dict),
    )


def load(folder: Path) -> SourceConfig:
    try:
        return parse(packed.read_json(folder / "source.json"))
    except (OSError, ValueError, AttributeError) as error:
        raise SourceFailed("config_error", type(error).__name__) from error
