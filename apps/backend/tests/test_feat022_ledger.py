import pytest
from stored import d, rated, whole_bond
from watchlist_help import NO_OWN, isin_of, money

GOOD = rated("AA", "care", d(1))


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


def test_FEAT022_AC3_TC4_the_dangerous_come_first_then_the_maturing_then_by_name(engine):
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
    by_name = [one["company"] for one in engine.bonds(sort="name").json["items"]]
    assert by_name == ["alpha Limited", "Beta Limited", "Gamma Limited", "Zeta Limited"]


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
    assert engine.ask("getBonds", "GET", "/bonds", query={"view": "holding"}).status_code == 400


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


def test_FEAT022_AC4_TC10_the_next_payout_sorts_by_the_day_and_unknown_days_come_last(engine):
    for code, company, day in (
        ("1A1A", "Alpha Limited", 28),
        ("2B2B", "Beta Limited", 22),
        ("3C3C", "Gamma Limited", None),
    ):
        facts = whole_bond("nsdl", GOOD, isin=isin_of(code), company=company, credit_day=day)
        if day is None:
            facts = whole_bond("nsdl", GOOD, isin=isin_of(code), company=company, payout_cycle="atMaturity")
        engine.saved(facts, isin=isin_of(code))
    names = [one["company"] for one in engine.bonds(sort="nextPayout").json["items"]]
    assert names == ["Beta Limited", "Alpha Limited", "Gamma Limited"]
