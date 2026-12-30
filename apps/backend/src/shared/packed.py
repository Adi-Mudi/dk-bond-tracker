"""The one list of the files beside the code that the engine reads, for the engine and for the build of the app.

config/scripts/pack_engine.py packs exactly these. The engine opens them only here, and a file that is not in the list is
refused on a computer too: so every test stops it, and not the phone of the owner."""

import json
from pathlib import Path, PurePosixPath
from typing import Any

SOURCE = Path(__file__).resolve().parents[1]
FILES = (
    "features/sync/gateways/*/source.json",
    "features/sync/gateways/approved-hosts.json",
    "shared/config/engine-settings.json",
    "shared/http/operations.json",
)


class NotPacked(Exception):
    """The file would be missing in the app: its name belongs into FILES."""


def is_listed(name: str) -> bool:
    return any(PurePosixPath(name).full_match(one) for one in FILES)


def read_json(file: Path) -> Any:
    if file.is_relative_to(SOURCE) and not is_listed(file.relative_to(SOURCE).as_posix()):
        raise NotPacked(file.name)
    return json.loads(file.read_text(encoding="utf-8"))
