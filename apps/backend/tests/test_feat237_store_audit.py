import json
from decimal import Decimal

import pytest
from backend.src.features.sync import joining, limits, repository, storing
from backend.src.features.sync.rules import SourceFacts, SourceFailed, merge
from backend.src.shared.db import Database, StorageFull
from backend.src.shared.errors import UpstreamFailed
from stored import BOND_A, CHANGELOG, ISIN, Phone, d, rated, says
from test_feat237_store_fetch import ISIN_2, buy, last_run, one

SOURCES = {"old app": '{"all": "oldApp"}', "owner": '{"all": "owner"}', "nothing": "{}", "unknown": '{"all": "gone"}'}
FACTS = {
    **BOND_A,
    "bond_name": "A",
    "series": "I",
    "exchange": "NSE",
    "issuer_type": "ncd",
    "secured": True,
    "start_on": d(19, 1, 2022),
    "listing_status": "listed",
    "credit_day": 15,
    "can_end_early": False,
    "deep_discount": False,
    "payment_rank": "senior",
}
OTHER = {
    "company": "Another Name Limited",
    "coupon_percent": Decimal(8),
    "face_value_minor": 100_000,
    "payout_cycle": "atMaturity",
    "maturity_on": d(19, 1, 2021),
    "bond_name": "B",
    "series": "II",
    "exchange": "BSE",
    "issuer_type": "sdi",
    "secured": False,
    "start_on": d(19, 1, 2040),
    "listing_status": "unlisted",
    "credit_day": 20,
    "can_end_early": True,
    "deep_discount": True,
    "payment_rank": "perpetual",
}
TOGETHER = {"cover_percent", "cover_kind", "cover_text", "call_days"}  # tested as sets in feat240_cover and feat249


@pytest.fixture
def phone(tmp_path, monkeypatch):
    return Phone(tmp_path, monkeypatch)


def stored(phone, sources, **facts):
    with phone.database.write() as conn:
        storing.bond_with_only_its_isin(conn, ISIN)
    columns = {repository.COLUMNS[name]: repository.as_column(value) for name, value in facts.items()}
    company = columns.pop("company_name", None)
    phone.run("UPDATE issuer_company SET company_name = ?", company)
    changes = "".join(f", {column} = ?" for column in columns)
    phone.run(f"UPDATE bond_instrument SET last_fetched_at = 1, field_sources = ?{changes}", sources, *columns.values())  # noqa: S608 - names of the engine


def joined_older(phone, answer):
    with phone.database.write() as conn:
        before = repository.read_bond(conn, ISIN)
    return joining.join_facts(before, merge(ISIN, [answer]), [answer], d(20))[2]


@pytest.mark.parametrize("sources", SOURCES.values(), ids=SOURCES)
def test_FEAT237_edge19_TC55_only_the_word_of_a_website_changes_a_stored_fact(phone, sources):
    stored(phone, sources, **(FACTS | {"payout_cycle": "atMaturity"}))
    found = phone.fetch(says("bse"))
    assert (found.facts.credit_day, phone.rows("SELECT * FROM instrument_change")) == (15, [])
    found = phone.fetch(says("bse", credit_day=20))
    assert (found.facts.credit_day, phone.rows("SELECT * FROM instrument_change")) == (15, [])
    assert "credit_day" in joined_older(phone, says("bse", credit_day=20))
    found = phone.fetch(says("bse", payout_cycle="atMaturity"))
    assert found.facts.credit_day is None
    assert [row[1:3] for row in phone.history("credit_day")] == [("15", None)]


@pytest.mark.parametrize("sources", SOURCES.values(), ids=SOURCES)
@pytest.mark.parametrize("name", FACTS)
def test_FEAT237_edge19_TC55_each_fact_can_change_whatever_its_source_was(phone, sources, name):
    stored(phone, sources, **FACTS)
    found = phone.fetch(says("bse", **{name: OTHER[name]}))
    assert set(
        phone.rows("SELECT s.source_code FROM instrument_change c JOIN data_source s ON s.id = data_source_id")
    ) <= {("bse",)}
    kept = json.loads(one(phone, "field_sources"))
    first = json.loads(sources).get("all")
    unsent = repository.COLUMNS["issuer_type" if name != "issuer_type" else "series"]
    assert kept.get(unsent) == first
    assert set(found.given_by.values()) <= {"bse", "gone"}


@pytest.mark.parametrize("sources", SOURCES.values(), ids=SOURCES)
def test_FEAT237_edge19_TC55_a_start_date_that_stays_keeps_its_source(phone, sources):
    stored(phone, sources, start_on=d(19, 1, 2022), maturity_on=d(19, 1, 2032))
    found = phone.fetch(says("bse", start_on=d(19, 1, 2040)))
    assert found.facts.start_on == d(19, 1, 2022)
    assert json.loads(one(phone, "field_sources")).get("start_on") == json.loads(sources).get("all")
    assert phone.rows("SELECT * FROM instrument_change") == []


@pytest.mark.parametrize("name", ["company", "bond_name", "series", "exchange"])
@pytest.mark.parametrize("blank", ["", " ", "\t\n", "\xa0 "])
def test_FEAT237_edge10_TC57_an_empty_text_erases_nothing(phone, name, blank):
    phone.fetch(says("bse", **{name: "Kept"}))
    found = phone.fetch(says("bse", **{name: blank}))
    assert (getattr(found.facts, name), name in found.given_by) == ("Kept", True)
    assert phone.rows("SELECT * FROM instrument_change") == []
    assert found.older == (("company",) if name == "company" else ())


def test_FEAT237_edge10_TC57_a_cut_text_has_no_blank_at_its_end():
    facts, wrong = limits.checked(SourceFacts("nse", ISIN, bond_name="  " + "A" * 119 + " B", series=" " * 61))
    assert (facts.bond_name, facts.series, wrong) == ("A" * 119, None, ())


@pytest.mark.parametrize(
    "value", ["1e30", "-1e30", "1e1000000", "-1e1000000", "NaN", "Infinity", "-Infinity", "-0.00001", "100.00001"]
)
def test_FEAT237_AC4_TC60_no_number_stops_the_check(value):
    facts, wrong = limits.checked(SourceFacts("nse", ISIN, coupon_percent=Decimal(value), series="I"))
    refused = [one.field for one in wrong]
    assert (facts.series, facts.coupon_percent, refused) in (
        ("I", None, ["coupon_percent"]),
        ("I", Decimal(value).quantize(Decimal(1)) if "00001" in value else None, []),
    )


def test_FEAT237_XC5_TC61_only_the_website_with_the_taken_name_loses_it(phone, log_lines):
    phone.fetch(says("nsdl", isin=ISIN_2, company="Second Company Limited"), isin=ISIN_2)
    buy(phone, ISIN_2)
    taken, right = says("bse", company="Second Company Ltd"), says("nse", company="Example Finance Ltd")
    phone.now += phone.step
    fetched = storing.Fetched(
        ISIN,
        phone.now,
        {"bse": taken, "bondcentral": says("bondcentral", company="Second Company Limited"), "nse": right},
    )
    found = storing.FetchStore(phone.database).keep(fetched)
    assert (found.facts.company, found.given_by["company"], found.older) == ("Example Finance Ltd", "nse", ())
    refused = [
        line["source"] for line in map(json.loads, log_lines().splitlines()) if line.get("event") == "data_rejected"
    ]
    assert sorted(refused) == ["bondcentral", "bse"]
    assert set(phone.rows("SELECT company_name FROM issuer_company WHERE issuer_code = '000X'")) == {
        ("Example Finance Ltd",)
    }


def test_FEAT237_AC8_TC62_the_open_log_of_the_file_counts_for_the_space(tmp_path, monkeypatch):
    file = tmp_path / "bonds.db"
    file.write_bytes(b"x" * 1000)
    wal = tmp_path / "bonds.db-wal"
    wal.write_bytes(b"x" * 500)
    free = [4499]
    monkeypatch.setattr("backend.src.shared.db.shutil.disk_usage", lambda _: type("Space", (), {"free": free[0]}))
    with pytest.raises(StorageFull):
        Database(file, CHANGELOG)._need_space()
    free[0] = 4500
    Database(file, CHANGELOG)._need_space()


def test_FEAT237_AC7_TC63_not_found_keeps_the_kind_of_each_failure(phone):
    with pytest.raises(UpstreamFailed):
        phone.fetch(nse=SourceFailed("blocked"), bse=SourceFailed("timeout"))
    assert last_run(phone) == ("isinEntry", "failed", 0, 2, "fetchFailed")
    kept = phone.rows("SELECT error_detail FROM fetch_run")[0][0]
    assert sorted(kept.split(", ")) == ["bse: timeout", "nse: blocked"]


def test_FEAT237_TC55_the_facts_of_this_test_are_all_facts():
    assert set(FACTS) == set(OTHER) == set(joining.FACTS) - TOGETHER


def test_FEAT237_AC5_TC58_the_rows_of_one_moment_are_read_as_they_were_written(phone, monkeypatch):
    numbers = iter(range(999, 10, -1))
    monkeypatch.setattr(repository, "new_id", lambda _: f"{next(numbers):026}")
    phone.fetch(says("indiabondinfo", rated("AA", "care"), rated("A", "icra"), rated("AAA", "crisil")))
    with phone.database.write() as conn:
        assert [one.rating.agency for one in repository.read_bond(conn, ISIN).ratings] == ["care", "icra", "crisil"]
