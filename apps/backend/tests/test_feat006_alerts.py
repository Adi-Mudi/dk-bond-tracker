import sqlite3

import pytest
from stored import CODES, d, rated, whole_bond
from watchlist_help import isin_of

BEFORE = rated("AA", "care", d(1, 1))
AFTER = rated("AA-", "care", d(1, 11))


def lower(engine, *ratings):
    engine.phone.now += engine.phone.step
    return engine.fetch(whole_bond("nse", *ratings))


def feed(engine, **query):
    return engine.alerts(**query).json["items"]


def dismiss(engine, alert):
    return engine.ask("dismissAlert", "POST", f"/alerts/{alert}")


def test_FEAT006_AC1_TC1_a_lowering_found_later_raises_one_alert(engine):
    bond = engine.saved(whole_bond("nse", BEFORE))
    assert feed(engine) == []
    lower(engine, BEFORE, AFTER)
    [alert] = feed(engine)
    assert (alert["title"], alert["severity"], alert["action"], alert["direction"], alert["bondId"]) == (
        "Danger: CARE lowered it",
        "Danger",
        "dismiss",
        "downgrade",
        bond["id"],
    )
    assert alert["ratingChange"] == {
        "isin": bond["isin"],
        "company": "Example Finance Limited",
        "agency": "care",
        "agencyName": None,
        "signal": "lowered",
        "from": "AA",
        "to": "AA-",
        "on": "2026-11-01",
    }
    lower(engine, BEFORE, AFTER)
    assert [one["id"] for one in feed(engine)] == [alert["id"]]
    assert engine.bonds().json["items"][0]["dangerReason"] == "ratingLowered"


def test_FEAT006_AC1_TC2_a_lowering_found_before_the_save_alerts_at_the_save_only(engine):
    lower(engine, BEFORE, AFTER)
    assert feed(engine) == []
    engine.saved()
    assert len(feed(engine)) == 1


def test_FEAT007_AC1_TC1_a_dismissed_alert_stays_away_but_the_bond_stays_dangerous(engine):
    engine.saved(whole_bond("nse", BEFORE, AFTER))
    [alert] = feed(engine)
    assert [dismiss(engine, alert["id"]).status_code for _ in range(2)] == [204, 204]
    lower(engine, BEFORE, AFTER)
    body = engine.alerts().json
    assert (body["items"], body["counts"]["all"]) == ([], 0)
    assert engine.bonds().json["items"][0]["status"] == "Danger"
    assert dismiss(engine, "0" * 26).status_code == 404


def test_FEAT007_AC2_TC2_a_new_lowering_after_a_dismissed_one_alerts_again(engine):
    engine.saved(whole_bond("nse", BEFORE, AFTER))
    [first] = feed(engine)
    dismiss(engine, first["id"])
    lower(engine, BEFORE, AFTER, rated("A", "care", d(10)))
    [second] = feed(engine)
    assert (second["id"] != first["id"], second["ratingChange"]["from"], second["ratingChange"]["to"]) == (
        True,
        "AA-",
        "A",
    )
    assert engine.rows("SELECT count(*), count(ended_at) FROM alert") == [(2, 1)]


def test_FEAT006_AC2_TC3_a_raised_rating_ends_the_alert(engine):
    engine.saved(whole_bond("nse", BEFORE, AFTER))
    assert len(feed(engine)) == 1
    lower(engine, BEFORE, AFTER, rated("AA+", "care", d(10)))
    assert feed(engine) == []


def test_FEAT006_AC1_TC4_two_agencies_give_two_alerts_and_two_brokers_one(engine):
    fitch = [rated("AA", "crisil", d(1, 1)), rated("A+", "crisil", d(2, 11))]
    engine.saved(whole_bond("nse", BEFORE, AFTER, *fitch), broker="Grip")
    engine.saved(broker="Zerodha")
    assert sorted(one["title"] for one in feed(engine)) == ["Danger: CARE lowered it", "Danger: CRISIL lowered it"]


def test_FEAT006_AC1_TC5_two_websites_with_near_days_mean_one_lowering(engine):
    engine.saved(whole_bond("nse", BEFORE, AFTER))
    engine.phone.now += engine.phone.step
    engine.fetch(whole_bond("nse", BEFORE, AFTER), whole_bond("nsdl", rated("AA-", "care", d(3, 11))))
    assert engine.rows("SELECT count(*) FROM alert") == [(1,)]


def test_FEAT006_AC3_TC6_pages_and_filters_of_the_feed(engine):
    for code in ("1A1A", "2B2B", "3C3C"):
        isin = isin_of(code)
        engine.phone.now += engine.phone.step
        engine.saved(whole_bond("nse", BEFORE, AFTER, isin=isin, company=f"{code} Limited"), isin=isin)
    first = engine.alerts(limit=2).json
    second = engine.alerts(limit=2, cursor=first["nextCursor"]).json
    names = [one["ratingChange"]["company"] for one in first["items"] + second["items"]]
    assert (names, second["nextCursor"]) == (["3C3C Limited", "2B2B Limited", "1A1A Limited"], None)
    assert first["counts"] == {"all": 3, "danger": 3, "mismatch": 0, "payouts": 0}
    assert engine.alerts(severity="Reminder").json["items"] == []
    assert engine.alerts(cursor="x").status_code == 400


@pytest.mark.parametrize("dismissed", [True, False])
def test_FEAT006_AC2_TC7_the_same_step_down_a_second_time_is_a_new_lowering(engine, dismissed):
    engine.saved(whole_bond("nse", BEFORE, AFTER))
    if dismissed:
        dismiss(engine, feed(engine)[0]["id"])
    up = rated("AA", "care", d(5))
    lower(engine, BEFORE, AFTER, up)
    assert feed(engine) == []
    lower(engine, BEFORE, AFTER, up, rated("AA-", "care", d(15)))
    [alert] = feed(engine)
    assert alert["ratingChange"]["on"] == "2026-12-15"
    assert len(CODES) > 5


@pytest.mark.parametrize(("later", "day"), [("nse", None), ("bse", "2026-11-01")])
def test_FEAT006_AC1_TC8_a_lowering_without_a_day_stays_one_alert_when_a_day_is_named(engine, later, day):
    engine.saved(whole_bond("nse", BEFORE))
    lower(engine, rated("AA-", "care"))
    [alert] = feed(engine)
    assert alert["ratingChange"]["on"] is None
    engine.phone.now += engine.phone.step
    engine.fetch(whole_bond(later, BEFORE, AFTER))
    [again] = feed(engine)
    assert (again["id"], again["ratingChange"]["on"]) == (alert["id"], day)


@pytest.mark.parametrize(
    ("column", "value"),
    [
        ("rating_agency", "moodys"),
        ("agency_name", "brickwork"),
        ("old_grade", ""),
        ("new_grade", None),
        ("changed_on", "2026-13-01"),
        ("changed_on", "yesterday"),
        ("ended_at", 0),
    ],
)
def test_FEAT006_AC1_TC9_the_database_refuses_a_broken_rating_change(engine, column, value):
    engine.saved(whole_bond("nse", BEFORE, AFTER))
    with pytest.raises(sqlite3.IntegrityError, match=column):
        engine.phone.run(f"UPDATE alert SET {column} = ?", value)  # noqa: S608 - a name of this list


def test_FEAT006_AC3_TC10_an_alert_of_the_old_app_shows_without_a_rating_change(engine):
    at = engine.now_ms()
    engine.phone.run(
        "INSERT INTO alert (id, alert_type, severity, title, message, raised_at) VALUES (?, 'fetchFailed', 'Reminder', ?, ?, ?)",
        "F" * 26,
        "Old title",
        "Old words",
        at,
    )
    [alert] = feed(engine)
    assert (alert["title"], alert["ratingChange"], alert["bondId"], alert["action"]) == (
        "Old title",
        None,
        None,
        "open",
    )


def test_FEAT006_AC2_TC11_a_bought_bond_alerts_and_a_finished_one_does_not(engine):
    bond = engine.saved(whole_bond("nse", BEFORE))["id"]
    engine.buy(bond)
    lower(engine, BEFORE, AFTER)
    assert [one["bondId"] for one in feed(engine)] == [bond]
    engine.finish(bond)
    lower(engine, BEFORE, AFTER, rated("BB", "care", d(15)))
    assert engine.rows("SELECT count(*) FROM alert") == [(1,)]
