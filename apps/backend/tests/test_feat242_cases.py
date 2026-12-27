import re
from dataclasses import replace

from backend.src.features.sync import gateways
from sources import ROOT
from stored import ISIN, d, rated, whole_bond
from watchlist_help import NO_OWN

GOOD = rated("AA", "care", d(1))
PAGES = ("alerts", "watchlist")
OF_THE_WEBSITE = (
    *("company_name", "coupon_percent", "face_value_minor", "payout_cycle", "issuer_type"),
    *("listing_status", "maturity_on", "credit_day", "is_secured", "has_no_end_date"),
)


def finished(engine, bond):
    """What Payment Edit will record at the end of a bond; the feature itself is not built yet."""
    at = engine.now_ms()
    engine.phone.run(
        "INSERT INTO monthly_payment (id, holding_id, payout_month, cycle_number, payment_type, credit_on,"
        " received_minor, tds_minor, principal_minor, remarks_chip, recorded_at, created_at, updated_at)"
        " VALUES (?, ?, '2026-12', 1, 'maturityRedemption', '2026-12-20', 10000000, 0, 10000000, 'onTime', ?, ?, ?)",
        bond[:-1] + ("0" if bond[-1] != "0" else "1"),
        *(bond, at, at, at),
    )


def around_the_view(text):
    """Every place where a page reads a fact of the websites past the view that knows the own values."""
    names = "|".join(OF_THE_WEBSITE)
    return re.findall(rf"\b(?:b|c|bond_instrument|issuer_company)\.(?:{names})\b", text)


def test_FEAT242_AC8_TC23_a_finished_bond_keeps_its_values_beside_the_new_entry(engine):
    old = engine.saved(whole_bond("nsdl", GOOD), ownValues=NO_OWN | {"couponPercent": 9.6})["id"]
    engine.buy(old)
    finished(engine, old)
    new = engine.saved(ownValues=NO_OWN | {"couponPercent": 9.8})["id"]
    assert dict(engine.rows("SELECT id, own_values FROM bond_position")) == {
        old: '{"coupon_percent":96000}',
        new: '{"coupon_percent":98000}',
    }


def test_FEAT242_XC1_TC25_own_values_without_a_nonce_are_401(engine):
    before = engine.everything()
    engine.nonce = {}
    assert engine.save(ownValues=NO_OWN | {"couponPercent": 9.6}).status_code == 401
    assert engine.everything() == before


def test_FEAT242_XC5_TC29_no_website_gets_an_own_value(engine):
    asked = []
    known = gateways.load_engines().ready

    def told(one):
        def fetch(subject, session):
            asked.append(repr(subject))
            return one.fetch(subject, session)

        return replace(one, fetch=fetch)

    known.update({name: told(one) for name, one in known.items()})
    engine.start()
    engine.saved(whole_bond("nsdl", GOOD), ownValues=NO_OWN | {"company": "Only My Words", "couponPercent": 9.6123})
    asked.clear()
    engine.fetch()
    assert asked
    assert all(ISIN in one and "Only My Words" not in one and "9.6123" not in one for one in asked)


def test_FEAT242_XC11_TC37_every_page_reads_the_facts_from_the_view():
    folder = ROOT / "apps/backend/src/features"
    found = {
        str(path.relative_to(folder)): around_the_view(path.read_text(encoding="utf-8"))
        for page in PAGES
        for path in (folder / page).rglob("*.py")
    }
    assert found
    assert not {name: places for name, places in found.items() if places}
    assert around_the_view("SELECT b.coupon_percent FROM bond_instrument b") == ["b.coupon_percent"]


def test_FEAT242_XC12_TC39_a_grade_that_does_not_exist_is_refused(engine):
    engine.fetch(whole_bond("nsdl", GOOD))
    before = engine.everything()
    for grade in ("AAA+", "D-", "AAAA", "AA(XX)"):
        answer = engine.save(ownValues=NO_OWN | {"rating": grade, "agency": "care"})
        assert (answer.status_code, answer.json["errors"][0]["field"]) == (400, "/ownValues/rating"), grade
    assert engine.everything() == before
