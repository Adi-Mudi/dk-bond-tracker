import datetime as dt
from decimal import Decimal

import httpx
import pytest
from backend.src.features.sync.gateways.tables import read_labels
from backend.src.features.sync.rules import SourceFailed, Subject
from sources import SAMPLES, ask, engine

NAME = "cdsl"
BOND = Subject("INE020B08831")
FILES = {"popup-isin": "summary.html", "CorpBondDatabase": "details.html"}


def website(change=lambda file, page: page):
    def answer(request):
        file = next(file for part, file in FILES.items() if part in str(request.url))
        page = change(file, (SAMPLES / NAME / file).read_text(encoding="utf-8", errors="replace"))
        return httpx.Response(200, text=page, headers={"Content-Type": "text/html"})

    return answer


def test_FEAT237_all_facts_of_a_bond_are_read():
    facts, _ = ask(NAME, BOND, website())
    assert facts.company == "RURAL ELECTRIFICATION CORPORATION LIMITED"
    assert (facts.coupon_percent, facts.payout_cycle, facts.series) == (Decimal("8.82"), "annual", "114")
    assert (facts.start_on, facts.maturity_on) == (dt.date(2013, 4, 12), dt.date(2023, 4, 12))
    assert (facts.face_value_minor, facts.secured, facts.listing_status) == (100_000_000, False, "listed")


def test_FEAT237_with_the_short_page_only_the_known_facts_are_given():
    facts, _ = ask(NAME, BOND, website(lambda file, page: page if file == "summary.html" else "<html>search</html>"))
    assert (facts.listing_status, facts.face_value_minor) == ("listed", 100_000_000)
    assert facts.coupon_percent is None


def test_FEAT237_a_page_about_another_bond_is_not_used():
    assert ask(NAME, Subject("INE000A00006"), website())[0] is None


def test_FEAT237_a_bond_without_end_has_no_maturity():
    label = 'lblDbntrBondsPerpetualNature"'

    def lasting(file, page):
        start = page.find(label)
        return page if start < 0 else page[:start] + page[start:].replace(">No<", ">Yes<", 1)

    facts, _ = ask(NAME, BOND, website(lasting))
    assert facts.maturity_on is None


def test_FEAT237_pages_without_any_known_label_are_layout_changed():
    with pytest.raises(SourceFailed) as failed:
        ask(NAME, BOND, website(lambda file, page: "<html><p>new website</p></html>"))
    assert failed.value.kind == "layout_changed"


@pytest.mark.parametrize("field", ["coupon", "maturity_on", "company", "cycle", "security", "listing"])
def test_FEAT237_a_renamed_label_is_named(field):
    label = engine(NAME).config.field(field)
    with pytest.raises(SourceFailed) as failed:
        ask(NAME, BOND, website(lambda file, page: page.replace(f'"{label}"', '"other"')))
    assert (failed.value.kind, failed.value.field) == ("layout_changed", label)


def test_FEAT237_a_refusal_is_blocked():
    with pytest.raises(SourceFailed) as failed:
        ask(NAME, BOND, lambda request: httpx.Response(403))
    assert failed.value.kind == "blocked"


def test_FEAT237_a_part_of_an_isin_finds_nothing():
    assert ask(NAME, Subject("INE020B"), website())[0] is None


def test_FEAT237_small_letters_in_a_value_change_nothing():
    facts, _ = ask(
        NAME,
        BOND,
        website(lambda file, page: page.replace(">Listed<", ">LISTED<").replace(">Unsecured<", ">unsecured<")),
    )
    assert (facts.listing_status, facts.secured) == ("listed", False)


def test_FEAT237_a_label_that_is_not_closed_does_not_swallow_the_next():
    assert read_labels('<span id="a">1<span id="b">2</span>') == {"a": "1", "b": "2"}
