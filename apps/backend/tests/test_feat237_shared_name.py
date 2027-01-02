"""What a silent website may not lose: the name that all bonds of an issuer share, a warning on a page that cannot be
read, and the facts of a rating agency that nobody asked (FEAT-237 XC-18, task 699)."""

import datetime as dt
import itertools
import json
import random
from dataclasses import replace
from decimal import Decimal

import pytest
import test_feat009_nse_ratings as nse_ratings
import test_feat009_sellers as sellers
import test_feat237_cdsl as cdsl
import web_double
from backend.src.features.sync import joining, repository
from backend.src.features.sync.rules import SourceFacts, SourceFailed, Subject
from backend.src.shared.errors import UpstreamFailed
from backend.src.shared.ids import new_id
from sources import ask
from sources import engine as engine_of
from stored import ISIN, READY, Phone, d, says, whole_bond
from test_feat009_bondcentral import SAME_BONDS
from test_feat009_indiabondinfo import website as india_bond_info
from test_feat009_sellers import html

SECOND = "INE000X07011"  # another bond of the same issuer
ALPHA, BETA = "Alpha Limited", "Beta Limited"
NEXT_DAY = dt.timedelta(hours=13)  # a bond that was only looked up stays 24 hours
FAILS = SourceFailed("timeout")
NO_WARNINGS = frozenset({"secured", "can_end_early", "call_days", "no_end_date"})  # CDSL with only its short page


@pytest.fixture
def phone(tmp_path, monkeypatch):
    return Phone(tmp_path, monkeypatch)


def name_of(phone, isin):
    """The name the bond shows, its website and the day on which that one last said it."""
    row = "SELECT c.company_name, b.field_sources, b.field_days FROM bond_instrument b"
    row += " JOIN issuer_company c ON c.id = b.issuer_company_id WHERE b.isin = ?"
    name, sources, days = phone.rows(row, isin)[0]
    return name, json.loads(sources).get("company_name"), json.loads(days or "{}").get("company_name")


def called(website, name, isin=ISIN):
    return says(website, company=name, isin=isin)


def second(phone, name=BETA, **others):
    return phone.fetch(called("nsdl", name, SECOND), isin=SECOND, **others)


# (1) one name for all bonds of an issuer


KINDS = pytest.mark.parametrize("kind", ["timeout", "blocked", "layout_changed"])
SAVED = pytest.mark.parametrize("saved", [False, True], ids=["new", "saved already with NSDL"])


@SAVED
@KINDS
def test_FEAT237_XC18_TC138_a_website_before_the_silent_one_changes_the_shared_name(phone, saved, kind):
    if saved:
        second(phone, ALPHA)
    phone.fetch(called("cdsl", ALPHA))
    phone.now += NEXT_DAY
    found = second(phone, cdsl=SourceFailed(kind))
    assert (found.facts.company, found.given_by["company"], found.said_on["company"]) == (BETA, "nsdl", d(21))
    assert "company" not in found.older
    assert name_of(phone, SECOND) == (BETA, "nsdl", "2026-12-21")
    assert name_of(phone, ISIN) == (BETA, None, None), "no website said this name for the first bond yet"
    told = [("company_name", ALPHA, BETA, "nsdl")] if saved else []
    assert phone.history("company_name") == told, "a new bond has no history"


@SAVED
@KINDS
def test_FEAT237_XC18_TC138_a_website_after_the_silent_one_changes_no_shared_name(phone, saved, kind):
    if saved:
        second(phone, ALPHA)
    phone.fetch(called("cdsl", ALPHA))
    phone.now += NEXT_DAY
    found = phone.fetch(called("bse", BETA, SECOND), isin=SECOND, cdsl=SourceFailed(kind))
    assert (found.facts.company, "company" in found.older) == (ALPHA, saved)
    assert name_of(phone, ISIN) == (ALPHA, "cdsl", "2026-12-20")
    assert name_of(phone, SECOND) == ((ALPHA, "nsdl", "2026-12-20") if saved else (ALPHA, None, None))
    assert phone.history("company_name") == []


def test_FEAT237_XC18_TC138_a_changed_name_has_no_website_on_the_other_bonds_until_they_answer(phone):
    phone.fetch(called("cdsl", ALPHA))
    phone.now += NEXT_DAY
    assert second(phone).facts.company == BETA, "CDSL does not know the second bond: it is not silent"
    assert name_of(phone, SECOND) == (BETA, "nsdl", "2026-12-21")
    assert name_of(phone, ISIN) == (BETA, None, None)
    found = phone.fetch(called("bse", "Gamma Limited"), cdsl=FAILS)
    assert (found.facts.company, "company" in found.given_by, found.older) == (BETA, False, ())
    assert name_of(phone, ISIN) == (BETA, None, None), "CDSL stands before BSE and can still say a name"
    assert phone.fetch(called("bse", BETA), cdsl=FAILS).given_by["company"] == "bse"


def test_FEAT237_XC18_TC138_a_name_that_is_only_written_another_way_moves_no_website(phone):
    phone.fetch(called("cdsl", ALPHA))
    second(phone, "ALPHA LTD")
    assert name_of(phone, ISIN)[:2] == (ALPHA, "cdsl")
    assert name_of(phone, SECOND)[:2] == (ALPHA, "nsdl")


def test_FEAT237_XC18_TC138_a_website_that_says_the_shared_name_today_stays_its_website(phone):
    phone.fetch(called("cdsl", ALPHA))
    second(phone, ALPHA)
    phone.now += NEXT_DAY
    found = second(phone, ALPHA, cdsl=FAILS)
    assert (found.given_by["company"], found.said_on["company"], found.older) == ("nsdl", d(21), ())
    found = phone.fetch(called("bse", BETA, SECOND), called("nsdl", ALPHA, SECOND), isin=SECOND, cdsl=FAILS)
    assert found.facts.company == ALPHA, "one that says it does not take the place of the silent one"
    assert name_of(phone, ISIN) == (ALPHA, "cdsl", "2026-12-20")


def test_FEAT237_XC18_TC138_a_bond_that_no_website_named_shows_the_shared_name_without_a_website(phone):
    phone.fetch(called("cdsl", ALPHA))
    found = phone.fetch(says("bse", isin=SECOND, coupon_percent=Decimal(9)), isin=SECOND)
    assert (found.facts.company, "company" in found.given_by, "company" in found.said_on) == (ALPHA, False, False)
    assert found.older == ()


def test_FEAT237_XC18_TC138_of_two_silent_websites_each_bond_keeps_its_own(phone):
    phone.fetch(called("cdsl", ALPHA))
    phone.now += NEXT_DAY
    second(phone, ALPHA)
    silent = {"cdsl": FAILS, "nsdl": FAILS}
    assert phone.fetch(called("bse", BETA), **silent).given_by["company"] == "cdsl"
    assert phone.fetch(called("bse", BETA, SECOND), isin=SECOND, **silent).given_by["company"] == "nsdl"


def test_FEAT237_XC18_TC138_a_silent_website_keeps_only_the_name_of_its_own_issuer(phone):
    phone.fetch(called("cdsl", "Other Limited", "INE111Y01234"), isin="INE111Y01234")
    phone.fetch(called("bse", ALPHA))
    assert second(phone, cdsl=FAILS).facts.company == BETA


def test_FEAT237_XC18_TC138_a_bond_of_another_issuer_and_an_empty_one_are_left_alone(phone):
    other, empty = "INE111Y01234", "INE000X05015"
    phone.fetch(called("cdsl", "Other Limited", other), isin=other)
    phone.fetch(called("cdsl", ALPHA))
    phone.run(
        "INSERT INTO bond_instrument (id, isin, issuer_company_id, created_at, updated_at)"
        " SELECT ?, ?, issuer_company_id, last_fetched_at, last_fetched_at FROM bond_instrument WHERE isin = ?",
        new_id(1),
        empty,
        ISIN,
    )
    second(phone)
    assert name_of(phone, other)[:2] == ("Other Limited", "cdsl")
    assert phone.rows("SELECT field_sources, field_days FROM bond_instrument WHERE isin = ?", empty) == [(None, None)]


def test_FEAT237_XC18_TC138_a_new_bond_waits_for_the_silent_website_of_the_name(phone):
    phone.fetch(called("cdsl", ALPHA))
    found = phone.fetch(called("bse", BETA, SECOND), isin=SECOND, cdsl=FAILS)
    assert (found.facts.company, "company" in found.given_by, found.older) == (ALPHA, False, ())
    assert phone.fetch(called("bse", BETA, SECOND), isin=SECOND).facts.company == BETA, "CDSL does not know this bond"


def test_FEAT237_XC18_TC138_the_shown_website_changes_its_name_also_beside_a_silent_one(phone):
    phone.fetch(called("bse", ALPHA))
    assert phone.fetch(called("bse", BETA), cdsl=FAILS).facts.company == BETA
    assert phone.fetch(called("nsdl", ALPHA), bse=FAILS).facts.company == BETA, "silent itself, nobody else changes it"
    assert phone.fetch(called("nsdl", ALPHA), says("bse")).facts.company == ALPHA, "it answered without a name"


def test_FEAT237_XC18_TC138_the_shown_website_goes_before_an_earlier_one(phone):
    phone.fetch(called("cdsl", ALPHA))
    for _ in range(2):
        found = phone.fetch(called("nsdl", BETA), called("cdsl", ALPHA))
        assert (found.facts.company, found.given_by["company"]) == (ALPHA, "cdsl"), "NSDL stands before CDSL"
    assert phone.history("company_name") == []
    assert phone.fetch(called("nsdl", BETA)).facts.company == BETA, "CDSL answered without this bond"


def test_FEAT237_XC18_TC138_the_first_website_that_says_the_name_is_shown(phone):
    phone.fetch(called("cdsl", ALPHA))
    phone.now += NEXT_DAY
    found = phone.fetch(called("bse", ALPHA), cdsl=FAILS)
    assert (found.given_by["company"], found.said_on["company"], found.older) == ("cdsl", d(20), ())
    found = phone.fetch(called("nsdl", "ALPHA LTD"), called("bse", ALPHA), cdsl=FAILS)
    assert (found.facts.company, found.given_by["company"], found.said_on["company"]) == (ALPHA, "nsdl", d(21))
    assert phone.history("company_name") == []


def test_FEAT237_XC18_TC138_an_agency_gives_no_name_and_nobody_waits_for_it(phone):
    phone.fetch(called("grip", ALPHA))
    phone.run("UPDATE bond_instrument SET field_sources = json_remove(field_sources, '$.company_name')")
    found = phone.fetch(called("crisil", "Gamma Limited"), called("ezbond", ALPHA), care=FAILS)
    assert (found.facts.company, found.given_by["company"]) == (ALPHA, "ezbond")
    phone.run("UPDATE bond_instrument SET field_sources = json_set(field_sources, '$.company_name', 'care')")
    assert phone.fetch(called("ezbond", BETA), care=FAILS).facts.company == BETA


def test_FEAT237_XC18_TC138_an_agency_is_never_shown_as_the_website_of_the_name(phone):
    phone.fetch(called("grip", ALPHA))
    phone.run("UPDATE bond_instrument SET field_sources = json_set(field_sources, '$.company_name', 'care')")
    found = phone.fetch(says("bse"))
    assert (found.facts.company, "company" in found.given_by, found.older) == (ALPHA, False, ())


def of_the_old_app(phone, *isins):
    """Bonds as the first start leaves them: every fact is of the old app."""
    for isin in isins:
        phone.fetch(called("cdsl", ALPHA, isin), isin=isin)
    phone.run("""UPDATE bond_instrument SET field_sources = '{"all": "oldApp"}', field_days = NULL""")


def test_FEAT237_XC18_TC138_a_name_of_the_old_app_waits_for_nobody(phone):
    of_the_old_app(phone, ISIN, SECOND)
    found = phone.fetch(called("bse", BETA), cdsl=FAILS)
    assert (found.facts.company, found.given_by["company"]) == (BETA, "bse")


def test_FEAT237_XC18_TC138_a_cleared_bond_of_the_old_app_waits_like_any_other(phone):
    of_the_old_app(phone, ISIN, SECOND)
    phone.fetch(called("nsdl", BETA))
    assert name_of(phone, SECOND)[0] == BETA
    found = phone.fetch(called("bse", "Gamma Limited", SECOND), isin=SECOND, cdsl=FAILS)
    assert (found.facts.company, "company" in found.given_by, found.older) == (BETA, False, ())
    found = second(phone, BETA)
    assert (found.given_by["company"], name_of(phone, ISIN)[:2]) == ("nsdl", (BETA, "nsdl"))


def test_FEAT237_XC18_TC138_a_late_fetch_of_a_cleared_bond_shows_no_website(phone):
    """While the websites answer, the first start brings both bonds of the old app, and the other one gets a new name."""

    def meanwhile():
        of_the_old_app(phone, ISIN, SECOND)
        phone.fetch(called("nsdl", BETA))

    found = phone.fetch(isin=SECOND, bse=lambda: meanwhile() or called("bse", "Gamma Limited", SECOND))
    assert name_of(phone, SECOND)[0] == BETA
    assert (found.facts.company, "company" in found.given_by, found.older) == (BETA, False, ())


def test_FEAT237_XC18_TC138_without_the_bond_that_shows_a_website_the_name_is_of_the_old_app_again(phone):
    of_the_old_app(phone, ISIN, SECOND)
    phone.fetch(called("nsdl", BETA))
    with phone.database.write("fetch") as conn:
        assert repository.drop_bond(conn, repository.bond_id(conn, ISIN))
    found = phone.fetch(called("bse", "Gamma Limited", SECOND), isin=SECOND, cdsl=FAILS)
    assert (found.facts.company, found.given_by["company"]) == ("Gamma Limited", "bse")


def test_FEAT237_XC18_TC138_a_name_of_the_old_app_that_nobody_says_is_marked_as_old(phone):
    of_the_old_app(phone, ISIN, SECOND)
    found = phone.fetch(says("bse"))
    assert (found.facts.company, "company" in found.older) == (ALPHA, True)


def test_FEAT237_XC18_TC138_a_name_that_nobody_says_today_stays_and_is_marked_as_old(phone):
    phone.fetch(called("cdsl", ALPHA))
    phone.now += NEXT_DAY
    found = phone.fetch(says("cdsl"), says("bse"))
    assert (found.facts.company, found.given_by["company"], found.said_on["company"]) == (ALPHA, "cdsl", d(20))
    assert found.older == ("company",)


@pytest.mark.parametrize("old_app", [False, True], ids=["of a website", "of the old app"])
def test_FEAT237_XC18_TC138_a_cleared_bond_is_not_marked_as_old(phone, old_app):
    if old_app:
        of_the_old_app(phone, ISIN, SECOND)
    else:
        phone.fetch(called("cdsl", ALPHA))
    second(phone)
    found = phone.fetch(says("bse", issuer_type="ncd"), cdsl=FAILS)
    assert (found.facts.company, "company" in found.given_by, found.older) == (BETA, False, ())


def test_FEAT237_XC18_TC138_a_name_left_out_by_B1_makes_no_website_silent(engine):
    """Another company in the Portfolio has the name: the next website after the one that said it decides."""
    other = "INE111Y01234"
    engine.saved(whole_bond("nsdl", isin=other, company="Taken Limited"), isin=other)
    phone = engine.phone
    phone.fetch(called("cdsl", ALPHA))
    found = phone.fetch(called("nsdl", "Taken Limited"), called("bse", BETA), cdsl=FAILS)
    assert found.facts.company == ALPHA, "CDSL is silent, and it stands before BSE"
    found = phone.fetch(called("nsdl", "Taken Limited"), called("cdsl", "Taken Limited"), called("bse", BETA))
    assert (found.facts.company, found.given_by["company"]) == (BETA, "bse")


def test_FEAT237_XC18_TC138_an_empty_name_is_filled_by_the_first_that_answers(phone):
    phone.fetch(says("bse"))
    found = phone.fetch(called("bse", BETA), called("grip", ALPHA), cdsl=FAILS)
    assert (found.facts.company, found.given_by["company"]) == (BETA, "bse")


FAULT = web_double.Response(503, text="Try again later")
NSE_BOND = nse_ratings.IN_FILE


def nse(ratings=None, bonds=nse_ratings.REPORTS):
    """What the reader of NSE makes of its two pages."""
    rows = [nse_ratings.row(CompanyName=BETA)] if ratings is None else ratings
    return lambda: ask("nse", Subject(NSE_BOND), nse_ratings.website(rows, reports=bonds))[0]


def test_FEAT237_XC18_TC138_nse_is_silent_for_the_name_only_without_its_ratings_page(phone):
    def beside(page):
        return phone.fetch(called("bse", "Gamma Limited", NSE_BOND), isin=NSE_BOND, nse=page).facts.company

    other = NSE_BOND[:9] + "999"
    phone.fetch(called("bse", ALPHA, other), isin=other)
    assert beside(nse(ratings=FAULT)) == ALPHA, "the bond file came, the page with the name did not"
    assert beside(nse(bonds=FAULT)) == BETA, "the page with the name came, the bond file did not"
    assert beside(nse(ratings=FAULT)) == BETA, "the shown website is silent"


def test_FEAT237_XC18_TC138_nse_without_its_bond_file_answers_for_the_name(phone):
    """Its ratings page does not know the bond, so NSE fails as a whole, but not for the name."""
    other = NSE_BOND[:9] + "999"
    phone.fetch(called("nsdl", ALPHA, other), isin=other)
    found = phone.fetch(called("bse", BETA, NSE_BOND), isin=NSE_BOND, nse=nse(ratings=[], bonds=FAULT))
    assert found.facts.company == BETA


def test_FEAT237_XC18_TC138_the_details_page_of_cdsl_comes_and_goes_with_one_name(phone):
    """Its two pages write the company in two ways: "REC LIMITED" and the old name of the company."""
    short = ask(cdsl.NAME, cdsl.BOND, cdsl.website(only_the("summary.html")))[0]
    both = ask(cdsl.NAME, cdsl.BOND, cdsl.website())[0]
    for answer in (both, short, both, short):
        found = phone.fetch(answer, isin=cdsl.BOND.isin)
        assert (found.facts.company, found.given_by["company"]) == ("REC LIMITED", "cdsl")
    assert phone.history("company_name") == []
    details = ask(cdsl.NAME, cdsl.BOND, cdsl.website(only_the("details.html")))[0]
    assert (details.company, details.series) == (None, "114"), "its short page cannot be read"


def test_FEAT237_XC18_TC138_cdsl_without_its_short_page_is_silent_for_the_name(phone):
    """The details page answers, and the short one came without its labels: BSE must not bring its name in."""
    phone.fetch(called("cdsl", ALPHA))
    details = ask(cdsl.NAME, cdsl.BOND, cdsl.website(only_the("details.html")))[0]
    found = phone.fetch(replace(details, isin=ISIN), called("bse", BETA))
    assert (found.facts.company, found.given_by["company"], found.facts.series) == (ALPHA, "cdsl", "114")
    assert phone.fetch(says("cdsl"), called("bse", BETA)).facts.company == BETA, "it answered without a name"


def test_FEAT237_XC18_TC138_cdsl_with_another_bond_on_its_short_page_is_not_silent():
    def other(file, page):
        return page.replace(cdsl.BOND.isin, "INE000A00006") if file == "summary.html" else page

    facts = ask(cdsl.NAME, cdsl.BOND, cdsl.website(other))[0]
    assert (facts.company, facts.series, facts.unread) == (None, "114", frozenset())


@pytest.mark.parametrize("order", list(itertools.permutations(range(4))), ids=lambda order: "".join(map(str, order)))
def test_FEAT237_XC18_TC138_no_order_of_four_bonds_takes_a_name_back(phone, order):
    """Three websites give each bond three names; each fails and comes back, and each bond is removed once."""
    chance = random.Random(repr(order))  # noqa: S311 - a fixed seed, no secret
    isins = [f"INE000X0{number}019" for number in range(4)]
    sites = {"nsdl": "Gamma Limited", "cdsl": ALPHA, "bse": BETA}
    names = []

    def look(isin):
        silent = dict.fromkeys(chance.sample(list(sites), chance.randrange(3)), FAILS)
        said = [called(site, name, isin) for site, name in sites.items() if site not in silent]
        names.append(phone.fetch(*said, isin=isin, **silent).facts.company)

    for place in order:
        look(isins[place])
    for place in order:
        with phone.database.write("fetch") as conn:
            assert repository.drop_bond(conn, repository.bond_id(conn, isins[place]))
        for isin in chance.sample(isins, 4):
            look(isin)
    place = [list(sites.values()).index(name) for name in names]
    assert place == sorted(place, reverse=True), "only to a website that stands before, and never back"


# (2) a website whose page with the warnings cannot be read


def only_the(name):
    """CDSL with one page; in place of the other one comes its search form."""
    return lambda file, page: page if file == name else "<html>search</html>"


QUARTERLY = Subject(SAME_BONDS["quarterly"][0])
NOT_FOUND = web_double.Response(400, text="No Record Found")
ON_THE_BOND_PAGE = frozenset({"secured", "payment_rank", "no_end_date", "maturity_on"})
WHOLE_ANSWER = "without this page the website gives no answer at all"
PAGES = {  # what a website cannot say without this page
    "indiabondinfo": {
        "issuer": WHOLE_ANSWER,
        "instrument": ON_THE_BOND_PAGE,
        "coupon": frozenset({"can_end_early", "call_days"}),
        "ratings": frozenset(),
        "listing": frozenset(),
    },
    "cdsl": {"summary": frozenset({"company"}), "details": NO_WARNINGS},
    "nse": {
        "reports": frozenset({"no_end_date"}),
        "bonds": frozenset({"no_end_date"}),
        "ratings": frozenset({"company"}),
    },
    "bondcentral": {"security": WHOLE_ANSWER},
    "indiabonds": {"search": WHOLE_ANSWER, "bond": WHOLE_ANSWER},
    "nsdl": {"search": WHOLE_ANSWER},
    "bse": {"bonds": WHOLE_ANSWER},
    "grip": {"bond": WHOLE_ANSWER},
    "ezbond": {"list": WHOLE_ANSWER, "bond": WHOLE_ANSWER},
    "goldenpi": {"bond": WHOLE_ANSWER},
}
WHOLE = {  # a bond and every page of it
    "indiabondinfo": (QUARTERLY, india_bond_info("quarterly")),
    "cdsl": (cdsl.BOND, cdsl.website()),
    "nse": (Subject(NSE_BOND), nse_ratings.website([nse_ratings.row()])),
}


def without(website, page, missing):
    """The answers of a website with this answer in place of one page."""
    path, answer = engine_of(website).config.pages[page].path, WHOLE[website][1]

    def is_it(request):  # the bond file of NSE has a new name every day
        return request.url.path.endswith(".csv") if "{" in path else request.url.path == path

    return lambda request: missing if is_it(request) else answer(request)


def test_FEAT237_XC18_TC139_the_table_names_every_page_of_every_website():
    asked = {name: set(one.config.pages) for name, one in READY.items() if one.config.role == "facts"}
    assert {name: set(pages) for name, pages in PAGES.items()} == asked, "a new page: which warning does it hold?"
    alone = {name for name, pages in PAGES.items() if set(pages.values()) == {WHOLE_ANSWER}}
    assert alone | set(WHOLE) == set(PAGES)
    for name, (bond, answer) in WHOLE.items():
        assert ask(name, bond, answer)[0].unread == frozenset(), name


@pytest.mark.parametrize("missing", ["fault", "No Record Found", "another page"])
@pytest.mark.parametrize(("website", "page"), [(name, page) for name in WHOLE for page in PAGES[name]])
def test_FEAT237_XC18_TC139_each_website_says_what_it_cannot_read_without_a_page(website, page, missing):
    """A website that fails as a whole is silent for everything, so it says enough too."""
    gone = {
        "fault": FAULT,
        "No Record Found": html(missing, engine_of(website).config.not_found_status or 200),
        "another page": html("<html>new</html>"),
    }[missing]
    try:
        facts, _ = ask(website, WHOLE[website][0], without(website, page, gone))
    except SourceFailed:
        return
    told = PAGES[website][page]
    assert facts is None if told == WHOLE_ANSWER else facts.unread == told


def test_FEAT237_XC18_TC139_a_website_answers_without_one_of_its_pages():
    """So that the table is not proved only by websites that fail as a whole."""
    found = {
        (website, page): ask(website, WHOLE[website][0], without(website, page, missing))[0].unread
        for website, page, missing in (
            ("indiabondinfo", "instrument", NOT_FOUND),
            ("indiabondinfo", "coupon", NOT_FOUND),
            ("cdsl", "details", html("No Record Found")),
            ("nse", "bonds", FAULT),
            ("nse", "ratings", FAULT),
        )
    }
    assert found == {(website, page): PAGES[website][page] for website, page in found}


@pytest.mark.parametrize("missing", ["fault", "No Record Found", "another page"])
@pytest.mark.parametrize("website", [name for name in PAGES if name not in WHOLE])
def test_FEAT237_XC18_TC139_a_website_with_one_page_gives_nothing_without_it(website, missing):
    gone = {
        "fault": FAULT,
        "No Record Found": html(missing, engine_of(website).config.not_found_status or 200),
        "another page": html("<html>new</html>"),
    }[missing]
    try:
        assert ask(website, Subject(sellers.LOW), lambda request: gone)[0] is None
    except SourceFailed:
        return


@pytest.mark.parametrize("website", ["indiabonds", "ezbond"])
def test_FEAT237_XC18_TC139_a_listed_bond_without_its_page_fails_as_a_whole(website):
    """The page of the search came and names the bond; only the page of the bond is missing."""
    with pytest.raises(SourceFailed):
        ask(website, Subject(sellers.LOW), sellers.website(website, "low_rating", "No Record Found"))


@pytest.mark.parametrize(
    ("name", "warning", "other", "page"),
    [
        ("secured", False, True, "instrument"),
        ("payment_rank", "perpetual", "senior", "instrument"),
        ("can_end_early", True, False, "coupon"),
    ],
)
def test_FEAT237_XC18_TC139_india_bond_info_is_silent_for_the_warnings_of_a_missing_page(
    phone, name, warning, other, page
):
    isin = QUARTERLY.isin
    missing = ask("indiabondinfo", QUARTERLY, without("indiabondinfo", page, NOT_FOUND))[0]
    taken_back = says("bondcentral", isin=isin, **{name: other})
    phone.fetch(says("bondcentral", isin=isin, **{name: warning}), isin=isin)
    assert getattr(phone.fetch(missing, taken_back, isin=isin).facts, name) == warning
    there = says("indiabondinfo", isin=isin)
    assert getattr(phone.fetch(there, taken_back, isin=isin).facts, name) == other


def test_FEAT237_XC18_TC139_a_call_day_stays_while_the_coupon_page_is_missing(phone):
    def call(website, year):
        return says(website, can_end_early=True, call_days=(d(1, 6, year),))

    phone.fetch(call("indiabondinfo", 2028))
    missing = says("indiabondinfo", unread=frozenset({"can_end_early", "call_days"}))
    assert phone.fetch(missing, call("cdsl", 2030)).facts.call_days == (d(1, 6, 2028),)
    sooner = phone.fetch(missing, call("cdsl", 2027)).facts.call_days
    assert sooner == (d(1, 6, 2028),), "changed in 0.15.0: a sooner day counted"


@pytest.mark.parametrize(
    ("said", "shown"),
    [
        ({"maturity_on": d(1, 1, 2030)}, (d(1, 1, 2031), None, "indiabondinfo")),
        ({"maturity_on": d(1, 1, 2032)}, (d(1, 1, 2031), None, "indiabondinfo")),  # changed in 0.15.0
        ({"no_end_date": True}, (None, True, "nsdl")),
    ],
    ids=["earlier", "later", "no end date"],
)
def test_FEAT237_XC18_TC134_an_end_date_stays_while_the_page_of_the_bond_is_missing(phone, said, shown):
    """India Bond Info without its instrument page is silent for the end date it gave (XC-18 (5))."""
    phone.fetch(says("indiabondinfo", maturity_on=d(1, 1, 2031)))
    found = phone.fetch(says("indiabondinfo", unread=ON_THE_BOND_PAGE), says("nsdl", **said))
    assert (found.facts.maturity_on, found.facts.no_end_date, found.given_by["maturity_on"]) == shown
    earlier = says("nsdl", maturity_on=d(1, 1, 2030))
    assert phone.fetch(says("indiabondinfo"), earlier).facts.maturity_on == d(1, 1, 2030), "the page came back"


def test_FEAT237_XC18_TC134_no_end_date_shows_behind_a_day(phone):
    """India Bond Info is silent for its end date: the first website in the order says a day, the next "no end date"."""
    phone.fetch(says("indiabondinfo", maturity_on=d(1, 1, 2031)))
    missing = says("indiabondinfo", unread=ON_THE_BOND_PAGE)
    found = phone.fetch(missing, says("nsdl", maturity_on=d(1, 1, 2032)), says("bse", no_end_date=True))
    assert (found.facts.maturity_on, found.facts.no_end_date, found.given_by["maturity_on"]) == (None, True, "bse")


@pytest.mark.parametrize(
    ("name", "warning", "other"),
    [("secured", False, True), ("can_end_early", True, False)],
)
def test_FEAT237_XC18_TC139_a_page_that_cannot_be_read_takes_no_warning_back(phone, name, warning, other):
    phone.fetch(says("indiabondinfo", **{name: warning}))
    taken_back = says("indiabondinfo", **{name: other})
    found = phone.fetch(taken_back, says("cdsl", unread=NO_WARNINGS, coupon_percent=Decimal(8)))
    assert (getattr(found.facts, name), found.facts.coupon_percent) == (warning, Decimal(8))
    assert getattr(phone.fetch(taken_back, says("cdsl")).facts, name) is other


def test_FEAT237_XC18_TC139_a_date_read_from_a_short_page_does_not_end_a_bond_without_an_end(phone):
    phone.fetch(says("cdsl", no_end_date=True))
    dated = {"maturity_on": d(19, 1, 2031)}
    assert phone.fetch(says("cdsl", unread=NO_WARNINGS, **dated)).facts.no_end_date
    assert phone.fetch(says("cdsl", **dated)).facts.maturity_on == d(19, 1, 2031)


def test_FEAT237_XC18_TC139_every_other_fact_of_the_short_page_is_used(phone):
    phone.fetch(says("cdsl", coupon_percent=Decimal(9), payout_cycle="monthly"))
    found = phone.fetch(says("cdsl", unread=NO_WARNINGS, coupon_percent=Decimal(8)), says("bse", payout_cycle="annual"))
    assert (found.facts.coupon_percent, found.facts.payout_cycle, found.older) == (Decimal(8), "annual", ())


# (3) a rating agency is asked only when a website names the company


def test_FEAT237_XC18_TC140_the_facts_of_an_agency_that_was_not_asked_stay(phone):
    phone.fetch(called("nsdl", ALPHA), says("crisil", coupon_percent=Decimal(9)))
    found = phone.fetch(says("bse", coupon_percent=Decimal(8)))
    assert (found.facts.coupon_percent, found.given_by["coupon_percent"]) == (Decimal(9), "crisil")
    assert phone.history("coupon_percent") == []
    last = (
        "SELECT run_outcome, sources_failed, error_code, error_detail FROM fetch_run ORDER BY started_at DESC LIMIT 1"
    )
    assert phone.rows(last) == [("succeeded", 0, None, None)]
    asked = "SELECT count(*) FROM source_snapshot s JOIN data_source d ON d.id = s.data_source_id WHERE d.source_code = 'crisil'"
    assert phone.rows(asked) == [(1,)], "only the first Fetch asked it"
    found = phone.fetch(called("nsdl", ALPHA), says("bse", coupon_percent=Decimal(8)))
    assert found.facts.coupon_percent == Decimal(8), "asked, and it does not know the bond"


def test_FEAT237_XC18_TC140_an_agency_that_was_not_asked_changes_no_error(phone):
    assert phone.fetch() is None
    with pytest.raises(UpstreamFailed):
        phone.fetch(nsdl=FAILS)
    assert phone.rows("SELECT run_outcome, error_code FROM fetch_run ORDER BY started_at") == [
        ("succeeded", None),
        ("failed", "fetchFailed"),
    ]


# (4) and (5) two rules that had no test


@pytest.mark.parametrize("source", ["", "oldApp"])
def test_FEAT237_XC18_TC141_a_warning_of_the_old_app_is_replaced_by_what_a_website_says(source):
    warned = {"secured": False, "can_end_early": True, "payment_rank": "perpetual", "no_end_date": True}
    sources = dict.fromkeys(("secured", "can_end_early", "payment_rank", "maturity_on"), source)
    stored = joining.Stored(SourceFacts("stored", ISIN, **warned), sources, fetched=True)
    said = {"secured": True, "can_end_early": False, "payment_rank": "senior", "maturity_on": d(19, 1, 2031)}
    found = joining.join(stored, [says("nsdl", **said)], d(20), 1)
    assert {name: getattr(found.facts, name) for name in said} == said
    assert (found.facts.no_end_date, set(found.sources.values())) == (None, {"nsdl"})


def test_FEAT237_XC18_TC142_a_website_moves_its_own_call_day_later(phone):
    def call(website, year):
        return says(website, can_end_early=True, call_days=(d(1, 6, year),))

    phone.fetch(says("cdsl", can_end_early=True))
    assert phone.fetch(call("nsdl", 2028), cdsl=FAILS).facts.call_days == (d(1, 6, 2028),)
    found = phone.fetch(call("nsdl", 2030), cdsl=FAILS)
    assert (found.facts.call_days, found.given_by["call_days"]) == ((d(1, 6, 2030),), "nsdl")
    assert found.given_by["can_end_early"] == "cdsl"
