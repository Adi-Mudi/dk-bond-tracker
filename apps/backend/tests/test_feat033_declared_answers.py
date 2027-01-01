"""The answers of the contract that come seldom, from the running engine: another kind of body, a damaged file, a phone
that stores nothing more. And the answers that never come, with the proof (FEAT-033)."""

import json
from contextlib import contextmanager

import pytest
from backend.src.features.portfolio import round as refreshes
from backend.src.features.sync.rules import SourceFailed
from contract_help import assert_answer
from goals_help import at_once
from move_help import TWELVE, form, link, logged, move, moving, stored
from portfolio_engine import GOAL, website
from test_feat088_engine import NEW_GOAL, PAYMENT
from watchlist_help import tap

FULL = """CREATE TRIGGER no_room BEFORE INSERT ON saved_answer
BEGIN SELECT RAISE(ABORT, 'database or disk is full'); END"""
BODIES = {
    "moveBond": ("POST", "/bonds/{finance}/move", form()),
    "linkGoal": ("POST", "/bonds/{cement}/goal", {"goalId": GOAL}),
    "createPayment": ("POST", "/bonds/{housing}/payments", PAYMENT),
    "createGoal": ("POST", "/goals", NEW_GOAL),
    "updateGoal": ("PATCH", f"/goals/{GOAL}", {"name": "Another name"}),
    "updatePrefs": ("PATCH", "/prefs", {"hideAmounts": True}),
}
WITHOUT_A_BODY = {
    "refreshBondFacts": ("POST", "/bonds/{roads}/refresh", None),
    "restoreGoal": ("POST", f"/goals/{GOAL}/restore", None),
}
WRITES = BODIES | WITHOUT_A_BODY
NO_WEBSITE = {
    "getBonds": "/bonds?view=holding",
    "getCashflowMatrix": "/portfolio/cashflow",
    "getGoals": "/goals",
    "getPrefs": "/prefs",
}


@pytest.fixture
def engine(tmp_path, monkeypatch):
    with moving(tmp_path, monkeypatch) as one:
        one.clock = 1_000.0
        monkeypatch.setattr(refreshes, "clock", lambda: one.clock)
        monkeypatch.setattr("backend.src.features.sync.market.Market.start", lambda *_: None)
        yield one


def send(engine, operation, key=None):
    method, path, body = WRITES[operation]
    return engine.ask(operation, method, path.format(**engine.bond), body, key=key)


@pytest.mark.parametrize("operation", BODIES)
def test_FEAT033_TC51_another_kind_of_body_is_refused_and_stores_nothing(engine, operation):
    """The same body is taken as JSON, so only its kind was wrong."""
    method, path, body = BODIES[operation]
    before, client = stored(engine), engine.app.test_client()
    for kind in (None, "text/plain", "application/x-www-form-urlencoded", "application/jsonp", "text/json"):
        headers = engine.nonce | {"Idempotency-Key": tap(1)}
        place = path.format(**engine.bond)
        answer = client.open(place, method=method, data=json.dumps(body), headers=headers, content_type=kind)
        assert_answer(operation, answer)
        assert (answer.status_code, answer.json["title"]) == (415, "Unsupported media type"), kind
    assert stored(engine) == before
    assert send(engine, operation, tap(1)).status_code in (200, 201)


@contextmanager
def a_full_phone(engine):
    """A rule in the database itself refuses the last row of every write."""
    engine.phone.run(FULL)
    yield
    engine.phone.run("DROP TRIGGER no_room")


@pytest.mark.parametrize("operation", ["linkGoal", "updateGoal", "restoreGoal"])
def test_FEAT033_TC84_a_phone_that_stores_nothing_more_takes_the_whole_write_back(engine, operation):
    """The last row is refused, after the change was written; the same tap works when there is room again."""
    if operation == "restoreGoal":
        engine.ask("archiveGoal", "POST", f"/goals/{GOAL}/archive")
    before = stored(engine)
    with a_full_phone(engine):
        says_nothing_of_the_inside(send(engine, operation, tap(1)))
    assert stored(engine) == before
    assert send(engine, operation, tap(1)).status_code == 200
    assert stored(engine) != before


def test_FEAT088_TC79_a_phone_that_stores_nothing_more_keeps_the_last_facts_of_a_refresh(engine):
    engine.websites(website("roads"))
    before = stored(engine)
    with a_full_phone(engine):
        says_nothing_of_the_inside(send(engine, "refreshBondFacts", tap(1)))
    assert stored(engine) == before
    engine.clock += 31
    assert send(engine, "refreshBondFacts", tap(1)).status_code == 200


def says_nothing_of_the_inside(answer):
    assert (answer.status_code, answer.json["code"]) == (500, "internalError")
    for word in ("room", "disk", "sqlite", "saved_answer", "malformed", "/home", ".py"):
        assert word not in answer.text


def test_FEAT033_TC84_a_damaged_file_is_no_list_of_payouts(engine):
    """Without the page with the bonds nobody knows the payouts: an error, never an empty list."""
    path = f"/bonds/{engine.bond['finance']}/planned-payouts"
    asked = {"purchaseDate": "2026-01-10", "quantity": "100"}
    file = engine.folder / "bonds.db"
    [(page, size)] = engine.rows(
        "SELECT rootpage, (SELECT page_size FROM pragma_page_size) FROM sqlite_master WHERE name = 'bond_position'"
    )
    engine.phone.database.empty_log()
    whole = file.read_bytes()
    file.write_bytes(whole[: (page - 1) * size] + b"\xff" * size + whole[page * size :])
    says_nothing_of_the_inside(engine.ask("getPlannedPayouts", "GET", path, query=asked))
    file.write_bytes(whole)
    assert len(engine.ask("getPlannedPayouts", "GET", path, query=asked).json["payouts"]) == 12


def test_FEAT088_TC80_no_wait_of_a_website_stops_an_operation_that_asks_none(engine):
    """Never given: 429 of getBonds, getCashflowMatrix, getGoals, getPrefs and moveBond. The contract names it for none but
    getBonds and getPrefs, which belong to other lanes too.

    Only a question to a website has to wait. Here every website says "too many requests"."""
    engine.websites(everyone=SourceFailed("rate_limited", retry_after=60))
    assert send(engine, "refreshBondFacts").status_code == 429
    asked = engine.rows("SELECT count(*) FROM fetch_run")
    for _ in range(35):  # more than the 30 questions a minute that a website allows
        for operation, path in NO_WEBSITE.items():
            assert engine.ask(operation, "GET", path).status_code == 200
    assert move(engine, "finance", goalId=GOAL, payouts=TWELVE).status_code == 200
    assert send(engine, "refreshBondFacts").status_code == 429
    assert engine.rows("SELECT count(*) FROM fetch_run") == asked


def test_FEAT070_TC27_no_state_of_a_goal_refuses_its_archive_or_its_return(engine):
    """Never given, so the contract names it no more: 409 of archiveGoal and restoreGoal. Every state of a goal allows both.

    Open, completed and archived goals, each asked twice, by two taps at the same moment too."""

    def ask(operation):
        return engine.ask(f"{operation}Goal", "POST", f"/goals/{GOAL}/{operation}")

    for state in ("active", "achieved"):
        if state == "achieved":
            move(engine, "finance", goalId=GOAL, payouts=TWELVE)
        assert ask("restore").json["status"] == state
        for operation, after in (("archive", "archived"), ("restore", state)):
            assert at_once(*[lambda one=operation: ask(one)] * 2) == [200, 200]
            assert ask(operation).json["status"] == after
        assert at_once(lambda: ask("archive"), lambda: ask("restore")) == [200, 200]
        ask("restore")


def test_FEAT088_TC78_no_state_of_a_held_bond_refuses_a_refresh(engine):
    """Never given, so the contract names it no more: 409 of refreshBondFacts. A held bond in every state is asked again.

    On-going, Danger, Maturing, Matured, just bought, and beside a payment of the same moment."""
    move(engine, "finance")
    seen = set()
    for name in ("housing", "cement", "roads", "steel", "energy", "finance"):
        engine.websites(website(name))
        path = f"/bonds/{engine.bond[name]}"
        seen.add(engine.ask("getBondDetail", "GET", f"{path}/detail").json["bond"]["status"])
        assert engine.ask("refreshBondFacts", "POST", f"{path}/refresh").status_code == 200
    assert seen == {"On-going", "Danger", "Maturing", "Matured"}
    engine.clock += 31
    engine.websites(website("housing"))
    path, lines = f"/bonds/{engine.bond['housing']}/refresh", len(logged(engine, "housing"))
    both = (lambda: send(engine, "createPayment"), lambda: engine.ask("refreshBondFacts", "POST", path))
    assert at_once(*both) == [200, 201]
    assert len(logged(engine, "housing")) == lines + 1
    assert link(engine, "housing", GOAL).status_code == 409  # a conflict of the bond itself is said by other operations
