import datetime as dt
import json
import threading
from contextlib import closing
from decimal import Decimal

import pytest
from backend.src.features.sync import repository, storing
from backend.src.features.sync.rules import SourceFailed
from backend.src.shared.errors import RateLimited, UpstreamFailed
from stored import BOND_A, CARE, CRISIL, ISIN, MERGED, OWNER, READY, Phone, bond_a, d, rated, says, without_clock

ISIN_OF_B, ISIN_2 = "INE000Y01232", "INE111X01230"


@pytest.fixture
def phone(tmp_path, monkeypatch):
    return Phone(tmp_path, monkeypatch)


def one(phone, column, table="bond_instrument"):
    return phone.rows(f"SELECT {column} FROM {table}")[0][0]  # noqa: S608 - fixed names


def last_run(phone):
    return phone.rows(
        "SELECT trigger_code, run_outcome, sources_ok, sources_failed, error_code FROM fetch_run ORDER BY started_at"
    )[-1]


def buy(phone, isin=ISIN, bought="2026-12-10", own=None):
    bond = phone.rows("SELECT id FROM bond_instrument WHERE isin = ?", isin)[0][0]
    entry = f"{isin}{'P' * 14}"
    phone.run(
        "INSERT INTO bond_position (id, bond_instrument_id, broker_name, saved_at, own_values) VALUES (?, ?, 'Grip', 1, ?)",
        entry,
        bond,
        own,
    )
    phone.run("INSERT INTO watchlist_entry (bond_position_id) VALUES (?)", entry)
    phone.run(
        "INSERT INTO holding (bond_position_id, purchase_on, quantity, invested_minor) VALUES (?, ?, 1, 100)",
        entry,
        bought,
    )
    return entry


def test_FEAT237_AC1_TC1_the_first_fetch_stores_the_bond_its_websites_and_the_run(phone, monkeypatch):
    monkeypatch.setattr("backend.src.features.sync.service.PATIENCE_S", 1.0)
    late = threading.Event()
    answers = {name: bond_a(name) for name in READY} | {"rbi": None, "sebi": lambda: late.wait(10) and None}
    try:
        found = phone.service(answers, roles="facts").look_up(ISIN)
    finally:
        late.set()
    assert phone.rows(
        "SELECT isin, coupon_percent, face_value_minor, payout_cycle, maturity_on FROM bond_instrument"
    ) == [(ISIN, 95_000, 10_000_000, "monthly", "2032-01-19")]
    sources = json.loads(one(phone, "field_sources"))
    assert sources == dict.fromkeys(
        ("company_name", "coupon_percent", "face_value_minor", "payout_cycle", "maturity_on"), "indiabondinfo"
    )
    assert last_run(phone) == ("isinEntry", "partial", 15, 1, None)
    outcomes = phone.rows("SELECT fetch_outcome, count(*) FROM source_snapshot GROUP BY 1 ORDER BY 1")
    assert outcomes == [("notFound", 1), ("ok", 15), ("timeout", 1)]
    assert phone.rows("SELECT * FROM instrument_change") == []
    assert (found.facts.company, found.stale) == ("Example Finance Limited", False)


def test_FEAT237_AC1_TC2_a_perpetual_bond_has_the_mark_and_no_date(phone):
    found = phone.fetch(says("bondcentral", company="Example", no_end_date=True, maturity_on=d(28, 2, 2099)))
    assert phone.rows("SELECT has_no_end_date, maturity_on FROM bond_instrument") == [(1, None)]
    assert phone.rows("SELECT has_no_end_date, maturity_on FROM source_snapshot WHERE fetch_outcome = 'ok'") == [
        (1, None)
    ]
    assert (found.facts.no_end_date, found.facts.maturity_on, found.next_interest) == (True, None, None)


def test_FEAT237_AC1_TC2_from_a_date_to_no_end_date_is_one_history_row(phone):
    phone.fetch(bond_a())
    phone.fetch(bond_a(maturity_on=None, no_end_date=True))
    assert [row[1:3] for row in phone.history("maturity_on")] == [("2032-01-19", "noEndDate")]
    assert phone.history("has_no_end_date") == []


def test_FEAT237_AC1_TC3_facts_of_another_isin_are_not_stored(phone):
    phone.fetch(bond_a("nsdl"), bond_a("bse", isin="INE999X99999", series="Wrong"))
    assert one(phone, "series") is None
    assert phone.rows(
        "SELECT x.fetch_outcome FROM source_snapshot x JOIN data_source s ON s.id = x.data_source_id WHERE s.source_code = 'bse'"
    ) == [("error",)]


def test_FEAT237_AC2_TC4_a_changed_fact_has_one_history_row(phone):
    phone.fetch(bond_a("nsdl"))
    for _ in range(2):
        found = phone.fetch(bond_a("bondcentral", coupon_percent=Decimal("9.60")))
        assert found.facts.coupon_percent == Decimal("9.60")
    assert [(row[1], row[2], row[3]) for row in phone.history("coupon_percent")] == [("95000", "96000", "bondcentral")]
    assert json.loads(one(phone, "field_sources"))["coupon_percent"] == "bondcentral"
    assert phone.rows("SELECT count(*) FROM instrument_change") == [(1,)]


@pytest.mark.parametrize(
    "same",
    [{"company": "Example Finance Ltd"}, {"coupon_percent": Decimal("9.50004")}],
    ids=["TC5 name", "TC6 rounding"],
)
def test_FEAT237_AC2_TC5_TC6_another_writing_is_no_change(phone, same):
    phone.fetch(bond_a())
    phone.fetch(bond_a(**same))
    assert phone.rows("SELECT count(*) FROM instrument_change") == [(0,)]
    assert one(phone, "company_name", "issuer_company") == "Example Finance Limited"


def test_FEAT237_AC3_TC7_a_fact_that_no_website_sends_stays(phone):
    phone.fetch(bond_a())
    found = phone.fetch(bond_a(maturity_on=None))
    assert (found.facts.maturity_on, found.stale) == (d(19, 1, 2032), True)
    assert one(phone, "maturity_on") == "2032-01-19"


def test_FEAT237_AC3_TC7_an_unknown_listing_never_erases_a_known_one(phone):
    phone.fetch(bond_a(listing_status="listed"))
    found = phone.fetch(bond_a(listing_status="unknown"))
    assert (found.facts.listing_status, found.stale) == ("listed", True)


def test_FEAT237_AC3_TC8_everything_confirmed_is_not_stale(phone):
    phone.fetch(bond_a("indiabondinfo", CRISIL, CARE))
    assert phone.fetch(bond_a("indiabondinfo", CRISIL, rated("AA", "care", d(12)))).stale is False


OLD_CARE = rated("AA", "care", d(1, 1, 2024))


@pytest.mark.parametrize("others", [(), (says("nse", OLD_CARE),)], ids=["silent", "older day"])
def test_FEAT237_AC3_TC52_one_unconfirmed_rating_is_stale(phone, others):
    phone.fetch(bond_a("indiabondinfo", CRISIL, CARE))
    found = phone.fetch(bond_a("indiabondinfo", CRISIL), *others)
    assert (found.stale, found.older) == (True, ("rating",))


def test_FEAT237_AC3_TC52_a_website_that_corrects_its_own_day_is_not_stale(phone):
    phone.fetch(bond_a("indiabondinfo", CRISIL, CARE))
    assert phone.fetch(bond_a("indiabondinfo", CRISIL, OLD_CARE)).stale is False


def test_FEAT237_AC4_TC10_the_next_website_replaces_a_refused_value(phone, log_lines):
    found = phone.fetch(
        bond_a("bondcentral", coupon_percent=Decimal(950)), says("indiabonds", coupon_percent=Decimal("9.50"))
    )
    assert (found.facts.coupon_percent, one(phone, "coupon_percent")) == (Decimal("9.50"), 95_000)
    events = [json.loads(line) for line in log_lines().splitlines()]
    wrong = [row for row in events if row["event"] == "data_rejected"]
    assert [(row["source"], row["field"]) for row in wrong] == [("bondcentral", "coupon_percent")]
    assert "950" not in json.dumps([row["rule"] for row in wrong])


def test_FEAT237_AC4_TC11_without_another_website_the_fact_is_empty(phone):
    found = phone.fetch(bond_a(coupon_percent=Decimal(950)))
    assert (found.facts.coupon_percent, one(phone, "coupon_percent")) == (None, None)


def test_FEAT237_XC4_TC28_wrong_values_among_right_ones(phone):
    found = phone.fetch(
        bond_a(
            "nsdl", rated("AAAA", "care"), company="N" * 400, face_value_minor=-5, credit_day=32, start_on=d(1, 1, 2040)
        )
    )
    assert phone.rows("SELECT face_value_minor, credit_day, start_on, coupon_percent FROM bond_instrument") == [
        (None, None, None, 95_000)
    ]
    assert (one(phone, "company_name", "issuer_company"), found.facts.company, phone.ratings()) == (
        "N" * 120,
        "N" * 120,
        [("care", None, None, "nsdl")],
    )


def test_FEAT237_XC4_TC28_the_start_date_of_one_website_after_the_end_of_another_is_left_out(phone):
    found = phone.fetch(bond_a("nsdl"), says("cdsl", start_on=d(1, 1, 2040)), says("bse", start_on=d(1, 1, 2022)))
    assert (one(phone, "start_on"), found.facts.start_on) == ("2022-01-01", d(1, 1, 2022))


def test_FEAT237_XC5_TC29_the_name_of_another_active_company_is_not_stored(phone):
    phone.fetch(bond_a())
    phone.fetch(says("nsdl", isin=ISIN_2, company="Second Company Limited"), isin=ISIN_2)
    buy(phone)
    buy(phone, ISIN_2)
    found = phone.fetch(bond_a(company="Second Company Ltd", coupon_percent=Decimal("9.60")))
    assert (found.facts.company, found.facts.coupon_percent) == ("Example Finance Limited", Decimal("9.60"))
    names = phone.rows("SELECT company_name FROM issuer_company ORDER BY 1")
    assert names == [("Example Finance Limited",), ("Second Company Limited",)]


def test_FEAT237_XC5_TC29_a_new_company_with_a_taken_name_is_stored_without_it(phone):
    phone.fetch(says("nsdl", isin=ISIN_2, company="Second Company Limited"), isin=ISIN_2)
    buy(phone, ISIN_2)
    assert phone.fetch(bond_a(company="Second Company Ltd")).facts.company is None
    assert phone.rows("SELECT company_name FROM issuer_company WHERE issuer_code = '000X'") == [(None,)]


def test_FEAT237_XC3_TC27_own_values_and_the_tables_of_the_owner_stay(phone):
    phone.fetch(bond_a("indiabondinfo", CRISIL))
    own = {name: "1" for name in repository.COLUMNS.values()} | {"rating": "BBB"}
    entry = buy(phone, own=json.dumps(own))
    phone.run(
        "INSERT INTO monthly_payment (id, holding_id, payout_month, cycle_number, payment_type)"
        " VALUES (?, ?, '2027-01', 1, 'interestAfterTds')",
        "M" * 26,
        entry,
    )
    before = phone.content(*OWNER)
    assert before["bond_position"] and before["monthly_payment"]
    links = phone.rows("SELECT isin, issuer_company_id FROM bond_instrument")
    changed = {
        "company": "Other Limited",
        "coupon_percent": Decimal(8),
        "face_value_minor": 1,
        "payout_cycle": "annual",
    }
    phone.fetch(bond_a("indiabondinfo", rated("A", "crisil", d(15)), **changed, maturity_on=d(1, 1, 2030)))
    assert phone.content(*OWNER) == before
    assert phone.rows("SELECT isin, issuer_company_id FROM bond_instrument") == links


def test_FEAT237_AC7_TC19_no_answer_changes_nothing_but_the_run(phone):
    phone.fetch(bond_a("indiabondinfo", CRISIL))
    tables = tuple(table for table in MERGED if table != "source_snapshot")
    before = phone.content(*tables)
    with pytest.raises(UpstreamFailed):
        phone.fetch(**{name: SourceFailed("unreachable") for name in READY})
    assert phone.content(*tables) == before
    assert last_run(phone)[1:] == ("failed", 0, 15, "fetchFailed")  # the agencies too, by the saved name


def test_FEAT237_AC7_TC19_the_wait_of_the_register_is_recorded(phone):
    failed = {name: SourceFailed("unreachable") for name in READY} | {
        "nsdl": SourceFailed("rate_limited", retry_after=7)
    }
    with pytest.raises(RateLimited):
        phone.fetch(**failed)
    assert last_run(phone)[1:] == ("failed", 0, 10, "rateLimited")
    assert phone.rows("SELECT count(*) FROM source_snapshot") == [(0,)]


def test_FEAT237_AC7_TC20_a_failed_write_stores_nothing(phone, monkeypatch):
    phone.fetch(bond_a("indiabondinfo", CRISIL))
    before = phone.content(*MERGED)

    def full(*_):
        raise OSError("disk full")

    monkeypatch.setattr(repository, "add_run", full)
    with pytest.raises(OSError, match="disk full"):
        phone.fetch(bond_a("indiabondinfo", rated("A", "crisil", d(15)), coupon_percent=Decimal(8)))
    assert phone.content(*MERGED) == before


def test_FEAT237_AC7_TC20_a_fault_in_the_joining_leaves_a_failed_run(phone, monkeypatch):
    phone.fetch(bond_a())
    monkeypatch.setattr(storing, "join", lambda *_: 1 // 0)
    before = phone.content(*MERGED)
    with pytest.raises(ZeroDivisionError):
        phone.fetch(bond_a())
    assert phone.content(*MERGED) == before
    assert last_run(phone)[1::3] == ("failed", "internalError")


def test_FEAT237_AC7_TC21_a_bond_nobody_knows_leaves_only_a_run(phone):
    assert phone.fetch() is None
    assert last_run(phone) == ("isinEntry", "succeeded", 0, 0, None)
    assert phone.content(*MERGED) == dict.fromkeys(MERGED, [])


def test_FEAT237_XC2_TC26_the_text_of_an_error_is_never_stored(phone):
    fault = SourceFailed("blocked", f"https://secret.example/{ISIN} <h1>Denied</h1>")
    phone.fetch(bond_a(), nsdl=fault)
    kept = json.dumps([phone.content("fetch_run"), phone.rows("SELECT error_message FROM source_snapshot")])
    assert "nsdl: blocked" in kept
    assert not any(word in kept for word in ("secret", "Denied", ISIN))


def test_FEAT237_XC6_TC30_only_the_raw_answers_of_today_stay(phone):
    phone.step = dt.timedelta(0)
    phone.now = dt.datetime(2026, 12, 20, 23, 59, tzinfo=storing.INDIA)
    phone.fetch(bond_a())
    phone.now = dt.datetime(2026, 12, 21, 0, 1, tzinfo=storing.INDIA)
    phone.fetch(bond_a())
    phone.now = dt.datetime(2026, 12, 21, 9, 0, tzinfo=storing.INDIA)
    phone.fetch(bond_a())
    assert phone.rows("SELECT count(DISTINCT fetch_run_id) FROM source_snapshot") == [(2,)]
    assert phone.rows("SELECT count(*) FROM fetch_run") == [(3,)]


def test_FEAT237_XC6_TC31_a_failed_clearing_does_not_fail_the_fetch(phone, monkeypatch, log_lines):
    monkeypatch.setattr(repository, "clear_snapshots", lambda *_: 1 // 0)
    assert phone.fetch(bond_a()).facts.company == "Example Finance Limited"
    assert [json.loads(line)["event"] for line in log_lines().splitlines()].count("job_failed") == 1


def test_FEAT237_XC7_TC32_one_event_with_counts_and_no_value(phone, log_lines):
    phone.fetch(bond_a("indiabondinfo", CRISIL))
    phone.fetch(bond_a("indiabondinfo", rated("A", "crisil", d(15)), coupon_percent=Decimal("8.25")))
    lines = log_lines()
    done = [json.loads(line) for line in lines.splitlines() if '"job_finished"' in line]
    assert [row["counts"]["historyRows"] for row in done] == [0, 2]
    assert done[1]["counts"] == {"succeeded": 1, "websites": 1, "websitesFailed": 0, "historyRows": 2}
    assert not any(word in without_clock(lines) for word in (ISIN, "Example", "8.25", "82500", '"A"', "crisil"))


def test_FEAT237_XC10_TC35_two_fetches_at_the_same_moment(phone):
    phone.fetch(bond_a())
    phone.step = dt.timedelta(0)
    faults = []

    def fetch():
        try:
            phone.fetch(bond_a(coupon_percent=Decimal("9.60")))
        except Exception as fault:  # noqa: BLE001 - every fault of the thread is counted
            faults.append(fault)

    both = [threading.Thread(target=fetch) for _ in range(2)]
    for thread in both:
        thread.start()
    for thread in both:
        thread.join()
    assert faults == []
    assert phone.rows("SELECT count(*), count(DISTINCT started_at) FROM fetch_run") == [(3, 3)]
    assert phone.rows("SELECT count(*) FROM bond_instrument") == [(1,)]
    assert len(phone.history("coupon_percent")) == 1


def test_FEAT237_edge14_TC1_a_bond_with_only_its_isin_gets_its_facts_without_history(phone):
    with phone.database.write() as conn:
        first = storing.bond_with_only_its_isin(conn, ISIN)
    with phone.database.write() as conn:
        assert storing.bond_with_only_its_isin(conn, ISIN) == first
    assert phone.rows("SELECT id, last_fetched_at FROM bond_instrument") == [(first, None)]
    assert phone.fetch(bond_a("indiabondinfo", CRISIL)).stale is False
    assert phone.rows("SELECT id, coupon_percent FROM bond_instrument") == [(first, 95_000)]
    assert phone.rows("SELECT count(*) FROM instrument_change") == [(0,)]


def test_FEAT237_edge19_TC13_a_bond_of_the_old_app(phone):
    with phone.database.write() as conn:
        bond = storing.bond_with_only_its_isin(conn, ISIN)
    phone.run(
        "UPDATE bond_instrument SET coupon_percent = 90000, credit_day = 5, field_sources = ?, last_fetched_at = 1",
        '{"all": "oldApp"}',
    )
    for n, agency in enumerate(("care", "other")):
        phone.run(
            "INSERT INTO instrument_rating (id, bond_instrument_id, rating_agency, statement_kind, grade, sent_grade,"
            " first_seen_at, last_seen_at) VALUES (?, ?, ?, 'valid', 'AA', 'AA', 1, 1)",
            str(n) * 26,
            bond,
            agency,
        )
    found = phone.fetch(bond_a("nse", rated("AA-", "care", d(12))))
    assert [row[1:3] for row in phone.history("coupon_percent")] == [("90000", "95000")]
    assert phone.ratings() == [
        ("care", "AA", None, None),
        ("other", "AA", None, None),
        ("care", "AA-", "2026-12-12", "nse"),
    ]
    assert (found.rating.grade, found.given_by["rating"], found.story.ratings) == ("AA-", "nse", ())
    sources = json.loads(one(phone, "field_sources"))
    assert (sources["credit_day"], sources["coupon_percent"], "all" in sources) == ("oldApp", "nse", False)
    assert (found.facts.credit_day, found.given_by.get("credit_day"), found.stale) == (5, None, True)


def test_FEAT237_edge10_TC1_only_the_clear_word_sets_unrated(phone):
    assert phone.fetch(bond_a()).unrated is None
    assert one(phone, "is_unrated") == 0
    assert phone.fetch(bond_a(unrated=True)).unrated is True
    assert one(phone, "is_unrated") == 1
    found = phone.fetch(bond_a("indiabondinfo", CRISIL, unrated=True))
    assert (found.unrated, one(phone, "is_unrated")) == (False, 0)


def test_FEAT237_TC1_the_answer_is_what_is_stored(phone):
    phone.fetch(bond_a("nsdl", CRISIL, CARE))
    found = phone.fetch(bond_a("bondcentral", coupon_percent=Decimal("9.75")))
    with closing(phone.database.connect(read_only=True)) as conn:
        stored = repository.read_bond(conn, ISIN)
    assert found.facts.coupon_percent == stored.facts.coupon_percent == Decimal("9.75")
    assert found.rating.grade == "AA"
    assert found.given_by["rating"] == "nsdl"
    assert BOND_A["company"] == found.facts.company


def test_FEAT237_AC1_TC3_an_answer_about_the_company_only_is_not_about_the_bond(phone):
    phone.fetch(bond_a(), says("crisil", rated("AAA", "crisil", d(1)), isin=None, company="Example Finance Limited"))
    assert last_run(phone)[1:4] == ("succeeded", 1, 0)
    assert phone.ratings() == []
    assert phone.rows("SELECT count(*) FROM source_snapshot WHERE fetch_outcome = 'ok'") == [(1,)]


@pytest.mark.parametrize("fact", ["bond_name", "series", "exchange", "start_on"])
def test_FEAT237_AC3_TC8_a_fact_the_form_does_not_show_is_kept_and_not_stale(phone, fact):
    values = {"bond_name": "Bond", "series": "I", "exchange": "NSE", "start_on": d(1, 1, 2022)}
    phone.fetch(bond_a(**values))
    found = phone.fetch(bond_a(**{name: value for name, value in values.items() if name != fact}))
    assert (getattr(found.facts, fact), found.stale) == (values[fact], False)
