"""The small reads of the services: the saved payments of a bond, and a goal for the Move and the bond page (FEAT-033)."""

import datetime as dt
import re
from pathlib import Path

import pytest
from backend.src.features.goals import repository as goals
from backend.src.features.goals import service as goals_service
from backend.src.features.portfolio.service import PortfolioService
from backend.src.features.sync.market import Market
from backend.src.shared.db import Database
from backend.src.shared.errors import NotFound, RuleViolated, ValidationFailed
from test_feat033_stores import EXIT, GOAL, INTEREST, conn, hold, link, pay
from test_feat237_store_upgrade import CHANGELOG, add, uid

__all__ = ["conn"]
TODAY = dt.date(2026, 12, 30)
MATURITY = {**INTEREST, "payment_type": "maturityRedemption", "principal_minor": 200_000, "received_minor": 272_000}
SELLER = {**INTEREST, "received_minor": 0, "tds_minor": 0, "credit_on": None, "is_not_for_me": 1}


@pytest.fixture
def service(tmp_path, conn):
    database = Database(tmp_path / "bonds.db", CHANGELOG)
    return PortfolioService(database, lambda *_: None, Market(database), lambda *_: None)


def made(conn, n=1, day="2026-07-01", **values):
    at = int(dt.datetime.fromisoformat(f"{day}T00:00:00+05:30").timestamp() * 1000)
    add(conn, "goal", id=uid("G", n), **GOAL | values, created_at=at)
    return uid("G", n)


def test_FEAT088_TC66_the_saved_payments_come_in_pages_in_the_order_of_their_months(conn, service):
    hold(conn, 0)
    for cycle, month in enumerate(("2026-09", "2026-10", "2026-11"), 1):
        pay(conn, 0, month, cycle, **INTEREST)
    first = service.get_payments(uid("P", 0), limit=2)
    assert ([one.month for one in first.rows], first.cursor) == (["2026-09", "2026-10"], first.rows[-1].row)
    second = service.get_payments(uid("P", 0), cursor=first.cursor, limit=2)
    assert ([one.month for one in second.rows], second.cursor) == (["2026-11"], None)
    assert service.get_payments(uid("P", 0), limit=3).cursor is None  # the last page is exactly full


def test_FEAT088_TC67_a_bond_without_a_payment_has_an_empty_page(conn, service):
    hold(conn, 0)
    page = service.get_payments(uid("P", 0))
    assert (page.rows, page.cursor) == ([], None)


@pytest.mark.parametrize("row", [uid("P", 1), "nothing"])
def test_FEAT088_TC68_only_a_bought_bond_has_payments(conn, service, row):
    hold(conn, 0)  # the bond 1 is only watched
    with pytest.raises(NotFound):
        service.get_payments(row)


def test_FEAT088_TC68_a_wrong_cursor_is_refused(conn, service):
    hold(conn, 0)
    with pytest.raises(ValidationFailed) as refused:
        service.get_payments(uid("P", 0), cursor="nothing")
    assert refused.value.errors[0]["field"] == "query:/cursor"


def test_FEAT060_TC47_an_open_goal_may_get_a_bond(conn):
    row = made(conn)
    assert goals_service.open_goal(conn, row, TODAY) == goals.goal(conn, row)


def test_FEAT060_TC48_a_goal_that_is_not_there_is_not_found(conn):
    for ask in (goals_service.open_goal, goals_service.short):
        with pytest.raises(NotFound):
            ask(conn, "nothing", TODAY)


@pytest.mark.parametrize("status", ["archived", "achieved"])
def test_FEAT060_TC48_a_closed_goal_gets_no_bond(conn, status):
    row = made(conn, goal_status=status)
    with pytest.raises(RuleViolated) as refused:
        goals_service.open_goal(conn, row, TODAY)
    assert refused.value.errors[0]["field"] == "/goalId"


def test_FEAT060_TC48_a_goal_that_reached_its_amount_gets_no_bond(conn):
    row = made(conn, monthly_amount_minor=100_000, start_on="2026-08-01", end_on="2026-09-30")
    link(conn, 0, row)
    assert goals_service.open_goal(conn, row, TODAY)  # the bond is only watched
    hold(conn, 0)
    with pytest.raises(RuleViolated):
        goals_service.open_goal(conn, row, TODAY)


def test_FEAT060_TC49_the_short_form_has_the_saved_amount_and_the_state(conn):
    row = made(conn)
    link(conn, 0, row)
    hold(conn, 0)
    pay(conn, 0, "2026-09", 1, **INTEREST)
    assert goals_service.short(conn, row, TODAY) == goals_service.Short(
        row, "Example Goal", 272_000, "active", "behind"
    )


def test_FEAT060_TC6_the_principal_the_proceeds_and_the_payout_of_the_seller_are_no_return(conn):
    row = made(conn)
    for n, values in enumerate((MATURITY, EXIT, SELLER)):
        link(conn, n, row)
        hold(conn, n)
        pay(conn, n, "2026-12", 1, **values)
    assert goals_service.short(conn, row, TODAY).saved_minor == 3 * 200_000 + 72_000


def test_FEAT060_TC49_an_archived_goal_has_no_state(conn):
    row = made(conn, goal_status="archived")
    found = goals_service.short(conn, row, TODAY)
    assert (found.status, found.health) == ("archived", None)


def test_FEAT060_TC7_the_months_before_the_goal_was_made_in_india_are_not_missed(conn):
    row = made(conn, day="2026-12-01")  # still November in London
    assert goals_service.short(conn, row, TODAY).health == "onTrack"
    assert goals_service.short(conn, row, dt.date(2027, 1, 1)).health == "behind"


def test_FEAT060_TC7_the_time_of_india_is_written_once_in_the_engine():
    source = Path(goals_service.__file__).parents[2]
    made = re.compile(r"timezone\(.*hours=5")
    found = [
        str(one.relative_to(source)) for one in source.rglob("*.py") if made.search(one.read_text(encoding="utf-8"))
    ]
    assert found == ["shared/texts.py"]
