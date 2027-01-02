"""Settings of the engine, read once at start (design S10-L1-1.1, S10-L2-3.1; list: design/backend/settings.json)."""

import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from backend.src.shared import packed

_GIVEN = packed.read_json(packed.SOURCE / "shared/config/engine-settings.json")
_SERVER = _GIVEN["server"]
BIND_HOST: str = _SERVER["host"]
SERVER_THREADS: int = _SERVER["threads"]
SERVER_NAME: str | None = _SERVER["name"]
MAX_BODY: int = _SERVER["most_body_bytes"]
PACK_ABOVE: int = _SERVER["pack_above_bytes"]
WEBSITES: Mapping[str, Any] = _GIVEN["websites"]
LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")


class ConfigError(Exception):
    """A start value is missing or wrong. `key` names it; the value itself is never kept."""

    def __init__(self, key: str) -> None:
        super().__init__(f"setting {key} is missing or not allowed")
        self.key = key


MOST_STARTS = 2**31 - 1  # Android counts in an int


def boot_count(env: Mapping[str, str]) -> int | None:
    """How often Android has started this phone; None when it is missing or no number of 0 or more (FEAT-157)."""
    told = env.get("DKBT_BOOT_COUNT", "")
    is_number = told.isascii() and told.isdigit() and len(told) <= len(str(MOST_STARTS))
    return int(told) if is_number and int(told) <= MOST_STARTS else None


@dataclass(frozen=True)
class Serving:
    """How the port is served; `name` is what the answers tell about the server, None tells nothing."""

    host: str = BIND_HOST
    threads: int = SERVER_THREADS
    name: str | None = SERVER_NAME
    most_head: int = _SERVER["most_head_bytes"]
    most_body: int = _SERVER["most_read_bytes"]
    pack_above: int = PACK_ABOVE
    idle_s: int = _SERVER["idle_s"]


@dataclass(frozen=True)
class Settings:
    data_dir: Path
    port: int  # 0: the phone gives a free one (ADR-0073)
    build: str
    log_level: str
    secrets_port: int = 0
    boot_count: int | None = None
    DRIVE_BACKUP: bool = False
    DEBUG_TOOLS: bool = False

    @classmethod
    def from_env(cls, env: Mapping[str, str] = os.environ) -> "Settings":
        folder = env.get("DKBT_DATA_DIR", "")
        if not folder or not os.path.isdir(folder) or not os.access(folder, os.W_OK):
            raise ConfigError("DKBT_DATA_DIR")
        port = env.get("DKBT_PORT", str(_SERVER["port"]))
        if not (port.isascii() and port.isdigit() and (int(port) == 0 or 1024 <= int(port) <= 65535)):
            raise ConfigError("DKBT_PORT")
        build = env.get("DKBT_BUILD", "release")
        if build not in ("release", "debug"):
            raise ConfigError("DKBT_BUILD")
        level = env.get("ENGINE_LOG_LEVEL", "INFO") if build == "debug" else "INFO"
        if level not in LEVELS:
            raise ConfigError("ENGINE_LOG_LEVEL")
        secrets_port = env.get("DKBT_SECRETS_PORT", "0")
        if not (secrets_port.isascii() and secrets_port.isdigit()):
            raise ConfigError("DKBT_SECRETS_PORT")
        return cls(
            Path(folder), int(port), build, level, int(secrets_port), boot_count(env), DEBUG_TOOLS=build == "debug"
        )
