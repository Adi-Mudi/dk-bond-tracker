"""The stack checkers must catch planted mistakes (first set: review round 1 of implementation step 2)."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def write(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


RTM, NFR = "docs/planning/traceability-matrix.json", "design/nfr/nfr-design.json"
CONSTRAINTS = "docs/planning/design-constraints.json"
PRD = "docs/planning/dk_bond_tracker_global_prd_20261130.json"
REG, MATRIX, B = "docs/stack/stack-register.json", "docs/stack/decision-matrix.json", "apps/backend/"


class StackChecks(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        reg = json.loads(read(os.path.join(ROOT, REG)))
        files = {w["file"] for c in reg["components"] for w in c["found_in"]} | {c["decision"].split(" (")[0] for c in reg["components"]}
        files |= {"docs/stack/" + f for f in os.listdir(os.path.join(ROOT, "docs/stack"))} | {"docs/adr/" + f for f in os.listdir(os.path.join(ROOT, "docs/adr"))}
        files |= {B + f for f in ("requirements.txt", "requirements-dev.txt", "requirements.lock", "requirements-dev.lock", "requirements-android.lock", "constraints-android.txt")}
        files |= {*("tools/stack/" + f for f in os.listdir(os.path.join(ROOT, "tools/stack")) if f.endswith(".py")), "tools/records/record_text.py", "tools/versioning/record_version.py", "docs/planning/traceability-matrix.json", "design/nfr/nfr-design.json", CONSTRAINTS}
        lists = ("dk_bond_tracker_global_prd_20261130.json", "db_claude_core_rules_psrs_20261209.json", "interface-requirements.json", "security-requirements.json")
        files |= {"docs/planning/" + f for f in os.listdir(os.path.join(ROOT, "docs/planning")) if f in lists or f.startswith("watchlist-") and f.endswith(".json")}
        files |= {"docs/specs/" + f for f in os.listdir(os.path.join(ROOT, "docs/specs")) if f.startswith("FEAT-")}
        for f in files:
            if os.path.isfile(os.path.join(ROOT, f)):
                os.makedirs(os.path.dirname(os.path.join(self.dir.name, f)), exist_ok=True)
                shutil.copy(os.path.join(ROOT, f), os.path.join(self.dir.name, f))

    def run_check(self, tool, arg):
        r = subprocess.run([sys.executable, "-B", os.path.join(self.dir.name, "tools/stack", tool), arg], capture_output=True, text=True)
        self.assertNotIn("Traceback", r.stderr)
        return r.returncode, r.stdout

    def caught(self, tool, arg, path, change, words):
        """Applies change(text) to one file, expects a failure that names the mistake, then restores the file."""
        p = os.path.join(self.dir.name, path)
        old = read(p) if os.path.exists(p) else None
        new = change(old)
        self.assertNotEqual(new, old, "the planted change did nothing")
        write(p, new)
        code, out = self.run_check(tool, arg)
        os.remove(p) if old is None else write(p, old)
        self.assertEqual(code, 1, out)
        self.assertIn(words, out)

    @staticmethod
    def component(cid, **fields):
        def change(text):
            d = json.loads(text)
            next(c for c in d["components"] if c["id"] == cid).update(fields)
            return json.dumps(d)
        return change

    @staticmethod
    def area(**fields):
        def change(text):
            d = json.loads(text)
            d["areas"][0].update(fields)
            return json.dumps(d)
        return change

    def test_real_files_pass(self):
        for tool, arg in (("check_stack.py", "--lock"), ("gen_decisions.py", "--check")):
            code, out = self.run_check(tool, arg)
            self.assertEqual(code, 0, out)

    def test_register_mistakes(self):
        c = self.component
        cases = [
            (REG, c("ST-07", decision="docs/adr/none.json"), "does not exist"),
            (REG, c("ST-07", decision="docs/adr/0005-fixed-tools.json"), "does not name this component"),
            (REG, c("ST-07", version="latest"), "not an exact version"),
            (REG, c("ST-07", licence="GPL-3.0-only"), "not allowed"),
            (REG, c("ST-05", scope="app"), "not allowed"),
            (REG, c("ST-07", found_in=[], note=""), "no file names it"),
            (REG, c("ST-07", name="other"), "package flask"),
            (REG, c("ST-07", owner=" "), "no owner"),
            (REG, c("ST-07", requirements=[]), "no requirement needs it"),
            (REG, c("ST-07", requirements=["NFR-NONE-1"]), "NFR-NONE-1 is no known requirement"),
            ("apps/frontend/pubspec.yaml", lambda t: t + "\ndependency_overrides:\n  http: 1.6.0\n", "dependency_overrides"),
            (B + "requirements-android.lock", lambda t: t.replace("markupsafe==3.0.4", "markupsafe==3.0.3"), "markupsafe"),
            (B + "requirements-dev.lock", lambda t: t + "leftpad==1.0 \\\n    --hash=sha256:" + "0" * 64 + "\n", "leftpad==1.0 was not written by uv"),
            (REG, c("ST-07", status="pending"), "1 pending"),
            (RTM, lambda t: t.replace("run of all automated tests", "pytest run", 1), "NFR-MNT-001: the requirement names pytest"),
            (RTM, lambda t: t.replace("generated requests, and a scan", "Schemathesis, and a scan", 1), "names Schemathesis"),
            (RTM, lambda t: t.replace("physically overwrite it in the database file", "physically overwrite it in SQLite", 1), "DBC-43: the requirement names SQLite"),
            (NFR, lambda t: t.replace("soak of the official Android build", "soak of Flutter", 1), "NFR-REL-003: the requirement names Flutter"),
            (NFR, lambda t: t.replace('"conditions": "local data present', '"conditions": "Python, local data present', 1), "NFR-PERF-001: the requirement names Python"),
            (CONSTRAINTS, lambda t: t.replace("the embedded engine and the database library", "serious_python", 1), "DC-003: the requirement names serious_python"),
            (CONSTRAINTS, lambda t: t.replace("the diagram of the database and the migrations. The", "DrawDB and the migrations. The", 1), "DC-022: the requirement names DrawDB"),
            (CONSTRAINTS, lambda t: t.replace("The app is one shell with", "The app is one Flutter shell with", 1), "DC-023: the requirement names Flutter"),
            (CONSTRAINTS, lambda t: t.replace("the public standard of each language", "the rules of Ruff", 1), "DC-026: the requirement names Ruff"),
            (PRD, lambda t: t.replace('"given": "a locked page is edited"', '"given": "a locked page is edited via Requests"', 1), "ES-5: the requirement names Requests"),
            (CONSTRAINTS, lambda t: t.replace("The app is one shell with", "The app is one shell with Riverpod and", 1), "DC-023: the requirement names Riverpod"),
            ("docs/planning/db_claude_core_rules_psrs_20261209.json", lambda t: t.replace("Only ONE bond per issuer company SHALL", "Only ONE bond in SQLite per issuer company SHALL", 1), "DBC-01: the requirement names SQLite"),
            ("docs/planning/security-requirements.json", lambda t: t.replace("never the database directly", "never SQLite directly", 1), "SEC-01: the requirement names SQLite"),
            ("docs/planning/interface-requirements.json", lambda t: t.replace('["IR-001", "Owner', '["IR-001", "Flutter, Owner', 1), "IR-001: the requirement names Flutter"),
            ("docs/specs/FEAT-242.json", lambda t: t.replace("when a security scanner attacks", "when ZAP attacks", 1), "FEAT-242.XC-26: the requirement names ZAP"),
            ("docs/planning/watchlist-sync.json", lambda t: t.replace('["FEAT-047.AC-9", "', '["FEAT-047.AC-9", "Flask ', 1), "FEAT-047.AC-9: the requirement names Flask"),
            (NFR, lambda t: t.replace("every write is one transaction", "every write goes through Flask", 1), "NFR-REL-001: the requirement names Flask"),
            (B + "requirements.txt", lambda t: t + "leftpad==1.0\n", "package leftpad"),
            (B + "requirements.txt", lambda t: t + "leftpad>=1.0\n", "not an exact pin"),
            ("apps/frontend/pubspec.yaml", lambda t: t.replace("  http: 1.7.0", "  http: 1.7.0\n  dio: 5.9.0"), "package dio"),
            ("apps/frontend/pubspec.yaml", lambda t: t.replace("  crypto: 3", "  crypto: ^3"), "crypto '^3.0.8' is not an exact version"),
            ("apps/frontend/pubspec.yaml", lambda t: t.replace("  crypto: 3.0.8", "  crypto: any"), "crypto 'any' is not an exact version"),
            (B + "requirements.lock", lambda t: t.replace("idna==", "idna==9"), "idna"),
            (B + "constraints-android.txt", lambda t: t.replace("idna==", "idna==9"), "idna"),
            (B + "requirements-android.lock", lambda t: t.replace("idna==", "idna==9"), "idna"),
            (B + "requirements-android.lock", lambda t: re.sub(r"(?m)(^idna==\S+)[^\n]*\n(?:    --hash.*\n)+", r"\1\n", t), "has no hash"),
        ]
        for path, change, words in cases:
            with self.subTest(words=words, path=path):
                self.caught("check_stack.py", "--lock", path, change, words)

    def test_matrix_mistakes(self):
        def weights(text):
            d = json.loads(text)
            for i, k in enumerate(d["criteria"]):
                k["weight"] = 0 if i else 100
            return json.dumps(d)
        first = json.loads(read(os.path.join(ROOT, MATRIX)))["areas"][0]
        chosen = first["chosen"]
        cases = [
            (MATRIX, self.area(why=""), "why is empty"),
            (MATRIX, self.area(risk=" "), "risk is empty"),
            (MATRIX, self.area(measured=["S99.99"]), "S99.99 is no measurement of the trial"),
            (REG, self.component("ST-07", requirements=[]), "0006-back-end-framework.json is stale"),
            (MATRIX, self.area(options={chosen: first["options"][chosen]}), "at least two options"),
            (MATRIX, self.area(options={**first["options"], chosen: [99, 5, 5, 5, 5]}), "from 1 to 5"),
            (MATRIX, weights, "weights must"),
            ("docs/adr/0099-orphan.json", lambda t: '{"generated_by": "tools/stack/gen_decisions.py"}', "has no area"),
        ]
        for path, change, words in cases:
            with self.subTest(words=words):
                self.caught("gen_decisions.py", "--check", path, change, words)


def test_a_new_gradle_brings_the_checksums_of_its_own_plugin():
    """Gradle 9.9.4 came without them on 2026-12-30, and no Android build could run."""
    android = os.path.join(ROOT, "apps/frontend/android/gradle")
    wrapper, known = read(f"{android}/wrapper/gradle-wrapper.properties"), read(f"{android}/verification-metadata.xml")
    tried = json.loads(read(os.path.join(ROOT, "docs/stack/compatibility.json")))["set"]
    assert f"gradle-{tried['Gradle']}-" in wrapper, "a new Gradle: write down which kotlin-dsl plugin it brings"
    plugin = tried["Gradle kotlin-dsl plugin"]
    assert f'name="org.gradle.kotlin.kotlin-dsl.gradle.plugin" version="{plugin}"' in known
    assert f'name="gradle-kotlin-dsl-plugins" version="{plugin}"' in known


if __name__ == "__main__":
    unittest.main()
