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
heavy = ("httpx", "openapi_schema_validator", "backend.src.features.sync.gateways")
print([name for name in heavy if name in sys.modules])
"""


class Start(unittest.TestCase):
    def test_FEAT236_the_start_loads_nothing_of_the_websites(self):
        paths = [str(ROOT / "apps"), str(ROOT / "tools/db-changelog")]
        with tempfile.TemporaryDirectory() as folder:
            code = START.format(paths=paths, folder=folder, changelog=str(ROOT / "db/on-device"))
            done = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True, timeout=30, check=False)
        self.assertEqual((done.returncode, done.stdout.strip()), (0, "[]"), done.stderr)


if __name__ == "__main__":
    unittest.main()
