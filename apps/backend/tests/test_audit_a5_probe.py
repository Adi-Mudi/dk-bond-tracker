"""Auditor A5, issue 699, part 5: probes and planted breaks. This branch is never merged."""

import concurrent.futures as cf
import datetime as dt
import os
import random
import re
import shutil
import subprocess
import sys
from dataclasses import replace

import pytest
import test_feat237_stable_facts as stable
import web_double
from backend.src.features.sync import joining, rating_story, service, storing
from backend.src.features.sync.gateways.client import Caller, failure_of
from backend.src.features.sync.money_risks import RANKS, coming
from backend.src.features.sync.rules import SourceFacts, SourceFailed
from backend.src.features.sync.steady import CAN_WARN
from backend.src.shared.errors import UpstreamFailed
from sources import ROOT
from stored import INDIA, ISIN, READY, Listed, Phone, bond_a, d, rated

SERVICE, STEADY, JOINING, RULES = (
    f"apps/backend/src/features/sync/{name}.py" for name in ("service", "steady", "joining", "rules")
)
TIMEOUT, STABLE, SHARED, LOOKUP, COMBINE = (
    f"apps/backend/tests/test_feat{name}.py"
    for name in ("009_timeout", "237_stable_facts", "237_shared_name", "009_lookup", "009_combine")
)
GAVE_UP = 'gave_up = any(isinstance(one, SourceFailed) and one.kind == "timeout" for one in by_code.values())'
NOT_ASKED = "return frozenset(self._engines[name].config.code for name in self._raters)"
OLD_GIVER = "    old, giver = stored.facts, source_of(stored, name)\n"
THREE = OLD_GIVER + "    if name in CAN_WARN:\n        return False\n"
ENDLESS = "endless = next((one for one in answers if one.no_end_date), None)"
ENDLESS_LATE = ENDLESS.replace("no_end_date)", "no_end_date and saved < day)")
LATER = "return endless or next((one for one in answers if saved < day <= (one.maturity_on or saved)), None)"
HEAR = "heard = evidence.hear(stored.ratings, answers, now_ms)"
KEPT = "tuple(one for one in stored.ratings if {})"
FAILED = "    if giver in stored.failed:\n        return True\n"
WAITS = "waits = silent & CAN_WARN.get(name, set())"
SAME = "same, silent = cycle == old.payout_cycle, giver in stored.failed"
RUN = (STABLE, "-k", "TC133")
REST = (STABLE, "-k", "not TC133")
TC140 = (SHARED, "-k", "TC140")

# name: (file, text, text in its place, tests, the result that is demanded; None only shows it)
BREAKS = {
    "C1 control TC208": ("", "", "", (TIMEOUT,), "green"),
    "C2 control TC208 again": ("", "", "", (TIMEOUT,), "green"),
    "C3 control TC208 a third time": ("", "", "", (TIMEOUT,), "green"),
    "C4 control stable facts": ("", "", "", (STABLE,), "green"),
    "C5 control TC140": ("", "", "", TC140, "green"),
    "S1 no timeout counts": (SERVICE, GAVE_UP, "gave_up = False", (TIMEOUT,), "red"),
    "S2 our own stop does not count": (SERVICE, GAVE_UP, GAVE_UP.replace("by_code", "outcomes"), (TIMEOUT,), "red"),
    "S3 a timeout behind a kept list does not count": (
        SERVICE,
        GAVE_UP,
        GAVE_UP.replace("by_code", "told"),
        (TIMEOUT, LOOKUP, COMBINE),
        None,
    ),
    "S4 every failure counts": (
        SERVICE,
        GAVE_UP,
        GAVE_UP.replace(' and one.kind == "timeout"', ""),
        (TIMEOUT,),
        "red",
    ),
    "S6 nobody is not asked": (SERVICE, NOT_ASKED, "return frozenset()", TC140, "red"),
    "S7 every agency is always not asked": (
        SERVICE,
        NOT_ASKED,
        NOT_ASKED.replace("self._raters", 'by_role(self._engines, "ratings")'),
        TC140,
        "red",
    ),
    "S8 names in place of codes": (SERVICE, NOT_ASKED, "return frozenset(self._raters)", TC140, None),
    "T1 three warnings go by a silence, TC133": (STEADY, OLD_GIVER, THREE, RUN, None),
    "T1 three warnings go by a silence, the rest": (STEADY, OLD_GIVER, THREE, REST, "red"),
    "T2 a stronger warning is held back": (STEADY, " or warns(new, name) > warns(old, name):", ":", RUN, "red"),
    "T3 no end date is held back": (STEADY, ENDLESS, "endless = None", RUN, None),
    "T3b no end date held back beside a date to come, TC133": (STEADY, ENDLESS, ENDLESS_LATE, RUN, None),
    "T3b no end date held back beside a date to come, the rest": (STEADY, ENDLESS, ENDLESS_LATE, REST, "red"),
    "T4 a passed date hides the danger": (STEADY, LATER, "return endless", RUN, "red"),
    "T5 a passed date stays four days more": (
        STEADY,
        LATER,
        LATER.replace("saved < day", "saved + dt.timedelta(days=4) < day"),
        RUN,
        "red",
    ),
    "T6 the day stays with another cycle": (STEADY, SAME, "same, silent = True, giver in stored.failed", RUN, "red"),
    "T7 a day at maturity": (STEADY, "(same or alone) and not ends else None", "(same or alone) else None", RUN, None),
    "T8 the whole old rule": (
        STEADY,
        "    given = dict(given)\n    stay =",
        "    return dict(given)\n    stay =",
        RUN,
        None,
    ),
    "T9 a fact goes with a failure, TC133": (STEADY, FAILED, "", RUN, None),
    "T9 a fact goes with a failure, the rest": (STEADY, FAILED, "", REST, "red"),
    "T10 the rating of a failed website is lost": (
        JOINING,
        HEAR,
        HEAR.replace("stored.ratings", KEPT.format("one.source not in stored.failed")),
        RUN,
        "red",
    ),
    "T10b the rating of every website without an answer is lost": (
        JOINING,
        HEAR,
        HEAR.replace("stored.ratings", KEPT.format("any(a.source == one.source for a in answers)")),
        RUN,
        None,
    ),
    "T12 nobody waits for a silent website, TC133": (STEADY, WAITS, "waits = frozenset()", RUN, None),
    "T12 nobody waits for a silent website, the rest": (STEADY, WAITS, "waits = frozenset()", REST, "red"),
    "T14 a day of another cycle": (RULES, "one.payout_cycle == cycle and ", "", RUN, "red"),
} | {
    f"R{seed} another seed": (STABLE, "random.Random(699)", f"random.Random({seed})", RUN, "green")
    for seed in (1, 2, 3, 4)
}


# the second run: the breaks that stayed green, against every test that could see them
WIDE = {
    "S3": ("042", "047", "009", "237", "021"),
    "S8": ("237", "009", "240", "047"),
    "T10b": ("237", "240", "009", "022", "006", "047"),
}


def files_of(numbers):
    here = ROOT / "apps/backend/tests"
    found = [str(one.relative_to(ROOT)) for number in numbers for one in sorted(here.glob(f"test_feat{number}_*.py"))]
    return tuple(one for one in found if one != STABLE)


BREAKS = {
    f"{name} wide": (*BREAKS[name][:3], ("-x", *files_of(WIDE[name.split()[0]])), None)
    for name in BREAKS
    if name.split()[0] in WIDE
}

def copy_of_the_tree(folder):
    for one in ROOT.iterdir():
        if one.name not in ("apps", ".git", "tmp", ".venv"):
            (folder / one.name).symlink_to(one)
    (folder / "apps").mkdir()
    for one in (ROOT / "apps").iterdir():
        if one.name != "backend":
            (folder / "apps" / one.name).symlink_to(one)
    shutil.copytree(ROOT / "apps/backend", folder / "apps/backend", ignore=shutil.ignore_patterns("__pycache__"))


def planted(folder, name):
    file, old, new, tests, _ = BREAKS[name]
    folder.mkdir()
    copy_of_the_tree(folder)
    if file:
        text = (folder / file).read_text(encoding="utf-8")
        if text.count(old) != 1:
            return f"broken: the text stands {text.count(old)} times", "", []
        (folder / file).write_text(text.replace(old, new), encoding="utf-8")
    env = {key: value for key, value in os.environ.items() if not key.startswith(("COV", "PYTEST"))}
    command = [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=line", *tests]
    done = subprocess.run(command, cwd=folder, env=env, capture_output=True, text=True, timeout=300, check=False)  # noqa: S603 - our own tests
    last = (done.stdout.strip().splitlines() or ["nothing"])[-1]
    red = re.findall(r"^FAILED \S+::(\S+)", done.stdout, re.MULTILINE)
    told = f"broken {done.returncode} {done.stdout[-600:]} {done.stderr[-300:]}"
    return {0: "green", 1: "red"}.get(done.returncode, told), last, red


def test_A5_00_breaks(tmp_path, capsys):
    wrong = []
    with cf.ThreadPoolExecutor(4) as pool:
        runs = {pool.submit(planted, tmp_path / str(n), name): name for n, name in enumerate(BREAKS)}
        for one in cf.as_completed(runs):
            name, wanted = runs[one], BREAKS[runs[one]][-1]
            result, last, red = one.result()
            with capsys.disabled():
                print(f"\nA5-BREAK {name} | wanted {wanted} | {result} | {last} | {red[:3]}", flush=True)
            if (wanted and result != wanted) or result.startswith("broken"):
                wrong.append((name, result))
    assert not wrong


@pytest.fixture
def phone(tmp_path, monkeypatch):
    return Phone(tmp_path, monkeypatch)


def tell(capsys, *words):
    with capsys.disabled():
        print("\nA5-SEEN", *words, flush=True)


def with_real_nse(phone, reports, ratings):
    """The real NSE engine behind an invented line; every other website does not know the bond."""

    def line(request):
        said = ratings if "corporate-credit-rating" in str(request.url) else reports
        if said == "late":
            raise web_double.ReadTimeout("late", request)
        return web_double.Response(said, content=b"{}", headers={"Content-Type": "application/json"})

    engines = dict(phone.service({})._engines) | {"nse": READY["nse"]}
    return service.SyncService(engines, Caller(web_double.MockTransport(line)), storing.FetchStore(phone.database))


def outcome(ask):
    try:
        return "Not Found" if ask() is None else "Found"
    except UpstreamFailed:
        return "No answer"


PAIRS = [("late", 500), ("late", "late"), (500, "late"), (404, "late"), (403, "late"), (500, 500)]


@pytest.mark.parametrize(("reports", "ratings"), PAIRS)
def test_A5_01_nse_with_one_late_page(phone, capsys, reports, ratings):
    phone.fetch(bond_a())
    phone.now += phone.step
    said = outcome(lambda: with_real_nse(phone, reports, ratings).look_up(ISIN))
    last = "SELECT run_outcome, error_code, error_detail FROM fetch_run ORDER BY started_at DESC, rowid DESC LIMIT 1"
    tell(capsys, f"NSE reports page {reports}, ratings page {ratings}:", said, phone.rows(last))


def test_A5_02_a_line_that_cannot_be_opened_in_time(phone, capsys):
    kind = failure_of(web_double.ConnectTimeout("late")).kind
    said = outcome(lambda: phone.fetch(bse=SourceFailed(kind)))
    tell(capsys, "ConnectTimeout is", kind, "and the lookup says", said)


def test_A5_03_a_timeout_behind_a_kept_list_is_no_not_found(phone, monkeypatch):
    phone.fetch(bse=Listed(None))
    real = phone.read_list

    def then_late(config, session):
        real(config, session)
        raise SourceFailed("timeout", "read")

    monkeypatch.setattr(phone, "read_list", then_late)
    assert outcome(lambda: phone.fetch(bse=Listed(None))) == "No answer"
    assert phone.downloads == 1, "the list came from memory"


def test_A5_04_the_app_is_told_no_answer(engine):
    engine.saved(bond_a())
    engine.websites()
    engine.answers["grip"] = SourceFailed("timeout")
    answer = engine.fetch()
    assert (answer.status_code, answer.json["code"]) == (502, "fetchFailed")


def weight(facts, name):
    value = getattr(facts, name)
    if name == "payment_rank":
        return RANKS.index(value) if value else 0
    return int(value is False if name == "secured" else bool(value))


def test_A5_05_what_the_random_run_meets(monkeypatch, capsys):
    """Counts the dangerous cases in the run of TC-133 itself."""
    met, real = {}, joining.join

    def note(what, yes=True):
        met[what] = met.get(what, 0) + bool(yes)

    def watched(stored, answers, day, now_ms):
        found = real(stored, answers, day, now_ms)
        if not stored.failed:
            return found
        note("rounds with a failure")
        sent = joining.merge(ISIN, answers).facts
        for name in ("secured", "can_end_early", "payment_rank", "no_end_date"):
            source = stored.sources.get("maturity_on" if name == "no_end_date" else name)
            said = (sent.maturity_on or sent.no_end_date) if name == "no_end_date" else getattr(sent, name) is not None
            silent = source in stored.failed
            note(
                f"{name}: its website fails and another one says the opposite",
                said and silent and weight(stored.facts, name) > weight(sent, name),
            )
            note(
                f"{name}: a stronger one comes while its website fails",
                silent and weight(sent, name) > weight(stored.facts, name),
            )
        saved = stored.facts.maturity_on
        silent = saved and stored.sources["maturity_on"] in stored.failed
        ahead = any(a.maturity_on and a.maturity_on >= day for a in answers)
        fallen = rating_story.in_danger(stored.ratings, day)
        note("a passed end date of a silent website and one to come said", silent and saved < day and ahead)
        note("an end date to come of a silent website", silent and saved >= day)
        note("the same beside no end date", silent and saved >= day and any(a.no_end_date for a in answers))
        note("danger while a website of a rating fails", fallen and any(r.source in stored.failed for r in stored.ratings))
        note("a saved call day", stored.facts.call_days)
        note("a page that was not read", any(a.unread for a in answers))
        return found

    monkeypatch.setattr(stable.joining, "join", watched)
    stable.test_FEAT237_XC18_TC133_no_order_of_answers_hides_a_warning_or_makes_a_pair_up()
    for what, times in met.items():
        tell(capsys, f"TC133 meets {times} x {what}")


WEB = ("indiabondinfo", "bondcentral", "nsdl", "cdsl", "nse")
WHOLE = frozenset()
PAGES = (
    WHOLE,
    WHOLE,
    WHOLE,
    frozenset({"secured", "payment_rank"}),
    frozenset({"can_end_early", "call_days"}),
    frozenset({"maturity_on", "no_end_date"}),
)
ENDS = (None, None, d(5, 1, 2027), d(20, 1, 2027), d(19, 1, 2031), "none")
CALLS = (None, (d(10, 1, 2027),), (d(1, 6, 2028),), (d(1, 6, 2030),))
RATINGS = ((), (), (rated("AA", "care", d(1)),), (rated("D", "care", d(2)),), (rated("BB", "icra"),))


def an_answer(chance, website):
    early, end, unread = chance.choice((None, False, True, True)), chance.choice(ENDS), chance.choice(PAGES)
    got = {
        "secured": chance.choice((None, True, False)),
        "can_end_early": early,
        "call_days": chance.choice(CALLS) if early else None,
        "payment_rank": chance.choice((None, *RANKS)),
        "coupon_percent": chance.choice((None, 8, 9)),
        "face_value_minor": chance.choice((None, 100, 1000)),
        "no_end_date": end == "none" or None,
        "maturity_on": None if end == "none" else end,
    }
    got |= dict.fromkeys(unread)
    return SourceFacts(website, ISIN, unread=unread, ratings=chance.choice(RATINGS), **got)


def faults_of(stored, answers, failed, new, day):
    """XC-18 written anew from its words, not from the code."""
    by = {one.source: one for one in answers}
    for name in ("secured", "can_end_early", "payment_rank"):
        old, now, giver = weight(stored.facts, name), weight(new.facts, name), stored.sources.get(name)
        silent = failed | {one.source for one in answers if name in one.unread}
        most = max((weight(one, name) for one in answers), default=0)
        own = by.get(giver)
        back = own is not None and giver not in silent and getattr(own, name) is not None and weight(own, name) < old
        free = back and not silent & CAN_WARN[name]
        if now < most:
            yield f"{name}: a warning of today is hidden"
        if now < old and not free:
            yield f"{name}: a warning went by a silence"
        if free and most < old and now == old:
            yield f"{name}: a warning stays although it was taken back"
    yield from faults_of_the_end(stored, by, failed, new, day)
    for name in ("coupon_percent", "face_value_minor"):
        before = getattr(stored.facts, name), stored.sources.get(name)
        if before[0] is not None and before[1] in failed and (getattr(new.facts, name), new.sources[name]) != before:
            yield f"{name}: changed while its website fails"
    days, giver = coming(stored.facts.call_days or (), day), stored.sources.get("call_days")
    silent = giver in failed or (giver in by and "call_days" in by[giver].unread)
    if days and silent and new.facts.can_end_early and new.facts.call_days != days:
        yield "call days: changed while its website is silent"
    if not any(one.ratings for one in answers):
        known = {(r.source, r.rating.agency, r.rating.grade) for r in stored.ratings}
        if known - {(r.source, r.rating.agency, r.rating.grade) for r in new.heard.rows}:
            yield "rating: lost while nobody says one"
        if rating_story.in_danger(stored.ratings, day) and not rating_story.in_danger(new.heard.rows, day):
            yield "danger: lost while nobody says a rating"


def faults_of_the_end(stored, by, failed, new, day):
    saved, giver = stored.facts.maturity_on, stored.sources.get("maturity_on")
    silent = giver in failed or (giver in by and "maturity_on" in by[giver].unread)
    endless = any(one.no_end_date for one in by.values())
    says_a_day = giver in by and by[giver].maturity_on
    if stored.facts.no_end_date and not new.facts.no_end_date and (silent or not says_a_day):
        yield "no end date: went by a silence"
    if not saved:
        return
    if endless and not new.facts.no_end_date and silent:
        yield "no end date: held back beside a silent website"
    if endless and not new.facts.no_end_date and not silent and not says_a_day:
        yield "SHOWN no end date: another website with a day stands before it"
    ahead = any(one.maturity_on and one.maturity_on >= day for one in by.values())
    if silent and not endless and saved >= day and new.facts.maturity_on != saved:
        yield "end date: a day to come of a silent website was changed"
    if silent and not endless and saved < day and ahead and not (new.facts.maturity_on or day) >= day:
        yield "end date: a passed day hides the danger"


def test_A5_06_the_rule_itself_in_random_rounds(capsys):
    seen, first = {}, {}
    chance = random.Random(11)  # noqa: S311 - a fixed seed, no secret
    for _ in range(300):
        stored = joining.Stored(SourceFacts("stored", ISIN), {}, fetched=True)
        for step in range(12):
            noon = dt.datetime.combine(d(20), dt.time(12), INDIA) + dt.timedelta(days=4 * step)
            said = {site: chance.choice(("fact", "fact", "fault", "nothing")) for site in WEB}
            answers = [an_answer(chance, site) for site in WEB if said[site] == "fact"]
            failed = frozenset(site for site in WEB if said[site] == "fault")
            new = joining.join(replace(stored, failed=failed), answers, noon.date(), int(noon.timestamp() * 1000))
            for fault in faults_of(stored, answers, failed, new, noon.date()):
                seen[fault] = seen.get(fault, 0) + 1
                first.setdefault(fault, (noon.date(), sorted(failed), stored.facts, dict(stored.sources), answers, new.facts))
            stored = joining.Stored(new.facts, new.sources, new.unrated, True, new.heard.rows, new.said_on)
    for fault, times in seen.items():
        tell(capsys, f"the rule in 3600 random rounds: {times} x {fault}; first: {first[fault]}")
    tell(capsys, "the rule in 3600 random rounds: kinds of faults:", len(seen))
    assert not [one for one in seen if not one.startswith("SHOWN")]


def test_A5_07_who_was_not_asked(phone):
    engines = phone.service({})._engines
    asking = service.Round(engines, lambda *_: None, ISIN)
    asking.run()
    assert asking.not_asked() == {one.config.code for one in READY.values() if one.config.role == "ratings"}
    named = service.Round(engines, lambda name, *_: bond_a() if name == "indiabondinfo" else None, ISIN)
    named.run()
    assert named.not_asked() == frozenset()
