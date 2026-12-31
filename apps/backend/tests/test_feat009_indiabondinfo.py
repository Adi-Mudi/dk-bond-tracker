import copy
import datetime as dt
import json
from decimal import Decimal

import pytest
import web_double
from backend.src.features.sync.rules import SourceFailed, Subject
from sources import SAMPLES, ask, engine, reply

NAME = "indiabondinfo"
PAGES = {
    "isins": "isins",
    "instruments": "instruments",
    "coupondetail": "coupondetail",
    "credit-ratings": "credit-ratings",
    "listings": "listings",
}
BONDS = {
    "half_yearly": ("INE053F09EO6", "10.04", "halfYearly", 15, "2027-06-07", 100_000_000, True, "listed", "AAA"),
    "yearly": ("INE091D11147", "0.40", "annual", 15, "2027-10-15", 100_000_000, False, "listed", "BBB-(CE)"),
    "monthly": ("INE721A07NU1", "9.03", "monthly", 12, "2028-07-12", 100_000, True, "listed", "AAA"),
    "quarterly": ("INE354H07130", "9", "quarterly", 31, "2027-03-31", 50_000_000, True, "listed", "AAA"),
    "zero": ("INE572F11273", "0", "atMaturity", None, "2027-01-31", 50_000_000, False, "listed", "A-(CE)"),
    "at_maturity": ("INE530B08110", "0", "atMaturity", None, "2028-06-24", 100_000, False, "listed", "AA+"),
    "unlisted_unrated": ("INE002Z08143", "0", "atMaturity", None, "2028-09-30", 10_000, False, "unlisted", None),
    "perpetual": ("INE020B08FP0", "7.99", "annual", 28, None, 1_000_000_000, False, "listed", "AAA"),
    "twelve_times": ("INE04HY07344", "12", "monthly", 16, "2028-10-16", 10_000_000, True, "listed", "A-"),
}


def sample(bond, page):
    return json.loads((SAMPLES / NAME / f"{bond}__{page}.json").read_text(encoding="utf-8"))


def website(bond, change=None):
    def answer(request):
        page = request.url.path.rsplit("/", 1)[1]
        saved = copy.deepcopy(sample(bond, page))
        if change:
            change(page, saved["body"])
        return reply(saved["body"], saved["status"])

    return answer


@pytest.mark.parametrize("bond", BONDS)
def test_FEAT009_every_kind_of_bond_is_read(bond):
    isin, rate, pays, credit_day, ends, face, secured, listing, rating = BONDS[bond]
    facts, site = ask(NAME, Subject(isin), website(bond))
    assert facts.isin == isin and facts.source == NAME
    assert facts.coupon_percent == Decimal(rate)
    assert (facts.payout_cycle, facts.credit_day) == (pays, credit_day)
    assert facts.maturity_on == (dt.date.fromisoformat(ends) if ends else None)
    assert (facts.face_value_minor, facts.secured, facts.listing_status) == (face, secured, listing)
    assert (facts.ratings[0].grade if facts.ratings else None) == rating
    assert len(site.calls) == 5
    assert all(call.url.params["isin"] == isin for call in site.calls)


def test_FEAT009_a_bond_with_two_agencies_keeps_both_newest_first():
    facts, _ = ask(NAME, Subject("INE530B08110"), website("at_maturity"))
    assert [(one.agency, one.grade) for one in facts.ratings] == [("other", "AA+"), ("crisil", "AA")]
    assert facts.ratings[0].rated_on > facts.ratings[1].rated_on


def test_FEAT009_XC31_TC109_the_website_says_whether_a_bond_is_rated():
    unrated, _ = ask(NAME, Subject("INE002Z08143"), website("unlisted_unrated"))
    rated, _ = ask(NAME, Subject("INE721A07NU1"), website("monthly"))
    assert (unrated.unrated, rated.unrated) == (True, False)


def test_FEAT009_XC32_TC110_the_day_of_payment_counts_not_the_due_day():
    facts, _ = ask(NAME, Subject("INE721A07NU1"), website("monthly"))
    assert facts.interest_on[0] == dt.date(2025, 7, 14)
    assert facts.credit_day == 12


def test_FEAT009_an_unknown_bond_is_not_found_after_one_call():
    facts, site = ask(NAME, Subject("INE000A00006"), website("not_found"))
    assert facts is None and len(site.calls) == 1


def test_FEAT009_a_bond_without_details_gives_the_company_only():
    def answer(request):
        page = request.url.path.rsplit("/", 1)[1]
        saved = sample("yearly" if page == "isins" else "not_found", page)
        return reply(saved["body"], saved["status"])

    facts, _ = ask(NAME, Subject("INE091D11147"), answer)
    assert facts.company == "PUNJAB INFRASTRUCTURE DEVELOPMENT BOARD"
    assert (facts.coupon_percent, facts.face_value_minor, facts.maturity_on, facts.ratings) == (None, None, None, ())
    assert facts.listing_status == "unknown"


def drop(target, key):
    def change(page, body):
        if page == target:
            holder = body
            *way, last = key.split(".")
            for step in way:
                holder = holder[step]
            del holder[last]

    return change


@pytest.mark.parametrize(
    ("page", "key"),
    [
        ("isins", "isin"),
        ("isins", "issuerName"),
        ("instruments", "instrumentsVo.instruments.faceValue"),
        ("instruments", "instrumentsVo.instruments.redemptionDate"),
        ("coupondetail", "coupensVo.couponDetails.couponRate"),
        ("coupondetail", "coupensVo.couponDetails"),
        ("credit-ratings", "currentRatings"),
        ("credit-ratings", "instrumentRateFlag"),
        ("listings", "listingStatus"),
    ],
)
def test_FEAT009_a_renamed_field_is_layout_changed_and_named_in_the_log(page, key, log_lines):
    with pytest.raises(SourceFailed) as failed:
        ask(NAME, Subject("INE053F09EO6"), website("half_yearly", drop(page, key)))
    assert failed.value.kind == "layout_changed"
    assert key.rsplit(".", 1)[-1] in failed.value.field
    assert '"event": "source_drift"' in log_lines()


@pytest.mark.parametrize("body", [[], "text", {"rows": 1}, {"isin": 5, "issuerName": "X"}, None])
def test_FEAT009_an_answer_of_another_shape_never_gives_facts(body):
    try:
        facts, _ = ask(NAME, Subject("INE053F09EO6"), lambda request: reply(body))
    except SourceFailed as failure:
        assert failure.kind == "layout_changed"
    else:
        assert facts is None


def test_FEAT009_facts_of_another_bond_are_refused():
    with pytest.raises(SourceFailed) as failed:
        ask(NAME, Subject("INE091D11147"), website("half_yearly"))
    assert failed.value.kind == "layout_changed"


def test_FEAT009_a_failed_detail_page_fails_the_whole_answer():
    def answer(request):
        if request.url.path.endswith("coupondetail"):
            return web_double.Response(500)
        return website("half_yearly")(request)

    with pytest.raises(SourceFailed) as failed:
        ask(NAME, Subject("INE053F09EO6"), answer)
    assert failed.value.kind == "server_error"


def test_FEAT009_the_log_never_holds_the_bond_number(log_lines):
    ask(NAME, Subject("INE053F09EO6"), website("half_yearly"))
    assert log_lines().count('"event": "outbound_call"') == 5
    assert "INE053F09EO6" not in log_lines() and "?" not in log_lines()


def test_FEAT009_the_links_come_from_the_configuration_file_only():
    config = engine(NAME).config
    _, site = ask(NAME, Subject("INE053F09EO6"), website("half_yearly"))
    assert [str(call.url.copy_with(query=None)) for call in site.calls] == [
        page.base_url + page.path for page in config.pages.values()
    ]


@pytest.mark.parametrize("page", ["coupondetail", "credit-ratings"])
def test_FEAT009_a_page_of_another_bond_is_never_mixed_in(page):
    def answer(request):
        asked = request.url.path.rsplit("/", 1)[1]
        saved = sample("yearly" if asked == page else "half_yearly", asked)
        return reply(saved["body"], saved["status"])

    with pytest.raises(SourceFailed) as failed:
        ask(NAME, Subject("INE053F09EO6"), answer)
    assert (failed.value.kind, failed.value.field) == ("layout_changed", "a page of another bond")
