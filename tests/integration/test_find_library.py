"""The search through the parts lists of all published versions names each version that holds a library."""

import importlib.util
import json
from pathlib import Path

FILE = Path(__file__).resolve().parents[2] / "config/scripts/find_library.py"
SPEC = importlib.util.spec_from_file_location("find_library", FILE)
find = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(find)


def release(tag, *files, draft=False):
    return {"tag_name": tag, "draft": draft, "assets": [{"name": f} for f in files]}


def github(monkeypatch, releases, lists):
    def answer(*args):
        if args[0] == "api":
            return json.dumps([releases])
        if args[2] not in lists:
            raise LookupError("no answer")
        return json.dumps({"components": [{"name": n, "version": v} for n, v in lists[args[2]]]})

    monkeypatch.setattr(find, "gh", answer)


def test_every_version_with_the_library_is_named(monkeypatch, capsys):
    all_ = [release("3", "a.sbom.cdx.json"), release("2", "a.sbom.cdx.json"), release("1", "a.sbom.cdx.json"), release("4", draft=True), release("0")]
    github(monkeypatch, all_, {"3": [("Flask", "3.2")], "2": [("flask", "3.1"), ("http", "1")], "1": [("http", "1")]})
    assert find.main(["flask"]) == 0
    assert capsys.readouterr().out.splitlines() == ["3: Flask 3.2", "2: flask 3.1", "flask: in 2 of 3 published versions, 0 not searched"]
    assert find.main(["flask", "3.1"]) == 0
    assert "in 1 of 3" in capsys.readouterr().out


def test_names_are_found_in_every_usual_form():
    parts = {"components": [{"name": "androidx.core:core", "version": "1"}, {"name": "typing_extensions", "version": "4"}, {"name": "core-ktx", "version": "1"}]}
    assert find.parts_with("core", None, parts) == ["androidx.core:core 1"]
    assert find.parts_with("typing-extensions", None, parts) == ["typing_extensions 4"]


def test_the_old_app_is_named_but_no_error(monkeypatch, capsys):
    github(monkeypatch, [release("2", "a.sbom.cdx.json"), release("v1.0.4", "app.apk")], {"2": [("flask", "3.1")]})
    assert find.main(["flask"]) == 0
    assert "the old app has no parts lists: v1.0.4" in capsys.readouterr().out


def test_a_version_that_cannot_be_searched_is_said(monkeypatch, capsys):
    github(monkeypatch, [release("2", "a.sbom.cdx.json"), release("1", "app.apk")], {})
    assert find.main(["flask"]) == 1
    out = capsys.readouterr().out
    assert "NOT SEARCHED 1: has an app but no parts list" in out
    assert "NOT SEARCHED 2: no answer" in out
