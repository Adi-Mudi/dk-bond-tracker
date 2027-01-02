"""The start channel of the engine, the folder DKBT_DATA_DIR/run: the key of this start and the port it opened
(design D8-3, S7-L1-1.1, ADR-0073)."""

import hmac
import os
import secrets
from pathlib import Path


def write_nonce(data_dir: Path) -> str:
    """Makes a new nonce and hands it to the app. The port of an older start goes first: the app reads nothing without it."""
    (data_dir / "run/port").unlink(missing_ok=True)
    nonce = secrets.token_urlsafe(32)
    _hand_over(data_dir, "nonce", nonce)
    return nonce


def write_port(data_dir: Path, port: int) -> None:
    """Tells the app the open port. It is the last file of a start: once it is there, the nonce is there too."""
    _hand_over(data_dir, "port", str(port))


def _hand_over(data_dir: Path, name: str, text: str) -> None:
    """Old file removed, temp name with mode 0600, then renamed: nobody else reads it, and the app never half a file."""
    run = data_dir / "run"
    run.mkdir(mode=0o700, exist_ok=True)
    target, temp = run / name, run / f"{name}.new"
    target.unlink(missing_ok=True)
    temp.unlink(missing_ok=True)
    fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="ascii") as f:
        f.write(text)
    os.replace(temp, target)


def matches(sent: str | None, nonce: str) -> bool:
    return sent is not None and hmac.compare_digest(sent.encode("utf-8", "replace"), nonce.encode("ascii"))
