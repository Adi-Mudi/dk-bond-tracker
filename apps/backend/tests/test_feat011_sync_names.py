"""A website name that comes later, and names left out: still one bond of a company (FEAT-011 AC-9, AC-10, DBC-03)."""

import pytest
from stored import whole_bond
from test_feat011_new_name import ALPHA, BETA, GOOD, ONE, TWO, by_owner, by_website, refused, rename
from test_feat021_save import with_check_digit
from watchlist_help import NO_OWN, isin_of

GAMMA, INDIA = "Gamma Works Limited", "Government of India"
THREE = isin_of("3C3C")
PAPERS = with_check_digit("IN002020029"), with_check_digit("IN003020031")
SPELLINGS = [ALPHA, "alpha works ltd.", "ALPHA WORKS PRIVATE LIMITED"]
LEFT_OUT = "SELECT new_value FROM instrument_change WHERE changed_field = 'company_name' ORDER BY changed_at, id"


def sync(engine, isin, name, **facts):
    """One bond of a Sync: a website gives its company name."""
    engine.phone.now += engine.phone.step
    engine.websites(whole_bond("nsdl", GOOD, isin=isin, company=name, **facts))
    return engine.phone.service(engine.answers).look_up(isin, "refreshIcon")


def stored_name(engine, isin):
    return engine.rows("SELECT company_name FROM issuer_company WHERE issuer_code = ?", isin[3:7])[0][0]


def shown(engine):
    return {one["isin"]: one["company"] for one in engine.bonds().json["items"]}


def with_a_name_left_out(engine):
    """Watched with a typed name; a Sync brought the name of another watched company."""
    first = by_website(engine, ONE, ALPHA)
    second = by_owner(engine, TWO, BETA)
    sync(engine, TWO, ALPHA)
    assert (stored_name(engine, TWO), engine.rows(LEFT_OUT)) == (None, [(ALPHA,)])
    return first, second


@pytest.mark.parametrize("name", [GAMMA, "gamma works ltd", "GAMMA WORKS PVT. LTD."])
@pytest.mark.parametrize("third_by", [by_website, by_owner])
def test_FEAT011_AC9_TC23_a_name_left_out_never_opens_the_name_of_another_company(engine, third_by, name):
    _, second = with_a_name_left_out(engine)
    third = third_by(engine, THREE, GAMMA)
    found = refused(engine, second, name, qty=3)
    assert (found["reason"], found["bondId"]) == ("companyWatched", third["id"])


def test_FEAT011_AC9_TC24_with_a_name_left_out_a_free_name_and_the_own_company_stay_open(engine):
    first, second = with_a_name_left_out(engine)
    for name in ("Delta Works Limited", ALPHA):  # who was of the company before the change stays
        assert rename(engine, second, name).status_code == 200
    assert shown(engine) == {ONE: first["company"], TWO: ALPHA}


def test_FEAT011_AC9_TC25_at_save_a_typed_name_counts_beside_the_one_left_out(engine):
    first, second = with_a_name_left_out(engine)
    engine.websites()
    typed = engine.save(THREE, ownValues=NO_OWN | {"company": BETA})
    assert (typed.status_code, typed.json["refusal"]["bondId"]) == (409, second["id"])
    fourth = isin_of("4D4D")
    engine.fetch(whole_bond("nsdl", GOOD, isin=fourth, company=ALPHA), isin=fourth)
    engine.remove(first["id"])
    engine.remove(second["id"])
    third = by_website(engine, THREE, GAMMA)
    found = engine.save(fourth, ownValues=NO_OWN | {"company": GAMMA})
    assert (found.status_code, found.json["refusal"]["bondId"]) == (409, third["id"])


@pytest.mark.parametrize("name", SPELLINGS)
def test_FEAT011_AC10_TC26_a_sync_never_gives_the_typed_name_of_another_bond(engine, name):
    first = by_owner(engine, ONE, ALPHA)
    second = by_owner(engine, TWO, BETA)
    entries = engine.rows("SELECT * FROM bond_position ORDER BY id")
    assert sync(engine, TWO, name) is not None
    assert (stored_name(engine, TWO), engine.rows(LEFT_OUT)) == (None, [(name,)])
    assert shown(engine) == {ONE: ALPHA, TWO: BETA}
    assert engine.rows("SELECT * FROM bond_position ORDER BY id") == entries
    assert engine.rows("SELECT coupon_percent FROM bond_instrument WHERE isin = ?", TWO) != [(None,)]
    assert engine.rows("SELECT run_outcome FROM fetch_run ORDER BY started_at DESC LIMIT 1") != [("failed",)]
    assert engine.change(second["id"], qty=4).status_code == 200
    assert engine.change(first["id"], qty=4).status_code == 200


def test_FEAT011_AC10_TC27_two_government_bonds_follow_the_same_rule(engine):
    one, two = PAPERS
    by_owner(engine, one, INDIA)
    by_owner(engine, two, "State of Kerala")
    sync(engine, two, "GOVERNMENT OF INDIA", issuer_type="government")
    assert (stored_name(engine, two), shown(engine)) == (None, {one: INDIA, two: "State of Kerala"})


@pytest.mark.parametrize("order", [(ONE, TWO), (TWO, ONE)], ids=["the owner's first", "the other first"])
def test_FEAT011_AC10_TC28_the_order_of_the_two_syncs_changes_nothing(engine, order):
    by_owner(engine, ONE, ALPHA)
    by_owner(engine, TWO, BETA)
    for isin in (*order, *order):
        sync(engine, isin, ALPHA)
    assert (stored_name(engine, ONE), stored_name(engine, TWO)) == (ALPHA, None)
    assert shown(engine) == {ONE: ALPHA, TWO: BETA}


def test_FEAT011_AC10_TC29_the_same_bond_at_two_brokers_gets_its_name(engine):
    by_owner(engine, ONE, ALPHA, broker="Grip")
    engine.saved(isin=ONE, broker="Zerodha")
    sync(engine, ONE, ALPHA)
    assert (stored_name(engine, ONE), engine.rows(LEFT_OUT)) == (ALPHA, [])


def test_FEAT011_AC10_TC30_a_typed_name_counts_for_a_bought_bond_until_it_is_finished(engine):
    first = by_owner(engine, ONE, ALPHA)
    engine.buy(first["id"])
    by_owner(engine, TWO, BETA)
    sync(engine, TWO, ALPHA)
    assert stored_name(engine, TWO) is None
    engine.finish(first["id"])
    sync(engine, TWO, ALPHA)
    assert stored_name(engine, TWO) == ALPHA


def test_FEAT011_AC10_TC35_beside_a_website_name_the_typed_one_does_not_count(engine):
    first = by_website(engine, ONE, GAMMA)
    assert engine.change(first["id"], ownValues=NO_OWN | {"company": ALPHA}).status_code == 200
    by_owner(engine, TWO, BETA)
    sync(engine, TWO, ALPHA)
    assert stored_name(engine, TWO) == ALPHA


@pytest.mark.parametrize("name", SPELLINGS)
def test_FEAT011_AC10_TC36_a_fetch_in_the_add_form_leaves_the_typed_name_out_too(engine, name):
    first = by_owner(engine, ONE, ALPHA)
    engine.fetch(whole_bond("nsdl", GOOD, isin=TWO, company=name), isin=TWO)
    assert stored_name(engine, TWO) is None
    found = engine.save(TWO, risk=None)
    assert (found.status_code, found.json["refusal"]["reason"]) == (409, "companyWatched")
    assert found.json["refusal"]["bondId"] == first["id"]
    engine.remove(first["id"])
    engine.phone.now += engine.phone.step
    engine.fetch(isin=TWO)
    assert engine.save(TWO, risk=None).json["company"] == name
