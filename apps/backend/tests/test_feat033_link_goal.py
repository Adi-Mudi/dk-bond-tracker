"""linkGoal: a bought bond without a goal gets one, once (FEAT-033 AC-3)."""

import pytest
from goals_help import at_once
from move_help import a_new_goal, after_each_stop, link, link_before, logged, moving, refused, saved_so_far, stored
from portfolio_engine import GOAL, company_of, detail
from watchlist_help import tap


@pytest.fixture
def engine(tmp_path, monkeypatch):
    with moving(tmp_path, monkeypatch) as one:
        one.family = a_new_goal(one, "F", goal_name="Family Vacation 2027")
        link_before(one, "roads", one.family)
        yield one


def test_FEAT033_TC22_the_goal_holds_the_bond_with_its_payments(engine):
    lines = len(logged(engine, "cement"))
    assert saved_so_far(engine, engine.family) == 10_135
    answer = link(engine, "cement", engine.family)
    assert answer.status_code == 200, answer.json
    assert (answer.json["goalId"], answer.json["goalName"]) == (engine.family, "Family Vacation 2027")
    assert answer.json == detail(engine, "cement").json["bond"]
    assert logged(engine, "cement")[lines:] == [("fieldFilled", "goal_id", None, engine.family)]
    assert saved_so_far(engine, engine.family) == 65_805


def test_FEAT033_TC23_a_link_stays_and_a_watched_bond_gets_none(engine):
    before = stored(engine)
    for goal in (GOAL, engine.family, "U" * 26):
        assert refused(engine, link(engine, "roads", goal), 409, before=before)["code"] == "conflict"
    refused(engine, link(engine, "finance", GOAL), 404, before=before)


def test_FEAT033_TC24_only_an_open_goal_gets_the_bond(engine):
    archived = a_new_goal(engine, "A", status="archived")
    completed = a_new_goal(engine, "C", rupees=1, end_on="2026-07-31")
    link_before(engine, "energy", completed)
    before = stored(engine)
    for goal in (archived, completed):
        refused(engine, link(engine, "cement", goal), 422, "/goalId", before=before)
    for goal in ("U" * 26, ""):
        refused(engine, link(engine, "cement", goal), 404, before=before)


def test_FEAT033_TC76_a_link_needs_the_nonce_and_a_known_bond(engine):
    before = stored(engine)
    for nonce in ("", "x" * 43):
        answer = link(engine, "cement", GOAL, headers={"X-DKBT-Nonce": nonce})
        assert (answer.status_code, stored(engine)) == (401, before)
    refused(engine, link(engine, "U" * 26, GOAL), 404, before=before)


def test_FEAT033_TC78_no_goal_and_no_company_in_the_log_of_the_engine(engine):
    link(engine, "cement", GOAL)
    link(engine, "cement", engine.family)
    text = engine.log_text()
    assert [word for word in (GOAL, engine.family, "Family", company_of("cement")) if word in text] == []


def test_FEAT033_TC81_TC82_the_same_key_links_once(engine):
    first = link(engine, "cement", GOAL, key=tap(1))
    after = stored(engine)
    engine.start()
    again = link(engine, "cement", GOAL, key=tap(1))
    assert (again.status_code, again.data, stored(engine)) == (200, first.data, after)
    assert link(engine, "cement", engine.family, key=tap(1)).status_code == 422
    assert stored(engine) == after


def test_FEAT033_TC83_a_stop_after_any_statement_leaves_the_whole_link_or_nothing(engine):
    def look():
        return engine.rows(
            "SELECT p.goal_id, (SELECT count(*) FROM change_log WHERE bond_position_id = p.id AND changed_field = 'goal_id'),"
            " (SELECT count(*) FROM saved_answer WHERE idempotency_key = ?) FROM bond_position p WHERE p.id = ?",
            tap(1),
            engine.bond["cement"],
        )[0]

    nothing, whole = (None, 0, 0), (GOAL, 1, 1)
    found = after_each_stop(engine, lambda: link(engine, "cement", GOAL, key=tap(1)), look)
    assert len(found) > 10
    assert [one for one in found if one not in (nothing, whole)] == []
    assert (found[0], found[-1]) == (nothing, whole)


def test_FEAT033_TC23_two_goals_at_the_same_moment(engine):
    asks = [lambda goal=goal: link(engine, "cement", goal) for goal in (GOAL, engine.family)]
    assert at_once(*asks) == [200, 409]
    assert len([one for one in logged(engine, "cement") if one[1] == "goal_id"]) == 1
