"""The folder check runs in every commit. A commit from a second working folder names the real repository in GIT_DIR;
on 2026-12-26 the check then set core.bare in the real repository, and git stopped working in the main folder."""
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = "config/scripts/check_structure.sh"


class StructureInWorktree(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.main, self.second = Path(folder.name, "main"), Path(folder.name, "second")
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env |= {"HOME": folder.name, "GIT_CONFIG_NOSYSTEM": "1"}
        for path in (SCRIPT, "tools/structure/check_structure.py"):
            (self.main / path).parent.mkdir(parents=True)
        shutil.copy(ROOT / SCRIPT, self.main / SCRIPT)
        (self.main / "tools/structure/check_structure.py").write_text("print('looked')\n", encoding="utf-8")
        (self.main / ".gitignore").write_text("tmp/\n", encoding="utf-8")
        self.git(self.main, "init", "-q")
        self.git(self.main, "config", "user.name", "t")
        self.git(self.main, "config", "user.email", "t@example.invalid")
        self.git(self.main, "add", ".")
        self.git(self.main, "commit", "-qm", "start")
        self.git(self.main, "worktree", "add", "-q", str(self.second))

    def git(self, where, *args):
        done = subprocess.run(["git", *args], cwd=where, env=self.env, capture_output=True, text=True, check=True)
        return done.stdout.strip()

    def test_the_real_repository_stays_as_it_is(self):
        (self.second / "new.txt").write_text("not prepared\n", encoding="utf-8")
        real = self.git(self.second, "rev-parse", "--absolute-git-dir")
        hook = self.env | {"GIT_DIR": real, "GIT_INDEX_FILE": f"{real}/index"}
        done = subprocess.run(["bash", SCRIPT], cwd=self.second, env=hook, capture_output=True, text=True, check=False)
        self.assertEqual((done.returncode, done.stdout.strip()), (0, "looked"), done.stderr)
        self.assertEqual(self.git(self.main, "config", "--file", ".git/config", "core.bare"), "false")
        self.assertEqual(self.git(self.second, "status", "--short"), "?? new.txt")


if __name__ == "__main__":
    unittest.main()
