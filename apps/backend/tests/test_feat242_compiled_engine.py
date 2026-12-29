"""The engine goes into the app compiled, and old compiled code can never run (FEAT-242 XC-31)."""

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
TOOL = ROOT / "config/scripts/compile_engine.py"


def staged(folder, **changed):
    """The folder as the build makes it: the whole source of the engine, `changed` files by their name."""
    shutil.copytree(ROOT / "apps/backend/src", folder / "backend/src", ignore=shutil.ignore_patterns("__pycache__"))
    (folder / "main.py").write_text(
        "import backend.src.shared.ids as ids\nprint(ids.new_id(1)[:10])\n", encoding="utf-8"
    )
    for name, text in changed.items():
        (folder / f"{name}.py").write_text(text, encoding="utf-8")
    return folder


def compiled(folder):
    return subprocess.run([sys.executable, "-I", "-B", TOOL, folder], capture_output=True, text=True, check=False)  # noqa: S603 - this file


def contents(folder):
    return {one.relative_to(folder).as_posix(): one.read_bytes() for one in folder.rglob("*") if one.is_file()}


def run(folder):
    """As the app does it: the start file is read as text, and its folder is on the path."""
    start = f"import sys; sys.path.insert(0, {str(folder)!r}); exec(open({str(folder / 'main.py')!r}).read())"
    return subprocess.run([sys.executable, "-B", "-c", start], capture_output=True, text=True, check=False)  # noqa: S603 - this file


def test_FEAT242_XC31_TC142_two_builds_are_the_same_and_no_source_stays(tmp_path):
    one, two = staged(tmp_path / "one"), staged(tmp_path / "a longer other name")
    names = {name for name in contents(one) if name.endswith(".py")}
    assert (compiled(one).returncode, compiled(two).returncode) == (0, 0)
    assert contents(one) == contents(two)
    assert {name for name in contents(one) if ".py" in name} == {f"{name}c" for name in names - {"main.py"}} | {
        "main.py"
    }
    assert str(tmp_path).encode() not in b"".join(contents(one).values()), "no folder of the computer in the app"
    assert run(one).returncode == 0
    assert len(names) > 100


def test_FEAT242_XC31_TC142_a_fault_still_names_its_place(tmp_path):
    folder = staged(tmp_path / "one", main="import part\n", part="\n\nraise ValueError('here')\n")
    compiled(folder)
    assert 'File "part.py", line 3' in run(folder).stderr


def test_FEAT242_XC31_TC143_a_changed_source_gives_new_code(tmp_path):
    for word in ("first", "second"):
        folder = staged(tmp_path / word, main="import part\n", part=f"print({word!r})\n")
        assert compiled(folder).returncode == 0
        assert run(folder).stdout == f"{word}\n"


def compiled_before(folder):
    compiled(folder)
    staged(folder / "again")


def wrong_source(folder):
    (folder / "part.py").write_text("def (", encoding="utf-8")


def no_start(folder):
    (folder / "main.py").unlink()


@pytest.mark.parametrize(
    ("fault", "words"),
    [(compiled_before, "before the compiling"), (wrong_source, "part.py cannot be"), (no_start, "no main.py")],
)
def test_FEAT242_XC31_TC144_a_fault_ends_the_build(tmp_path, fault, words):
    folder = staged(tmp_path / "one")
    fault(folder)
    found = compiled(folder)
    assert found.returncode == 1
    assert words in found.stderr


def test_FEAT242_XC31_TC144_the_build_compiles_after_the_folder_is_new():
    text = (ROOT / "config/scripts/build_android.sh").read_text(encoding="utf-8")
    made, by_us, app = (
        text.index(one) for one in ("serious_python:main package", "compile_engine.py", "flutter build apk")
    )
    assert made < by_us < app
