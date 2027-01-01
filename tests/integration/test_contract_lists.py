"""The lists of error codes and page calls, and the rule that certificates are always checked: each with a planted mistake."""

import importlib.util
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("check_contract_lists", ROOT / "config/scripts/check_contract_lists.py")
lists = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(lists)

READS = {"getGoals", "getAlerts", "getBonds", "getSyncState"}


def screen(on_open, on_tap=(), code=("goals",)):
    return [{"screen": "Goals", "pages": ["Goals"], "code": list(code), "on_open": on_open, "on_tap": list(on_tap)}]


def test_the_real_lists_are_true():
    assert lists.problems(ROOT) == []


def test_every_error_code_has_one_row():
    good = {"enum": ["a", "b"], "x-catalog": [{"code": "a"}, {"code": "b"}]}
    assert '"code": "b"' in lists.errors_text({"$defs": {"ErrorCode": good}})
    for rows in ([{"code": "a"}], [{"code": "a"}, {"code": "b"}, {"code": "b"}]):
        with pytest.raises(SystemExit, match="different codes"):
            lists.errors_text({"$defs": {"ErrorCode": good | {"x-catalog": rows}}})


def test_a_page_with_too_many_calls():
    assert lists.screen_gaps(screen([["getGoals", "getSyncState"], ["getAlerts"], ["getBonds"]]), {"Goals"}, READS) == []
    assert "4 calls one after the other" in lists.screen_gaps(screen([["getGoals"]] * 4), {"Goals"}, READS)[0]


def test_a_missing_page_and_an_unknown_operation():
    assert "page Alerts" in lists.screen_gaps(screen([["getGoals"]]), {"Goals", "Alerts"}, READS)[0]
    assert "getNothing is no read operation" in lists.screen_gaps(screen([], ["getNothing"]), {"Goals"}, READS)[0]


def test_a_call_in_the_code_that_the_list_does_not_name():
    code = {"goals": "await _api.getGoals(); await _api\n    .getAlerts();"}
    assert lists.code_gaps(screen([["getGoals"]], ["getAlerts"]), code) == []
    assert "goals calls getAlerts" in lists.code_gaps(screen([["getGoals"]]), code)[0]


SPEC_LINE = "**Contract:** `linkGoal` PATCH /bonds/{bondId}/goal, request: bondId (path, required); body {goalId*, note} → 200, 404 (* = required)"
LINK = {
    "linkGoal": {
        "address": "PATCH /bonds/{bondId}/goal",
        "inputs": {"bondId": True},
        "fields": {"goalId": True, "note": False},
        "answers": {"200", "404"},
    }
}


@pytest.mark.parametrize(
    "old, new, told",
    [
        ("", "", None),
        ("`linkGoal`", "`tieGoal`", "no operation tieGoal"),
        ("PATCH", "POST", "address"),
        ("/goal,", "/goals,", "address"),
        ("(path, required)", "(path)", "inputs"),
        ("goalId*", "goalId", "fields"),
        (", note", ", remark", "fields"),
        (", 404", "", "answers"),
    ],
)
def test_a_spec_that_says_something_else_than_the_contract(old, new, told):
    found = lists.spec_gaps({"spec.json": SPEC_LINE.replace(old, new)}, LINK)
    assert (found == []) if told is None else (len(found) == 1 and told in found[0])


def test_the_operations_are_read_with_every_reference():
    goal = lists.operations(ROOT)["updateGoal"]
    assert goal["address"] == "PATCH /goals/{goalId}"
    assert goal["inputs"]["goalId"] and goal["inputs"]["Idempotency-Key"]
    assert "name" in goal["fields"] and "412" in goal["answers"]


def test_a_record_with_an_operation_that_is_gone():
    rows = [("one row", "contract: createGoal, tieGoal; tables goal:C")]
    assert ["tieGoal" in one for one in lists.gone(rows, "operationId: createGoal")] == [True]


def test_a_second_copy_of_a_contract_file(tmp_path):
    for name, text in {
        "contracts/goal.json": '{"goal": 1}',
        "docs/goal.json": '{"goal": 1}',
        "docs/api.yaml": "openapi: 3.1.0",
        "legacy/goal.json": '{"goal": 1}',
        "docs/other.json": '{"goal": 2}',
    }.items():
        (tmp_path / name).parent.mkdir(exist_ok=True)
        (tmp_path / name).write_text(text, encoding="utf-8")
    files = [p.relative_to(tmp_path).as_posix() for p in tmp_path.rglob("*.*")]
    assert sorted(one.split()[0] for one in lists.copies(files, tmp_path)) == ["docs/api.yaml", "docs/goal.json"]


def test_the_engine_opens_to_no_website():
    assert lists.cors_gaps({"a.py": 'r.headers["Access-Control-Allow-Origin"] = "*"'}) == ["a.py sends an Access-Control header"]


@pytest.mark.parametrize(
    "path, text",
    [
        ("lib/core/network/x.dart", "client.badCertificateCallback = (a, b, c) => true;"),
        ("lib/core/network/x.dart", "HttpOverrides.global = Mine();"),
        ("android/app/src/main/kotlin/X.kt", "object : X509TrustManager {}"),
        ("android/app/src/main/res/xml/n.xml", '<certificates src="user"/>'),
        ("android/app/src/main/AndroidManifest.xml", '<application android:usesCleartextTraffic="true"/>'),
    ],
)
def test_code_that_trusts_a_wrong_certificate(tmp_path, path, text):
    (tmp_path / "lib").mkdir()
    (tmp_path / "lib/main.dart").write_text("void main() {}\n", encoding="utf-8")
    file = tmp_path / path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(text, encoding="utf-8")
    done = subprocess.run(
        ["/bin/bash", str(ROOT / "config/scripts/check_flutter_imports.sh"), str(tmp_path / "lib")], capture_output=True, text=True, check=False
    )
    assert done.returncode == 1
    assert "certificates are always checked" in done.stdout
