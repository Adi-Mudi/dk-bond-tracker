import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CHECK = os.path.join(ROOT, "tools", "build-plan", "check_kit.py")
KIT = "tools/workshop-kit"


def change_a_byte(tmp):
    with open(os.path.join(tmp, KIT, "AGENTS.md"), "a", encoding="utf-8") as f:
        f.write(" ")


def lose_a_file(tmp):
    os.remove(os.path.join(tmp, KIT, "checklists/05_design/04_contract.json"))


def add_a_file(tmp):
    with open(os.path.join(tmp, KIT, "templates", "ours.json"), "w", encoding="utf-8") as f:
        f.write("{}\n")


def empty_list(tmp):
    with open(os.path.join(tmp, "docs/build/workshop-kit.sha256"), "w", encoding="utf-8"):
        pass


def old_plan(tmp):
    path = os.path.join(tmp, "tools/structure/structure.json")
    with open(path, encoding="utf-8") as f:
        plan = json.load(f)
    plan["tailoredFrom"] = "2.5.806"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(plan, f)


class WorkshopKit(unittest.TestCase):
    def run_on(self, change):
        with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as tmp:
            shutil.copytree(os.path.join(ROOT, KIT), os.path.join(tmp, KIT))
            for name in ("docs/build/workshop-kit.sha256", "tools/structure/structure.json"):
                os.makedirs(os.path.dirname(os.path.join(tmp, name)), exist_ok=True)
                shutil.copy(os.path.join(ROOT, name), os.path.join(tmp, name))
            change(tmp)
            return subprocess.run([sys.executable, "-B", CHECK, "--root", tmp], capture_output=True, text=True)

    def test_the_kit_is_unchanged(self):
        out = subprocess.run([sys.executable, "-B", CHECK], capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)

    def test_planted_mistakes_fail(self):
        plants = {
            change_a_byte: "AGENTS.md: changed",
            lose_a_file: "04_contract.json: missing in the kit",
            add_a_file: "templates/ours.json: not a file of the kit",
            empty_list: "the list of checksums is empty",
            old_plan: "is tailored from 2.5.806",
        }
        for change, message in plants.items():
            with self.subTest(change.__name__):
                out = self.run_on(change)
                self.assertEqual(out.returncode, 1, out.stdout + out.stderr)
                self.assertIn(message, out.stdout)


if __name__ == "__main__":
    unittest.main()
