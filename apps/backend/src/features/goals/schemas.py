import datetime as dt
from decimal import Decimal
from typing import Any

from backend.src.features.goals.rules import Progress, Side, added
from backend.src.features.goals.service import GoalDetail, GoalPage, LinkedBond, Shown

MOST_BONDS = 500  # the contract shows so many linked bonds; the sums count every one
NAME_LETTERS = 120


def goals_body(page: GoalPage) -> dict[str, Any]:
    counts = page.counts
    total = sum(counts.values())
    return {
        "items": [goal_body(one) for one in page.rows],
        "nextCursor": page.cursor,
        "total": total,
        "counts": {"all": total} | {name: counts.get(name, 0) for name in ("active", "achieved", "archived")},
    }


def goal_body(one: Shown) -> dict[str, Any]:
    goal, progress = one.goal, one.progress
    changed = dt.datetime.fromtimestamp(goal.updated_at / 1000, dt.UTC)
    return {
        "id": goal.row,
        "name": goal.name,
        "monthlyAmount": money(goal.monthly),
        "startDate": goal.start_on.isoformat(),
        "endDate": goal.end_on.isoformat(),
        "totalMonths": len(progress.rows),
        "targetAmount": money(progress.target_minor),
        "savedAmount": money(progress.saved_minor),
        "note": goal.note,
        "status": one.status,
        "health": progress.health,
        "completedMonths": progress.completed,
        "missedMonthsCount": one.missed,
        "paceText": None,  # the card makes this line from the monthly amount, so that the eye can hide it
        "updatedAt": changed.isoformat(timespec="seconds").replace("+00:00", "Z"),
    }


def goal_detail_body(found: GoalDetail) -> dict[str, Any]:
    shown = found.shown
    progress = shown.progress
    return {
        "goal": goal_body(shown),
        "months": months_body(shown.goal.monthly, progress),
        "totals": totals_body(progress),
        "linkedBonds": [bond_body(one) for one in found.bonds[:MOST_BONDS]],
        "missedMonthsCount": shown.missed,
        "before": side_body(progress.before, progress.before.total_minor),
        "after": side_body(progress.after, progress.saved_minor),
    }


def months_body(target_minor: int, progress: Progress) -> list[dict[str, Any]]:
    return [
        {
            "month": one.month,
            "target": money(target_minor),
            "invested": money(one.invested_minor),
            "returns": money(one.returns_minor),
            "runningTotal": money(one.running_minor),
            "state": one.state,
        }
        for one in progress.rows
    ]


def totals_body(progress: Progress) -> dict[str, Any]:
    """The last row of the table: with the money from before and after the goal it gives the saved amount."""
    inside = [Side(one.invested_minor, one.returns_minor) for one in progress.rows]
    every = added([progress.before, *inside, progress.after])
    return {
        "months": len(progress.rows),
        "completed": progress.completed,
        "target": money(progress.target_minor),
        "invested": money(every.invested_minor),
        "returns": money(every.returns_minor),
    }


def side_body(side: Side, running_minor: int) -> dict[str, Any]:
    return {
        "invested": money(side.invested_minor),
        "returns": money(side.returns_minor),
        "runningTotal": money(running_minor),
    }


def bond_body(one: LinkedBond) -> dict[str, Any]:
    coupon = one.coupon_percent  # ten-thousandths of a percent
    return {
        "bondId": one.row,
        "name": (one.company or one.isin)[:NAME_LETTERS],
        "isin": one.isin,
        "couponPercent": None if coupon is None else float(Decimal(coupon) / 10_000),
        "totalInterestReceived": money(one.interest_minor),
    }


def money(minor: int) -> dict[str, Any]:
    return {"amountMinor": minor, "currency": "INR"}
