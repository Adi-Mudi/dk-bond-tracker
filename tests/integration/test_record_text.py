"""A written record is JSON; its old text comes back without losing a character."""

import json
import subprocess
import sys
from pathlib import Path

import jsonschema
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/records"))
import record_text as rt  # noqa: E402

SCHEMA = json.loads((ROOT / rt.SCHEMA).read_text(encoding="utf-8"))
HEAD = {
    "$schema": rt.SCHEMA, "id": "a", "title": "A", "version": "1.0.0", "versionStage": "dev.1", "versionNote": "first-words-written", "status": "in use",
    "owner": "Developer", "updatedOn": "2026-12-30",
}
TEXTS = {
    "headings and text": "# One\n\nWords here\nand here.\n## Two\nNo empty line.\n",
    "table": "| a | b |\n|---|---|\n| 1 \\| 2 |  |\n| `x` | y |\n",
    "table with its own rule": "| a | b |\n|:--|--:|\n| 1 | 2 |\n",
    "lists": "- one\n  goes on\n  - deeper\n    1. first\n    2. second\n* star\n\n1. a\n2. b\n4. d\n",
    "code": "```python\n# no heading\n\n- no list\n```\n\n~~~\nx\n~~~\n",
    "open code": "```\nnever closed\n\n# x\n",
    "fields": "---\nstatus: accepted\ndate: 2026-12-17\n---\n\n# T\n",
    "quote and a line that fits nothing": "> said\n>\n> more\n\n   three spaces\n<!-- a note -->\n",
    "many empty lines and no end": "\n\n# T\n\n\n\nx",
}


@pytest.mark.parametrize("text", TEXTS.values(), ids=TEXTS)
def test_every_character_comes_back(text):
    record = {**HEAD, **rt.body_of(text, "document")}
    assert rt.text_of(json.loads(rt.dump(record))) == text
    jsonschema.validate(record, SCHEMA)


@pytest.mark.parametrize("end", ["\n", "\r\n"])
def test_a_table_file_comes_back(end):
    text = f'a,b{end}"x, y","he said ""no"""{end},2{end}'
    record = {**HEAD, **rt.body_of(text, "table")}
    assert rt.text_of(record) == text
    jsonschema.validate(record, SCHEMA)


def test_a_table_is_kept_as_rows_and_not_as_lines():
    block = rt.blocks_of("| a | b |\n|---|---|\n| 1 | 2 |")[0]
    assert block == {"columns": ["a", "b"], "rows": [["1", "2"]]}


def test_a_bar_in_a_cell_is_kept_without_the_backslash():
    text = "| a | b |\n|---|---|\n| `x \\|\\| 1` | 2 |"
    block = rt.blocks_of(text)[0]
    assert block["rows"] == [["`x || 1`", "2"]]
    assert "\n".join(rt.block_lines(block)) == text


def test_a_row_with_more_cells_than_columns_is_no_table():
    assert "rows" not in rt.blocks_of("| a | b |\n|---|---|\n| x || 1 | 2 |")[0]


def test_the_header_of_a_signed_record_is_guarded(tmp_path, monkeypatch):
    sys.path.insert(0, str(ROOT / "tools/versioning"))
    import check_locks

    monkeypatch.setattr(check_locks, "ROOT", tmp_path)
    path = tmp_path / "docs/a.json"
    path.parent.mkdir()
    good = {**HEAD, "owner": rt.OWNER, **rt.body_of("# A\n", "document")}
    path.write_text(rt.dump(good), encoding="utf-8")
    assert check_locks.header_gaps("docs/a.json") == []
    for field, wrong in {"status": "replaced", "owner": "nobody", "title": "B", "id": "b"}.items():
        path.write_text(rt.dump({**good, field: wrong}), encoding="utf-8")
        assert [field in gap for gap in check_locks.header_gaps("docs/a.json")] == [True]


def test_a_quoted_git_command_keeps_the_old_name():
    import convert

    assert convert.QUOTED.search("proof `git log --diff-filter=A ")
    assert not convert.QUOTED.search("proof `git log x.md` and see ")
    lock = (ROOT / "design/db/locks/03_select_pass1_lock.json").read_text(encoding="utf-8")
    assert '["`design/db/adr/README.md`"' in lock, "the list of decisions is signed too"


def test_saving_the_same_text_changes_nothing_and_new_text_raises_the_version(tmp_path, monkeypatch):
    monkeypatch.setattr(rt, "ROOT", tmp_path)
    path = tmp_path / "a.json"
    path.write_text(rt.dump({**HEAD, **rt.body_of("# A\n", "document")}), encoding="utf-8")
    monkeypatch.setattr(rt, "git", lambda *_: json.dumps(HEAD))
    assert not rt.save(path, "# A\n")
    assert rt.save(path, "# B\n", "second-words-written")
    assert rt.text(path) == "# B\n"
    assert rt.rv.joined(rt.load(path)) == "1.0.0-dev.2+second-words-written"
    assert rt.save(path, "# C\n")
    assert rt.rv.joined(rt.load(path)) == "1.0.0-dev.2+second-words-written", "once for each commit"


def test_a_checksum_signed_for_the_markdown_file_still_counts(tmp_path, monkeypatch):
    sys.path.insert(0, str(ROOT / "tools/versioning"))
    import check_locks

    monkeypatch.setattr(check_locks, "ROOT", tmp_path)
    old = tmp_path / "a.md"
    old.write_text("## 1. A\none\n\n## 2. B\ntwo\n", encoding="utf-8")
    whole, part = check_locks.checksum("a.md", None), check_locks.checksum("a.md", "## 1. A … ## 2. B")
    record = {**HEAD, **rt.body_of(old.read_text(encoding="utf-8"), "document")}
    old.unlink()
    new = tmp_path / "a.json"
    new.write_text(rt.dump(record), encoding="utf-8")
    signed = {"list": [{"path": "a.md", "sha256": whole}, {"path": "a.md", "from": "## 1. A", "to": "## 2. B", "sha256_of_text": part}]}
    assert [(path, check_locks.checksum(path, section) == want) for path, section, want in check_locks.entries(signed)] == [("a.json", True)] * 2
    new.write_text(new.read_text(encoding="utf-8").replace("two", "three"), encoding="utf-8")
    assert not any(check_locks.checksum(path, section) == want for path, section, want in check_locks.entries(signed))


def test_a_page_shows_words_and_never_runs_them():
    record = {**HEAD, **rt.body_of("# T <script>\n\n| a |\n|---|\n| **x** |\n", "document")}
    page = rt.page(record)
    assert "<script>" not in page
    assert "<strong>x</strong>" in page


def test_a_link_to_a_record_opens_its_page():
    assert rt.inline("[Fetch](how-to/fetch.json)") == '<a href="how-to/fetch.html">Fetch</a>'
    assert "href" not in rt.inline('[x](javascript:alert(1))')


def test_an_old_page_is_found(tmp_path, monkeypatch):
    monkeypatch.setattr(rt, "ROOT", tmp_path)
    (tmp_path / "docs/user").mkdir(parents=True)
    path = tmp_path / "docs/user/a.json"
    path.write_text(rt.dump({**HEAD, **rt.body_of("# A\n", "document")}), encoding="utf-8")
    assert rt.pages(True) == 1
    assert rt.pages(False) == 0
    assert rt.pages(True) == 0
    path.write_text(path.read_text(encoding="utf-8").replace('"heading": "A"', '"heading": "B"'), encoding="utf-8")
    assert rt.pages(True) == 1


def test_every_record_of_the_project_keeps_the_form():
    names = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "*.json"], cwd=ROOT, capture_output=True, text=True, check=True)
    check, seen = jsonschema.Draft202012Validator(SCHEMA), {}
    for name in names.stdout.splitlines():
        path = ROOT / name
        if name.startswith("legacy/") or not path.exists() or rt.SCHEMA not in path.read_text(encoding="utf-8")[:300]:
            continue
        record = rt.load(path)
        if not rt.is_record(record):
            continue
        assert not [e.message[:200] for e in check.iter_errors(record)], name
        assert path.read_text(encoding="utf-8") == rt.dump(record), f"{name}: run record_text.py format {name}"
        assert seen.setdefault(record["id"], name) == name, f"{name} and {seen[record['id']]} have the same id"
        for table in [record] if "rows" in record else [one for one in record["blocks"] if "rows" in one]:
            assert rt.same_width(table), f"{name}: a row has not one cell for each column"
    assert seen


def test_a_plain_report_stays_plain(tmp_path, monkeypatch):
    monkeypatch.setattr(rt, "ROOT", tmp_path)
    path = tmp_path / "a.json"
    path.write_text(rt.dump({**HEAD, **rt.body_of("# | id | verdict |\nwords\n", "plain")}), encoding="utf-8")
    assert rt.save(path, "# | id | verdict |\nother words\n")
    assert rt.load(path)["blocks"] == [{"lines": ["# | id | verdict |", "other words"]}]


def test_a_page_keeps_the_numbers_of_the_steps():
    page = rt.page({**HEAD, **rt.body_of("1. a\n\nwords\n\n2. b\n", "document")})
    assert "<li value=2>b</li>" in page


@pytest.mark.parametrize("end", [".csv", ".md"])
def test_an_older_commit_may_hold_the_old_file(monkeypatch, end):
    monkeypatch.setattr(rt, "git", lambda _, name: "ID,Status\n" if name == f"HEAD:docs/a{end}" else None)
    assert rt.text_at("HEAD", "docs/a.json") == "ID,Status\n"
    with pytest.raises(FileNotFoundError):
        rt.text_at("HEAD", "docs/b.json")


def test_a_file_that_moved_is_found_by_its_old_name(tmp_path):
    (tmp_path / "map.json").write_text("{}", encoding="utf-8")
    (tmp_path / "notes.json").write_text("{}", encoding="utf-8")
    assert rt.now("map.yaml", tmp_path) == "map.json"
    assert rt.now("notes.md", tmp_path) == "notes.md", "an ordinary JSON file is not the old text"
