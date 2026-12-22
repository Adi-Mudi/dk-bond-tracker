"""The code rules hold for the engine, and each planted mistake is blocked (step 5 of the build)."""
import importlib.util
import json
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONFIG = str(ROOT / "apps/backend/pyproject.toml")
CODE = [str(ROOT / "apps/backend"), str(ROOT / "config/scripts")]


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / f"config/scripts/{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


cov, keys = load("check_coverage"), load("check_keys")


def run(*args, cwd=ROOT):
    r = subprocess.run([sys.executable, "-B", "-m", *args], cwd=cwd, capture_output=True, text=True, check=False)
    return r.returncode, r.stdout + r.stderr


def mypy(*args, cwd):
    return run("mypy", "--config-file", CONFIG, "--cache-dir", "/dev/null", *args, cwd=cwd)


class TheCode(unittest.TestCase):
    def test_format(self):
        code, out = run("ruff", "format", "--no-cache", "--check", "--config", CONFIG, *CODE)
        self.assertEqual(code, 0, out)

    def test_rules(self):
        code, out = run("ruff", "check", "--no-cache", "--config", CONFIG, *CODE)
        self.assertEqual(code, 0, out)

    def test_types(self):
        code, out = mypy("backend/src", cwd=ROOT / "apps")
        self.assertEqual(code, 0, out)


    def test_switched_off_rule_has_a_reason(self):
        for f in sorted(p for d in CODE for p in Path(d).rglob("*.py")):
            for line in f.read_text(encoding="utf-8").splitlines():
                if "noqa" in line or "type: ignore" in line:
                    self.assertRegex(line, r"(noqa: [A-Z]+\d+|type: ignore\[[\w-]+\]).* - \w+", f.name)

    def test_switched_off_rules_are_in_the_list(self):
        off = tomllib.loads(Path(CONFIG).read_text(encoding="utf-8"))["tool"]["ruff"]["lint"]["per-file-ignores"]
        rows = json.loads((ROOT / "docs/coding-standards.json").read_text(encoding="utf-8"))["exceptions"]["list"]
        for where, rules in off.items():
            place = where.strip("*/").removesuffix("/*.py")
            named = {r for row in rows if row["where"].endswith(place) for r in row["rule"].split(", ")}
            self.assertEqual(set(rules) - named, set(), where)

    def test_files_stay_small(self):
        files = [*(ROOT / "apps/backend/src").rglob("*.py"), *(ROOT / "apps/frontend/lib").rglob("*.dart")]
        self.assertGreater(len(files), 20)
        for f in files:
            if not cov.GENERATED.search(f.as_posix()):
                self.assertLessEqual(len(f.read_text(encoding="utf-8").splitlines()), 400, f)


class PlantedMistakes(unittest.TestCase):
    def planted(self, text):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        p = Path(d.name) / "planted.py"
        p.write_text(text, encoding="utf-8")
        return p

    def rule(self, text):
        return run("ruff", "check", "--no-cache", "--config", CONFIG, "--output-format", "concise", str(self.planted(text)))

    def test_clean_file_passes(self):
        self.assertEqual(self.rule("def one() -> int:\n    return 1\n")[0], 0)

    def test_unformatted(self):
        p = self.planted("x = {  'a':1 }\n")
        self.assertEqual(run("ruff", "format", "--no-cache", "--check", "--config", CONFIG, str(p))[0], 1)

    def test_wrong_type(self):
        p = self.planted('def one() -> int:\n    return "1"\n')
        code, out = mypy(p.name, cwd=p.parent)
        self.assertEqual(code, 1, out)
        self.assertIn("Incompatible return value", out)

    def test_query_built_from_text(self):   # CWE-89
        code, out = self.rule('def q(db, name):\n    return db.execute(f"SELECT * FROM bonds WHERE name = \'{name}\'")\n')
        self.assertEqual(code, 1)
        self.assertIn("S608", out)

    def test_password_in_the_code(self):   # CWE-798
        code, out = self.rule('db_password = "' + "hunter" + '2-not-real"\n')
        self.assertEqual(code, 1)
        self.assertIn("S105", out)

    def test_key_in_the_code(self):   # CWE-798, names that Ruff does not know
        long = "MIIEvQIBADANBg" + "kqhkiG9w0"
        for line in (f'API_KEY = "{long}"', f"private_key: str = '{long}'", f"const clientSecret = '{long}';", f"storePassword={long!r}", f"KEY = '{long}'", f"stripe_key = '{long}'",
                     f'{{"api_key": "{long}"}}', "x = 'sk_" + "live_" + "a1b2c3d4e5'", "-----BEGIN " + "PRIVATE KEY-----"):
            self.assertTrue(keys.problems("planted.py", line), line)

    def test_words_about_keys_are_no_keys(self):
        for line in ("API_KEY = os.environ['API_KEY']", "final key = await store.read(name);", "token = secrets.token_urlsafe(32)", "label = 'your key'",
                     "token_url = 'https://example.com/token'", "api_key_header = 'X-DKBT-Nonce'", "secret_name = 'bond-tracker-secret'",
                     "final key = 'watchlist-page'", "'idempotency_key': '3f2b8c1e-9a4d-4e6f-8b2a-1c3d5e7f9a0b'"):
            self.assertEqual(keys.problems("planted.py", line), [], line)

    def test_no_key_in_any_file(self):
        r = subprocess.run([sys.executable, "-B", str(ROOT / "config/scripts/check_keys.py")], cwd=ROOT, capture_output=True, text=True, check=False)
        self.assertEqual(r.returncode, 0, r.stdout)


class Coverage(unittest.TestCase):
    F = "apps/backend/src/a.py"
    DIFF = f"--- a/{F}\n+++ b/{F}\n@@ -1,0 +1,10 @@\n+x\n"

    def judge(self, run_lines, missed):
        report = json.dumps({"files": {"/x/" + self.F: {"executed_lines": run_lines, "missing_lines": missed}}})
        return cov.judge(cov.changed_lines(self.DIFF), cov.engine_lines(report), lambda f: "")

    def test_counts_only_changed_lines(self):
        tested, total, open_lines = self.judge([1, 2, 3, 4, 5, 6, 7], [8, 9, 10, 11, 12])
        self.assertEqual((tested, total, open_lines), (7, 10, {self.F: [8, 9, 10]}))

    def test_line_taken_out_of_the_count_is_not_tested(self):
        report = json.dumps({"files": {self.F: {"executed_lines": [1], "missing_lines": [], "excluded_lines": [2, 3]}}})
        r = cov.judge(cov.changed_lines(self.DIFF), cov.engine_lines(report), lambda f: "")
        self.assertEqual(r, (1, 3, {self.F: [2, 3]}))

    def test_hidden_lines_are_refused(self):
        for text in ("a(); // coverage:ignore-line", "// coverage:ignore-start", "// coverage:ignore-file", "x()  # pragma: no cover"):
            self.assertEqual(cov.hidden({self.F: {1}}, lambda f, t=text: t), [self.F])
        self.assertEqual(cov.hidden({self.F: {1}}, lambda f: "a();"), [])

    def test_file_without_any_test(self):
        diff = self.DIFF.replace(self.F, "apps/frontend/lib/a.dart")
        r = cov.judge(cov.changed_lines(diff), {}, lambda f: "import 'x';\n// text\nfinal a = 1;\n}\n")
        self.assertEqual(r, (0, 1, {"apps/frontend/lib/a.dart": [3]}))

    def test_tests_and_generated_files_are_left_out(self):
        for name in ("apps/backend/tests/a.py", "apps/frontend/lib/core/network/generated/a.dart", "docs/a.json",
                     "apps/frontend/lib/core/theme/app_theme.dart", "apps/frontend/lib/a.g.dart"):
            self.assertEqual(cov.changed_lines(self.DIFF.replace(self.F, name)), {})

    def test_app_report(self):
        self.assertEqual(cov.app_lines("SF:lib/a.dart\nDA:1,2\nDA:3,0\n"), {"apps/frontend/lib/a.dart": ({1}, {3})})

    def main(self, missed):
        """The whole script, in a small repository of its own."""
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / self.F
            src.parent.mkdir(parents=True)

            def git(*a):
                subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "core.hooksPath=/dev/null", *a],
                               cwd=d, check=True, capture_output=True)
            git("init", "-q")
            src.write_text("", encoding="utf-8")
            git("add", ".")
            git("commit", "-qm", "start")
            src.write_text("".join(f"x{i} = {i}\n" for i in range(10)), encoding="utf-8")
            lines = {"executed_lines": list(range(1, 11 - missed)), "missing_lines": list(range(11 - missed, 11))}
            (Path(d) / "e.json").write_text(json.dumps({"files": {self.F: lines}}), encoding="utf-8")
            (Path(d) / "a.info").write_text("", encoding="utf-8")
            r = subprocess.run([sys.executable, "-B", str(ROOT / "config/scripts/check_coverage.py"), "HEAD", "e.json", "a.info"],
                               cwd=d, capture_output=True, text=True, check=False)
            return r.returncode, r.stdout

    def test_eighty_of_hundred_pass(self):
        self.assertEqual(self.main(2)[0], 0)

    def test_less_is_blocked(self):
        code, out = self.main(3)
        self.assertEqual(code, 1)
        self.assertIn("70%", out)


if __name__ == "__main__":
    unittest.main()
