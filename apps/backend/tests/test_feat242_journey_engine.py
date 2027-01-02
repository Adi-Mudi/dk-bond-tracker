"""The saved answers of the journey tests, asked without a phone: a wrong one is found here in seconds."""

import json
import sqlite3
import time
import uuid
from contextlib import closing as closed
from types import SimpleNamespace

import pytest
import update_data
import web_double
from backend.src.app import build
from backend.src.features.sync import service as sync
from backend.src.shared import logging as log
from backend.src.shared.config import Settings
from backend.src.shared.db import Database
from journey_engine import BONDS, NSE_FILES, ORDERS, TEMPLATE, TWO_WORDS, SavedWebsites, closing, orders_of
from sources import SAMPLES
from stored import CHANGELOG

FINE, RISKY = "INE000X07011", "INE000Y07019"


class Closed(BaseException):
    """Stands for the end of the app."""


def close():
    raise Closed


@pytest.fixture
def phone(tmp_path):
    template = json.loads((SAMPLES / "bondcentral/half_yearly__security.json").read_text(encoding="utf-8"))
    assert TEMPLATE.endswith(".json")
    websites = SavedWebsites(template, orders_of(tmp_path))
    log.start(tmp_path, "INFO")
    app = build(Settings.from_env({"DKBT_DATA_DIR": str(tmp_path)}), CHANGELOG, web_double.MockTransport(websites))
    nonce = (tmp_path / "run/nonce").read_text()

    def ask(method, path, body=None, **orders):
        (tmp_path / ORDERS).write_text(json.dumps(orders))
        headers = {"X-DKBT-Nonce": nonce, "Idempotency-Key": str(uuid.uuid4())}
        return app.test_client().open(path, method=method, json=body, headers=headers)

    yield ask
    log.stop()


def look_up(phone, isin, **orders):
    return phone("GET", f"/watch/lookup?isin={isin}", **orders)


def save(phone, isin, **orders):
    body = {"isin": isin, "watchState": "watching", "expectedYieldPercent": 9.65}
    return phone("POST", "/bonds", body, **orders)


@pytest.mark.parametrize("isin", BONDS)
def test_FEAT242_XC22_TC99_every_bond_of_the_journeys_has_all_facts(phone, isin):
    answer = look_up(phone, isin)
    assert answer.status_code == 200
    facts = answer.get_json()
    assert (facts["company"], facts["rating"], facts["agency"]) == (*BONDS[isin], "care")
    empty = [name for name in ("couponPercent", "faceValue", "payoutCycle", "issuerType") if facts[name] is None]
    empty += [name for name in ("listingStatus", "maturityDate", "creditDay", "secured") if facts[name] is None]
    assert empty == []


def test_FEAT242_XC22_TC99_the_other_answers_of_the_websites(phone):
    assert look_up(phone, "INE000V07015").get_json()["state"] == "notFound"
    for line in ("offline", "down"):
        answer = look_up(phone, FINE, line=line)
        assert (answer.status_code, answer.get_json()["code"]) == (502, "fetchFailed")


@pytest.mark.parametrize(("orders", "status"), [({}, 404), ({"nse": "silent"}, 503)])
def test_FEAT242_XC22_TC99_only_the_files_of_NSE_can_be_silent(orders, status):
    websites = SavedWebsites({"data": [{"data": {"ratings": [{}]}}]}, lambda: orders)

    def ask(host):
        return websites(SimpleNamespace(url=SimpleNamespace(host=host, params={"isin": FINE}))).status

    assert (ask(NSE_FILES), ask("api.bondcentral.in")) == (status, 200)


def test_FEAT242_XC22_TC99_a_late_website_of_the_journeys_holds_the_answer_for_its_wait_only(phone, monkeypatch):
    monkeypatch.setattr(sync, "LAST_WEBSITE_S", 0.5)
    began = time.monotonic()
    answer = look_up(phone, FINE, late={"api.bseindia.com": 6})
    assert (answer.status_code, answer.get_json()["company"]) == (200, BONDS[FINE][0])
    assert 0.5 <= time.monotonic() - began < 5


def test_FEAT242_XC22_TC99_the_journey_bond_with_two_words_keeps_the_first(phone):
    words = [look_up(phone, TWO_WORDS, **orders).get_json() for orders in ({}, {"silent": ["api.bondcentral.in"]})]
    assert [one["issuerType"] for one in words] == ["corporate_bond"] * 2
    assert words[1]["company"] == BONDS[TWO_WORDS][0]


def test_FEAT242_XC22_TC99_the_later_website_really_says_another_word(phone):
    """Without this the journey would be green although nothing could jump."""
    assert look_up(phone, TWO_WORDS, silent=["api.bondcentral.in"]).get_json()["issuerType"] == "ncd"


def test_FEAT242_XC22_TC99_the_journeys_end_without_an_answer_after_a_while(phone):
    began = time.monotonic()
    answer = look_up(phone, FINE, line="down", late={"all": 1})
    assert (answer.status_code, answer.get_json()["code"]) == (502, "fetchFailed")
    assert time.monotonic() - began >= 1


def test_FEAT242_XC22_TC99_a_lowered_rating_is_seen(phone):
    look_up(phone, FINE)
    assert save(phone, FINE).status_code == 201
    assert look_up(phone, FINE, lowered=[FINE]).get_json()["rating"] == "A"
    [alert] = phone("GET", "/alerts").get_json()["items"]
    assert alert["title"] == "Danger: CARE lowered it"


def test_FEAT242_XC22_TC99_a_riskier_bond_asks_first(phone):
    look_up(phone, RISKY)
    refused = save(phone, RISKY)
    assert (refused.status_code, refused.get_json()["refusal"]["reason"]) == (409, "riskNotConfirmed")


def test_FEAT242_XC22_TC99_closed_during_save_stores_nothing(phone, tmp_path, monkeypatch):
    look_up(phone, FINE)
    monkeypatch.setattr(Database, "write", closing(Database.write, orders_of(tmp_path), close))
    with pytest.raises(Closed):
        save(phone, FINE, closeInSave=True)
    with sqlite3.connect(tmp_path / "bonds.db") as conn:
        assert conn.execute("SELECT count(*) FROM watchlist_entry").fetchone() == (0,)
    assert save(phone, FINE).status_code == 201


def write(file, *orders):
    with closed(sqlite3.connect(file)) as conn, conn:
        for order in orders:
            conn.execute(order)


@pytest.fixture
def updated(phone, tmp_path):
    """The database with the bonds of the update test, its safety copy, and the same database one version later."""

    def ask(method, path, body=None):
        lowered = [FINE] if update_data.LOWERED in seen else []
        answer = phone(method, path, body, lowered=lowered)
        assert answer.status_code < 400, answer.get_json()
        return answer.get_json()

    seen = []
    update_data.fill(ask)
    seen.append(update_data.LOWERED)
    update_data.lower(ask)
    files = [tmp_path / f"{name}.db" for name in ("before", "after", "copy")]
    with closed(sqlite3.connect(tmp_path / "bonds.db")) as conn, conn:
        now = update_data.version(conn)
        for file in files:
            with closed(sqlite3.connect(file)) as other:
                conn.backup(other)
    write(files[1], f"PRAGMA user_version = {now + 1}", "ALTER TABLE bond_instrument ADD COLUMN later INTEGER")
    return files


def test_FEAT242_XC23_TC102_an_update_that_only_adds_a_column_loses_nothing(updated):
    assert update_data.compare(*updated) == []


@pytest.mark.parametrize(
    ("place", "fault", "said"),
    [
        (1, "UPDATE bond_position SET broker_name = 'Other' WHERE broker_name = 'Grip'", "1 of 3 rows"),
        (1, "UPDATE bond_position SET own_values = NULL WHERE own_values IS NOT NULL", "1 of 3 rows"),
        (1, "DROP TABLE alert", "alert: no longer there"),
        (1, "PRAGMA user_version = 1", "stayed at version"),
        (2, "UPDATE bond_position SET broker_name = 'Other' WHERE broker_name = 'Grip'", "safety copy, bond_position"),
    ],
)
def test_FEAT242_XC23_TC102_a_planted_fault_of_an_update_is_found(updated, place, fault, said):
    write(updated[place], fault)
    assert any(said in one for one in update_data.compare(*updated))


def test_FEAT242_XC23_TC102_an_empty_older_app_proves_nothing(phone, tmp_path):
    found = update_data.compare(*[tmp_path / "bonds.db"] * 3)
    empty = [one for one in found if one.endswith("nothing in it before the update")]
    assert len(empty) == len(update_data.OF_THE_OWNER)
