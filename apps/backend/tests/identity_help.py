"""The lock of the engine in a test: a new key and certificate each time, made here and used once."""

import re
import socket
import ssl
import subprocess
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[3] / "config/scripts/make_identity.sh"


def app_starts(folder: Path) -> Path:
    """The file that the app makes before it starts the engine; the engine deletes it when it ends."""
    running = folder / "run/running"
    running.parent.mkdir(mode=0o700, exist_ok=True)
    running.touch()
    return running


def give(folder: Path, address: str = "IP:127.0.0.1") -> ssl.SSLContext:
    """Puts both where the app puts them, and returns what the app keeps: the trust in this one certificate."""
    made = subprocess.run(  # noqa: S603 - our own script
        ["bash", str(SCRIPT), address],  # noqa: S607 - the bash of this computer
        capture_output=True, text=True, check=True,
    ).stdout  # fmt: skip
    (folder / "run").mkdir(mode=0o700, exist_ok=True)
    (folder / "run/identity").write_text(made, encoding="ascii")
    trust = ssl.create_default_context(
        cadata=re.search("-----BEGIN CERT.+?-----END CERTIFICATE-----", made, re.DOTALL)[0]
    )
    trust.minimum_version = ssl.TLSVersion.TLSv1_2  # one test offers no newer one, and the engine refuses it
    return trust


def line(trust: ssl.SSLContext, port: int) -> ssl.SSLSocket:
    plain = socket.create_connection(("127.0.0.1", port), timeout=20)
    return trust.wrap_socket(plain, server_hostname="127.0.0.1")
