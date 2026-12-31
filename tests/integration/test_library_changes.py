"""A new, raised or removed library without its record, and a version that is too young, stop the pull request."""

import importlib.util
import json
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("check_library_changes", ROOT / "tools/stack/check_library_changes.py")
lib = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(lib)

TODAY = date(2027, 1, 10)
PLAIN = {"native_code": False, "saved_data_or_sign_in": False}
KEY = ("pub", "http")
FIX = {"advisory": "CVE-2026-12345", "approved_by": "the Developer"}


def record(changes=(), early=(), traits=PLAIN, reviewed="2026-12-30"):
    return {"libraries": {"http": traits}, "came_along": {}, "reviews": [{"date": reviewed}], "changes": list(changes), "early_fixes": list(early)}


def gaps(old, new, book, left=()):
    before, now = ({KEY: v} if v else {} for v in (old, new))
    return lib.change_gaps(book, before, now, lambda _: list(left))


def entry(kind, old, new, *groups):
    return {"package": "http", "kind": kind, "from": old, "to": new} | {f: "written down" for g in groups for f in lib.NEEDS[g]}


def test_a_new_library_needs_its_record():
    assert "existing_options" in gaps(None, "1.7.0", record())[0]
    good = entry("added", None, "1.7.0", "added")
    assert gaps(None, "1.7.0", record([good])) == []
    assert gaps(None, "1.7.0", record([good | {"trial": ""}])) == ["http added: trial is empty"]


def test_a_big_step_needs_its_record_and_a_small_one_does_not():
    assert gaps("1.7.0", "1.7.1", record()) == []
    assert "migration_guide" in gaps("1.7.0", "2.0.0", record())[0]
    assert "migration_guide" in gaps("0.20.3", "0.21.0", record())[0]
    assert gaps("1.7.0", "2.0.0", record([entry("raised", "1.7.0", "2.0.0", "big step")])) == []


def test_native_code_and_saved_data_need_more():
    native, data = PLAIN | {"native_code": True}, PLAIN | {"saved_data_or_sign_in": True}
    assert "code_read" in gaps("1.7.0", "1.7.1", record(traits=native))[0]
    assert gaps("1.7.0", "1.7.1", record(traits=data)) == []
    assert "old_data_test" in gaps("1.7.0", "2.0.0", record(traits=data))[0]


def test_a_removed_library_leaves_nothing_behind():
    gone = record([entry("removed", "1.7.0", None, "removed")])
    assert "gone" in gaps("1.7.0", None, record())[0]
    assert gaps("1.7.0", None, gone) == []
    assert gaps("1.7.0", None, gone, ["a.dart"]) == ["http was removed, but a.dart still names it"]


LOCK = """packages:
  local_auth:
    dependency: "direct main"
    description:
      name: local_auth
    source: hosted
    version: "3.0.4"
  local_auth_android:
    dependency: transitive
    version: "2.4.0"
  intl:
    dependency: "direct main"
    version: "0.20.3"
  http:
    dependency: transitive
    version: "1.7.0"
"""
NEEDS = {("local_auth", "3.0.4"): ("local_auth_android", "flutter"), ("local_auth_android", "2.4.0"): ("http", "local_auth")}


def test_a_removed_library_may_still_come_with_another_one(monkeypatch):
    monkeypatch.setattr(lib, "pub_needs", lambda name, version: NEEDS.get((name, version), ()), raising=False)
    before, along = {KEY: "1.7.0"}, entry("removed", "1.7.0", None, "removed") | {"still_comes_with": "local_auth"}

    def said(left, lock=LOCK, one=along):
        return lib.change_gaps(record([one]), before, {}, lambda _: left, lock=lock)

    assert said(list(lib.COMES_ALONG)) == []
    assert said(["a.dart", lib.COMES_ALONG[0]]) == ["http was removed, but a.dart still names it"]
    assert len(said([lib.COMES_ALONG[0]], one=along | {"still_comes_with": ""})) == 1
    for wrong in ("", LOCK.replace("transitive", '"direct main"'), LOCK.replace('"direct main"', "transitive")):
        assert "do not show it" in said([], lock=wrong)[0]
    assert "do not show it" in said([], one=along | {"still_comes_with": "intl"})[0], "a direct library, but not the one that brings it"
    monkeypatch.setattr(lib, "pub_needs", lambda *_: ())
    assert "do not show it" in said([])[0], "no answer of pub.dev proves nothing"


def young(seen, early=()):
    return lib.young_gaps(record(early=early), {}, {KEY: "2.0.0"}, lambda *_: seen, TODAY)


def test_a_young_version_waits_or_has_its_early_fix():
    fix = {"package": "http", "version": "2.0.0", "advisory": "GHSA-2222-3333-4444", "approved_by": "the Developer", "from": "2027-01-08", "until": "2027-01-20"}
    assert young(date(2027, 1, 3)) == []
    assert "only 6 days old" in young(date(2027, 1, 4))[0]
    assert "unknown age" in young(None)[0]
    assert young(date(2027, 1, 9), [fix]) == []
    assert young(date(2027, 1, 9), [fix | {"version": "2.0.1"}])
    assert young(date(2027, 1, 9), [fix | {"until": "2027-01-09"}])


@pytest.mark.parametrize(
    "book, said",
    [
        (record(reviewed="2026-07-01"), "not reviewed"),
        (record(early=[{"package": "http"}]), "is missing"),
        (record(early=[dict.fromkeys(lib.EARLY, "x") | FIX | {"from": "2027-01-01", "until": "2027-02-01"}]), "at most 14 days"),
        (record(early=[dict.fromkeys(lib.EARLY, "x") | FIX | {"advisory": "soon"}]), "not soon"),
        (record(early=[dict.fromkeys(lib.EARLY, "x") | FIX | {"approved_by": "Claude"}]), "only the Developer"),
        (record(traits={}), "say native_code"),
        (record() | {"came_along": {"jni": {"what": "C, in the app", "read": ""}}}, "jni in came_along: read is empty"),
        (record() | {"libraries": {}}, "http is missing in libraries"),
        (record() | {"libraries": {"http": PLAIN, "dio": PLAIN}}, "no manifest names it"),
    ],
)
def test_the_file_itself(book, said):
    assert any(said in one for one in lib.file_gaps(book, {KEY: "1.7.0"}, TODAY))


def test_the_locks_are_read():
    lock = (ROOT / lib.LOCKS[0]).read_text(encoding="utf-8")
    assert len(lib.locked(lib.LOCKS[0], lock)) == lock.count("source: hosted")


REGISTER = {"components": [{"id": "ST-90", "name": "http", "version": "1.7.0"}, {"id": "ST-91", "name": "Gitleaks", "version": "8.30.1"}]}
MATRIX = {"criteria": [{"weight": 60}, {"weight": 40}], "areas": [{"component": "ST-90, ST-92", "options": {"http": [5, 4], "dio": [3, 3]}}]}


def test_tools_services_and_android_parts_are_compared_too():
    files = {
        lib.REGISTER: json.dumps(REGISTER),
        "apps/frontend/pubspec.yaml": "dependencies:\n  http: 1.7.0\n\nflutter:\n",
        "apps/frontend/android/gradle/libs.versions.toml": '[versions]\nagp = "9.1.0"\n[plugins]\na = {id = "com.android.application", version.ref = "agp"}\n[libraries]\nw = {module = "a.b:c", version = "2"}\n',
        "apps/frontend/android/settings.gradle.kts": 'plugins {\n    id("a.plugin") version "3.0" apply false\n}\n',
        "apps/frontend/android/app/build.gradle.kts": 'dependencies {\n    implementation("androidx.work:work-runtime:2.11.0")\n}\n',
    }
    read = lambda path: files.get(path, "")
    now = lib.direct(read, files)
    assert lib.others(read, now) == {("part", "Gitleaks"): "8.30.1"}
    assert now["gradle", "com.android.application"] == "9.1.0"
    assert (now["gradle", "a.b:c"], now["gradle", "a.plugin"]) == ("2", "3.0")
    assert now["gradle", "androidx.work:work-runtime"] == "2.11.0"
    found = lib.change_gaps(record(), {}, {("gradle", "androidx.work:work-runtime"): "2.11.0"}, lambda _: [])
    assert "no record" in found[0]
    big = lib.change_gaps(record(), {("gradle", "kotlin"): "2.4.0"}, {("gradle", "kotlin"): "3.0.0"}, lambda _: [])
    assert "migration_guide" in big[0]
    assert "released" in lib.change_gaps(record(), {("part", "x"): "1.0.0"}, {("part", "x"): "1.0.1"}, lambda _: [])[0]


def test_a_new_part_needs_its_score_table():
    assert lib.score_gaps("http", REGISTER, MATRIX) == []
    assert "no score table" in lib.score_gaps("Gitleaks", REGISTER, MATRIX)[0]
    assert "not in the register" in lib.score_gaps("dio", REGISTER, MATRIX)[0]
    alone = MATRIX | {"areas": [{"component": "ST-90", "options": {"http": [5, 4]}}]}
    assert lib.score_gaps("http", REGISTER, alone)
    assert lib.score_gaps("http", REGISTER, MATRIX | {"criteria": [{"weight": 60}]})


def test_a_new_part_needs_its_signed_page():
    signed = [{"role": role, "by": "a person", "date": "2027-01-09", "version": "1.7.0"} for role in lib.SIGNERS]
    page = {"points": {"1.1": {"status": "done", "why": "docs/stack/x.json"}, "1.2": {"status": "n/a", "why": "no web app any more"}}, "signed": signed}

    def told(change, version="1.7.0"):
        return lib.page_gaps("http", version, {"parts": {"http": page | change}}, ["1.1", "1.2"])

    assert told({}) == []
    assert "no page" in lib.page_gaps("dio", "1", {"parts": {}}, ["1.1"])[0]
    assert "1.2 has no answer" in told({"points": {"1.1": page["points"]["1.1"]}})[0]
    assert "is open" in told({"points": page["points"] | {"1.2": {"status": "open", "why": "not looked at yet"}}})[0]
    assert "has no reason" in told({"points": page["points"] | {"1.2": {"status": "n/a", "why": ""}}})[0]
    assert "has not signed" in told({"signed": signed[:1]})[0]
    assert len(told({}, "1.8.0")) == 2  # signed for another version


def test_a_page_takes_the_answers_of_its_kind():
    signed = [{"role": "tech lead", "by": "a person", "date": "2027-01-09", "version": "1"}]
    answer = {"status": "done", "why": "docs/stack/x.json"}
    pages = {
        "kinds": {"tool": {"1.1": answer, "1.2": answer}},
        "own": ["1.1"],
        "waiting": {"9.2": "line 24 of the page", "supply-chain owner": "line 24 of the page"},
        "parts": {"jq": {"kind": "tool", "points": {"1.1": answer}, "signed": signed}},
    }
    points = ["1.1", "1.2", "9.2"]
    assert lib.page_gaps("jq", "1", pages, points) == []
    assert "own answer" in lib.page_gaps("jq", "1", pages | {"parts": {"jq": {"kind": "tool", "points": {}, "signed": signed}}}, points)[0]
    assert len(lib.page_gaps("jq", "1", pages | {"waiting": {}}, points)) == 2  # the decision fell: point and owner are asked
    assert "1.2 has no answer" in lib.page_gaps("jq", "1", pages | {"kinds": {}}, points)[0]


def test_a_new_app_package_runs_on_android():
    marks = {"parts": {"ST-90": {"package": {"android": True}}}}
    assert lib.android_gaps("pub", "http", REGISTER, marks) == []
    assert lib.android_gaps("pub", "http", REGISTER, {"parts": {"ST-90": {"package": {"android": False}}}})
    assert lib.android_gaps("pub", "dio", REGISTER, marks)
    assert lib.android_gaps("pypi", "flask", REGISTER, marks) == []


def test_native_code_that_comes_along_is_read():
    old, new = {("pypi", "rpds-py"): "1.0"}, {("pypi", "rpds-py"): "1.1", ("maven", "a.b:jni:2.0"): "2.0"}
    plain, native = (lambda *_: False), (lambda *_: True)
    assert lib.came_along_gaps(record(), old, new, set(), plain) == []
    assert len(lib.came_along_gaps(record(), old, new, set(), native)) == 2
    assert lib.came_along_gaps(record(), old, new, {"rpds-py", "a.b:jni"}, native) == []
    known = record() | {"came_along": {"a.b:jni": {}}}
    assert "a.b:jni 2.0 came along" in lib.came_along_gaps(known, old, new, set(), plain)[0]
    read = record([{"package": "a.b:jni", "to": "2.0", "code_read": "the diff", "static_scan": "no finding"}]) | known
    read["changes"] = [{"package": "a.b:jni", "to": "2.0", "code_read": "the diff", "static_scan": "no finding"}]
    assert lib.came_along_gaps(read, old, new, set(), plain) == []


def test_the_pull_request_says_what_we_already_have():
    good = "What we already have: our own web client cannot follow redirects"
    assert lib.pull_gaps(good, {"dio"}) == []
    assert lib.pull_gaps("", set()) == []
    for body in ("", "What we already have:", "What we already have: <!-- only for a new part, fill it here -->", "What we already have: no"):
        assert "must answer" in lib.pull_gaps(body, {"dio"})[0]
    assert lib.PULL_FIELD in (ROOT / ".github/pull_request_template.md").read_text(encoding="utf-8")


def test_a_young_tool_waits_too():
    book = record([{"package": "zizmor", "kind": "raised", "from": "1.0", "to": "1.1", "released": "2027-01-08"}])
    assert "only 2 days old" in lib.part_age_gaps(book, {("part", "zizmor"): "1.0"}, {("part", "zizmor"): "1.1"}, TODAY)[0]


def test_every_kind_of_lock_is_read():
    android = (ROOT / lib.ANDROID).read_text(encoding="utf-8")
    assert len(lib.locked(lib.ANDROID, android)) > 500
    node = json.dumps({"packages": {"": {}, "node_modules/a/node_modules/@x/b": {"version": "2.0.0"}}})
    assert lib.locked(lib.NODE, node) == {("npm", "@x/b@2.0.0"): "2.0.0"}


@pytest.mark.parametrize(
    "path, text",
    [
        ("docs/stack/licences.json", '{"dio": "MIT"}'),
        ("config/settings/app/library-doors.json", '{"dio": "a.dart"}'),
        ("apps/frontend/android/app/proguard-rules.pro", "-keep class (dio)"),
        ("apps/backend/requirements.lock", "dio==1.0 \\"),
        (".github/dependabot.yml", "- {dependency-name: dio, update-types: []}"),
        ("apps/frontend/android/app/proguard-rules.pro", "-keep class dio.** { *; }"),
        ("apps/backend/.env.example", "DIO_URL=x"),
        ("apps/frontend/lib/a.dart", "import 'package:dio/dio.dart';"),
    ],
)
def test_a_removed_part_is_looked_for_everywhere(monkeypatch, tmp_path, path, text):
    file = tmp_path / path
    file.parent.mkdir(parents=True)
    monkeypatch.setattr(lib, "ROOT", tmp_path)
    monkeypatch.setattr(lib, "git", lambda *_: path)
    file.write_text(text, encoding="utf-8")
    assert lib.leftovers("dio") == [path]
    file.write_text(text.replace("dio", "radio").replace("DIO", "RADIO"), encoding="utf-8")
    assert lib.leftovers("dio") == []


def test_the_kit_points_are_those_of_the_new_library():
    assert {"1.1", "9.6", "14.1"} <= set(lib.kit_points())


def test_the_real_file_is_complete():
    book = json.loads((ROOT / lib.RECORD).read_text(encoding="utf-8"))
    named = lib.direct(lambda p: (ROOT / p).read_text(encoding="utf-8"), lib.our_files())
    now = {key: v for key, v in named.items() if key[0] in lib.PACKAGES}
    assert lib.file_gaps(book, now, lib.day(book["reviews"][-1]["date"])) == []
    assert "check_library_changes.py --base" in (ROOT / ".github/workflows/tracking-check.yml").read_text(encoding="utf-8")


def test_a_package_after_a_part_of_flutter_is_not_skipped():
    lock = """packages:
  flutter:
    dependency: "direct main"
    source: sdk
    version: "0.0.0"
  flutter_lints:
    dependency: "direct dev"
    source: hosted
    version: "6.0.0"
"""
    assert lib.locked("apps/frontend/pubspec.lock", lock) == {("pub", "flutter_lints"): "6.0.0"}


@pytest.mark.parametrize(
    "path, text",
    [
        ("apps/frontend/android/app/proguard-rules.pro", "-keep class com.ghost.ghost_box.** { *; }"),
        ("apps/frontend/android/app/src/main/AndroidManifest.xml", '<uses-permission android:name="com.ghostbox.READ" />'),
        ("apps/backend/.env.example", "GHOST_BOX_URL=x"),
        ("config/settings/app/x.json", '{"ghostBox": 1}'),
        (".github/workflows/a.yml", "run: ghost-box --all"),
    ],
)
def test_a_removed_part_in_another_spelling(monkeypatch, tmp_path, path, text):
    file = tmp_path / path
    file.parent.mkdir(parents=True)
    monkeypatch.setattr(lib, "ROOT", tmp_path)
    monkeypatch.setattr(lib, "git", lambda *_: path)
    file.write_text(text, encoding="utf-8")
    assert lib.leftovers("ghost_box") == lib.leftovers("ghost-box") == [path]
    assert lib.leftovers("ghost_car") == []


NAMED = {("pub", "dio"): "5.9.0"}
YES = {
    "request": "I want the app to follow a moved page",
    "today": "The app stops at a moved page",
    "different": "The app opens the new page by itself",
    "why": "Two bonds could not be fetched last week",
    "agreed": "Only dio, no other package comes with it",
    "date": "2027-01-10 14:05",
    "by": "the Developer",
    "issue": 600,
}


def approved(said):
    return lib.approval_gaps(NAMED, {"parts": {"dio": {"approval": said}} if said else {}})


def test_only_the_developer_approves_a_part():
    assert approved(YES) == []
    assert "has no approval" in approved(None)[0]
    assert "has no approval" in approved("Claude")[0]
    assert "an AI never approves" in approved(YES | {"by": "Claude"})[0]
    assert "why" in approved(YES | {"why": "yes"})[0]
    assert "date" in approved(YES | {"date": "2027-01-10"})[0]
    assert "issue" in approved({k: v for k, v in YES.items() if k != "issue"})[0]


def test_no_part_waits_any_more():
    """The 83 parts of 2026-12-31 have the yes of the Developer, so a part that only waits is refused."""
    assert "has no approval" in approved("waits for the Developer")[0]
    assert "no part any more" in lib.approval_gaps({}, {"parts": {"dio": {"approval": YES}}})[0]


def test_no_new_name_uses_the_yes_for_the_first_list():
    """Five parts left the list, and their places stay empty: a copy of the common yes counts for no other name."""
    given = json.loads((ROOT / lib.APPROVALS).read_text(encoding="utf-8"))["parts"]
    common = {name: one["approval"] for name, one in given.items() if one["approval"]["date"] == lib.FIRST_YES}
    assert len(lib.FIRST) == 78
    assert common.keys() <= lib.FIRST
    copied = common["httpx"]
    assert "needs its own yes" in approved(copied)[0]
    assert "needs its own yes" in approved(copied | {"date": "2027-01-10 14:05"})[0]
    assert "needs its own yes" in approved(copied | {"issue": 600})[0]
    assert "needs its own yes" in lib.approval_gaps({("pypi", "waitress"): "3"}, {"parts": {"waitress": {"approval": copied}}})[0]
    assert lib.approval_gaps({("pypi", "httpx"): "1"}, {"parts": {"httpx": {"approval": copied}}}) == []


def test_every_big_step_comes_alone():
    before = {("part", "Flutter SDK"): "3.47.9", ("part", "Android Gradle Plugin"): "9.1.0", ("gradle", "com.android.application"): "9.1.0"}
    agp = before | {("part", "Android Gradle Plugin"): "10.0.0", ("gradle", "com.android.application"): "10.0.0"}
    assert lib.alone_gaps(before, agp) == []  # one step, named in two places
    assert "2 big steps" in lib.alone_gaps(before, agp | {("part", "Flutter SDK"): "4.0.0"})[0]
    assert lib.alone_gaps(before, agp | {("part", "Flutter SDK"): "3.48.0"}) == []


def test_a_version_in_one_lock_does_not_hide_another_one():
    name = "apps/backend/requirements.lock"
    known = {(("pypi", "six"), "1.17.0")}
    assert lib.unknown(known, name, "six==1.18.0 \\\n") == {("pypi", "six"): "1.18.0"}
    assert lib.unknown(known, name, "six==1.17.0 \\\n") == {}


def test_the_same_part_in_a_register_and_in_a_list_is_no_new_part():
    now = {("npm", "@stoplight/prism-cli"): "5.16.0"}
    assert lib.aligned({("part", "@stoplight/prism-cli"): "5.16.0"}, now) == now


@pytest.mark.parametrize(
    "artifacts, holds, native",
    [
        (["n-1.0.aar"], True, True),
        (["n-1.0.aar"], False, False),
        (["n-1.0.aar"], None, True),  # nobody can read it, so a person has to
        (["n-1.0.pom"], None, False),
        ([], None, True),
    ],
)
def test_machine_code_in_an_android_part(monkeypatch, tmp_path, artifacts, holds, native):
    file = tmp_path / lib.ANDROID
    file.parent.mkdir(parents=True)
    inside = "".join(f'<artifact name="{one}"/>' for one in artifacts)
    file.write_text(f'<component group="a.b" name="n" version="1.0">{inside}</component>', encoding="utf-8")
    monkeypatch.setattr(lib, "ROOT", tmp_path)
    monkeypatch.setattr(lib, "native_file", lambda address: holds)
    lib.has_native_code.cache_clear()
    assert lib.has_native_code("maven", "a.b:n", "1.0") is native
    lib.has_native_code.cache_clear()


def test_a_download_of_the_register_is_that_part_and_any_other_is_new():
    script = "curl -o a https://github.com/x/gitleaks/releases/download/v8.30.1/g\ncurl -o b https://github.com/x/newtool/releases/download/v1.2.3/n\n"
    files = {lib.REGISTER: json.dumps(REGISTER), "config/scripts/a.sh": script}
    now = lib.direct(lambda path: files.get(path, ""), files)
    assert now == {("download", "newtool"): "1.2.3"}
    assert "no record" in lib.change_gaps(record(), {}, now, lambda _: [])[0]
    assert "newtool has no approval" in lib.approval_gaps(now, {"parts": {}})[0]


GIVEN = {"version": "1.7.0", "by": "a person", "day": "2027-01-09", "what": "all files", "result": "read: no network"}


@pytest.mark.parametrize(
    "change, said",
    [
        ({"by": ""}, "says no by"),
        ({"version": "1.6.0"}, "read in 1.6.0, in use is 1.7.0"),
        ({"day": "soon"}, "the day is a day"),
        ({"result": "fine"}, "starts with read:"),
        ({"result": "not read: too large"}, "say in instead"),
    ],
)
def test_native_code_says_what_was_read(change, said):
    def told(read):
        return lib.file_gaps(record(traits={"native_code": True, "saved_data_or_sign_in": False, "read": read}), {KEY: "1.7.0"}, TODAY)

    assert told(GIVEN) == []
    assert any(said in one for one in told(GIVEN | change))
    assert len(told({})) == 5
    book = record() | {"came_along": {"engine": {"what": "the engine, in the app", "read": "not read: too large for us"}}}
    assert "engine in came_along" in lib.file_gaps(book, {KEY: "1.7.0"}, TODAY)[0]
