"""The saved answers of the journey tests, asked without a phone: a wrong one is found here in seconds."""

import json
import sqlite3
import uuid

import httpx
import pytest
from backend.src.app import build
from backend.src.shared import logging as log
from backend.src.shared.config import Settings
from backend.src.shared.db import Database
from journey_engine import BONDS, ORDERS, TEMPLATE, SavedWebsites, closing, orders_of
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
    app = build(Settings.from_env({"DKBT_DATA_DIR": str(tmp_path)}), CHANGELOG, httpx.MockTransport(websites))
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
