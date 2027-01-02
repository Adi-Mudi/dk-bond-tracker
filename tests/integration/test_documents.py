"""The documents are the ones of their programs, lead somewhere, use no vague word, and each code example in them runs."""

import json
import os
import re
import shutil
import signal
import socket
import ssl
import sqlite3
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/records"))
import check_documents as documents  # noqa: E402 - the folder stands in the path only now
import document_list  # noqa: E402

BOOK = json.loads((ROOT / documents.BOOK).read_text(encoding="utf-8"))
RECORDS = json.loads((ROOT / document_list.LIST).read_text(encoding="utf-8"))
PAGES = list(documents.readable(RECORDS))
EXAMPLES = [(name, language, text) for name, words in PAGES
            if not name.startswith("design/frontend/stitch/")   # locked by the Developer, belongs to main tab 5
            for language, text in re.findall(r"^```(\w*)\n(.*?)^```", words, re.S | re.M)]
NAMES = documents.git_files()
ALL = list(documents.everything(RECORDS, NAMES))
WORKFLOWS = "\n".join(path.read_text(encoding="utf-8") for path in (ROOT / ".github/workflows").glob("*.yml"))
HAS_LYCHEE = shutil.which("lychee") or (Path.home() / ".local/bin/lychee").exists()


# ---- programs

def test_every_program_that_writes_is_known():
    assert documents.unknown_programs(BOOK, NAMES) == []


def test_a_new_and_a_gone_program_are_found(tmp_path, monkeypatch):
    name = "tools/new/gen_new.py"
    (tmp_path / "tools/new").mkdir(parents=True)
    (tmp_path / name).write_text("Path('docs/x.json').write_text('x')", encoding="utf-8")
    monkeypatch.setattr(documents, "ROOT", tmp_path)
    book = {"programs": {"compared": {"tools/gone.py": "--check"}}}
    found = documents.unknown_programs(book, [name])
    assert len(found) == 2
    assert name in found[0]
    assert "tools/gone.py is gone" in found[1]


@pytest.mark.parametrize("name", BOOK["programs"]["built_again"])
def test_a_file_that_is_written_again_is_the_same(name):
    assert documents.built_again(name, BOOK["programs"]["built_again"][name]) == []


def program(tmp_path, monkeypatch, text):
    (tmp_path / "p.py").write_text(text, encoding="utf-8")
    (tmp_path / "a.json").write_text("old", encoding="utf-8")
    monkeypatch.setattr(documents, "ROOT", tmp_path)
    found = documents.built_again("p.py", {"arguments": "", "writes": ["a.json"]})
    assert (tmp_path / "a.json").read_text(encoding="utf-8") == "old"   # the check never leaves a change behind
    return found


def test_an_old_file_and_a_program_that_fails_are_found(tmp_path, monkeypatch):
    assert "is not the one" in program(tmp_path, monkeypatch, "open('a.json', 'w').write('new')")[0]
    assert "fails" in program(tmp_path, monkeypatch, "open('a.json', 'w').write('new'); raise SystemExit('no')")[0]


def test_a_program_whose_compare_mode_is_red_is_found(tmp_path, monkeypatch):
    (tmp_path / "p.py").write_text("raise SystemExit('stale')", encoding="utf-8")
    monkeypatch.setattr(documents, "ROOT", tmp_path)
    assert "stale" in documents.programs({"programs": {"compared": {"p.py": "--check"}, "built_again": {}}}, ["p.py"])[0]


# ---- links and words

@pytest.mark.skipif(not HAS_LYCHEE, reason="lychee is not on this computer; the job structure-check has it")
def test_every_link_leads_somewhere():
    assert documents.links(BOOK, NAMES, ALL) == []


@pytest.mark.skipif(not HAS_LYCHEE, reason="lychee is not on this computer; the job structure-check has it")
def test_a_broken_link_in_a_page_is_found(tmp_path):
    (tmp_path / "a.md").write_text("# A\n[good](b.html#here) [gone](c.md)", encoding="utf-8")
    (tmp_path / "b.html").write_text('<p id="here"><a href="a.md#none">x</a></p>', encoding="utf-8")
    lychee = HAS_LYCHEE if isinstance(HAS_LYCHEE, str) else str(Path.home() / ".local/bin/lychee")
    found = sorted(documents.broken_in_pages(lychee, ["a.md", "b.html"], tmp_path))
    assert len(found) == 2
    assert "c.md" in found[0]
    assert "a.md#none" in found[1]


@pytest.mark.parametrize(("text", "found"), [
    ("[a](README.md)", 0), ("[a](gone.json)", 1), ("[a](https://example.com/x)", 0), ("[a](#part)", 0), ("`tools/records/forms.json`", 0),
    ("`tools/records/gone.json`", 1), ("`python3 tools/gone.py --check`", 1), ("`docs/planning/watchlist-*`", 0), ("`docs/specs/FEAT-NNN.json`", 0),
    ("`tools/records/`", 0), ("tools/gone.py without marks", 1), ("see tools/gone/ and docs/then", 0), ("docs/build/step2..6-gate.json", 0),
    ("605ab8c4f1:docs/gone.json", 0), ("`design/db/L[1-3].json`", 0), ("a design/x.json.bz2 file", 0),
])
def test_a_link_and_a_path_in_a_record(text, found):
    there = set(NAMES) | {"tools/records"}
    assert len(documents.broken("docs/planning/x.json", text.replace("README.md", "../README.md"), there, BOOK["paths_that_may_be_gone"])) == found


def test_every_document_is_read():
    read = {name for name, _ in ALL}
    assert "contracts/openapi.yaml" in read
    assert "docs/reviews/db-design/batch01_agy.json" in read   # a finished record is read too
    left = [row[0] for row in RECORDS["rows"] if row[0] not in read and not row[0].startswith(documents.MAIN_TAB_5)]
    assert left == []


def test_a_path_in_a_plain_field_and_in_yaml_is_found(tmp_path, monkeypatch):
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs/a.json").write_text('{"rows": [{"evidence": "See docs/gone/plain.json"}]}', encoding="utf-8")
    (tmp_path / "docs/b.yaml").write_text("runbook_url: docs/gone/other.md\n", encoding="utf-8")
    monkeypatch.setattr(documents, "ROOT", tmp_path)
    read = documents.everything({"rows": [["docs/a.json"]]}, ["docs/a.json", "docs/b.yaml"])
    found = [one for name, text in read for one in documents.broken(name, text, set(), [])]
    assert len(found) == 2


def test_a_file_that_is_gone_is_named_with_a_commit_that_has_it():
    text = "f735b3a6b4:design/db/tools/gen_docs.py and f735b3a6b4:design/db/never.md"
    assert documents.not_in_git([("docs/x.json", text)]) == ["docs/x.json: names f735b3a6b4:design/db/never.md, which Git does not have"]


def test_a_line_of_the_list_that_nobody_needs_is_found(monkeypatch):
    monkeypatch.setattr(documents, "program", lambda: None)
    book = {"paths_that_may_be_gone": [{"document": "x", "path": "gone"}, {"document": "x", "path": "never"}]}
    found = documents.links(book, [], [("docs/x.json", "tools/gone.py")])
    assert len(found) == 2   # the line, and that lychee is missing
    assert "never" in found[0]


def test_a_program_that_is_called_check_may_write_too(tmp_path, monkeypatch):
    (tmp_path / "tools").mkdir()
    (tmp_path / "tools/check_x.py").write_text("Path('a').open('w').writelines(rows)", encoding="utf-8")
    monkeypatch.setattr(documents, "ROOT", tmp_path)
    assert len(documents.unknown_programs({"programs": {}}, ["tools/check_x.py"])) == 1


def test_no_word_is_vague():
    assert documents.words(BOOK, ALL) == []


@pytest.mark.parametrize(("text", "found"), [
    ("A page opens fast.", 1), ("An EASY way", 1), ("coupon, rating, etc.", 1), ("user-friendly", 1), ("TBD", 1), ("It fails fast.", 0), ("breakfast", 0), ("It opens quickly.", 1), ("as soon as possible", 1),
    ("various pages", 1), ("to be decided", 1), ("as appropriate", 1), ("sufficient", 1), ("0 TBD or TBC", 0),
    ("a fast-forward", 0), ("It opens in 2.0 s.", 0),
])
def test_a_vague_word_is_found(text, found):
    assert len(documents.words(BOOK, [("docs/x.json", text)])) == found


def test_the_specs_are_read_with_the_same_list():
    sys.path.insert(0, str(ROOT / "docs/reviews/requirements"))
    import check_feature_specs
    assert set(BOOK["vague_words"]) < set(check_feature_specs.BANNED)


# ---- code examples: a new one without a test fails test_every_example_has_a_test

TREES = ("docs/design/\n", "design/backend/\n", "[start] --Save", "Flutter UI ──HTTP", "design sources (DrawDB", "| | |\n|---|---|\n| Type |")
RUN = {("README.md", "bash"), ("docs/specs/FEAT-237.json", "sql"), ("docs/specs/FEAT-240.json", "sql"), ("observability/dashboards/daily-summary.json", "sh"),
       ("tools/db-design/drawdb-patches/README.md", "bash")}


def example(name, language):
    return [text for where, kind, text in EXAMPLES if (where, kind) == (name, language)]


def test_every_example_has_a_test():
    left = [(name, language, text[:60]) for name, language, text in EXAMPLES
            if language != "mermaid" and (name, language) not in RUN and not text.startswith(("cd db && liquibase", *TREES))]
    assert left == [], "give the new example a test in this file"


def make(*words, cwd=ROOT, env=None):
    return subprocess.run(["make", *words], cwd=cwd, env=env, capture_output=True, text=True, timeout=60, check=True).stdout


def test_the_commands_of_the_readme_are_the_ones_that_the_pipeline_runs():
    told = re.findall(r"^make (\S+)", "\n".join(example("README.md", "bash")), re.M)
    assert told == ["setup", "run", "test", "build"]
    assert make("-n", "build").strip() in WORKFLOWS
    engine, app = make("-n", "test").strip().splitlines()
    assert "-m pytest -v tests apps/backend/tests" in engine
    assert "flutter test" in app
    assert "make coverage-engine" in WORKFLOWS
    assert "make coverage-app" in WORKFLOWS


def test_the_three_patches_give_our_drawdb(tmp_path):
    """The commands of the README run on the makers' project from GitHub and give the written tree; only its build is left out."""
    block, = example("tools/db-design/drawdb-patches/README.md", "bash")
    (tmp_path / "bin").mkdir()
    (tmp_path / "bin/pnpm").write_text('#!/bin/bash\necho "pnpm $*"\n', encoding="utf-8")
    (tmp_path / "bin/pnpm").chmod(0o755)
    env = {**os.environ, "PATH": f"{tmp_path / 'bin'}:{os.environ['PATH']}", "PATCHES": str(ROOT / "tools/db-design/drawdb-patches")}
    said = subprocess.run(["bash", "-ec", block], cwd=tmp_path, env=env, capture_output=True, text=True, timeout=100, check=False)
    assert said.returncode == 0, said.stderr
    assert said.stdout.split("\n")[:3] == [re.search(r"must say (\w{40})", block)[1], "pnpm install", "pnpm build"]


def test_the_readme_example_make_setup(tmp_path):
    hooks = [f"tools/git-hooks/{one}" for one in ("commit-msg", "pre-commit", "pre-push", "reference-transaction")]
    for name in ("Makefile", "config/scripts/setup.sh", "config/scripts/issue_number.py", *hooks, ".python-version", "apps/frontend/.flutter-version"):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / name, tmp_path / name)
    subprocess.run(["git", "init", "-q", tmp_path], timeout=60, check=True)
    (tmp_path / ".python-version").write_text("{}.{}".format(*sys.version_info), encoding="utf-8")
    version = (ROOT / "apps/frontend/.flutter-version").read_text(encoding="utf-8").strip()
    tools = {"uv": '[ "$1" = venv ] && { mkdir -p .venv/bin; ln -s "$REAL" .venv/bin/python; }; echo "uv $*" >> "$CALLS"',
             "flutter": f'echo "flutter $*" >> "$CALLS"; echo \'"frameworkVersion": "{version}"\'', "rsync": ""}
    (tmp_path / "bin").mkdir()
    for name, text in tools.items():
        (tmp_path / "bin" / name).write_text(f"#!/bin/bash\n{text}\ntrue\n", encoding="utf-8")
        (tmp_path / "bin" / name).chmod(0o755)
    env = {**os.environ, "PATH": f"{tmp_path / 'bin'}:{os.environ['PATH']}", "REAL": sys.executable, "CALLS": str(tmp_path / "calls.txt")}
    assert "setup complete" in make("setup", cwd=tmp_path, env=env)
    path = subprocess.run(["git", "config", "--local", "core.hooksPath"], cwd=tmp_path, capture_output=True, text=True, timeout=60, check=True)
    assert path.stdout == "tools/git-hooks\n"   # the hooks are switched on
    calls = (tmp_path / "calls.txt").read_text(encoding="utf-8")
    assert "--require-hashes --python .venv/bin/python apps/backend/requirements-dev.lock" in calls
    assert "flutter pub get --offline --enforce-lockfile" in calls


def test_the_readme_example_make_run(tmp_path):
    with socket.socket() as free:
        free.bind(("127.0.0.1", 0))
        port = free.getsockname()[1]
    env = {**os.environ, "DKBT_DATA_DIR": str(tmp_path), "DKBT_PORT": str(port)}
    engine = subprocess.Popen(["make", "run", f"VENV={Path(sys.executable).parents[1]}"], cwd=ROOT, env=env, start_new_session=True,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
        for _ in range(100):
            time.sleep(0.2)
            try:
                trust = ssl.create_default_context(cafile=tmp_path / "run/certificate")   # as the README tells it
                urllib.request.urlopen(f"https://127.0.0.1:{port}/health", timeout=2, context=trust)
            except urllib.error.HTTPError as answer:
                assert answer.code == 401   # the engine runs, and answers nobody without the key of this start
                return
            except OSError:
                assert engine.poll() is None, engine.stdout.read()[-1500:]
        pytest.fail("the engine did not answer in 20 seconds")
    finally:
        if engine.poll() is None:
            os.killpg(engine.pid, signal.SIGTERM)
        engine.wait(timeout=20)


def flat(sql):
    return "".join(sql.split())


@pytest.mark.parametrize("name", ["docs/specs/FEAT-237.json", "docs/specs/FEAT-240.json"])
def test_the_sql_of_a_spec_runs_and_is_the_one_of_the_database(name):
    schema = (ROOT / "design/db/schema.sql").read_text(encoding="utf-8")
    db = sqlite3.connect(":memory:")
    db.executescript(schema)
    for kind in ("trigger", "view"):
        for (one,) in db.execute("SELECT name FROM sqlite_schema WHERE type = ?", (kind,)).fetchall():
            db.execute(f"DROP {kind} {one}")
    statements = [one.strip() for text in example(name, "sql") for one in re.sub(r"^--.*\n", "", text, flags=re.M).split(";") if one.strip()]
    assert statements
    new = {}
    for one in statements:
        if column := re.match(r"ALTER TABLE (\w+) ADD COLUMN (\w+)", one):
            new.setdefault(column[1], []).append(column[2])
        else:
            db.execute("DROP INDEX " + re.match(r"CREATE UNIQUE INDEX (\w+)", one)[1])
    for table, columns in new.items():   # the table as it was before the change
        kept = ", ".join(row[1] for row in db.execute(f"PRAGMA table_xinfo({table})") if row[1] not in columns)
        db.executescript(f"PRAGMA foreign_keys = OFF; CREATE TABLE old AS SELECT {kept} FROM {table}; DROP TABLE {table}; ALTER TABLE old RENAME TO {table};")
    for one in statements:
        db.execute(one)
        assert flat(re.sub(r"^ALTER TABLE \w+ ADD COLUMN ", "", one)) in flat(schema)


def test_the_example_of_the_daily_summary(tmp_path):
    assert shutil.which("jq"), "the example needs jq"
    line = {"ts": "2026-12-31T00:05:00Z", "event": "metrics_summary", "buildType": "release", "appVersion": "3.0.0",
            "requests": {"total": {"all": 120, "criticalPath": 40}, "errors": {"criticalPathInternalError": 0},
                         "duration": {"reads": {"p95": 80}, "writes": {"p95": 90}}},
            "db": {"pool": {"waiting": 0}}, "jobs": {"state": {"sync": {"oldestAgeS": 3}, "backup": {"oldestAgeS": 7}}},
            "process": {"memory": {"rssMb": 95}}, "log": {"pipeline": {"drops": 0, "bytes": 2048}}}
    rows = [line, {**line, "buildType": "debug"}, {**line, "event": "request_summary"}]
    (tmp_path / "engine-1.jsonl").write_text("\n".join(map(json.dumps, rows)), encoding="utf-8")
    text = example("observability/dashboards/daily-summary.json", "sh")[0]
    done = subprocess.run(["bash", "-e", "-c", text], cwd=tmp_path, capture_output=True, text=True, check=True)
    assert done.stdout.strip().split("\t") == ["2026-12-31", "3.0.0", "120", "0", "40", "80", "90", "0", "7", "95", "0", "2048"]


def test_the_liquibase_example_is_the_command_of_the_pipeline():
    text = next(text for _, _, text in EXAMPLES if text.startswith("cd db && liquibase"))
    workflow = (ROOT / ".github/workflows/db-migrate.yml").read_text(encoding="utf-8")
    for word in re.findall(r"--\S+", text):
        assert word in workflow
    assert re.search(r'"\$LB" "\$\{ARGS\[@\]\}" update$', workflow, re.M)


def test_an_address_of_a_website_is_read_once_and_without_its_last_point():
    found = documents.addresses([("a.json", "See https://example.org/a, and (https://example.org/b)."), ("b.json", "`https://example.org/a`")])
    assert found == {"https://example.org/a": ["a.json", "b.json"], "https://example.org/b": ["a.json"]}


def test_the_daily_job_opens_the_addresses_and_no_pull_request_does():
    weekly = (ROOT / ".github/workflows/weekly.yml").read_text(encoding="utf-8")
    assert weekly.count("security.sh outside") == 1
    assert WORKFLOWS.count("security.sh outside") == 1
    assert re.search(r"  outside-links:.*\n    if: github.event_name != 'pull_request'\n", weekly)


@pytest.mark.parametrize(("old", "new", "code"), [
    ("LAST TERM OF ORDER BY", "RIGHT PART OF ORDER BY", 0), ('"sqlite": "', '"sqlite": "0', 0),
    ("USING INDEX ix_issuer_company_normalised_name", "USING INDEX ix_other", 1), ("USE TEMP B-TREE FOR ORDER BY", "", 1), ("heavy 10-year load", "small load", 1),
    ('"updatedOn": "20', '"updatedOn": "19', 0), ('"updatedOn": "', '"updated": "', 1), ("WHERE isin = :isin", "WHERE isin <> :isin", 1),
])
def test_only_the_words_of_another_sqlite_are_no_difference(tmp_path, old, new, code):
    words = (ROOT / "design/backend/data-access/query-index-map.json").read_text(encoding="utf-8")
    assert old in words
    (tmp_path / "map.json").write_text(words.replace(old, new), encoding="utf-8")
    done = subprocess.run([sys.executable, "-B", "tools/be-design/gen_query_index_map.py", "--check", str(tmp_path / "map.json")], cwd=ROOT, capture_output=True, text=True, check=False)
    assert done.returncode == code, done.stdout


@pytest.mark.parametrize(("old", "new", "code"), [("", "", 0), ("WHERE isin = :isin", "WHERE isin <> :isin", 1), ("heavy 10-year load", "small load", 1)])
def test_another_sqlite_on_a_later_day_is_no_difference_but_a_changed_query_is(tmp_path, old, new, code):
    words = (ROOT / "design/backend/data-access/query-index-map.json").read_text(encoding="utf-8")
    assert old in words
    (tmp_path / "map.json").write_text(words.replace(old, new) if old else words, encoding="utf-8")
    other = "import runpy, sqlite3, sys; sqlite3.sqlite_version = '0.0.0'; sys.argv = sys.argv[1:]; runpy.run_path(sys.argv[0], run_name='__main__')"
    done = subprocess.run([sys.executable, "-B", "-c", other, "tools/be-design/gen_query_index_map.py", "--check", str(tmp_path / "map.json")], cwd=ROOT, capture_output=True, text=True, check=False)
    assert (done.returncode, "stale (SQLite 0.0.0" in done.stdout) == (code, bool(code)), done.stdout + done.stderr
