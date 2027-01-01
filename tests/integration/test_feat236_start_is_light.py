import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
START = """
import sys
sys.path[:0] = {paths!r}
from pathlib import Path
from backend.src.app import build
from backend.src.shared.config import Settings
app = build(Settings.from_env({{"DKBT_DATA_DIR": {folder!r}}}), Path({changelog!r}))
nonce = Path({folder!r}, "run/nonce").read_text()
assert app.test_client().get("/health", headers={{"X-DKBT-Nonce": nonce}}).status_code == 200
heavy = ("requests", "urllib3", "jsonschema", "backend.src.features.sync.gateways")
print([name for name in heavy if name in sys.modules])
"""

SIDE_BY_SIDE = """
import sys, time
sys.path[:0] = {paths!r}
from pathlib import Path
from backend.src import app
from backend.src.shared.config import Settings
early = "flask" in sys.modules
key = Path({folder!r}, "run/nonce")
real, seen = app.maintenance.first_start, []
def checked(database):
    end = time.monotonic() + 20
    while "flask" not in sys.modules and time.monotonic() < end:
        time.sleep(0.01)
    seen.append(("flask" in sys.modules, key.exists()))
    if {broken!r}:
        raise OSError("planted")
    return real(database)
app.maintenance.first_start = checked
try:
    app.build(Settings.from_env({{"DKBT_DATA_DIR": {folder!r}}}), Path({changelog!r}))
    end = "built"
except OSError as e:
    end = str(e)
print(early, seen, end, key.exists())
"""


class Start(unittest.TestCase):
    def side_by_side(self, broken):
        paths = [str(ROOT / "apps"), str(ROOT / "tools/db-changelog")]
        with tempfile.TemporaryDirectory() as folder:
            code = SIDE_BY_SIDE.format(paths=paths, folder=folder, changelog=str(ROOT / "db/on-device"), broken=broken)
            done = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True, timeout=60, check=False)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout.strip()

    def test_FEAT236_XC8_TC29_the_libraries_are_loaded_while_the_bond_file_is_checked(self):
        """The check waits here until the libraries are there: one after the other, it would wait for nothing (NFR-PERF-004)."""
        self.assertEqual(self.side_by_side(broken=False), "False [(True, False)] built True")

    def test_FEAT236_XC8_TC30_a_bond_file_that_is_not_good_still_ends_the_start_without_a_key(self):
        self.assertEqual(self.side_by_side(broken=True), "False [(True, False)] planted False")

    def test_FEAT236_the_start_loads_nothing_of_the_websites(self):
        paths = [str(ROOT / "apps"), str(ROOT / "tools/db-changelog")]
        with tempfile.TemporaryDirectory() as folder:
            code = START.format(paths=paths, folder=folder, changelog=str(ROOT / "db/on-device"))
            done = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True, timeout=30, check=False)
        self.assertEqual((done.returncode, done.stdout.strip()), (0, "[]"), done.stderr)


if __name__ == "__main__":
    unittest.main()
