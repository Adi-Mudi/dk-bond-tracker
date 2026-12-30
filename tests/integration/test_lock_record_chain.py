"""The lock check compares a record with all its earlier versions: a dropped file is found, a moved one is not reported."""
import hashlib
import importlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[2] / "tools/versioning"
sys.path.insert(0, str(TOOLS))
check_locks = importlib.import_module("check_locks")


GATE = {"areas": [{"area": "Front end", "lock": "docs/planning/locks/fe-v1.2.0.json", "state": "LOCKED", "lock_state": "Frozen"}, {"area": "Database", "lock": "design/db/locks/", "state": "LOCKED", "lock_state": "Frozen", "records": 2}],
        "requirements_baseline": "docs/planning/locks/rb-v0.2.0.json", "requirements_state": "LOCKED", "requirements_lock_state": "Frozen"}
LOCKS = [("docs/planning/locks/fe-v1.2.0.json", ["docs/planning/locks/fe-v1.1.0.json"]), ("docs/planning/locks/rb-v0.2.0.json", ["docs/planning/locks/rb-v0.1.0.json"]),
         ("design/db/locks/1.json", []), ("design/db/locks/2.json", [])]


class DesignGate(unittest.TestCase):
    def gaps(self, change=None, index="", status="LOCKED", lock_state="Frozen"):
        gate = json.loads(json.dumps(GATE))
        if change:
            change(gate)
        return check_locks.gate_gaps(gate, index, LOCKS, lambda _: {"status": status, "lock_state": lock_state})

    def test_the_present_locks_pass_and_the_real_gate_is_read(self):
        self.assertEqual(self.gaps(), [])
        self.assertTrue((TOOLS.parents[1] / check_locks.GATE).is_file())
        self.assertTrue((TOOLS.parents[1] / check_locks.INDEX).is_file())

    def test_an_old_lock_in_the_gate_or_in_the_map_is_found(self):
        self.assertIn("the newest is docs/planning/locks/fe-v1.2.0.json", self.gaps(lambda g: g["areas"][0].update(lock="docs/planning/locks/fe-v1.1.0.json"))[0])
        self.assertIn("the newest is docs/planning/locks/rb-v0.2.0.json", self.gaps(lambda g: g.update(requirements_baseline="docs/planning/locks/rb-v0.1.0.json"))[0])
        self.assertIn("docs/INDEX.json names docs/planning/locks/rb-v0.1.0.json", self.gaps(index="see docs/planning/locks/rb-v0.1.0.json")[0])

    def test_another_state_no_state_no_record_and_a_wrong_count_are_found(self):
        self.assertEqual(len(self.gaps(status="LOCKED WITH CONDITIONS")), 2)
        self.assertIn("says None", self.gaps(status=None)[0])
        self.assertEqual(len(self.gaps(lock_state="Draft")), 4)   # both records of the folder too
        self.assertIn("is no lock record", self.gaps(lambda g: g["areas"][0].update(lock="docs/none.json"))[0])
        self.assertIn("counts 3 records in design/db/locks/, there are 2", self.gaps(lambda g: g["areas"][1].update(records=3))[0])


class LockRecordChain(unittest.TestCase):
    def test_every_lock_record_says_draft_or_frozen(self):
        self.assertEqual([rec for rec, _ in check_locks.current_records() if check_locks.state_gap(check_locks.load(rec))], [])
        self.assertEqual(check_locks.state_gap({"lock_state": "Frozen", "status": "LOCKED — PROVISIONAL"}), [])
        self.assertIn("NO STATE", check_locks.state_gap({"status": "LOCKED"})[0])
        self.assertIn("NO STATE", check_locks.state_gap({"lock_state": "locked"})[0])
        self.assertIn("OTHER STATE", check_locks.state_gap({"lock_state": "Frozen", "status": "NOT LOCKED: blocked"})[0])

    def check(self, *versions):
        """versions: (locked files with their text, moved paths). The files on disk are those of the last one."""
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for folder in ("tools/versioning", "tools/records", "docs/locks"):
                (root / folder).mkdir(parents=True)
            for tool in TOOLS.glob("*.py"):
                shutil.copy(tool, root / "tools/versioning")
            shutil.copy(TOOLS.parent / "records/record_text.py", root / "tools/records")
            for n, (files, moved) in enumerate(versions, 1):
                (root / f"docs/locks/x-v0.{n}.0.json").write_text(json.dumps({
                    "id": "x", "kind": "lock_record", "lock_state": "Frozen", "moved": [{"from": a, "to": b} for a, b in moved.items()],
                    "files": [{"path": p, "sha256": hashlib.sha256(t.encode()).hexdigest()} for p, t in files.items()]}), encoding="utf-8")
            for p, t in versions[-1][0].items():
                (root / p).write_text(t, encoding="utf-8")
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            r = subprocess.run([sys.executable, "-B", "tools/versioning/check_locks.py"], cwd=root, capture_output=True, text=True, check=False)
            return r.returncode, r.stdout

    def old_versions(self, told, file_version):
        with tempfile.TemporaryDirectory(dir=TOOLS.parent) as d:
            path = Path(d, "a.json")
            path.write_text(f'{{\n "version": "{file_version}"\n}}', encoding="utf-8")
            row = {"path": str(path.relative_to(TOOLS.parents[1])), "version": told, "sha256": "0"}
            return list(check_locks.stale_versions({"items": [row]}))

    def test_an_entry_names_the_version_of_its_file(self):
        self.assertEqual(self.old_versions("1.2.0-dev.1+a", "1.2.0+a"), [])
        self.assertEqual(self.old_versions("1.2.0+a (note)", "1.2.0+a"), [])
        self.assertIn("OLD VERSION", self.old_versions("1.1.0+a", "1.2.0+a")[0])
        self.assertIn("OLD VERSION", self.old_versions("1.2.0+a", "1.2.0+b")[0])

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
