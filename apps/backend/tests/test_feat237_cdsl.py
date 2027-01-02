import datetime as dt
from decimal import Decimal

import pytest
import web_double
from backend.src.features.sync.gateways.cdsl.read import coupon_in, maturity_in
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
        return web_double.Response(200, text=page, headers={"Content-Type": "text/html"})

    return answer


def test_FEAT237_all_facts_of_a_bond_are_read():
    facts, _ = ask(NAME, BOND, website())
    assert facts.company == "REC LIMITED", "the short page names the company, also beside the details page"
    assert (facts.coupon_percent, facts.payout_cycle, facts.series) == (Decimal("8.82"), "annual", "114")
    assert (facts.start_on, facts.maturity_on) == (dt.date(2013, 4, 12), dt.date(2023, 4, 12))
    assert (facts.face_value_minor, facts.secured, facts.listing_status) == (100_000_000, False, "listed")


def test_FEAT237_with_the_short_page_only_the_known_facts_are_given():
    facts, _ = ask(NAME, BOND, website(lambda file, page: page if file == "summary.html" else "<html>search</html>"))
    assert (facts.listing_status, facts.face_value_minor) == ("listed", 100_000_000)
    assert (facts.coupon_percent, facts.maturity_on) == (Decimal("8.82"), dt.date(2023, 4, 12))
    assert (facts.company, facts.series, facts.secured) == ("REC LIMITED", None, None)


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


@pytest.mark.parametrize("field", ["coupon", "maturity_on", "summary_address", "cycle", "security", "listing"])
def test_FEAT237_a_renamed_label_is_named(field):
    label = engine(NAME).config.field(field)
    with pytest.raises(SourceFailed) as failed:
        ask(NAME, BOND, website(lambda file, page: page.replace(f'"{label}"', '"other"')))
    assert (failed.value.kind, failed.value.field) == ("layout_changed", label)


def test_FEAT237_a_refusal_is_blocked():
    with pytest.raises(SourceFailed) as failed:
        ask(NAME, BOND, lambda request: web_double.Response(403))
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
    assert read_labels('<span id="a">1<span id="b">2</span>', "span") == {"a": "1", "b": "2"}


def test_FEAT237_the_answer_of_december_2026_gives_the_main_facts():
    def answer(request):
        file = "short.html" if "popup-isin" in str(request.url) else "search.html"
        return web_double.Response(
            200, content=(SAMPLES / NAME / file).read_bytes(), headers={"Content-Type": "text/html"}
        )

    facts, _ = ask(NAME, Subject("INE053F09EO6"), answer)
    assert facts.company == "INDIAN RAILWAY FINANCE CORPORATION LIMITED"
    assert (facts.coupon_percent, facts.maturity_on) == (Decimal("10.04"), dt.date(2027, 6, 7))


@pytest.mark.parametrize(
    ("name", "rate", "ends"),
    [
        ("ACME LTD 9% NCD RED DT 01.02.2030", "9", (2030, 2, 1)),
        ("ACME LTD 9% TO 10% NCD RED DT 01.02.2030", None, (2030, 2, 1)),
        ("ACME LTD NCD SR 9 ALT DT 01.02.2020", None, None),
        ("ACME LTD 9.5 % NCD RD DT 31.02.2030", "9.5", None),
    ],
)
def test_FEAT237_only_a_clear_rate_and_end_date_are_taken_from_the_name(name, rate, ends):
    assert coupon_in(name) == (Decimal(rate) if rate else None)
    assert maturity_in(name) == (dt.date(*ends) if ends else None)
