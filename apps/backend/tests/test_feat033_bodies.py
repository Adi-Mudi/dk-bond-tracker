"""What no app would send to moveBond and linkGoal: it is refused, or is only a text, and nothing else is stored (FEAT-033)."""

import json

import pytest
from backend.src.shared.http import MAX_BODY
from move_help import form, move, moving, stored
from portfolio_engine import GOAL
from test_feat088_engine import ATTACKS, NO_JSON

WRITES = {"moveBond": ("finance", "move", form()), "linkGoal": ("cement", "goal", {"goalId": GOAL})}
OF_THE_ENGINE = ("bondId", "version", "goalStatus", "investedMinor")


@pytest.fixture
def engine(tmp_path, monkeypatch):
    with moving(tmp_path, monkeypatch) as one:
        yield one


def write(engine, operation, raw, query=None, **headers):
    name, place, _ = WRITES[operation]
    return engine.ask(operation, "POST", f"/bonds/{engine.bond[name]}/{place}", raw=raw, query=query, headers=headers)


@pytest.mark.parametrize("operation", WRITES)
def test_FEAT033_TC51_a_body_that_cannot_be_read_is_refused_and_changes_nothing(engine, operation):
    before = stored(engine)
    for kind, raw in NO_JSON.items():
        more = {"Content-Encoding": "gzip"} if kind == "packed" else {}
        answer = write(engine, operation, raw, **more)
        assert (answer.status_code, answer.json["code"]) == (400, "validationError"), kind
    assert stored(engine) == before


@pytest.mark.parametrize("operation", WRITES)
def test_FEAT033_TC51_a_body_of_64_KiB_is_read_and_one_byte_more_is_not(engine, operation):
    full, before = json.dumps(WRITES[operation][2]).encode().ljust(MAX_BODY), stored(engine)
    assert write(engine, operation, full + b" ").status_code == 413
    assert stored(engine) == before
    assert write(engine, operation, full).status_code == 200


@pytest.mark.parametrize("operation", WRITES)
def test_FEAT033_TC51_a_field_that_the_contract_does_not_know_is_refused(engine, operation):
    before, body = stored(engine), WRITES[operation][2]
    for field in OF_THE_ENGINE:
        answer = write(engine, operation, json.dumps(body | {field: "1"}).encode())
        assert (answer.status_code, answer.json["code"]) == (400, "validationError"), field
        assert answer.json["errors"][0]["message"].endswith("additionalProperties"), field
    assert write(engine, operation, json.dumps(body).encode(), query={"bondId": "1"}).status_code == 400
    assert stored(engine) == before


@pytest.mark.parametrize("text", ATTACKS)
def test_FEAT033_TC44_an_attack_text_is_only_a_text(engine, text):
    tables, before = engine.rows("SELECT name FROM sqlite_master ORDER BY name"), stored(engine)
    assert move(engine, "finance", goalId=text).status_code in (400, 404)
    assert stored(engine) == before
    answer = move(engine, "finance", brokerRef=text)
    assert answer.status_code == 200, answer.json
    sql = "SELECT broker_ref FROM holding WHERE bond_position_id = ?"
    assert engine.rows(sql, engine.bond["finance"]) == [(text,)]
    assert engine.rows("SELECT name FROM sqlite_master ORDER BY name") == tables
