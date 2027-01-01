"""The ten example bonds and the three goals of the locked page, for the tests of the Portfolio and the Goals (FEAT-033)."""

import datetime as dt
from dataclasses import replace
from decimal import Decimal

from backend.src.features.portfolio.plan import payouts, terms_of
from backend.src.features.portfolio.rules import Saved, lines
from backend.src.features.sync.rules import SourceFacts

TODAY = dt.date(2026, 12, 30)


def d(text):
    return dt.date.fromisoformat(text)


def facts(coupon, face, cycle, end, credit_day):
    """Face value in rupees, as on the page."""
    return SourceFacts(
        "example",
        coupon_percent=None if coupon is None else Decimal(coupon),
        face_value_minor=None if face is None else face * 100,
        payout_cycle=cycle,
        maturity_on=end and d(end),
        credit_day=credit_day,
    )


FACTS = {
    "housing": facts("9.60", 1000, "monthly", "2028-10-15", 15),
    "cement": facts("8.40", 1000, "quarterly", "2027-02-20", 20),
    "roads": facts("9.00", 1000, "monthly", "2029-01-18", 18),
    "steel": facts("8.00", 1000, "monthly", "2026-11-10", 10),
    "energy": facts("9.20", 1000, "halfYearly", "2029-09-25", 25),
    "finance": facts("9.50", 1000, "monthly", "2029-03-31", 15),
    "power": facts("8.10", 1000, "annual", "2027-02-27", 27),
    "infra": facts("9.10", 1_000_000, "atMaturity", "2030-03-31", None),
    "bank": replace(facts("8.75", 100_000, "annual", None, 20), start_on=d("2024-08-20")),
    "old": facts("9.00", 1000, "annual", "2026-11-30", 30),
}
BOUGHT = {  # day, quantity, payouts that are missed
    "housing": ("2026-08-10", 100, 1),
    "cement": ("2025-06-12", 50, 0),
    "roads": ("2026-11-05", 10, 0),
    "steel": ("2026-01-02", 30, 0),
    "energy": ("2026-04-02", 20, 0),
}


def terms(name, bought=None, quantity=None, **more):
    """One of the ten bonds; a watched one is bought on the given day."""
    on, units, _ = BOUGHT.get(name, ("2026-01-10", 1, 0))
    return replace(terms_of(FACTS[name], d(bought or on), quantity or units, None), **more)


def plan(name, bought=None, quantity=None, today=TODAY, **more):
    return payouts(terms(name, bought, quantity, **more), today)


def saved_as_planned(one, **more):
    """A payment of this payout, saved with the planned amount on its day."""
    kind = "maturityRedemption" if one.principal_minor else "interestAfterTds"
    return Saved(one.month, kind, one.total_minor, one.principal_minor, one.tds_minor, one.on, **more)


def payments(name):
    """What the owner saved: every payout before today, but the missed ones at the end."""
    past = [one for one in plan(name) if one.on < TODAY]
    return [saved_as_planned(one) for one in past[: len(past) - BOUGHT[name][2]]]


def held(name):
    return lines(plan(name), payments(name), TODAY)
