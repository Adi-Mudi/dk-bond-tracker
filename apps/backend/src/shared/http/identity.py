"""The certificate of this start: DKBT_DATA_DIR/run/identity, made by the app, read once and deleted (ADR-0068)."""

import ssl
import time
from pathlib import Path

LONGEST_WAIT = 10.0  # seconds; the app waits 15 for the engine, so it still hears why there is none
ONE_LOOK = 0.005


def wait_for_identity(data_dir: Path) -> None:
    """Android makes the certificate while the engine loads its parts. It puts the whole file there in one step, or the app
    leaves run/no_identity. What is there then is read by read_identity."""
    files = data_dir / "run/identity", data_dir / "run/no_identity"
    end = time.monotonic() + LONGEST_WAIT
    while not any(file.exists() for file in files) and time.monotonic() < end:
        time.sleep(ONE_LOOK)


def read_identity(data_dir: Path) -> ssl.SSLContext:
    """The lock of the port. Without a proper file there is none, and then the engine opens no port (OSError)."""
    file = data_dir / "run/identity"
    lock = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    lock.minimum_version = ssl.TLSVersion.TLSv1_3
    try:
        lock.load_cert_chain(file)  # Python takes a key only from a file
    finally:
        file.unlink(missing_ok=True)
    return lock
