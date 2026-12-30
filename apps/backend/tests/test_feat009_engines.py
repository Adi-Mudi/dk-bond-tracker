import json
import shutil

import pytest
from backend.src.features.sync.gateways import FOLDER, load_engines
from backend.src.features.sync.gateways.client import APPROVED_HOSTS
from backend.src.features.sync.gateways.config import load
from backend.src.features.sync.rules import SourceFacts, SourceFailed
from sources import SAMPLES, engine, problems

NAMES = sorted(file.parent.name for file in FOLDER.glob("*/source.json"))


@pytest.fixture
def folders(tmp_path):
    for name in NAMES:
        shutil.copytree(FOLDER / name, tmp_path / name, ignore=shutil.ignore_patterns("__pycache__"))
    return tmp_path


def rewrite(folder, change):
    file = folder / "source.json"
    row = json.loads(file.read_text(encoding="utf-8"))
    change(row)
    file.write_text(json.dumps(row), encoding="utf-8")


def test_FEAT009_every_engine_folder_loads():
    found = load_engines()
    assert found.broken == {}
    assert sorted(found.ready) == NAMES


@pytest.mark.parametrize("name", NAMES)
def test_FEAT009_every_engine_is_complete(name):
    config = load(FOLDER / name)
    assert config.code.lower() == name
    assert {"source.json", "fetch.py", "read.py", "README.md"} <= {file.name for file in (FOLDER / name).iterdir()}
    assert any((SAMPLES / name).iterdir())
    assert {page.base_url.removeprefix("https://") for page in config.pages.values()} <= APPROVED_HOSTS
    assert config.check["expect"]


@pytest.mark.parametrize("name", NAMES)
def test_FEAT009_no_engine_holds_a_link_or_uses_another_engine(name):
    for file in (FOLDER / name).glob("*.py"):
        code = file.read_text(encoding="utf-8")
        assert "http" not in code.replace("httpx", "")
        assert not [other for other in NAMES if other != name and f"gateways.{other}" in code]


@pytest.mark.parametrize("name", NAMES)
@pytest.mark.parametrize("fault", ["broken json", "http link", "no pages", "switched off", "no file"])
def test_FEAT009_a_fault_in_one_engine_leaves_the_others_working(folders, name, fault):
    folder = folders / name
    if fault == "broken json":
        (folder / "source.json").write_text("{", encoding="utf-8")
    elif fault == "no file":
        shutil.rmtree(folder)
    elif fault == "http link":
        rewrite(folder, lambda row: row.update(base_url="http://example.org"))
    elif fault == "no pages":
        rewrite(folder, lambda row: row.pop("pages"))
    else:
        rewrite(folder, lambda row: row.update(enabled=False))
    found = load_engines(folders)
    assert sorted(found.ready) == [other for other in NAMES if other != name]
    assert (name in found.broken) == (fault not in ("switched off", "no file"))


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("requests_per_minute", 0),
        ("requests_per_minute", True),
        ("parallel", 0),
        ("parallel", 5),
        ("waits_s", {"connect": 0, "retry": 2, "unknown": 60, "blocked": 86400}),
        ("waits_s", {"connect": 5, "retry": 2, "unknown": 60, "blocked": 30}),
        ("cut_pause_minutes", -1),
        ("cut_pause_minutes", 61),
        ("enabled", "yes"),
        ("code", ""),
        ("priority", "1"),
    ],
)
def test_FEAT009_a_wrong_value_in_a_configuration_file_is_named(folders, key, value):
    folder = folders / NAMES[0]
    rewrite(folder, lambda row: row.update({key: value}))
    with pytest.raises(SourceFailed) as failed:
        load(folder)
    assert (failed.value.kind, failed.value.field) == ("config_error", key)


@pytest.mark.parametrize("name", NAMES)
def test_FEAT009_XC15_TC146_the_website_test_fails_when_one_fact_is_missing(name):
    check = engine(name).config.check
    lists = ("ratings", "news", "interest_on")
    full = {key: ("one",) if key in lists else "one" for key in check["gives"]} | check["expect"]
    assert engine(name).config.role == "facts" or {"ratings", "news"} & set(check["gives"])
    assert problems(check, SourceFacts(**{"source": name, **full})) == []
    assert problems(check, None)
    for key in full:
        lost = {**full, key: () if key in lists else None}
        assert len(problems(check, SourceFacts(**{"source": name, **lost}))) == 1


def test_FEAT009_a_missing_field_name_is_a_configuration_error():
    with pytest.raises(SourceFailed) as failed:
        engine(NAMES[0]).config.field("no_such_field")
    assert (failed.value.kind, failed.value.field) == ("config_error", "fields.no_such_field")
