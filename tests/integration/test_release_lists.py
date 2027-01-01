import importlib.util
import json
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
            for file in (Path("design/db/conceptual/glossary.json"), Path("design/db/erd/logical_erd.json")):
                text = file.read_text(encoding="utf-8")
                old = release.read_version(text, str(file))
                file.write_text(release.set_version(text, str(file), old, "9.9.9+new-words"), encoding="utf-8")
            release.refresh_lists("2026-12-30")
            staged = release.git("diff", "--cached", "--name-only")
            self.assertIn("design/db/coverage/README.md", staged)
            self.assertEqual(
                ["docs/records.json"], [name for name in staged.split() if not name.startswith("design/db/")]
            )
            before, after = (json.loads(release.git("show", f"{place}:docs/records.json")) for place in ("HEAD", ""))
            self.assertLess(release.number(before["version"]), release.number(after["version"]))
            self.assertNotIn("versionStage", after)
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

    def test_the_release_is_the_same_after_its_merge_and_on_another_day(self):
        """The tag step makes it again when feat already holds it, perhaps after midnight; one other letter is none."""
        with tempfile.TemporaryDirectory() as folder:
            release.git("clone", "-q", str(ROOT), folder)
            shutil.copy(ROOT / "tools/versioning/release.py", Path(folder) / "tools/versioning/release.py")
            self.addCleanup(os.chdir, Path.cwd())
            os.chdir(folder)
            release.git("config", "user.name", "a test")
            release.git("config", "user.email", "test@example.invalid")
            drawing = Path("design/db/erd/logical_erd.json")
            text = drawing.read_text(encoding="utf-8")
            new = release.set_version(text, str(drawing), release.read_version(text, str(drawing)), "9.9.9-dev.1+new-words")
            drawing.write_text(new, encoding="utf-8")
            release.git("commit", "-qam", "fix(db): raise the version of the drawing")
            base = release.git("rev-parse", "HEAD")
            release.git("update-ref", "refs/remotes/origin/feat", base)
            words = ["tools/versioning/release.py", "--apply", "--since-release", "--no-tag", "--date", "2026-12-30"]
            release.subprocess.run([sys.executable, "-B", *words], check=True, stdout=release.subprocess.DEVNULL)
            self.assertEqual("2026-12-30", json.loads(Path("design/db/verification/config-audit.json").read_text(encoding="utf-8"))["updatedOn"])
            listed = [sys.executable, "-B", "tools/records/document_list.py", "--check"]
            self.assertEqual(0, release.subprocess.run(listed, check=False).returncode)
            release.git("update-ref", "refs/remotes/origin/feat", "HEAD")
            self.assertTrue(release.is_release(base, "HEAD"))
            audit = Path("design/db/verification/config-audit.json")
            audit.write_text(audit.read_text(encoding="utf-8").replace("2026-12-30", "2026-12-29"), encoding="utf-8")
            release.git("commit", "-qam", "chore(release): another day in the record")
            self.assertFalse(release.is_release(base, "HEAD"))
            os.chdir(ROOT)


if __name__ == "__main__":
    unittest.main()
