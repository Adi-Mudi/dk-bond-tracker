import importlib.util
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/versioning"))
spec = importlib.util.spec_from_file_location("release", ROOT / "tools/versioning/release.py")
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)


class ReleaseLists(unittest.TestCase):
    def test_a_new_version_reaches_the_generated_lists(self):
        with tempfile.TemporaryDirectory() as folder:
            release.git("clone", "-q", str(ROOT), folder)
            shutil.copy(ROOT / "tools/versioning/release.py", Path(folder) / "tools/versioning/release.py")
            self.addCleanup(os.chdir, Path.cwd())
            os.chdir(folder)
            glossary = Path("design/db/conceptual/glossary.json")
            text = glossary.read_text(encoding="utf-8")
            old = release.read_version(text, str(glossary))
            glossary.write_text(release.set_version(text, str(glossary), old, "9.9.9+new-words"), encoding="utf-8")
            release.refresh_lists()
            staged = release.git("diff", "--cached", "--name-only")
            self.assertIn("design/db/coverage/README.md", staged)
            self.assertEqual([], [name for name in staged.split() if not name.startswith("design/db/")])
            for tool in ("gen_docs", "config_audit"):
                check = release.subprocess.run(
                    [sys.executable, "-B", f"tools/db-design/{tool}.py", "--check"], check=False
                )
                self.assertEqual(0, check.returncode, tool)
            self.assertIn("9.9.9+new-words", Path("design/db/coverage/README.md").read_text(encoding="utf-8"))
            os.chdir(ROOT)

    def test_a_new_contract_version_reaches_the_app(self):
        with tempfile.TemporaryDirectory() as folder:
            release.git("clone", "-q", str(ROOT), folder)
            self.addCleanup(os.chdir, Path.cwd())
            os.chdir(folder)
            client = Path(release.API_CLIENT)
            old = client.read_text(encoding="utf-8").split("const contractVersion = '")[1].split("'")[0]
            release.refresh_client(old, "9.9.9+new-words")
            self.assertIn("const contractVersion = '9.9.9+new-words';", client.read_text(encoding="utf-8"))
            self.assertEqual(release.API_CLIENT, release.git("diff", "--cached", "--name-only").strip())
            with self.assertRaises(SystemExit):
                release.refresh_client("0.0.1+never-there", "9.9.9+new-words")
            os.chdir(ROOT)


if __name__ == "__main__":
    unittest.main()
