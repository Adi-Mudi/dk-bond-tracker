"""The certificate of this start: DKBT_DATA_DIR/run/identity, made by the app, read once and deleted (ADR-0065)."""

import ssl
from pathlib import Path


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
