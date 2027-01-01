"""The payouts a bought bond should bring, worked out from its facts and never stored (D-01)."""

import datetime as dt
from dataclasses import dataclass

from backend.src.features.portfolio.money import YEAR_DAYS, Payout, half_up, tds_of
from backend.src.features.sync.rules import MONTHS, PayoutCycle, SourceFacts, day_in_month

COUPON_PARTS = 10_000  # a percent with four decimals as a whole number
MONTHS_AHEAD = 60


@dataclass(frozen=True)
class Terms:
    """A purchase with the facts that count; None is a fact that nobody knows."""

    purchase_on: dt.date
    quantity: int
    face_value_minor: int | None
    coupon: int | None
    payout_cycle: PayoutCycle | None
    credit_day: int
    start_on: dt.date | None = None
    maturity_on: dt.date | None = None

    @property
    def principal_minor(self) -> int:
        return self.quantity * (self.face_value_minor or 0)


def terms_of(facts: SourceFacts, purchase_on: dt.date, quantity: int, credit_day: int | None) -> Terms:
    """`facts` are the own values of the owner before those of the website; `credit_day` is the one of the holding."""
    coupon = facts.coupon_percent
    return Terms(
        purchase_on,
        quantity,
        facts.face_value_minor,
        None if coupon is None else int(coupon * COUPON_PARTS),
        facts.payout_cycle,
        credit_day or facts.credit_day or 1,
        facts.start_on,
        facts.maturity_on,
    )


def payouts(terms: Terms, today: dt.date) -> tuple[Payout, ...]:
    """Every payout after the day of the purchase, numbered from 1; none when a needed fact is missing."""
    cycle, coupon = terms.payout_cycle, terms.coupon
    if terms.face_value_minor is None or coupon is None or cycle is None:
        return ()
    of_100_years = terms.principal_minor * coupon
    if cycle == "atMaturity":
        days = [terms.maturity_on] if terms.maturity_on else []
        held = (terms.maturity_on - terms.purchase_on).days if terms.maturity_on else 0
        gross = half_up(of_100_years * max(YEAR_DAYS, held), 100 * COUPON_PARTS * YEAR_DAYS)
    else:
        days = days_of(terms, MONTHS[cycle], today)
        gross = half_up(of_100_years * MONTHS[cycle], 1200 * COUPON_PARTS)
    found = [(on, terms.principal_minor if on == terms.maturity_on else 0) for on in days if on > terms.purchase_on]
    worth_it = [(on, principal) for on, principal in found if gross or principal]  # no interest, nothing to wait for
    return tuple(
        Payout(number, on, gross, tds_of(gross), principal) for number, (on, principal) in enumerate(worth_it, 1)
    )


def days_of(terms: Terms, step: int, today: dt.date) -> list[dt.date]:
    """Counted back from the month of the end to that of the purchase; without an end from the first month of the bond."""
    if end := terms.maturity_on:
        last = month_count(end)
        months = range(last, month_count(terms.purchase_on) - 1, -step)
        return [end if month == last else day_in_month(month, terms.credit_day) for month in reversed(months)]
    first = month_count(terms.start_on or terms.purchase_on)
    return [
        day_in_month(month, terms.credit_day) for month in range(first, month_count(today) + MONTHS_AHEAD + 1, step)
    ]


def month_count(on: dt.date) -> int:
    """The number that day_in_month of sync/rules.py takes."""
    return on.year * 12 + on.month - 1


def first_to_ask(terms: Terms, today: dt.date) -> tuple[Payout, ...]:
    """The payouts the Move asks for: those the owner should have got before today."""
    return tuple(one for one in payouts(terms, today) if one.on < today)
