"""bonds.py <root of a checkout> <file>: the database of 500 invented watched bonds, made by the code of that commit."""

import sys
import tempfile
from pathlib import Path

root = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(root / "apps/backend/tests"))
import phone_data  # noqa: E402

with tempfile.TemporaryDirectory() as work:
    print(phone_data.make(Path(work), 500))
    Path(sys.argv[2]).write_bytes((Path(work) / "bonds-500.db").read_bytes())
