import importlib
from dataclasses import dataclass
from pathlib import Path

from backend.src.features.sync.gateways.config import load
from backend.src.features.sync.gateways.engine import Engine
from backend.src.features.sync.rules import SourceFailed
from backend.src.shared import logging as log
from backend.src.shared import packed

FOLDER = packed.SOURCE / "features/sync/gateways"


@dataclass(frozen=True)
class Engines:
    ready: dict[str, Engine]
    broken: dict[str, str]


def load_engine(folder: Path) -> Engine:
    config = load(folder)
    base = f"{__name__}.{folder.name}"
    fetch = importlib.import_module(f"{base}.fetch").fetch
    read = importlib.import_module(f"{base}.read").read
    return Engine(config, fetch, read)


def load_engines(root: Path = FOLDER) -> Engines:
    ready: dict[str, Engine] = {}
    broken: dict[str, str] = {}
    for file in sorted(root.glob("*/source.json")):
        name = file.parent.name
        try:
            engine = load_engine(file.parent)
        except SourceFailed as failure:
            broken[name] = str(failure)
        except (ImportError, SyntaxError, AttributeError, NameError) as error:
            broken[name] = type(error).__name__
        else:
            if engine.config.enabled:
                ready[name] = engine
    for name, reason in broken.items():
        log.event("source_blocked", source=name, reason=reason)
    return Engines(dict(sorted(ready.items(), key=lambda pair: pair[1].config.priority)), broken)
