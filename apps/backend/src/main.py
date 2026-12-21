"""Entry point on the phone. The build puts migrate.py and on-device/ next to this file (config/scripts/build_android.sh).

The phone runs this file without a __file__ name, so the folder is taken from migrate.py, which is imported normally."""

from pathlib import Path

import migrate

from backend.src.app import main

if (code := main(Path(migrate.__file__).resolve().parent / "on-device")) != 0:
    raise RuntimeError(f"engine did not start, code {code}")
