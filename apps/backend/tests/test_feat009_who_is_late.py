"""Every case of a Fetch with a late website, as one table (issue 699, FEAT-009 XC-48).

The clock is invented, so the real limits count and nothing waits: 5 seconds for the last website, 20 when the bond is
found, 24 for the whole Fetch. A website answers 1 second after it was asked; a silent one never does."""

from dataclasses import replace
from types import SimpleNamespace
from typing import NamedTuple

import pytest
from backend.src.features.sync import service as sync
from backend.src.features.sync.gateways import client
from backend.src.features.sync.rules import SourceFailed
from backend.src.shared.errors import UpstreamFailed
from stored import CODES, CRISIL, ISIN, READY, Phone, bond_a, d, rated, says

FACTS = [name for name, one in READY.items() if one.config.role == "facts"]
AGENCIES = [name for name, one in READY.items() if one.config.role == "ratings"]
WARNS = says("care", rated("D", "care", d(18)))
NEW, COMPANY, SAVED_D = "new bond", "saved, with a company", "saved, with a D"
FOUND, NOBODY, FAILED = "found", "no such bond", "failed"
LATE = {
    "nobody": (),
    "one fact website (BSE)": ("bse",),
    "NSDL": ("nsdl",),
    "the only one that names the company": ("indiabondinfo",),
    "one agency (CARE)": ("care",),
    "two (BSE and NSDL)": ("bse", "nsdl"),
    "all": (*FACTS, *AGENCIES),
}
NEVER, NOT_ASKED = None, None
LIMIT, PATIENCE = 24, 20


class Row(NamedTuple):
    """Seconds from the tap: when the short wait begins, when the agencies are asked, when the form says `says`."""

    wait: int | None
    agencies: int | None
    ends: int
    says: str


D, OLD_D, NO_D, NOT_FOUND, NO_ANSWER = (
    "Found, D",
    "Found, D as old data",
    "Found, AA; only the saved run names CARE",
    "Not Found",
    "No answer",
)
UNASKED = "Found, rating Not known, all agencies silent in the saved run"
TABLE = {
    ("nobody", FOUND, NEW): Row(NEVER, 1, 2, D),
    ("nobody", FOUND, COMPANY): Row(NEVER, 0, 1, D),
    ("nobody", FOUND, SAVED_D): Row(NEVER, 0, 1, D),
    ("nobody", NOBODY, NEW): Row(NEVER, NOT_ASKED, 1, NOT_FOUND),
    ("nobody", NOBODY, COMPANY): Row(NEVER, 0, 1, NOT_FOUND),
    ("nobody", NOBODY, SAVED_D): Row(NEVER, 0, 1, NOT_FOUND),
    ("nobody", FAILED, NEW): Row(NEVER, NOT_ASKED, 1, NO_ANSWER),
    ("nobody", FAILED, COMPANY): Row(NEVER, 0, 1, NO_ANSWER),
    ("nobody", FAILED, SAVED_D): Row(NEVER, 0, 1, NO_ANSWER),
    ("the only one that names the company", FOUND, NEW): Row(NEVER, NOT_ASKED, PATIENCE, UNASKED),
    ("the only one that names the company", FOUND, COMPANY): Row(1, 0, 6, D),
    ("the only one that names the company", FOUND, SAVED_D): Row(1, 0, 6, D),
    ("one agency (CARE)", FOUND, NEW): Row(2, 1, 7, NO_D),
    ("one agency (CARE)", FOUND, COMPANY): Row(1, 0, 6, NO_D),
    ("one agency (CARE)", FOUND, SAVED_D): Row(1, 0, 6, OLD_D),
    ("one agency (CARE)", NOBODY, NEW): Row(NEVER, NOT_ASKED, 1, NOT_FOUND),
    ("one agency (CARE)", NOBODY, COMPANY): Row(1, 0, 6, NO_ANSWER),
    ("one agency (CARE)", NOBODY, SAVED_D): Row(1, 0, 6, NO_ANSWER),
    ("one agency (CARE)", FAILED, NEW): Row(NEVER, NOT_ASKED, 1, NO_ANSWER),
    ("one agency (CARE)", FAILED, COMPANY): Row(NEVER, 0, LIMIT, NO_ANSWER),
    ("one agency (CARE)", FAILED, SAVED_D): Row(NEVER, 0, LIMIT, NO_ANSWER),
    ("two (BSE and NSDL)", FOUND, NEW): Row(NEVER, 1, PATIENCE, D),
    ("two (BSE and NSDL)", FOUND, COMPANY): Row(NEVER, 0, PATIENCE, D),
    ("two (BSE and NSDL)", FOUND, SAVED_D): Row(NEVER, 0, PATIENCE, D),
    ("all", "nothing", NEW): Row(NEVER, NOT_ASKED, LIMIT, NO_ANSWER),
    ("all", "nothing", COMPANY): Row(NEVER, 0, LIMIT, NO_ANSWER),
    ("all", "nothing", SAVED_D): Row(NEVER, 0, LIMIT, NO_ANSWER),
}
for _late in ("one fact website (BSE)", "NSDL"):  # NSDL is no special case any more
    TABLE[_late, FOUND, NEW] = Row(2, 1, 7, D)
    TABLE[_late, FOUND, COMPANY] = TABLE[_late, FOUND, SAVED_D] = Row(1, 0, 6, D)
for _late in ("one fact website (BSE)", "NSDL", "the only one that names the company"):
    TABLE[_late, NOBODY, NEW] = Row(NEVER, NOT_ASKED, LIMIT, NO_ANSWER)  # the late one could still name the company
    TABLE[_late, NOBODY, COMPANY] = TABLE[_late, NOBODY, SAVED_D] = Row(1, 0, 6, NO_ANSWER)
for _late in ("one fact website (BSE)", "NSDL", "the only one that names the company", "two (BSE and NSDL)"):
    TABLE[_late, FAILED, NEW] = Row(NEVER, NOT_ASKED, LIMIT, NO_ANSWER)
    TABLE[_late, FAILED, COMPANY] = TABLE[_late, FAILED, SAVED_D] = Row(NEVER, 0, LIMIT, NO_ANSWER)
TABLE["two (BSE and NSDL)", NOBODY, NEW] = Row(NEVER, NOT_ASKED, LIMIT, NO_ANSWER)
TABLE["two (BSE and NSDL)", NOBODY, COMPANY] = Row(NEVER, 0, LIMIT, NO_ANSWER)
TABLE["two (BSE and NSDL)", NOBODY, SAVED_D] = Row(NEVER, 0, LIMIT, NO_ANSWER)


class Clock:
    """Threads, waiting and time of one Fetch: a question is answered at its second, in the order of the seconds."""

    def __init__(self, monkeypatch, takes):
        self.now, self.takes, self.asked, self.wait_began = 0.0, takes, [], None
        self.coming = []
        watch = sync.Round._watch_the_last

        def watched(one):
            watch(one)
            self.wait_began = None if one._last_until is None else one._last_until - sync.LAST_WEBSITE_S

        time = SimpleNamespace(monotonic=lambda: self.now, sleep=self.sleep)
        monkeypatch.setattr(sync, "time", time)
        monkeypatch.setattr(client, "time", time)
        monkeypatch.setattr(sync, "threading", SimpleNamespace(Thread=self.thread))
        monkeypatch.setattr(sync, "cf", SimpleNamespace(Future=sync.cf.Future, wait=self.wait, FIRST_COMPLETED=None))
        monkeypatch.setattr(sync.Round, "_watch_the_last", watched)

    def sleep(self, seconds):
        self.now += seconds

    def thread(self, target, args, **_):
        _, asking, name, subject = args
        self.asked.append((self.now, name, subject.company))
        takes = self.takes.get(name, 1)
        if takes is not None:
            self.coming.append((self.now + takes, asking, lambda: target(*args)))
        return SimpleNamespace(start=lambda: None)

    def wait(self, waiting, timeout, return_when):
        due = min((at for at, asking, _ in self.coming if asking in waiting), default=self.now + timeout + 1)
        if due > self.now + timeout:
            self.now += timeout
            return set(), waiting
        self.now = max(self.now, due)
        ready = [one for one in self.coming if one[0] <= self.now]
        self.coming = [one for one in self.coming if one[0] > self.now]
        for _, _, answer in ready:
            answer()
        return {asking for _, asking, _ in ready if asking in waiting}, waiting

    def agencies_asked(self):
        times = {at for at, name, _ in self.asked if name in AGENCIES}
        assert len(times) < 2, "they are asked once"
        return times.pop() if times else None


@pytest.fixture
def phone(tmp_path, monkeypatch):
    return Phone(tmp_path, monkeypatch)


def know(phone, known):
    if known != NEW:
        phone.fetch(bond_a(), *([WARNS] if known == SAVED_D else []))
    phone.now += phone.step


def told(late, said):
    """The answers of everybody who is not late."""
    if said != FOUND:
        return dict.fromkeys((*FACTS, *AGENCIES), SourceFailed("server_error") if said == FAILED else None)
    bond = {name: bond_a(name) for name in FACTS} | {
        "cdsl": bond_a("cdsl", CRISIL)
    }  # a good grade beside the D of CARE
    if "indiabondinfo" in LATE[late]:
        bond = {name: replace(one, company=None) for name, one in bond.items()}
    return bond | {"care": WARNS}


def form(phone, answers):
    try:
        found = phone.service(answers).look_up(ISIN)
    except UpstreamFailed:
        return NO_ANSWER
    if found is None:
        return NOT_FOUND
    assert found.facts.coupon_percent is not None
    run = phone.rows("SELECT error_detail FROM fetch_run ORDER BY started_at")[-1][0] or ""
    silent = [name for name in AGENCIES if f"{CODES[name]}: timeout" in run]
    grade = found.rating and found.rating.grade
    if grade == "D":
        return OLD_D if "rating" in found.older else D
    named = {("AA", "care"): NO_D, (None, *AGENCIES): UNASKED}
    return named.get((grade, *silent), f"Found, {grade}, silent in the saved run: {silent}")


def kept(phone):
    """What the owner has of the bond: its facts, its company and its D."""
    bond = phone.rows("SELECT coupon_percent, maturity_on FROM bond_instrument")
    return bond, phone.rows("SELECT company_name FROM issuer_company"), phone.ratings()


def test_FEAT009_XC48_TC214_the_table_has_every_case():
    others = [(late, said) for late in LATE if late != "all" for said in (FOUND, NOBODY, FAILED)] + [("all", "nothing")]
    assert set(TABLE) == {(*one, known) for one in others for known in (NEW, COMPANY, SAVED_D)}
    assert (sync.LAST_WEBSITE_S, sync.PATIENCE_S, client.DEADLINE_S) == (5, PATIENCE, LIMIT)


@pytest.mark.parametrize(("late", "said", "known"), TABLE, ids=[" - ".join(one) for one in TABLE])
def test_FEAT009_XC48_TC214_who_is_late(phone, monkeypatch, late, said, known):
    know(phone, known)
    before = kept(phone)
    clock = Clock(monkeypatch, dict.fromkeys(LATE[late]))
    shown = form(phone, told(late, said))
    assert Row(clock.wait_began, clock.agencies_asked(), clock.now, shown) == TABLE[late, said, known]
    after = kept(phone)
    if shown in (NOT_FOUND, NO_ANSWER):
        assert after == before
    elif known != NEW:
        assert after[:2] == before[:2]
        assert set(before[2]) <= set(after[2])


@pytest.mark.parametrize("known", [NEW, COMPANY, SAVED_D])
def test_FEAT009_XC48_TC215_the_case_of_the_reader(phone, monkeypatch, known):
    """NSDL needs 7 seconds, the bond is found at NSE, which names no company, and CARE has a D."""
    know(phone, known)
    clock = Clock(monkeypatch, {"nsdl": 7})
    answers = dict.fromkeys(FACTS) | {"nse": bond_a("nse", company=None), "nsdl": bond_a("nsdl"), "care": WARNS}
    assert form(phone, answers) == D
    assert (clock.agencies_asked(), clock.now) == ((7, 8) if known == NEW else (0, 6))


def test_FEAT009_XC48_TC215_an_agency_without_a_rating_says_nothing_about_the_bond(phone, monkeypatch):
    """Every other website with bond facts failed: the last one may be the only one that knows the bond."""
    know(phone, COMPANY)
    clock = Clock(monkeypatch, {"bse": 7})
    failed = dict.fromkeys(FACTS, SourceFailed("server_error"))
    assert phone.service(failed | {"bse": bond_a("bse")}).look_up(ISIN)
    assert phone.rows("SELECT sources_ok FROM fetch_run ORDER BY started_at")[-1] == (1,)
    assert clock.now == 7


def test_FEAT009_XC48_TC215_another_bond_of_a_known_company_asks_the_agencies_at_once(phone, monkeypatch):
    """Characters 4 to 7 of the ISIN are the company."""
    know(phone, COMPANY)
    clock = Clock(monkeypatch, {})
    phone.service({"bse": bond_a("bse", isin="INE000X07014")}).look_up("INE000X07014")
    assert {company for _, name, company in clock.asked if name in AGENCIES} == {"Example Finance Limited"}
    assert clock.agencies_asked() == 0


@pytest.mark.parametrize("early", [True, False], ids=["the old name has the D", "the new name has the D"])
def test_FEAT009_XC48_TC215_a_company_with_a_new_name_is_asked_for_by_that_name_too(phone, monkeypatch, early):
    know(phone, COMPANY)
    clock = Clock(monkeypatch, {})
    names = iter([WARNS, None] if early else [None, WARNS])
    bonds = {name: bond_a(name, company="Example Money Limited") for name in ("indiabondinfo", "nsdl")}
    assert form(phone, bonds | {"care": lambda: next(names)}) == D
    care = [(at, company) for at, name, company in clock.asked if name == "care"]
    assert care == [(0, "Example Finance Limited"), (1, "Example Money Limited")]


def test_FEAT009_XC48_TC215_the_same_name_in_other_letters_is_not_asked_again(phone, monkeypatch):
    know(phone, COMPANY)
    clock = Clock(monkeypatch, {})
    form(phone, {"indiabondinfo": bond_a(company="EXAMPLE FINANCE LTD."), "care": WARNS})
    assert clock.agencies_asked() == 0


def test_FEAT009_XC48_TC215_an_agency_that_is_late_with_the_new_name_is_named(phone, monkeypatch):
    """Its "no" for the old name is not its word about the new one."""
    know(phone, COMPANY)
    clock = Clock(monkeypatch, {})
    thread = clock.thread

    def slow(target, args, **more):
        clock.takes["care"] = None if args[3].company == "Example Money Limited" else 1
        return thread(target, args, **more)

    monkeypatch.setattr(sync.threading, "Thread", slow)
    assert form(phone, {"indiabondinfo": bond_a("indiabondinfo", CRISIL, company="Example Money Limited")}) == NO_D
    assert clock.now == 7


def unasked(phone, *answers):
    """A Fetch in which no website names the company."""
    return phone.fetch(*(replace(one, company=None) for one in answers))


def test_FEAT009_XC48_TC216_agencies_that_were_not_asked_are_silent_in_the_saved_run(phone):
    unasked(phone, bond_a("cdsl"))
    run = phone.rows("SELECT run_outcome, sources_failed, error_detail FROM fetch_run")
    assert run == [("partial", 5, ", ".join(f"{CODES[name]}: timeout" for name in AGENCIES))]


def test_FEAT009_XC48_TC216_a_good_grade_never_stands_alone_when_no_agency_was_asked(phone):
    """Also not in the saved bond; the next Fetch that knows the company brings the grade back."""
    found = unasked(phone, bond_a("cdsl", CRISIL), bond_a("nse", unrated=True))
    assert (found.rating, found.unrated, found.story.ratings, found.story.history) == (None, None, (), ())
    assert "rating" not in found.given_by
    assert phone.ratings() == []
    assert phone.rows("SELECT is_unrated FROM bond_instrument") == [(0,)]
    assert phone.fetch(bond_a("cdsl", CRISIL)).rating.grade == "AA"


@pytest.mark.parametrize(("grade", "stays"), [("BBB-", False), ("BB+", True), ("D", True)])
def test_FEAT009_XC48_TC216_a_low_grade_stays_when_no_agency_was_asked(phone, grade, stays):
    earlier = rated("AA", "icra", d(1, 3))
    bond = bond_a("cdsl", rated(grade, "icra", d(1)), CRISIL, earlier_ratings=(earlier,))
    found = unasked(phone, bond)
    assert (found.rating and found.rating.grade) == (grade if stays else None)
    assert "AA" not in str(found.story) or stays
    assert any(one.before == "AA" for one in found.story.signals) == stays


def test_FEAT009_XC48_TC216_unrated_stays_when_no_website_gave_a_grade(phone):
    assert unasked(phone, bond_a("cdsl", unrated=True)).unrated is True


def test_FEAT009_XC48_TC216_a_saved_grade_is_shown_as_old_data(phone):
    """Saved before this rule: no website of today holds it up, so the form says that it is old."""
    phone.fetch(bond_a("cdsl", CRISIL))
    phone.run("UPDATE issuer_company SET company_name = NULL")
    found = unasked(phone, bond_a("cdsl", CRISIL))
    assert (found.rating.grade, "rating" in found.older) == ("AA", True)


@pytest.mark.parametrize("trigger", ["isinEntry", "refreshIcon"])
def test_FEAT009_XC48_TC210_a_website_whose_own_limit_ended_is_no_no(phone, monkeypatch, trigger):
    """We stopped waiting for it, whichever limit it was; the Sync of a bond then says "no answer" too."""
    Clock(monkeypatch, {})
    with pytest.raises(UpstreamFailed):
        phone.service({"bse": SourceFailed("timeout", "read")}).look_up(ISIN, trigger)
