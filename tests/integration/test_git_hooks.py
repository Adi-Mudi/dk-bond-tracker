"""A mistake is stopped on this computer, before the commit. The first test is the mistake of 2026-12-21:
a record was changed, its version was not raised, and only GitHub saw it."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/versioning"))
import record_version as rv  # noqa: E402 - the folder stands in the path only now


class Hooks(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.top = Path(d.name) / "repo"
        for part in ("tools/versioning", "tools/git-hooks", ".agents/guards"):
            shutil.copytree(ROOT / part, self.top / part, ignore=shutil.ignore_patterns("__pycache__", "check_locks.py"))
        # nothing of this computer's own git settings, and nothing a running hook hands over
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env |= {"HOME": d.name, "GIT_CONFIG_NOSYSTEM": "1"}
        self.git("init", "-q", "-b", "work")
        self.git("config", "user.name", "t")
        self.git("config", "user.email", "t@example.invalid")
        self.write("1.0.0+first-record-written", 0)
        self.git("add", ".")
        self.git("commit", "-qm", "docs: start")
        self.git("update-ref", "refs/remotes/origin/feat", "HEAD")
        self.git("config", "core.hooksPath", "tools/git-hooks")
        code, out = self.commit("1.0.1-dev.1+first-change-made", 1)
        self.assertEqual(code, 0, out)

    def git(self, *a, ok=True):
        r = subprocess.run(["git", *a], cwd=self.top, env=self.env, capture_output=True, text=True, check=False)
        if ok:
            self.assertEqual(r.returncode, 0, r.stderr)
        return r.returncode, r.stdout + r.stderr

    def write(self, version, body):
        (self.top / "record.json").write_text(json.dumps({**rv.split(version), "body": body}), encoding="utf-8")

    def commit(self, version, body, subject="docs: change the record", *more):
        self.write(version, body)
        self.git("add", ".")
        return self.git("commit", "-qm", subject, *more, ok=False)

    def commits(self):
        return int(self.git("rev-list", "--count", "HEAD")[1])

    def test_version_not_raised_is_stopped(self):
        before = self.commits()
        code, out = self.commit("1.0.1-dev.1+first-change-made", 2)
        self.assertEqual(code, 1)
        self.assertIn("counter did not go up", out)
        self.assertEqual(self.commits(), before)

    def test_ai_guard_stops_a_change_of_the_old_app(self):
        """agents checklist 09, Agents Lock 2.3: a planted guard breach is blocked at commit (guard G-001)"""
        (self.top / "legacy").mkdir()
        (self.top / "legacy" / "db.py").write_text("x = 1\n", encoding="utf-8")
        before = self.commits()
        code, out = self.commit("1.0.1-dev.2+second-change-made", 2)
        self.assertEqual(code, 1)
        self.assertIn("G-001", out)
        self.assertEqual(self.commits(), before)

    def test_ai_guard_lets_an_approved_rewrite_of_a_long_record_pass(self):
        """issue 814: the guard G-014 judges when the message is known; without the approval line it still refuses"""
        record = {**rv.split("1.0.1-dev.2+second-change-made"), "body": [0] * 400}
        (self.top / "record.json").write_text(json.dumps(record, indent=1), encoding="utf-8")
        self.git("add", ".")
        before = self.commits()
        code, out = self.git("commit", "-qm", "docs: change the record", ok=False)
        self.assertEqual(code, 1)
        self.assertIn("G-014", out)
        self.assertEqual(self.commits(), before)
        code, out = self.git("commit", "-qm", "docs: change the record", "-m", "Approved-change: Developer 2027-01-03", ok=False)
        self.assertEqual(code, 0, out)
        self.assertEqual(self.commits(), before + 1)

    def test_ai_guard_stops_a_push_to_feat(self):
        """agents checklist 07, 3.3: the git-flow guard refuses a push straight to feat at pre-push (guard G-005)"""
        hook = self.top / "tools" / "git-hooks" / "pre-push"
        r = subprocess.run(["bash", str(hook), "origin"], cwd=self.top, env=self.env, capture_output=True, text=True, check=False,
                           input="refs/heads/work abc1234 refs/heads/feat 0000000\n")
        self.assertEqual(r.returncode, 1)
        self.assertIn("G-005", r.stderr)

    def test_ai_guard_reads_a_merge_commit(self):
        """Kimi S8C4: a merge commit that adds its own file is checked too (the pipeline's 'diff BASE' run)"""
        base = self.git("rev-parse", "HEAD")[1].strip()
        self.git("checkout", "-qb", "side")
        self.git("commit", "-q", "--no-verify", "--allow-empty", "-m", "docs: side")
        self.git("checkout", "-q", "-")
        self.git("merge", "-q", "--no-ff", "--no-commit", "side")
        (self.top / ("planted" + ".j" + "ks")).write_text("k", encoding="utf-8")   # a key file name, carried only by the merge
        self.git("add", ".")
        self.git("commit", "-q", "--no-verify", "-m", "docs: merge side")
        r = subprocess.run(["python3", "-B", ".agents/guards/run.py", "diff", base], cwd=self.top, env=self.env,
                           capture_output=True, text=True, check=False)
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn("G-003", r.stderr)

    def test_version_raised_passes(self):
        self.assertEqual(self.commit("1.0.1-dev.2+second-change-made", 2)[0], 0)

    def test_what_is_prepared_counts_not_the_folder(self):
        self.write("1.0.1-dev.1+first-change-made", 2)
        self.git("add", ".")
        self.write("1.0.1-dev.2+second-change-made", 2)   # right, but not in the commit
        self.assertEqual(self.git("commit", "-qm", "docs: change the record", ok=False)[0], 1)

    def test_subject_too_long_or_without_type_is_stopped(self):
        self.assertEqual(self.commit("1.0.1-dev.2+second-change-made", 2, "docs: " + "x" * 70)[0], 1)
        self.assertEqual(self.commit("1.0.1-dev.2+second-change-made", 2, "changed the record a little")[0], 1)

    def test_first_change_must_raise_too(self):
        self.write("2.0.0+other-record-written", 0)
        (self.top / "record.json").rename(self.top / "other.json")
        self.git("checkout", "-q", "record.json")
        self.git("add", ".")
        self.git("commit", "-qm", "docs: other record", "--no-verify")
        self.git("update-ref", "refs/remotes/origin/feat", "HEAD")
        for version, body in (("2.0.0+other-record-written", 1), ("2.0.1-dev.1+other-record-changed", 2)):
            (self.top / "other.json").write_text(json.dumps({**rv.split(version), "body": body}), encoding="utf-8")
            self.git("add", ".")
            self.git("commit", "-qm", "docs: change it", "--no-verify")
        code, out = self.git("push", "-q", ".", "HEAD:refs/heads/there", ok=False)
        self.assertEqual(code, 1)
        self.assertIn("first change on this branch", out)

    def test_push_looks_at_every_commit(self):
        self.git("init", "-q", "--bare", "../remote.git")
        self.git("remote", "add", "there", "../remote.git")
        self.git("push", "-q", "there", "work")
        self.assertEqual(self.commit("1.0.1-dev.1+first-change-made", 2, "docs: change it", "--no-verify")[0], 0)
        self.assertEqual(self.commit("1.0.1-dev.2+second-change-made", 3)[0], 1)   # the older mistake is still named
        self.assertEqual(self.git("push", "-q", "there", "work", ok=False)[0], 1)


if __name__ == "__main__":
    unittest.main()
