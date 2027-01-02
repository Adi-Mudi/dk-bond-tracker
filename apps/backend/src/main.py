"""Entry point on the phone. The build puts migrate.py and on-device/ next to this file (config/scripts/build_android.sh).

The phone runs this file without a __file__ name, so the folder is taken from migrate.py, which is imported normally."""

import os
from pathlib import Path

try:
    import migrate

    from backend.src.app import main
except BaseException:  # app.main never runs, so its end is done here: the app may start again, and no key stays
    run = Path(os.environ.get("DKBT_DATA_DIR") or "/nonexistent") / "run"
    try:
        (run / "running").unlink(missing_ok=True)
    finally:
        (run / "identity").unlink(missing_ok=True)
    raise

if (code := main(Path(migrate.__file__).resolve().parent / "on-device")) != 0:
    raise RuntimeError(f"engine did not start, code {code}")
