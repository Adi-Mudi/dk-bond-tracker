"""The lock check compares a record with all its earlier versions: a dropped file is found, a moved one is not reported."""
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[2] / "tools/versioning"


class LockRecordChain(unittest.TestCase):
    def check(self, *versions):
        """versions: (locked files with their text, moved paths). The files on disk are those of the last one."""
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for folder in ("tools/versioning", "docs/locks"):
                (root / folder).mkdir(parents=True)
            for tool in TOOLS.glob("*.py"):
                shutil.copy(tool, root / "tools/versioning")
            for n, (files, moved) in enumerate(versions, 1):
                (root / f"docs/locks/x-v0.{n}.0.json").write_text(json.dumps({
                    "id": "x", "kind": "lock_record", "moved": [{"from": a, "to": b} for a, b in moved.items()],
                    "files": [{"path": p, "sha256": hashlib.sha256(t.encode()).hexdigest()} for p, t in files.items()]}), encoding="utf-8")
            for p, t in versions[-1][0].items():
                (root / p).write_text(t, encoding="utf-8")
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            r = subprocess.run([sys.executable, "-B", "tools/versioning/check_locks.py"], cwd=root, capture_output=True, text=True, check=False)
            return r.returncode, r.stdout

    def test_moved_and_changed_later_is_allowed(self):
        code, out = self.check(({"old.txt": "one"}, {}), ({"new.txt": "one"}, {"old.txt": "new.txt"}), ({"new.txt": "two"}, {}))
        self.assertEqual(code, 0, out)

    def test_dropped_two_versions_ago(self):
        code, out = self.check(({"a.txt": "a", "b.txt": "b"}, {}), ({"a.txt": "a"}, {}), ({"a.txt": "a"}, {}))
        self.assertEqual(code, 1)
        self.assertIn("DROPPED b.txt", out)

    def test_a_move_to_other_content_is_a_drop(self):
        code, out = self.check(({"old.txt": "one"}, {}), ({"new.txt": "two"}, {"old.txt": "new.txt"}))
        self.assertEqual(code, 1)
        self.assertIn("DROPPED old.txt", out)

    def test_moved_and_then_dropped(self):
        code, out = self.check(({"old.txt": "one"}, {}), ({"new.txt": "one"}, {"old.txt": "new.txt"}), ({"a.txt": "a"}, {}))
        self.assertEqual(code, 1)
        self.assertIn("DROPPED new.txt", out)


if __name__ == "__main__":
    unittest.main()
