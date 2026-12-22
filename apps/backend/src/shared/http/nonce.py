"""The per-run nonce and its start channel, DKBT_DATA_DIR/run/nonce (design D8-3, S7-L1-1.1)."""

import hmac
import os
import secrets
from pathlib import Path


def write_nonce(data_dir: Path) -> str:
    """Makes a new nonce and hands it to the app: old file removed, temp name with mode 0600, then renamed."""
    run = data_dir / "run"
    run.mkdir(mode=0o700, exist_ok=True)
    target, temp = run / "nonce", run / "nonce.new"
    target.unlink(missing_ok=True)
    temp.unlink(missing_ok=True)
    nonce = secrets.token_urlsafe(32)
    fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="ascii") as f:
        f.write(nonce)
    os.replace(temp, target)
    return nonce


def matches(sent: str | None, nonce: str) -> bool:
    return sent is not None and hmac.compare_digest(sent.encode("utf-8", "replace"), nonce.encode("ascii"))
