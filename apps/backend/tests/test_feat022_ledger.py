import time

import pytest
from backend.src.features.sync import market_store
from backend.src.shared.db import Database
from market_help import weekdays
from stored import d, rated, whole_bond
from watchlist_help import NO_OWN, isin_of, money

GOOD = rated("AA", "care", d(1))
SORTS = ("monthsLeft", "expectedYield", "company")
QUERIES = 8  # entries, holdings, order, facts, ratings, days, trades, changes: each once, for all bonds


def fill(engine, count):
    """`count` companies with one bond each, written by the engine without a website."""
    return [engine.saved(isin=isin_of(f"{number:04}"))["isin"] for number in range(count)]


def lowered(isin, company):
    return whole_bond("nse", rated("AA", "care", d(1, 1)), rated("A", "care", d(1, 11)), isin=isin, company=company)


def test_FEAT022_AC1_TC1_an_empty_watchlist_has_no_rows_and_zero_counts(engine):
    body = engine.bonds().json
    assert (body["items"], body["nextCursor"]) == ([], None)
    assert set(body["counts"].values()) == {0}


@pytest.mark.parametrize(("count", "pages"), [(1, [1]), (100, [100]), (101, [100, 1])])
def test_FEAT022_AC2_TC2_one_100_and_101_cards_come_in_whole_pages(engine, count, pages):
    isins, cursor, seen, sizes = fill(engine, count), None, [], []
    for _ in pages:
        body = engine.bonds(**({"cursor": cursor} if cursor else {})).json
        cursor = body["nextCursor"]
        sizes.append(len(body["items"]))
        seen += [one["isin"] for one in body["items"]]
        assert body["counts"]["watching"] == count
    assert (sizes, cursor, sorted(seen)) == (pages, None, sorted(isins))


def test_FEAT022_AC2_TC3_a_page_never_cuts_a_company(engine):
    first = isin_of("1A1A")
    for broker in ("Grip", "Zerodha", "Wint"):
        engine.saved(isin=first, broker=broker)
    engine.saved(isin=isin_of("2B2B"))
    one = engine.bonds(limit=2).json
    assert [row["isin"] for row in one["items"]] == [first] * 3
    two = engine.bonds(limit=2, cursor=one["nextCursor"]).json
    assert ([row["isin"] for row in two["items"]], two["nextCursor"]) == ([isin_of("2B2B")], None)


def test_FEAT022_AC3_TC4_the_dangerous_come_first_then_the_maturing_and_equal_bonds_by_name(engine):
    names = {"1A1A": "Zeta Limited", "2B2B": "Beta Limited", "3C3C": "alpha Limited", "4D4D": "Gamma Limited"}
    codes = {code: isin_of(code) for code in names}
    engine.saved(whole_bond("nsdl", GOOD, isin=codes["1A1A"], company=names["1A1A"]), isin=codes["1A1A"])
    soon = whole_bond("nsdl", GOOD, isin=codes["2B2B"], company=names["2B2B"], maturity_on=d(20, 3, 2027))
    engine.saved(soon, isin=codes["2B2B"])
    engine.saved(whole_bond("nsdl", GOOD, isin=codes["3C3C"], company=names["3C3C"]), isin=codes["3C3C"])
    engine.saved(lowered(codes["4D4D"], names["4D4D"]), isin=codes["4D4D"])
    body = engine.bonds().json
    assert [(one["company"], one["status"], one["dangerReason"]) for one in body["items"]] == [
        ("Gamma Limited", "Danger", "ratingLowered"),
        ("Beta Limited", "Maturing", None),
        ("alpha Limited", "On-going", None),
        ("Zeta Limited", "On-going", None),
    ]
    assert (body["counts"]["watching"], body["counts"]["ratingLowered"]) == (4, 1)
    by_name = [one["company"] for one in engine.bonds(sort="company").json["items"]]
    assert by_name == ["Gamma Limited", "Beta Limited", "alpha Limited", "Zeta Limited"]


@pytest.mark.parametrize(
    ("day", "status", "days"), [(d(20, 3, 2027), "Maturing", 90), (d(21, 3, 2027), "On-going", 91)]
)
def test_FEAT022_AC3_TC5_maturing_starts_90_days_before(engine, day, status, days):
    body = engine.saved(whole_bond("nsdl", GOOD, maturity_on=day))
    assert (body["status"], body["daysToMaturity"]) == (status, days)


def test_FEAT022_AC4_TC6_search_and_status_narrow_the_rows_and_all_counts_them(engine):
    engine.saved(whole_bond("nsdl", GOOD, isin=isin_of("1A1A"), company="Zeta 100% Limited"), isin=isin_of("1A1A"))
    engine.saved(lowered(isin_of("2B2B"), "Beta Limited"), isin=isin_of("2B2B"))
    for query, found in (
        ({"q": "zeta"}, 1),
        ({"q": "100%"}, 1),
        ({"q": "ine2b2b"}, 1),
        ({"q": "_"}, 0),
        ({"q": "  "}, 2),
        ({"status": "Danger"}, 1),
        ({"status": "Maturing"}, 0),
    ):
        body = engine.bonds(**query).json
        assert (len(body["items"]), body["counts"]["all"], body["counts"]["watching"]) == (found, found, 2), query


@pytest.mark.parametrize("cursor", ["x", "WyJuYW1lIl0=", "bm8=", "W10=", "é"])
def test_FEAT022_AC2_TC7_a_foreign_cursor_is_refused(engine, cursor):
    assert engine.bonds(cursor=cursor).status_code == 400
    assert engine.ask("getBonds", "GET", "/bonds").status_code == 400
    assert engine.ask("getBonds", "GET", "/bonds", query={"view": "soon"}).status_code == 400


def test_FEAT033_AC7_TC64_the_view_holding_is_the_portfolio(engine):
    watched, bought = (engine.saved(isin=isin_of(code), broker="Grip") for code in ("1A1A", "2B2B"))
    engine.buy(bought["id"])
    answer = engine.bonds(view="holding")
    counts = answer.json["counts"]
    assert (answer.status_code, [one["id"] for one in answer.json["items"]]) == (200, [bought["id"]])
    assert (counts["all"], counts["holding"], counts["watching"]) == (1, 1, 1)
    assert [one["id"] for one in engine.bonds().json["items"]] == [watched["id"]]


def test_FEAT022_AC5_TC8_a_bought_bond_leaves_the_watchlist(engine):
    bond = engine.saved(whole_bond("nsdl", GOOD), broker="Grip")
    engine.saved(broker="Zerodha")
    engine.buy(bond["id"])
    body = engine.bonds().json
    assert (body["items"], body["counts"]["watching"], body["counts"]["holding"]) == ([], 0, 1)
    assert engine.detail(bond["id"]).status_code == 404


def test_FEAT022_AC3_TC9_a_company_stands_by_its_worst_bond_and_twins_count_once(engine):
    engine.fetch(lowered(isin_of("1A1A"), "Zeta Limited"), isin=isin_of("1A1A"))
    engine.saved(isin=isin_of("1A1A"), broker="Grip")
    engine.saved(isin=isin_of("1A1A"), broker="Zerodha")
    counts = engine.bonds().json["counts"]
    assert (counts["watching"], counts["ratingLowered"]) == (2, 1)


def test_FEAT026_AC1_TC1_details_show_the_entry_and_the_facts_without_a_website(engine):
    engine.fetch(whole_bond("nsdl", GOOD))
    bond = engine.saved(broker="Grip", amount=money(5), ownValues=NO_OWN | {"couponPercent": 9.6})
    engine.answers.clear()
    body = engine.detail(bond["id"]).json
    assert body["bond"] == bond
    facts = body["facts"]
    assert (facts["couponPercent"], facts["rating"], facts["state"], facts["isinLocked"]) == (9.5, "AA", "found", True)
    assert (facts["existingBroker"], facts["olderFacts"], facts["staleData"]) == ("Grip", [], False)
    assert (facts["fetchedAt"], facts["ownValues"]) == ("2026-12-20T06:30:00Z", bond["ownValues"])


def test_FEAT026_AC1_TC2_a_bond_nobody_fetched_shows_empty_facts(engine):
    bond = engine.saved()
    body = engine.detail(bond["id"]).json
    assert (body["facts"]["state"], body["facts"]["fetchedAt"], body["facts"]["company"]) == ("notFound", None, None)
    assert engine.detail("0" * 26).status_code == 404


def test_FEAT022_AC4_TC10_an_unknown_sort_and_status_are_refused(engine):
    engine.saved(whole_bond("nsdl", GOOD))
    for query in ({"sort": "nextPayout"}, {"sort": ""}, {"status": "Watching"}):
        assert engine.bonds(**query).status_code == 400, query


def test_FEAT022_AC9_TC11_one_group_shows_and_the_numbers_of_all_groups_stay(engine):
    never = {"maturity_on": None, "no_end_date": True}
    for code, facts in {
        "1A1A": {"maturity_on": d(20, 3, 2027)},
        "2B2B": {},
        "3C3C": never,
        "4D4D": {},
    }.items():
        said = whole_bond("nsdl", GOOD, isin=isin_of(code), company=f"{code} Limited", **facts)
        engine.saved(said, isin=isin_of(code))
    engine.saved(lowered(isin_of("5E5E"), "Low Limited"), isin=isin_of("5E5E"))
    ended = engine.saved(whole_bond("nsdl", GOOD, isin=isin_of("6F6F"), company="Old Limited"), isin=isin_of("6F6F"))
    past = NO_OWN | {"maturityDate": "2026-12-19"}
    assert engine.change(ended["id"], ownValues=past).status_code == 200
    groups = {"danger": 1, "maturing": 1, "onGoing": 3, "matured": 1}
    for status, name in (
        ("Danger", "danger"),
        ("Maturing", "maturing"),
        ("On-going", "onGoing"),
        ("Matured", "matured"),
    ):
        body = engine.bonds(status=status).json
        assert [one["status"] for one in body["items"]] == [status] * groups[name]
        assert {key: body["counts"][key] for key in groups} == groups
        assert body["counts"]["watching"] == sum(groups.values())
    order = ["Danger", "Maturing", "On-going", "Matured"]
    for sort in SORTS:
        shown = [order.index(one["status"]) for one in engine.bonds(sort=sort).json["items"]]
        assert shown == sorted(shown), sort


def watched(engine, code, company, rate, ends=None, **more):
    """One saved bond: its name, its Expected Yield and its last day; without a day it has no end date."""
    facts = {"maturity_on": ends} if ends else {"maturity_on": None, "no_end_date": True}
    said = whole_bond("nsdl", GOOD, isin=isin_of(code), company=company, **facts)
    return engine.saved(said, isin=isin_of(code), expectedYieldPercent=rate, **more)


@pytest.fixture
def seven(engine):
    """Equal months, equal yields, equal both, two brokers, a bond without an end date and one without a yield."""
    watched(engine, "1A1A", "Echo Limited", 9, d(19, 1, 2032))
    watched(engine, "2B2B", "Delta Limited", 10, d(10, 1, 2032))
    watched(engine, "3C3C", "charlie Limited", 10, d(19, 1, 2032))
    watched(engine, "4D4D", "Bravo Limited", 9, d(30, 6, 2028), broker="Grip")
    watched(engine, "4D4D", "Bravo Limited", 11, d(30, 6, 2028), broker="Wint")
    watched(engine, "5E5E", "Alpha Limited", 12)
    none = watched(engine, "6F6F", "Foxtrot Limited", 9, d(1, 1, 2028))
    engine.phone.run("UPDATE bond_position SET offered_yield_percent = NULL WHERE id = ?", none["id"])
    return engine


@pytest.mark.parametrize(
    ("sort", "names"),
    [
        ("monthsLeft", ["Foxtrot", "Bravo", "Bravo", "charlie", "Delta", "Echo", "Alpha"]),
        ("expectedYield", ["Alpha", "Bravo", "Bravo", "charlie", "Delta", "Echo", "Foxtrot"]),
        ("company", ["Alpha", "Bravo", "Bravo", "charlie", "Delta", "Echo", "Foxtrot"]),
    ],
)
def test_FEAT045_AC2_TC2_each_order_inside_a_group(seven, sort, names):
    body = seven.bonds(sort=sort).json
    assert [one["company"].removesuffix(" Limited") for one in body["items"]] == names
    assert body["sort"] == sort
    assert [one["broker"] for one in body["items"] if one["broker"]] == ["Wint", "Grip"], "the higher yield first"


def test_FEAT045_AC2_TC3_equal_yields_stand_by_fewer_months(engine):
    watched(engine, "1A1A", "Alpha Limited", 10, d(19, 1, 2032))
    watched(engine, "2B2B", "Zeta Limited", 10, d(19, 1, 2030))
    watched(engine, "3C3C", "Beta Limited", 10)
    names = [one["company"] for one in engine.bonds(sort="expectedYield").json["items"]]
    assert names == ["Zeta Limited", "Alpha Limited", "Beta Limited"]


def test_FEAT045_AC2_TC4_in_the_last_month_the_days_count(engine):
    watched(engine, "1A1A", "Alpha Limited", 12, d(19, 1, 2027))
    watched(engine, "2B2B", "Zeta Limited", 9, d(25))
    assert [one["company"] for one in engine.bonds().json["items"]] == ["Zeta Limited", "Alpha Limited"]


def test_FEAT045_AC2_TC5_101_bonds_in_every_sort_and_filter(engine):
    isins = fill(engine, 101)
    for sort in SORTS:
        for query in ({"sort": sort}, {"sort": sort, "status": "On-going"}):
            whole, cursor, sizes = [], None, []
            while cursor or not sizes:
                body = engine.bonds(**query, **({"cursor": cursor} if cursor else {})).json
                cursor = body["nextCursor"]
                sizes.append(len(body["items"]))
                whole += [one["isin"] for one in body["items"]]
            assert (sizes, sorted(whole)) == ([100, 1], sorted(isins)), query
        assert engine.bonds(sort=sort, status="Danger").json["items"] == []


def test_FEAT045_AC2_TC6_a_cursor_of_another_sort_or_filter_is_refused(engine):
    for code in ("1A1A", "2B2B", "3C3C"):
        engine.saved(isin=isin_of(code))
    asked = {"sort": "company", "status": "On-going", "limit": 1}
    cursor = engine.bonds(**asked).json["nextCursor"]
    assert engine.bonds(**asked, cursor=cursor).status_code == 200
    others = [{"sort": "monthsLeft"}, {"sort": "expectedYield"}, {"status": "Danger"}, {"q": "x"}]
    for other in others:
        assert engine.bonds(**(asked | other), cursor=cursor).status_code == 400, other


def test_FEAT045_AC3_TC7_the_chosen_order_stays_after_a_restart(seven):
    assert seven.bonds().json["sort"] == "monthsLeft"
    seven.bonds(sort="company")
    assert seven.bonds().json["sort"] == "monthsLeft", "a look alone keeps nothing"
    for sort in SORTS:
        answer = seven.ask("setWatchSort", "POST", "/watch/sort", {"sort": sort})
        assert (answer.status_code, answer.data) == (204, b"")
        seven.start()
        body = seven.bonds().json
        assert body["sort"] == sort
        assert body["items"] == seven.bonds(sort=sort).json["items"]


def test_FEAT045_AC3_TC8_an_unknown_order_is_not_kept(engine):
    engine.ask("setWatchSort", "POST", "/watch/sort", {"sort": "company"})
    for body in ({"sort": "name"}, {"sort": None}, {}, {"sort": "company", "more": 1}):
        assert engine.ask("setWatchSort", "POST", "/watch/sort", body).status_code == 400, body
    assert engine.bonds().json["sort"] == "company"


def test_FEAT022_AC2_TC12_the_queries_of_the_list_with_1_100_and_500_bonds(engine, monkeypatch, measured):
    asked, connect = [], Database.connect

    def counted(database, read_only=False):
        conn = connect(database, read_only)
        conn.set_trace_callback(asked.append)
        return conn

    def read_list():
        asked.clear()
        began = time.perf_counter()
        body = engine.bonds().json
        took = (time.perf_counter() - began) * 1000
        return body["counts"]["watching"], sum(one.lstrip().startswith("SELECT") for one in asked), took

    def add(number):
        isin = isin_of(f"{number:04}")
        engine.saved(whole_bond("nsdl", GOOD, isin=isin, company=f"Company {number} Limited"), isin=isin)

    with engine.phone.database.write() as conn:
        for on in weekdays(d(18), 30):
            market_store.keep_day(conn, on, {}, engine.now_ms())
    queries = {}
    for before, size in ((0, 1), (1, 100), (100, 500)):
        for number in range(before, size):
            add(number)
        engine.start()  # nothing is in memory
        with monkeypatch.context() as patched:
            patched.setattr(Database, "connect", counted)
            found = [read_list() for _ in range(5)]
        assert {row[0] for row in found} == {size}
        queries[size] = found[0][1]
        assert {row[1] for row in found[1:]} == {QUERIES - 1}, "the trades are in memory now"
        best = min(row[2] for row in found)
        measured(f"getBonds, watched bonds {size}: {queries[size]} queries, {best:.1f} ms, the best of 5")
    assert queries == {1: QUERIES, 100: QUERIES, 500: QUERIES}
