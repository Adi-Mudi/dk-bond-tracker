"""An own company name that Save changes gives to a saved bond (FEAT-011 AC-9, DBC-03)."""

import pytest
from stored import d, rated, whole_bond
from watchlist_help import NO_OWN, isin_of

GOOD = rated("AA", "care", d(1))
ALPHA, BETA = "Alpha Works Limited", "Beta Works Limited"
ONE, TWO = isin_of("1A1A"), isin_of("2B2B")


def by_website(engine, isin, name):
    return engine.saved(whole_bond("nsdl", GOOD, isin=isin, company=name), isin=isin)


def by_owner(engine, isin, name, **fields):
    """A bond that no website knows, with the company name the owner typed."""
    engine.websites()
    return engine.saved(isin=isin, ownValues=NO_OWN | {"company": name}, **fields)


def rename(engine, bond, name, **fields):
    return engine.change(bond["id"], ownValues=bond["ownValues"] | {"company": name}, **fields)


def refused(engine, bond, name, **fields):
    before = engine.everything()
    answer = rename(engine, bond, name, **fields)
    assert answer.status_code == 409, answer.json
    assert engine.everything() == before
    return answer.json["refusal"]


@pytest.mark.parametrize("name", [ALPHA, "alpha works ltd.", "ALPHA WORKS PRIVATE LIMITED"])
@pytest.mark.parametrize("first_by", [by_website, by_owner])
def test_FEAT011_AC9_TC16_the_name_of_a_watched_company_is_refused(engine, first_by, name):
    first = first_by(engine, ONE, ALPHA)
    second = by_owner(engine, TWO, BETA)
    found = refused(engine, second, name, qty=7)
    assert (found["reason"], found["bondId"], found["isin"], found["company"]) == (
        "companyWatched",
        first["id"],
        ONE,
        ALPHA,
    )


def test_FEAT011_AC9_TC17_the_name_of_a_bought_company_is_refused_until_it_is_finished(engine):
    first = by_website(engine, ONE, ALPHA)
    engine.buy(first["id"])
    second = by_owner(engine, TWO, BETA)
    found = refused(engine, second, ALPHA)
    assert (found["reason"], found["bondId"]) == ("companyBought", first["id"])
    engine.finish(first["id"])
    assert rename(engine, second, ALPHA).status_code == 200


def test_FEAT011_AC9_TC18_a_free_name_and_back_to_the_old_one(engine):
    by_website(engine, ONE, ALPHA)
    second = by_owner(engine, TWO, BETA)
    for name in ("Gamma Works Limited", BETA, "BETA WORKS LTD"):
        answer = rename(engine, second, name)
        assert (answer.status_code, answer.json["company"]) == (200, name)


def test_FEAT011_AC9_TC19_the_name_of_a_website_decides_alone(engine):
    by_website(engine, ONE, ALPHA)
    second = by_website(engine, TWO, BETA)
    answer = engine.change(second["id"], ownValues=NO_OWN | {"company": ALPHA})
    assert (answer.status_code, answer.json["company"]) == (200, ALPHA)


def test_FEAT011_AC9_TC20_a_pair_from_before_never_blocks_a_change(engine):
    by_owner(engine, ONE, ALPHA)
    second = by_owner(engine, TWO, BETA)
    third = by_website(engine, isin_of("3C3C"), "Gamma Works Limited")
    pair = "UPDATE bond_position SET own_values = replace(own_values, ?, ?) WHERE id = ?"
    engine.phone.run(pair, BETA, ALPHA, second["id"])  # stored before the rule was asked here
    assert engine.change(second["id"], qty=5).status_code == 200
    assert rename(engine, second, ALPHA, qty=6).status_code == 200
    assert rename(engine, second, "ALPHA WORKS LTD", qty=7).status_code == 200
    assert refused(engine, second, "Gamma Works Ltd")["bondId"] == third["id"]


def test_FEAT011_AC9_TC21_the_same_bond_at_two_brokers_is_no_clash(engine):
    first = by_owner(engine, TWO, BETA, broker="Grip")
    engine.saved(isin=TWO, broker="Zerodha")
    assert rename(engine, first, ALPHA).status_code == 200
    assert [one["company"] for one in engine.bonds().json["items"]] == [ALPHA, ALPHA]


def test_FEAT011_AC9_TC22_a_name_that_is_taken_away_is_a_missing_box(engine):
    by_website(engine, ONE, ALPHA)
    second = by_owner(engine, TWO, BETA)
    found = refused(engine, second, None)
    assert (found["reason"], found["missing"]) == ("detailsMissing", ["company"])
