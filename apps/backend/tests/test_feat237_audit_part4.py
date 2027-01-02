"""Probes of the audit of task 699, part 4. Never merged: each plants ONE break in a copy and wants a red test."""

import os
import random
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from decimal import Decimal

import pytest
import test_feat009_nse_ratings as nse_ratings
import test_feat237_shared_name as shared
from backend.src.features.sync.rules import SourceFailed, Subject
from sources import ROOT, ask
from stored import CODES, ISIN, Phone, d, says

SYNC = "apps/backend/src/features/sync/"
STEADY, NSE, CDSL = SYNC + "steady.py", SYNC + "gateways/nse/read.py", SYNC + "gateways/cdsl/read.py"
INDIA, NAME = SYNC + "gateways/indiabondinfo/read.py", "test_feat237_shared_name.py"
FAILS = SourceFailed("timeout")
P = "test_FEAT237_XC18_"
UNREAD_COMPANY = '        unread = frozenset() if config.field("summary_isin") in summary else frozenset({"company"})\n'
BREAKS = {  # the file, the words, the words in their place, the one test that must turn red
    "nse without its ratings page counts as answered for the name": (
        NSE,
        'replace(bond, unread=frozenset({"company"})) if failed else bond',
        "bond",
        "TC138_nse_is_silent_for_the_name_only_without_its_ratings_page",
    ),
    "nse that fails as a whole is silent for the name": (
        NSE,
        'frozenset() if isinstance(rated, SourceFailed) else frozenset({"company"})',
        "frozenset()",
        "TC138_nse_without_its_bond_file_answers_for_the_name",
    ),
    "nse without its bond file says it read the end": (
        NSE,
        'replace(rated, unread=frozenset({"no_end_date"})) if failed else rated',
        "rated",
        "TC139_a_website_answers_without_one_of_its_pages",
    ),
    "the details page of cdsl names the company": (
        CDSL,
        "company=company_in(summary, config) if summary else None,",
        'company=text(cell(details, config, "bond_name")),',
        "TC138_the_details_page_of_cdsl_comes_and_goes_with_one_name",
    ),
    "cdsl without its short page is not silent": (
        CDSL,
        UNREAD_COMPANY,
        "        unread: frozenset[str] = frozenset()\n",
        "TC138_cdsl_without_its_short_page_is_silent_for_the_name",
    ),
    "cdsl with another bond on its short page is silent": (
        CDSL,
        UNREAD_COMPANY,
        '        unread = frozenset() if in_summary else frozenset({"company"})\n',
        "TC138_cdsl_with_another_bond_on_its_short_page_is_not_silent",
    ),
    "cdsl forgets the call days": (
        CDSL,
        '"can_end_early", "call_days", "no_end_date"',
        '"can_end_early", "no_end_date"',
        "TC139_each_website_says_what_it_cannot_read_without_a_page",
    ),
    "india bond info forgets the end date": (
        INDIA,
        '"no_end_date", "maturity_on"}',
        '"no_end_date"}',
        "TC139_a_website_answers_without_one_of_its_pages",
    ),
    "india bond info forgets the payment rank": (
        INDIA,
        '"secured", "payment_rank", ',
        '"secured", ',
        "TC139_india_bond_info_is_silent_for_the_warnings_of_a_missing_page",
    ),
    "india bond info forgets the early end": (
        INDIA,
        '{"can_end_early", "call_days"}',
        '{"call_days"}',
        "TC139_india_bond_info_is_silent_for_the_warnings_of_a_missing_page",
    ),
    "a listed bond of indiabonds without its page is unknown": (
        SYNC + "gateways/indiabonds/read.py",
        '        raise SourceFailed("layout_changed", config.field("isin"))\n',
        "        return None\n",
        "TC139_a_listed_bond_without_its_page_fails_as_a_whole",
    ),
    "a page that was not read does not count as silent": (
        STEADY,
        "return stored.failed | {one.source for one in answers if name in one.unread}",
        "return stored.failed",
        "TC139_a_page_that_cannot_be_read_takes_no_warning_back",
    ),
    "a warning waits only for the website that gave it": (
        STEADY,
        "waits = silent & CAN_WARN.get(name, set())",
        "waits = silent & {giver}",
        "TC139_a_page_that_cannot_be_read_takes_no_warning_back",
    ),
    "a date of a short page takes no end date back": (
        STEADY,
        "ITS_WARNING.get(name, name)",
        "name",
        "TC139_a_date_read_from_a_short_page_does_not_end_a_bond_without_an_end",
    ),
    "a website that missed one page is silent for every fact": (
        STEADY,
        "    if giver in stored.failed:\n        return True\n",
        "    if giver in stored.failed or any(one.unread for one in answers if one.source == giver):\n        return True\n",
        "TC139_every_other_fact_of_the_short_page_is_used",
    ),
    "the end date waits only for a website that failed": (
        STEADY,
        'source_of(stored, "maturity_on") in silent_for(stored, "maturity_on", answers)',
        'source_of(stored, "maturity_on") in stored.failed',
        "TC134_an_end_date_stays_while_the_page_of_the_bond_is_missing",
    ),
    "no end date counts only as the first word": (
        STEADY,
        "next((one for one in answers if one.no_end_date), None)",
        "next((one for one in answers if one.maturity_on or one.no_end_date), None)",
        "TC134_no_end_date_shows_behind_a_day",
    ),
    "the call day waits only for a website that failed": (
        STEADY,
        'source_of(stored, "call_days") in silent_for(stored, "call_days", answers)',
        'source_of(stored, "call_days") in stored.failed',
        "TC139_a_call_day_stays_while_the_coupon_page_is_missing",
    ),
    "another website moves a call day to come": (
        STEADY,
        "free = not coming(stored.facts.call_days or (), day)",
        "free = True",
        "TC139_a_call_day_stays_while_the_coupon_page_is_missing",
    ),
    "a website cannot move its own call day": (
        STEADY,
        "return own or (told[0] if told and free else None)",
        "return told[0] if told and free else None",
        "TC142_a_website_moves_its_own_call_day_later",
    ),
    "a fact of the old app is a fact of a website": (
        STEADY,
        "or giver in NO_WEBSITE or warns(new, name)",
        'or giver == "owner" or warns(new, name)',
        "TC141_a_warning_of_the_old_app_is_replaced_by_what_a_website_says",
    ),
    "an agency nobody asked is not silent": (
        SYNC + "service.py",
        "trigger, turn, asking.not_asked())",
        "trigger, turn)",
        "TC140_the_facts_of_an_agency_that_was_not_asked_stay",
    ),
    "an agency nobody asked makes the run partial": (
        SYNC + "storing.py",
        '"partial" if failures else "succeeded"',
        '"partial" if failures or fetched.not_asked else "succeeded"',
        "TC140_the_facts_of_an_agency_that_was_not_asked_stay",
    ),
    "an agency nobody asked makes the run of an unknown bond partial": (
        SYNC + "storing.py",
        '"partial" if failures else "succeeded"',
        '"partial" if failures or fetched.not_asked else "succeeded"',
        "TC140_an_agency_that_was_not_asked_changes_no_error",
    ),
    "nobody waits for an earlier website": (
        STEADY,
        "return None if waits else told[0]",
        "return told[0]",
        "TC138_no_order_of_four_bonds_takes_a_name_back",
    ),
    "an empty name waits for a silent website": (
        STEADY,
        "if not stored.facts.company or of_old_app:",
        "if of_old_app:",
        "TC138_an_empty_name_is_filled_by_the_first_that_answers",
    ),
}
WIDE = {  # the same, but any test of these files may see it
    "the other bonds keep the website of the old name": (
        SYNC + "repository.py",
        "    conn.execute(statements.CLEAR_NAME_GIVER, (company,))\n",
        "    statements.CLEAR_NAME_GIVER.strip()\n",
        "test_feat237_shared_name.py",
    ),
    "nse that failed with its ratings page answers for the name": (
        NSE,
        'frozenset() if isinstance(rated, SourceFailed) else frozenset({"company"})',
        'frozenset({"company"})',
        "test_feat009_[!n]*.py test_feat047_*.py test_feat240_*.py",
    ),
}
SEEN = frozenset(BREAKS)  # all red, and the control green, in the run 53341350198 of this branch: not run again
CONTROL, WIDE_CONTROL = "nothing is broken", "nothing is broken, the wide files"


def at_once(config, line):
    """Into the log of GitHub now: a job that is stopped after 15 minutes keeps what was seen until then."""
    with config.pluginmanager.getplugin("capturemanager").global_and_fixture_disabled():
        config.pluginmanager.getplugin("terminalreporter").write_line(f"audit: {line}")


def each(config, one, jobs):
    """Three at a time; each result is told as soon as it and those before it are there."""
    found = {}
    with ThreadPoolExecutor(3) as pool:
        for name, (code, told) in pool.map(one, enumerate(jobs)):
            found[name] = code, told
            for line in sorted({one for one in told.splitlines() if one.startswith("FAILED") or one.endswith("[E]")}):
                at_once(config, f"    red: {line[:200]}")
            at_once(config, f"{name}: exit {code}, {(told.splitlines() or ['no words'])[-1]}")
    return found


def copy_of(folder, *parts):
    """The project with its own copy of these parts; every other folder is only a link."""
    folder.mkdir()
    for one in ROOT.iterdir():
        if one.name not in ("apps", ".git", "tmp"):
            (folder / one.name).symlink_to(one)
    (folder / "apps").mkdir()
    for one in (ROOT / "apps").iterdir():
        if one.name in parts:
            shutil.copytree(
                one, folder / "apps" / one.name, symlinks=True, ignore=shutil.ignore_patterns("__pycache__")
            )
        else:
            (folder / "apps" / one.name).symlink_to(one)
    return folder


def plant(folder, file, old, new):
    text = (folder / file).read_text(encoding="utf-8")
    assert text.count(old) == 1, f"{old!r} stands {text.count(old)} times in {file}"
    (folder / file).write_text(text.replace(old, new), encoding="utf-8")


def run(words, folder, **around):
    done = subprocess.run(  # noqa: S603 - our own words
        words, cwd=folder, env=os.environ | around, capture_output=True, text=True, timeout=400, check=False
    )
    return done.returncode, done.stdout + done.stderr


def engine_tests(folder, *tests):
    call = [sys.executable, "-B", "-m", "pytest", "-q", "--tb=no", "-rfE", "-p", "no:cacheprovider", *tests]
    return run(call, folder / "apps/backend/tests", COVERAGE_PROCESS_START="")


@pytest.fixture(scope="module")
def broken(tmp_path_factory, request):
    place = tmp_path_factory.mktemp("breaks")

    def one(job):
        number, (name, row) = job
        try:
            folder = copy_of(place / str(number), "backend")
            if row is None:
                return name, engine_tests(folder, NAME)
            file, old, new, test = row
            if name != WIDE_CONTROL:
                plant(folder, file, old, new)
            if name in WIDE or name == WIDE_CONTROL:
                tests = folder / "apps/backend/tests"
                files = sorted(f.name for words in test.split() for f in tests.glob(words) if "audit" not in f.name)
                return name, engine_tests(folder, *files)
            return name, engine_tests(folder, f"{NAME}::{P}{test}")
        except AssertionError as fault:
            return name, (99, str(fault))

    wide = (WIDE_CONTROL, list(WIDE.values())[-1])
    return each(request.config, one, [(CONTROL, None), wide, *WIDE.items()])


def test_FEAT237_audit_the_copy_without_a_break_is_green(broken):
    for name in (CONTROL, WIDE_CONTROL):
        code, told = broken[name]
        assert code == 0, told[-3000:]


@pytest.mark.parametrize("name", [name for name in BREAKS if name not in SEEN])
def test_FEAT237_audit_the_named_test_turns_red(broken, name, measured):
    code, told = broken[name]
    red = [line for line in told.splitlines() if line.startswith("FAILED")]
    measured(f"{name}: exit {code}, {told.splitlines()[-1]}")
    assert code == 1, told[-3000:]
    assert red
    assert all(f"::{P}{BREAKS[name][3]}" in line for line in red)
    assert "ERROR" not in told


@pytest.mark.parametrize("name", WIDE)
def test_FEAT237_audit_some_test_turns_red(broken, name, measured):
    code, told = broken[name]
    measured(f"{name}: exit {code}, {told.splitlines()[-1]}")
    assert code == 1, told[-3000:]


# the rule (8) written once more from the words of XC-18, beside the engine


ALL = ("nsdl", "cdsl", "bse", "grip")
NAMES = ("Alpha Limited", "Beta Limited", "Gamma Limited")
BONDS = ("INE000X01234", "INE000X07011", "INE000X05015")


@pytest.fixture
def phone(tmp_path, monkeypatch):
    return Phone(tmp_path, monkeypatch)


def name_by_the_rule(name, own, said, silent):
    """(8) (a) to (c) and (g): the saved name, the website shown on this bond, who says what, who failed."""
    told = [one for one in ALL if one in said]
    if not told:
        return name
    if name is None:
        return said[told[0]]
    if own in silent:
        return name
    if own in said:
        return said[own]
    return name if any(ALL.index(one) < ALL.index(told[0]) for one in silent) else said[told[0]]


def website_by_the_rule(own, sayers, silent):
    """(8) (h): the first website in the order that said this name in its last answer."""
    if not sayers:
        return own
    return own if own in silent and ALL.index(own) < ALL.index(sayers[0]) else sayers[0]


@pytest.mark.parametrize("seed", range(30))
def test_FEAT237_audit_the_name_goes_by_the_written_rule(phone, seed):
    chance = random.Random(seed)  # noqa: S311 - a fixed seed, no secret
    assert list(ALL) == [one for one in CODES if one in ALL], "the fixed order"
    name, shown, moved = None, dict.fromkeys(BONDS), 0
    for turn in range(40):
        isin, said, silent, answers = chance.choice(BONDS), {}, {}, []
        for one in ALL:
            way = chance.choice(("fails", "unknown", "no name", "name", "name"))
            if way == "fails":
                silent[one] = SourceFailed(chance.choice(("timeout", "blocked", "layout_changed")))
            elif way != "unknown":
                said |= {one: chance.choice(NAMES)} if way == "name" else {}
                answers.append(says(one, isin=isin, company=said.get(one)))
        own = shown[isin]
        found = phone.fetch(*answers, says("goldenpi", isin=isin, coupon_percent=Decimal(9)), isin=isin, **silent)
        new = name_by_the_rule(name, own, said, silent)
        if new != name:
            shown, moved = dict.fromkeys(BONDS), moved + 1
            own = None
        name = new
        sayers = [one for one in ALL if name is not None and said.get(one) == name]
        shown[isin] = website_by_the_rule(own, sayers, silent)
        real = found.facts.company, found.given_by.get("company"), "company" in found.older
        assert real == (name, shown[isin], shown[isin] is not None and not sayers), (turn, isin, said, set(silent))
    assert moved


SAY = ("indiabondinfo", "bondcentral", "cdsl", "ezbond")  # each can say Unsecured


def secured_by_the_rule(value, giver, said, failed, unread):
    """(1) to (4) and (9): the saved word, its website, and who says what today."""
    worst = [one for one in SAY if said.get(one) is False] or [one for one in SAY if one in said]
    if not worst:
        return value, giver
    new = said[worst[0]]
    if value is None or (value and not new):
        return new, worst[0]
    if value is False and new:
        taken_back = said.get(giver) is True and not failed and not unread
        return (new, worst[0]) if taken_back else (value, giver)
    return value, giver if giver in failed else worst[0]


@pytest.mark.parametrize("seed", range(30))
def test_FEAT237_audit_unsecured_goes_by_the_written_rule(phone, seed):
    """A page that was not read counts as silent, and every other answer is used."""
    chance = random.Random(seed)  # noqa: S311 - a fixed seed, no secret
    value, giver = None, None
    for turn in range(40):
        said, failed, unread, answers = {}, {}, set(), []
        for one in SAY:
            way = chance.choice(("fails", "not read", "unknown", "nothing", "yes", "yes", "yes", "no"))
            if way == "fails":
                failed[one] = FAILS
            elif way == "not read":
                unread.add(one)
                answers.append(says(one, unread=frozenset({"secured"})))
            elif way != "unknown":
                said |= {"yes": {one: True}, "no": {one: False}}.get(way, {})
                answers.append(says(one, secured=said.get(one)))
        found = phone.fetch(*answers, says("goldenpi", coupon_percent=Decimal(9)), **failed)
        value, giver = secured_by_the_rule(value, giver, said, failed, unread)
        assert (found.facts.secured, found.given_by.get("secured")) == (value, giver), (turn, said, set(failed), unread)


# what the tests of part 4 leave open


def test_FEAT237_audit_an_end_date_of_a_missing_page_is_marked_as_old(phone):
    phone.fetch(says("indiabondinfo", maturity_on=d(1, 1, 2031)))
    missing = says("indiabondinfo", unread=shared.ON_THE_BOND_PAGE)
    found = phone.fetch(missing, says("nsdl", maturity_on=d(1, 1, 2032)))
    assert (found.facts.maturity_on, "maturity_on" in found.older) == (d(1, 1, 2031), True)
    assert phone.history("maturity_on") == []


def test_FEAT237_audit_the_name_of_cdsl_without_its_short_page_is_marked_as_old(phone):
    phone.fetch(shared.called("cdsl", shared.ALPHA))
    missing = says("cdsl", unread=frozenset({"company"}))
    found = phone.fetch(missing, shared.called("bse", shared.BETA))
    assert (found.facts.company, "company" in found.older) == (shared.ALPHA, True)


def test_FEAT237_audit_nse_that_failed_with_its_ratings_page_is_silent_for_the_name(phone):
    """Its bond file does not know the bond, its ratings page failed: NSE stands before BSE and can still say a name."""
    bond, other = shared.NSE_BOND[:9] + "888", shared.NSE_BOND[:9] + "999"
    phone.fetch(shared.called("nsdl", shared.ALPHA, other), isin=other)
    pages = nse_ratings.website(shared.FAULT)
    found = phone.fetch(
        shared.called("bse", shared.BETA, bond), isin=bond, nse=lambda: ask("nse", Subject(bond), pages)[0]
    )
    assert found.facts.company == shared.ALPHA


def test_FEAT237_audit_a_fact_of_an_agency_not_asked_is_marked_as_old(phone):
    phone.fetch(shared.called("nsdl", shared.ALPHA), says("crisil", coupon_percent=Decimal(9)))
    found = phone.fetch(says("bse", coupon_percent=Decimal(8)))
    assert "coupon_percent" in found.older


def test_FEAT237_audit_a_silent_page_twice_changes_nothing(phone):
    phone.fetch(says("indiabondinfo", maturity_on=d(1, 1, 2031), secured=False))
    missing = says("indiabondinfo", unread=shared.ON_THE_BOND_PAGE)
    for _ in range(2):
        found = phone.fetch(missing, says("nsdl", maturity_on=d(1, 1, 2032)), says("bondcentral", secured=True))
        assert (found.facts.maturity_on, found.facts.secured) == (d(1, 1, 2031), False)
        assert found.given_by["secured"] == "indiabondinfo"
    found = phone.fetch(replace(missing, unread=frozenset(), maturity_on=d(2, 1, 2031), secured=True))
    assert (found.facts.maturity_on, found.facts.secured) == (d(2, 1, 2031), True)
    assert phone.rows("SELECT isin FROM bond_instrument") == [(ISIN,)]


# the app: only GitHub has Flutter


LOOKUP = "apps/frontend/lib/features/watchlist/presentation/state/isin_lookup.dart"
BUTTON = "apps/frontend/lib/features/watchlist/presentation/widgets/fetch_button.dart"
AWAY = "test/features/watchlist/feat009_away_and_back_test.dart"
WAIT = "_wait(_changed ? LookupStage.idle : LookupStage.noAnswer, noAnswerWait);"
APP_BREAKS = {
    "no wait after a changed ISIN, as before": (
        LOOKUP,
        WAIT,
        "_changed ? _show(LookupStage.idle) : _wait(LookupStage.noAnswer, noAnswerWait);",
    ),
    "the message shows for the new ISIN": (LOOKUP, WAIT, "_wait(LookupStage.noAnswer, noAnswerWait);"),
    "the message comes at the end": (
        LOOKUP,
        "          ? stage\n          : LookupStage.idle,\n      facts",
        "          ? stage\n          : LookupStage.noAnswer,\n      facts",
    ),
    "59 seconds": (LOOKUP, "noAnswerWait = 60", "noAnswerWait = 59"),
    "typing ends the wait": (
        LOOKUP,
        "state = state.left > 0",
        "state = state.left > 0 && state.stage != LookupStage.idle",
    ),
    "the search key sends a lookup in the wait": (
        LOOKUP,
        "stage != LookupStage.checking && left == 0;",
        "stage != LookupStage.checking && (left == 0 || stage == LookupStage.idle);",
    ),
    "the answer of the earlier ISIN shows": (
        LOOKUP,
        "bool get _changed => _inField != _asked;",
        "bool get _changed => false;",
    ),
}
PROBE = """
import 'dart:async';

import 'package:app/core/network/web_client.dart' as http;
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat009_countdown_test.dart' show number, ring;
import 'feat009_fetch_test.dart'
    show FakeEngine, answer, clear, company, fetch, fetchIsin, found, isinField, ok, openAddForm, problem;

const other = 'INE0I5X07125';

void main() {
  late FakeEngine engine;
  late Completer<http.Response> gate;
  setUp(() => engine = FakeEngine((_) => (gate = Completer()).future));

  Future<void> away(WidgetTester tester, http.Response reply, {DateTime Function()? now}) async {
    await openAddForm(tester, engine, now: now);
    await fetchIsin(tester, found);
    await tester.enterText(isinField, other);
    await tester.pump();
    gate.complete(reply);
    await tester.pumpAndSettle();
  }

  testWidgets('P1 the first ISIN typed again in the wait: the button goes on, no message', (tester) async {
    await away(tester, problem(502, 'fetchFailed'));
    await tester.pump(const Duration(seconds: 10));
    await tester.enterText(isinField, found);
    await tester.pump();
    expect(number(50), findsOne);
    expect(find.textContaining('websites down'), findsNothing);
    await tester.tap(clear);
    await tester.pump();
    expect(number(50), findsOne);
    await tester.pump(const Duration(seconds: 50));
    expect(ring, findsNothing);
    expect(engine.lookups, 1);
  });

  testWidgets('P2 the phone was away for 2 minutes: the wait is over', (tester) async {
    var time = DateTime(2027, 1, 3, 23, 59, 30);
    await away(tester, problem(502, 'fetchFailed'), now: () => time);
    expect(number(60), findsOne);
    time = time.add(const Duration(minutes: 2));
    await tester.pump(const Duration(seconds: 1));
    expect(ring, findsNothing);
    expect(tester.widget<FilledButton>(fetch).onPressed, isNotNull);
  });

  testWidgets('P3 the facts of an earlier Found are gone too', (tester) async {
    await openAddForm(tester, engine);
    await fetchIsin(tester, found);
    gate.complete(ok(answer(found)));
    await tester.pumpAndSettle();
    expect(company, findsOne);
    await fetchIsin(tester, found);
    await tester.enterText(isinField, other);
    await tester.pump();
    gate.complete(problem(502, 'fetchFailed'));
    await tester.pumpAndSettle();
    expect(number(60), findsOne);
    expect(company, findsNothing);
  });

  testWidgets('P4 what stands there today: a 429 shows its sentence beside the new ISIN', (tester) async {
    await away(tester, problem(429, 'rateLimited', wait: 5));
    expect(number(5), findsOne);
    expect(find.textContaining('asked us to wait'), findsOne);
    await tester.pump(const Duration(seconds: 5));
    expect(find.textContaining('asked us to wait'), findsNothing);
  });
}
"""


@pytest.fixture(scope="module")
def app(tmp_path_factory, request):
    place, flutter = tmp_path_factory.mktemp("app"), shutil.which("flutter")
    assert flutter, "this probe needs Flutter, so it runs on GitHub"

    def one(job):
        number, (name, row) = job
        try:
            folder, test = copy_of(place / str(number), "frontend"), AWAY
            if name == "probe":
                test = "test/features/watchlist/feat009_audit_probe_test.dart"
                (folder / "apps/frontend" / test).write_text(PROBE, encoding="utf-8")
            elif row:
                plant(folder, *row)
            call = [flutter, "test", "--no-pub", "--reporter", "expanded", test]
            own = place / f"tmp{number}"
            own.mkdir()
            return name, run(call, folder / "apps/frontend", TMPDIR=str(own))
        except AssertionError as fault:
            return name, (99, str(fault))

    return each(request.config, one, [(CONTROL, None), ("probe", None), *APP_BREAKS.items()])


def test_FEAT009_audit_the_app_without_a_break_is_green(app):
    code, told = app[CONTROL]
    assert code == 0, told[-3000:]


def test_FEAT009_audit_the_probes_of_the_app(app):
    code, told = app["probe"]
    assert code == 0, told[-4000:]


@pytest.mark.parametrize("name", APP_BREAKS)
def test_FEAT009_audit_the_test_of_the_app_turns_red(app, name, measured):
    code, told = app[name]
    red = sorted({line.split(": ", 1)[1] for line in told.splitlines() if line.endswith("[E]")})
    measured(f"app, {name}: exit {code}, red: {red}")
    assert code == 1, told[-3000:]
    assert any("TC187" in line for line in red), told[-3000:]
    assert "Compilation failed" not in told
