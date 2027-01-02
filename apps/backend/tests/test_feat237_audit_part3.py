"""Audit of #699, part 3: probes of the shared company name and of pages that could not be read, and breaks of the code.

Each break is one changed text in a copy of the source; the named tests must turn red there. Never merged."""

import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from pathlib import Path

import pytest
import test_feat009_nse_ratings as nse_ratings
import test_feat237_cdsl as cdsl
from backend.src.features.sync import repository
from backend.src.features.sync.rules import SourceFailed, Subject
from backend.src.shared.ids import new_id
from sources import ROOT, ask, reply
from stored import ISIN, Phone, d, says
from test_feat237_shared_name import (
    ALPHA,
    BETA,
    FAILS,
    FAULT,
    NEXT_DAY,
    NO_WARNINGS,
    NSE_BOND,
    ON_THE_BOND_PAGE,
    QUARTERLY,
    SECOND,
    called,
    name_of,
    nse,
    of_the_old_app,
    only_the,
    without,
)

SYNC = "apps/backend/src/features/sync/"
TESTS = "apps/backend/tests/"
FIRST = ("test_feat237_shared_name.py", "test_feat237_cdsl.py", "test_feat237_stable_facts.py")
GIVEN_UP = 240


@pytest.fixture
def phone(tmp_path, monkeypatch):
    return Phone(tmp_path, monkeypatch)


# probes


@pytest.mark.parametrize(("page", "body"), [("instrument", {"instrumentsVo": None}), ("coupon", {"coupensVo": None})])
def test_FEAT237_XC18_probe_a_page_of_india_bond_info_that_came_empty(page, body):
    """XC-18 (9): the page came and holds nothing. Is the website silent for its warnings?"""
    facts = ask("indiabondinfo", QUARTERLY, without("indiabondinfo", page, reply(body)))[0]
    told = ON_THE_BOND_PAGE if page == "instrument" else frozenset({"can_end_early", "call_days"})
    assert facts.unread == told


def another(file, page):
    """The short page without its labels, the details page with another bond."""
    return "<html>search</html>" if file == "summary.html" else page.replace(cdsl.BOND.isin, "INE000A00006")


def test_FEAT237_XC18_probe_cdsl_cannot_read_its_short_page_and_details_show_another_bond():
    """XC-18 (8)(d): when the short page cannot be read, CDSL is silent for the name."""
    try:
        facts = ask(cdsl.NAME, cdsl.BOND, cdsl.website(another))[0]
    except SourceFailed:
        return
    assert facts is not None, "it says that it does not know the bond, so the name is free for everybody"
    assert "company" in facts.unread


def test_FEAT237_XC18_probe_cdsl_does_not_know_the_bond_and_its_details_page_is_a_search_form():
    """Table of section 11: without its details page CDSL is silent for the warnings."""

    def page_of(file, page):
        return page.replace(cdsl.BOND.isin, "INE000A00006") if file == "summary.html" else "<html>search</html>"

    try:
        facts = ask(cdsl.NAME, cdsl.BOND, cdsl.website(page_of))[0]
    except SourceFailed:
        return
    assert facts is not None
    assert facts.unread >= NO_WARNINGS


def not_this_bond(file, page):
    """Its short page answers about another bond; in place of the details page comes the search form of December 2026."""
    return page.replace(cdsl.BOND.isin, "INE000A00006") if file == "summary.html" else "<html>search</html>"


def cdsl_says(pages):
    return lambda: ask(cdsl.NAME, cdsl.BOND, cdsl.website(pages))[0]


def test_FEAT237_XC18_probe_bse_takes_the_name_of_cdsl_whose_short_page_cannot_be_read(phone):
    """XC-18 (8)(d), the whole way: short page without labels, details page with another bond."""
    phone.fetch(called("cdsl", ALPHA))
    assert phone.fetch(called("bse", BETA), cdsl=cdsl_says(another)).facts.company == ALPHA


def test_FEAT237_XC18_probe_unsecured_stays_while_cdsl_shows_only_its_search_form(phone):
    """Section 11: a website counts as answered for a warning only when the page that holds it answered."""
    phone.fetch(says("indiabondinfo", secured=False))
    taken_back = says("indiabondinfo", secured=True)
    form_alone = says("cdsl", unread=NO_WARNINGS)
    assert phone.fetch(taken_back, form_alone).facts.secured is False, "as the builder's test shows it"
    assert phone.fetch(taken_back, cdsl=cdsl_says(not_this_bond)).facts.secured is False


OLD_CODE = "9fc6e5c11"
ON_THE_OLD_CODE = """
from decimal import Decimal
import pytest
from stored import ISIN, Phone, says

@pytest.fixture
def phone(tmp_path, monkeypatch):
    return Phone(tmp_path, monkeypatch)

def test_hindi(phone):
    phone.fetch(says("cdsl", company="\u0905\u0932\u094d\u092b\u093e"))
    assert phone.rows("SELECT company_name FROM issuer_company WHERE issuer_code = ?", ISIN[3:7])[0][0]

def test_cycle(phone):
    phone.fetch(says("indiabondinfo", payout_cycle="monthly"))
    assert phone.fetch(says("indiabondinfo"), says("bse", payout_cycle="annual")).facts.payout_cycle == "monthly"

def test_unsecured(phone):
    phone.fetch(says("indiabondinfo", secured=False))
    assert phone.fetch(says("indiabondinfo", secured=True)).facts.secured is False
"""


def test_FEAT237_XC18_probe_what_was_so_before_the_change(tmp_path, measured):
    """Only tells: which of the found points the code before this change had too."""
    git = ["git", "archive", "-o", str(tmp_path / "old.tar"), OLD_CODE, "apps/backend", "config", "db", "tools/db-changelog"]
    subprocess.run(git, cwd=ROOT, check=True)  # noqa: S603
    top = tmp_path / "old"
    shutil.unpack_archive(tmp_path / "old.tar", top)
    (top / TESTS / "test_old_code.py").write_text(ON_THE_OLD_CODE, encoding="utf-8")
    told = run_tests(top, TESTS + "test_old_code.py").stdout
    measured("old code | " + json.dumps(re.findall(r"^(?:FAILED|ERROR) .*|\d+ (?:passed|failed).*", told, re.MULTILINE)))
    assert re.search(r"\d+ (passed|failed)", told)


def test_FEAT237_XC18_probe_a_missing_coupon_page_moves_no_payout_cycle(phone):
    """Rule 2 of the issue: does a fact jump when one page of the first website is missing?"""
    phone.fetch(says("indiabondinfo", payout_cycle="monthly", credit_day=19, coupon_percent=Decimal(9)))
    coupon = frozenset({"can_end_early", "call_days"})
    other = says("bse", payout_cycle="annual", credit_day=3, coupon_percent=Decimal(8))
    found = phone.fetch(says("indiabondinfo", unread=coupon), other)
    assert (found.facts.payout_cycle, phone.history("payout_cycle")) == ("monthly", [])


def test_FEAT237_XC18_probe_an_old_app_name_beside_a_bond_that_was_never_fetched(phone):
    of_the_old_app(phone, ISIN)
    phone.run(
        "INSERT INTO bond_instrument (id, isin, issuer_company_id, created_at, updated_at)"
        " SELECT ?, ?, issuer_company_id, last_fetched_at, last_fetched_at FROM bond_instrument WHERE isin = ?",
        new_id(1),
        "INE000X05015",
        ISIN,
    )
    found = phone.fetch(called("bse", BETA), cdsl=FAILS)
    assert (found.facts.company, found.given_by["company"]) == (BETA, "bse")


@pytest.mark.parametrize("code", ["care", "owner", ""])
def test_FEAT237_XC18_probe_an_agency_or_the_owner_is_no_website_of_the_name(phone, code):
    of_the_old_app(phone, ISIN, SECOND)
    change = "UPDATE bond_instrument SET field_sources = json_object('company_name', ?) WHERE isin = ?"
    phone.run(change, code, SECOND)
    assert phone.fetch(called("bse", BETA), cdsl=FAILS).facts.company == BETA


def test_FEAT237_XC18_probe_nse_silent_for_the_name_alone_and_nobody_says_it(phone):
    phone.fetch(called("nse", ALPHA, NSE_BOND), isin=NSE_BOND)
    phone.now += NEXT_DAY
    found = phone.fetch(isin=NSE_BOND, nse=nse(ratings=FAULT))
    assert (found.facts.company, found.given_by["company"], found.said_on["company"]) == (ALPHA, "nse", d(20))
    assert "company" in found.older


def test_FEAT237_XC18_probe_the_same_fetch_again_and_again_changes_nothing(phone):
    phone.fetch(called("cdsl", ALPHA))
    phone.fetch(called("nsdl", ALPHA, SECOND), isin=SECOND)
    seen = set()
    for _ in range(3):
        phone.fetch(called("bse", BETA), cdsl=FAILS)
        phone.fetch(called("bse", BETA, SECOND), isin=SECOND, nsdl=FAILS)
        seen.add((name_of(phone, ISIN), name_of(phone, SECOND)))
    assert seen == {((ALPHA, "cdsl", "2026-12-20"), (ALPHA, "nsdl", "2026-12-20"))}
    assert phone.history("company_name") == []


def test_FEAT237_XC18_probe_the_day_of_the_name_is_the_day_in_india(phone):
    phone.now = dt.datetime(2026, 12, 20, 18, 40, tzinfo=dt.UTC)
    assert phone.fetch(called("cdsl", ALPHA)).said_on["company"] == d(21)
    assert name_of(phone, ISIN) == (ALPHA, "cdsl", "2026-12-21")


def test_FEAT237_XC18_probe_a_very_long_name_is_the_same_name_the_next_day(phone):
    long = "Very Long " * 40
    first = phone.fetch(called("cdsl", long)).facts.company
    assert len(first) <= 120
    found = phone.fetch(called("cdsl", long + "x"), called("bse", BETA))
    assert (found.facts.company, phone.history("company_name")) == (first, [])


def test_FEAT237_XC18_probe_a_name_in_hindi(phone):
    hindi = "अल्फा वित्त"
    found = phone.fetch(called("cdsl", hindi))
    assert found.facts.company == hindi
    assert name_of(phone, ISIN)[0] == hindi, "the name that the form shows is stored"


def test_FEAT237_XC18_probe_two_names_in_hindi_are_two_names(phone):
    phone.fetch(called("cdsl", ALPHA))
    phone.fetch(called("cdsl", "अल्फा वित्त"))
    found = phone.fetch(called("cdsl", "बीटा बैंक"))
    assert found.facts.company == "बीटा बैंक"


def test_FEAT237_XC18_probe_a_second_bond_never_takes_the_danger_of_the_first(phone):
    """A new name on another bond changes the name alone: every other column and sentence of the first bond stays."""
    from stored import rated

    phone.fetch(says("cdsl", rated("D", "care", d(1)), company=ALPHA, secured=False, maturity_on=d(1, 1, 2031)))
    columns = "is_secured, maturity_on, last_fetched_at, json_remove(field_sources, '$.company_name')"
    before = phone.rows(f"SELECT {columns} FROM bond_instrument WHERE isin = ?", ISIN), phone.ratings()  # noqa: S608
    phone.fetch(called("nsdl", BETA, SECOND), isin=SECOND)
    after = phone.rows(f"SELECT {columns} FROM bond_instrument WHERE isin = ?", ISIN), phone.ratings()  # noqa: S608
    assert before == after
    found = phone.fetch(called("bse", BETA), cdsl=FAILS)
    assert (found.rating.grade, found.facts.secured, found.facts.company) == ("D", False, BETA)


def test_FEAT237_XC18_probe_all_answers_silent_keep_the_name_of_both_bonds(phone):
    phone.fetch(called("cdsl", ALPHA))
    phone.fetch(called("nsdl", ALPHA, SECOND), isin=SECOND)
    fails = dict.fromkeys(("indiabondinfo", "nsdl", "cdsl", "nse", "bse"), SourceFailed("blocked"))
    found = phone.fetch(says("ezbond", coupon_percent=Decimal(9)), **fails)
    assert (found.facts.company, found.given_by["company"]) == (ALPHA, "cdsl")
    assert "company" in found.older


def test_FEAT237_XC18_probe_a_hundred_bonds_of_one_issuer_get_the_new_name(phone):
    isins = [f"INE000X{number:05d}" for number in range(100)]
    for isin in isins:
        phone.fetch(called("cdsl", ALPHA, isin), isin=isin)
    phone.fetch(called("nsdl", BETA, isins[0]), isin=isins[0])
    with phone.database.read() as conn:
        found = repository.read_bonds(conn, isins)
    assert {one.facts.company for one, _ in found.values()} == {BETA}
    assert {one.sources.get("company") for one, _ in found.values()} == {None, "nsdl"}


def test_FEAT237_XC18_probe_nse_answers_are_told_apart():
    """Bond file and ratings page: each of the nine pairs of fault, without the bond, with the bond."""
    bonds = {"fault": {"reports": FAULT}, "none": {"file": nse_ratings.FILE.split("\n")[0] + "\n"}, "bond": {}}
    rated = {"fault": FAULT, "none": [], "bond": [nse_ratings.row(CompanyName=BETA)]}
    told = {}
    for bond, change in bonds.items():
        for row, page in rated.items():
            try:
                facts = ask("nse", Subject(NSE_BOND), nse_ratings.website(page, **change))[0]
                told[bond, row] = None if facts is None else set(facts.unread)
            except SourceFailed as failure:
                told[bond, row] = "fails, answered " + str(sorted(failure.answered))
    assert told == {
        ("fault", "fault"): "fails, answered []",
        ("fault", "none"): "fails, answered ['company']",
        ("fault", "bond"): {"no_end_date"},
        ("none", "fault"): "fails, answered []",
        ("none", "none"): None,
        ("none", "bond"): set(),
        ("bond", "fault"): {"company"},
        ("bond", "none"): set(),
        ("bond", "bond"): set(),
    }


# breaks: name, file, old text, new text

BREAKS = {
    "control, nothing broken": ("storing.py", "", ""),
    "storing: an agency nobody asked is not silent": (
        "storing.py",
        "return self.not_asked | self.failures().keys()",
        "return frozenset(self.failures())",
    ),
    "storing: an agency nobody asked counts as failed": (
        "storing.py",
        "return {code: one for code, one in self.outcomes.items() if isinstance(one, SourceFailed)}",
        "return {c: o for c, o in self.outcomes.items() if isinstance(o, SourceFailed)}"
        ' | dict.fromkeys(self.not_asked, SourceFailed("timeout"))',
    ),
    "storing: a failed website never answered for the name": (
        "storing.py",
        'return "company" in said.answered',
        "return False",
    ),
    "storing: a failed website always answered for the name": (
        "storing.py",
        'return "company" in said.answered',
        "return True",
    ),
    "storing: a website without the bond is silent for the name": (
        "storing.py",
        'return said is None or "company" not in said.unread',
        'return said is not None and "company" not in said.unread',
    ),
    "storing: an unread page of the name is not silent": (
        "storing.py",
        'return said is None or "company" not in said.unread',
        "return True",
    ),
    "storing: an agency is waited for": (
        "storing.py",
        "if code not in steady.RATERS and not answered_name(one)]",
        "if not answered_name(one)]",
    ),
    "storing: a late Fetch shows the old website of the name": (
        "storing.py",
        "join(steady.with_own_name_giver(late, of_old_app=of_old_app), ",
        "join(late, ",
    ),
    "storing: a cleared bond reads oldApp again": (
        "storing.py",
        "known = steady.with_own_name_giver(known, of_old_app=of_old_app)",
        "known = known",
    ),
    "storing: nobody clears the other bonds": ("storing.py", "repository.clear_name_giver(conn, company)", "pass"),
    "storing: the new name is not used for the answer": ("storing.py", "name = giver.company\n", "pass\n"),
    "storing: another writing is another name": (
        "storing.py",
        "if company_key(giver.company) == company_key(name):\n                break",
        "if giver.company == name:\n                break",
    ),
    "storing: a name left out by B1 is forgotten": ("storing.py", "left_out.append(giver)", "pass"),
    "storing: the other way round through the order": (
        "storing.py",
        "list(fetched.outcomes), []",
        "list(fetched.outcomes)[::-1], []",
    ),
    "storing: what is said of another name stays in the answers": (
        "storing.py",
        "known, answers = steady.with_only_this_name(known, name, silent, order, answers)",
        "known = known",
    ),
    "repository: every name is one of the old app": (
        "repository.py",
        'return "oldApp" in shown and shown <= {*NO_WEBSITE, *RATERS}',
        'return "oldApp" in shown',
    ),
    "repository: a name without a website is one of the old app": (
        "repository.py",
        'return "oldApp" in shown and shown <= {*NO_WEBSITE, *RATERS}',
        "return shown <= {*NO_WEBSITE, *RATERS}",
    ),
    "repository: an agency counts as a website of the name": (
        "repository.py",
        "shown <= {*NO_WEBSITE, *RATERS}",
        "shown <= {*NO_WEBSITE}",
    ),
    "repository: a bond that was never fetched hides the old app": (
        "repository.py",
        "conn.execute(statements.SHOWN_FOR_THE_NAME, (company,)) if code}",
        "conn.execute(statements.SHOWN_FOR_THE_NAME, (company,))}",
    ),
    "statements: all is not read": (
        "statements.py",
        "coalesce(json_extract(field_sources, '$.company_name'), json_extract(field_sources, '$.all'))",
        "json_extract(field_sources, '$.company_name')",
    ),
    "statements: the names of every issuer are read": (
        "statements.py",
        'FROM bond_instrument WHERE issuer_company_id = ?"\n)\nCLEAR',
        'FROM bond_instrument WHERE ? IS NOT NULL"\n)\nCLEAR',
    ),
    "statements: the day of the name stays": (
        "statements.py",
        "field_days = json_remove(field_days, '$.company_name')",
        "field_days = field_days",
    ),
    "statements: the website of the name stays": (
        "statements.py",
        "field_sources = json_remove(field_sources, '$.company_name')",
        "field_sources = field_sources",
    ),
    "statements: the bonds of every issuer are cleared": (
        "statements.py",
        "'$.company_name') WHERE issuer_company_id = ?",
        "'$.company_name') WHERE ? IS NOT NULL",
    ),
    "cdsl: the short page is never missed": (
        "gateways/cdsl/read.py",
        'in summary else frozenset({"company"})',
        "in summary else frozenset()",
    ),
    "cdsl: another bond on the short page gives its name": (
        "gateways/cdsl/read.py",
        "full(details, summary if in_summary else None, subject, config)",
        "full(details, summary, subject, config)",
    ),
    "cdsl: the details page is never missed": (
        "gateways/cdsl/read.py",
        "unread=ON_THE_DETAILS_PAGE,",
        "unread=frozenset(),",
    ),
    "cdsl: the details page holds no call day": ("gateways/cdsl/read.py", '"call_days", "no_end_date"}', '"no_end_date"}'),
    "cdsl: the whole address is the name": ("gateways/cdsl/read.py", '.partition("\\n")[0])', ")"),
    "india bond info: no page is ever missed": ("gateways/indiabondinfo/read.py", "if pages[page] is None for", "if False for"),
    "india bond info: the page of the bond holds no end date": (
        "gateways/indiabondinfo/read.py",
        '"no_end_date", "maturity_on"}',
        '"no_end_date"}',
    ),
    "india bond info: the coupon page holds no call day": (
        "gateways/indiabondinfo/read.py",
        '{"can_end_early", "call_days"}',
        '{"can_end_early"}',
    ),
    "nse: the ratings page is never missed": (
        "gateways/nse/read.py",
        'replace(bond, unread=frozenset({"company"})) if failed else bond',
        "bond",
    ),
    "nse: the ratings page is always missed": (
        "gateways/nse/read.py",
        'replace(bond, unread=frozenset({"company"})) if failed else bond',
        'replace(bond, unread=frozenset({"company"}))',
    ),
    "nse: the bond file is never missed": (
        "gateways/nse/read.py",
        'replace(rated, unread=frozenset({"no_end_date"})) if failed else rated',
        "rated",
    ),
    "nse: without its ratings page it answered for the name": (
        "gateways/nse/read.py",
        'frozenset() if isinstance(rated, SourceFailed) else frozenset({"company"})',
        'frozenset({"company"})',
    ),
    "steady: a silent shown website does not hold the name": ("steady.py", "    if own in silent:\n        return None\n", ""),
    "steady: the shown website has no first word": (
        "steady.py",
        "    if mine := next((one for one in told if one.source == own), None):\n        return mine\n",
        "",
    ),
    "steady: nobody waits for an earlier silent website": ("steady.py", "return None if waits else told[0]", "return told[0]"),
    "steady: everybody waits for every silent website": (
        "steady.py",
        "waits = any(order.index(code) < order.index(told[0].source) for code in silent)",
        "waits = bool(silent)",
    ),
    "steady: an agency gives the name": (
        "steady.py",
        "told = [one for one in answers if one.company and one.source not in RATERS]",
        "told = [one for one in answers if one.company]",
    ),
    "steady: a name of the old app waits": (
        "steady.py",
        "if not stored.facts.company or of_old_app:",
        "if not stored.facts.company:",
    ),
    "steady: an empty name waits": ("steady.py", "if not stored.facts.company or of_old_app:", "if of_old_app:"),
    "steady: a silent website stays before an earlier one that says the name": (
        "steady.py",
        "stays = own in silent and (first is None or order.index(own) < order.index(first))",
        "stays = own in silent",
    ),
    "steady: an agency is shown for the name": (
        "steady.py",
        "same = [one.source not in RATERS and company_key",
        "same = [company_key",
    ),
    "steady: a cleared bond keeps the old day": (
        "steady.py",
        'for name, day in stored.said_on.items() if name != "company"}',
        "for name, day in stored.said_on.items()}",
    ),
    "joining: a name without a website is marked as old": (
        "joining.py",
        'kept -= set() if sources.get("company") else {"company"}',
        "kept -= set()",
    ),
}


def linked(source, target):
    try:
        os.link(source, target)
    except OSError:  # another disk
        shutil.copy2(source, target)


def copy_of(folder, name):
    """The project without its history and documents; the files are links, so a changed one is first taken away."""
    top = folder / name
    left = shutil.ignore_patterns(".git", ".venv", "tmp", "docs", "build", "android", ".dart_tool", "__pycache__")
    shutil.copytree(ROOT, top, ignore=left, copy_function=linked, symlinks=True)
    (top / TESTS / Path(__file__).name).unlink()
    return top


def run_tests(top, *words):
    env = {key: value for key, value in os.environ.items() if not key.startswith(("COV", "PYTEST"))}
    command = [sys.executable, "-B", "-m", "pytest", "-q", "--tb=line", "-p", "no:cacheprovider", *words]
    return subprocess.run(command, cwd=top, env=env, capture_output=True, text=True, timeout=GIVEN_UP)  # noqa: S603


def that_start(folder):
    """The test files that can be read in a copy; the others are named in the log and left out for every break."""
    top = copy_of(folder, "start")
    slow = ("test_feat237_store_upgrade.py", "test_feat237_evidence_table.py")  # the upgrade and the grades alone
    names = sorted(one.name for one in (top / TESTS).glob("test_feat237_*.py") if one.name not in (*FIRST, *slow))
    names += ["test_feat009_nse_ratings.py", "test_feat009_indiabondinfo.py", "test_feat009_combine.py"]
    names += ["test_feat011_sync_names.py"]
    files = [TESTS + one for one in (*FIRST, *names)]
    told = run_tests(top, "--collect-only", "--continue-on-collection-errors", *files).stdout
    out = set(re.findall(r"^ERROR (\S+\.py)", told, re.MULTILINE))
    return [one for one in files if one not in out], sorted(out)


def broken(folder, number, name, files):
    """The tests on a copy with one break: the red ones, or what went wrong."""
    file, old, new = BREAKS[name]
    top = copy_of(folder, str(number))
    source = top / SYNC / file
    text = source.read_text(encoding="utf-8")
    if old and text.count(old) != 1:
        return f"NOT PLANTED: the text stands there {text.count(old)} times"
    source.unlink()
    source.write_text(text.replace(old, new) if old else text, encoding="utf-8")
    try:
        done = run_tests(top, "--maxfail=3", *files)
    except subprocess.TimeoutExpired:
        return "TIME OVER"
    red = re.findall(r"^(?:FAILED|ERROR) .*?::(.+?)(?: - .*)?$", done.stdout, re.MULTILINE)
    shutil.rmtree(top)
    if done.returncode == 0:
        return "GREEN"
    return "RED " + json.dumps(red) if done.returncode == 1 and red else "BROKEN RUN " + done.stdout[-600:]


@pytest.fixture(scope="module")
def results(tmp_path_factory):
    folder = tmp_path_factory.mktemp("breaks")
    files, out = that_start(folder)
    with ThreadPoolExecutor(max_workers=os.cpu_count() or 2) as pool:
        running = {name: pool.submit(broken, folder, number, name, files) for number, name in enumerate(BREAKS)}
        return {name: one.result() for name, one in running.items()} | {"left out": out}


@pytest.mark.parametrize("name", BREAKS)
def test_FEAT237_XC18_break_turns_a_test_red(results, measured, name):
    measured(f"break | {name} | {results[name]}")
    if name.startswith("control"):
        measured(f"break | left out in every copy | {results['left out']}")
    assert results[name].startswith("GREEN" if name.startswith("control") else "RED ")
