"""The layer rules must hold for all 13 features and catch every kind of forbidden import."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
F = "backend.src.features."


class LayerRules(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.dir.cleanup)
        cls.root = Path(cls.dir.name)
        shutil.copytree(ROOT / "apps/backend", cls.root / "apps/backend", ignore=shutil.ignore_patterns("__pycache__", "*.lock"))
        (cls.root / "config/scripts").mkdir(parents=True)
        shutil.copy(ROOT / "config/scripts/gen_layer_rules.py", cls.root / "config/scripts")
        cls.features = cls.root / "apps/backend/src/features"
        rows = [(Path(f["folder"]).name, f["files"]) for f in json.loads((ROOT / "design/backend/feature-folder-map.json").read_text(encoding="utf-8"))["folders"] if f.get("files")]
        for name, files in [*rows, ("maintenance", ["jobs.py", "service.py", "repository.py"])]:
            for x in ["__init__.py", *files]:
                p = cls.features / name / x.rstrip("/")
                p = p / "__init__.py" if x.endswith("/") else p
                p.parent.mkdir(parents=True, exist_ok=True)
                if p.suffix == ".py":
                    p.touch()
        for x in ("rules.py", "schemas.py"):
            (cls.features / "goals" / x).touch()

    def generate(self, root, *args):
        return subprocess.run([sys.executable, "-B", str(root / "config/scripts/gen_layer_rules.py"), *args], capture_output=True, text=True, check=False)

    def lint(self):
        code = "import sys; from importlinter.cli import lint_imports_command as c; sys.exit(c())"
        return subprocess.run([sys.executable, "-B", "-c", code, "--config", "backend/.importlinter.ini", "--no-cache", "--no-logo"], cwd=self.root / "apps",
                              env={**os.environ, "PYTHONPATH": ".", "COLUMNS": "300"}, capture_output=True, text=True, check=False)

    def test_written_file_is_fresh(self):
        r = self.generate(ROOT, "--check")
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_all_features_and_planted_breaks(self):
        r = self.generate(self.root)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("23 active", r.stdout)
        clean = self.lint()
        self.assertEqual(clean.returncode, 0, clean.stdout + clean.stderr)
        for file, line, rule in (
            ("goals/controller.py", f"import {F}goals.repository", "Controllers and the job door"),
            ("goals/controller.py", "from backend.src.shared.db import Database", "Controllers and the job door"),
            ("goals/controller.py", "from backend.src.shared.db import alert_rows", "Controllers and the job door"),
            ("goals/schemas.py", f"from {F}goals import repository", "Schemas never import"),
            ("goals/schemas.py", "import backend.src.shared.db", "Schemas never import"),
            ("goals/rules.py", "from backend.src.shared.db import Database", "Rules never import"),
            ("goals/service.py", "import flask", "never import flask"),
            ("goals/service.py", "import backend.src.shared.web", "never import flask"),
            ("goals/rules.py", "import sqlite3", "sqlite3 only in"),
            ("goals/repository.py", f"import {F}goals.service", "Inside a feature"),
            ("goals/service.py", f"import {F}search.service", "level order"),
            ("search/service.py", f"import {F}alerts.repository", "search never imports"),
            ("goals/schemas.py", f"import {F}goals.controller", "Inside a feature"),
            ("sync/market_store.py", f"import {F}sync.market", "Inside a feature"),
            ("sync/market_store.py", f"import {F}sync.gateways", "no store imports a gateway"),
            ("sync/gateways/client.py", f"import {F}sync.repository", "no gateway imports a store"),
            ("sync/storing.py", "import sqlite3", "sqlite3 only in"),
            ("sync/round.py", "import flask", "never import flask"),
            ("watchlist/service.py", f"import {F}sync.first_rows", "watchlist never imports"),
            ("../shared/http/nonce.py", f"import {F}goals.rules", "shared/ imports no feature"),
        ):
            with self.subTest(file=file, line=line):
                p = self.features / file
                old = p.read_text(encoding="utf-8")
                p.write_text(line + "\n", encoding="utf-8")
                r = self.lint()
                p.write_text(old, encoding="utf-8")
                self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
                self.assertRegex(" ".join(r.stdout.split()), rf"{rule}(?:(?!KEPT|BROKEN).)*BROKEN")

    def test_a_file_without_a_layer_is_reported(self):
        self.generate(self.root)
        extra = self.features / "goals/helper.py"
        extra.touch()
        r = self.lint()
        extra.unlink()
        self.assertNotEqual(r.returncode, 0, r.stdout)
        self.assertIn("helper", r.stdout + r.stderr)

    def test_feature_without_rules_is_reported(self):
        extra = self.features / "extra"
        extra.mkdir()
        (extra / "__init__.py").touch()
        r = self.generate(self.root)
        shutil.rmtree(extra)
        self.assertEqual(r.returncode, 1)
        self.assertIn("feature extra has no rules", r.stdout)


if __name__ == "__main__":
    unittest.main()
