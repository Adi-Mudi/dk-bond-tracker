import sqlite3
import threading

from backend.src.features.watchlist import repository
from stored import ISIN, d, rated, whole_bond
from watchlist_help import OF_A_BOND, isin_of

GOOD = rated("AA", "care", d(1))
LOWERED = whole_bond("nse", rated("AA", "care", d(1, 1)), rated("A", "care", d(1, 11)))


def test_FEAT036_AC1_TC1_the_last_entry_takes_everything_about_the_bond_with_it(engine):
    bond = engine.saved(LOWERED, broker="Private Broker", sourceNote="secret")
    assert engine.rows("SELECT count(*) FROM alert") == [(1,)]
    assert engine.remove(bond["id"]).status_code == 204
    assert {name: len(rows) for name, rows in engine.everything().items()} == dict.fromkeys(OF_A_BOND, 0)
    files = [file.read_bytes() for file in engine.folder.glob("bonds.db*")]
    assert not [word for word in (b"Private Broker", b"secret", ISIN.encode()) for file in files if word in file]


def test_FEAT036_AC2_TC2_with_another_entry_left_the_facts_and_alerts_stay(engine):
    bond = engine.saved(LOWERED, broker="Grip")
    other = engine.saved(broker="Zerodha")
    facts = engine.phone.content("bond_instrument", "instrument_rating", "alert", "source_snapshot")
    assert engine.remove(bond["id"]).status_code == 204
    assert engine.phone.content(*facts) == facts
    assert [one["id"] for one in engine.bonds().json["items"]] == [other["id"]]
    assert engine.alerts().json["items"][0]["bondId"] == other["id"]


def test_FEAT036_AC1_TC3_a_second_remove_is_404_and_other_bonds_stay(engine):
    bond, other = engine.saved(), engine.saved(isin=isin_of("1A1A"))
    assert [engine.remove(bond["id"]).status_code for _ in range(2)] == [204, 404]
    assert engine.remove("' OR 1=1").status_code == 404
    assert engine.bonds().json["items"] == [other]


def test_FEAT036_AC3_TC4_a_bought_bond_is_not_removed(engine):
    bond = engine.saved(whole_bond("nsdl", GOOD))
    engine.buy(bond["id"])
    before = engine.everything()
    answer = engine.remove(bond["id"])
    assert (answer.status_code, answer.json["refusal"]["reason"]) == (409, "inPortfolio")
    assert engine.everything() == before


def test_FEAT036_XC1_TC5_a_stop_in_the_middle_keeps_the_whole_entry(engine, monkeypatch):
    bond = engine.saved(whole_bond("nsdl", GOOD))
    before = engine.everything()

    def stop(*_):
        raise OSError("stopped")

    monkeypatch.setattr("backend.src.features.sync.saved.forget", stop)
    assert engine.remove(bond["id"]).status_code == 500
    assert engine.everything() == before


def test_FEAT036_XC2_TC6_two_removes_at_once_end_cleanly(engine):
    bond = engine.saved(whole_bond("nsdl", GOOD))
    found = []
    both = [threading.Thread(target=lambda: found.append(engine.remove(bond["id"]).status_code)) for _ in range(3)]
    for one in both:
        one.start()
    for one in both:
        one.join(20)
    assert sorted(found) == [204, 404, 404]


def test_FEAT036_AC1_TC7_the_bond_can_be_saved_again_as_new(engine):
    bond = engine.saved(whole_bond("nsdl", GOOD))
    engine.remove(bond["id"])
    again = engine.saved(whole_bond("nsdl", GOOD))
    assert again["id"] != bond["id"]
    with engine.phone.database.read() as conn:
        assert len(repository.watched(conn)) == 1


def test_FEAT036_AC1_TC8_a_busy_file_after_the_remove_is_no_failure(engine, monkeypatch):
    bond = engine.saved(whole_bond("nsdl", GOOD))

    def busy(_):
        raise sqlite3.OperationalError("database is locked")

    monkeypatch.setattr("backend.src.shared.db.Database.empty_log", busy)
    assert engine.remove(bond["id"]).status_code == 204
    assert engine.bonds().json["items"] == []
