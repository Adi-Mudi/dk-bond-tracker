"""Amounts of a payout in whole paise: interest, principal and TDS, the days that count, and the yearly return.

`interest` is always before TDS, so interest + principal = amount + TDS."""

import datetime as dt
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

Kind = Literal[
    "interestAfterTds", "grossInterest", "interestPlusPrincipal", "principalOnly", "maturityRedemption", "earlyExit"
]
Problem = Literal[
    "notPositive", "noPrincipal", "belowTheInterest", "belowThePrincipal", "aboveThePrincipal", "onlyMaturity"
]
WrongDay = Literal["inTheFuture", "beforeThePurchase"]
WITH_AMOUNT: tuple[Kind, ...] = (
    "interestAfterTds",
    "grossInterest",
    "interestPlusPrincipal",
    "principalOnly",
    "maturityRedemption",
)
YEAR_DAYS = 365
LOWEST, HIGHEST = -0.95, 5.0
STEPS = 100


@dataclass(frozen=True)
class Payout:
    """One planned payout of a bond, as plan.py works it out.

    `is_last` also holds for a last payout whose principal came back before."""

    number: int
    on: dt.date
    gross_minor: int
    tds_minor: int
    principal_minor: int
    is_last: bool = False

    @property
    def month(self) -> str:
        return self.on.isoformat()[:7]

    @property
    def net_minor(self) -> int:
        """The interest after TDS."""
        return self.gross_minor - self.tds_minor

    @property
    def total_minor(self) -> int:
        """What the owner gets."""
        return self.net_minor + self.principal_minor

    @property
    def ends(self) -> bool:
        return self.is_last or self.principal_minor > 0


@dataclass(frozen=True)
class Parts:
    interest_minor: int
    principal_minor: int
    tds_minor: int


def half_up(amount: int, divisor: int) -> int:
    """The one division of an amount that is not negative; half a paisa goes up (DBC-17)."""
    return (2 * amount + divisor) // (2 * divisor)


def tds_of(gross_minor: int) -> int:
    return half_up(gross_minor, 10)


def allowed_kinds(amount_minor: int, planned: Payout | None, principal_minor: int) -> tuple[Kind, ...]:
    """The types to choose from for an amount; an early exit is a way of its own.

    The last payout with all the principal that is left is a maturity and nothing else, or the bond would never end (D-06)."""
    return ("maturityRedemption",) if ends_the_bond(amount_minor, planned, principal_minor) else WITH_AMOUNT


def ends_the_bond(amount_minor: int, planned: Payout | None, principal_minor: int) -> bool:
    return planned is not None and planned.ends and amount_minor >= principal_minor


def parts(kind: Kind, amount_minor: int, tds_on: bool, planned: Payout | None, principal_minor: int) -> Parts | Problem:
    """What an amount that came to the bank is made of, or why it cannot be. An early exit has no parts: check_exit.

    `planned` is the payout of the month, if it has one; `principal_minor` is what the bond still has of its principal."""
    if amount_minor <= 0:
        return "notPositive"
    if kind not in allowed_kinds(amount_minor, planned, principal_minor):
        return "onlyMaturity"
    net, tds = (planned.net_minor, planned.tds_minor) if planned else (0, 0)
    principal = {
        "principalOnly": amount_minor,
        "maturityRedemption": principal_minor,
        "interestPlusPrincipal": amount_minor - (net if tds_on else net + tds),
    }.get(kind, 0)
    received = amount_minor - principal
    if problem := problem_of(kind, principal, received, principal_minor):
        return problem
    if kind == "grossInterest" or not tds_on:
        tds = 0
    elif received != net:
        tds = half_up(received, 9)
    return Parts(received + tds, principal, tds)


def problem_of(kind: Kind, principal: int, received: int, principal_minor: int) -> Problem | None:
    if principal < 0:
        return "belowTheInterest"
    if received < 0:
        return "belowThePrincipal"
    if principal > principal_minor:
        return "aboveThePrincipal"
    return "noPrincipal" if kind == "interestPlusPrincipal" and principal == 0 else None


def kind_of(amount_minor: int, planned: Payout, principal_minor: int) -> tuple[Kind, bool] | None:
    """The type that fits a typed amount and whether TDS is on, the first that fits; None when the owner has to choose."""
    whole: Kind = "maturityRedemption" if planned.ends else "interestPlusPrincipal"
    net, gross = planned.net_minor, planned.gross_minor
    with_principal: tuple[tuple[int, Kind, bool], ...] = (
        (principal_minor + net, whole, True),
        (principal_minor + gross, whole, False),
    )
    fitting: tuple[tuple[int, Kind, bool], ...] = (
        (net, "interestAfterTds", True),
        (gross, "grossInterest", False),
        (principal_minor, "principalOnly", False),
        *with_principal,
    )
    if ends_the_bond(amount_minor, planned, principal_minor):
        fitting = (*with_principal, (principal_minor, whole, True))
    return next(
        ((kind, tds_on) for expected, kind, tds_on in fitting if amount_minor > 0 and is_near(amount_minor, expected)),
        None,
    )


def is_near(amount_minor: int, expected_minor: int) -> bool:
    """At most ₹ 1 off, or 1% up to ₹ 5."""
    off = abs(amount_minor - expected_minor)
    return expected_minor > 0 and (off <= 100 or (off <= 500 and off * 100 <= expected_minor))


def check_day(on: dt.date, purchase_on: dt.date, today: dt.date) -> WrongDay | None:
    """A Credit Date or an Exit Date: from the day of the purchase to today."""
    if on > today:
        return "inTheFuture"
    return "beforeThePurchase" if on < purchase_on else None


def check_exit(
    exit_on: dt.date, proceeds_minor: int, purchase_on: dt.date, today: dt.date
) -> tuple[tuple[str, Problem | WrongDay], ...]:
    """Every wrong field of an early exit, by its name in the contract. Reason and remark are checked at the edge."""
    wrong: list[tuple[str, Problem | WrongDay]] = []
    if problem := check_day(exit_on, purchase_on, today):
        wrong.append(("exitDate", problem))
    if proceeds_minor <= 0:
        wrong.append(("liquidationProceeds", "notPositive"))
    return tuple(wrong)


def xirr(flows: Sequence[tuple[dt.date, int]], year_days: float = YEAR_DAYS) -> float | None:
    """The return of a year in percent, not rounded. None when it is not between −95% and 500%: never a wrong number."""
    first = min((on for on, _ in flows), default=None)
    if first is None or len({on for on, _ in flows}) < 2:
        return None

    def worth(rate: float) -> float:
        return sum(amount * (1 + rate) ** (-(on - first).days / year_days) for on, amount in flows)

    low, high = LOWEST, HIGHEST
    try:
        if not worth(low) >= 0 >= worth(high):
            return None
    except OverflowError:  # more than two hundred years
        return None
    for _ in range(STEPS):
        middle = (low + high) / 2
        low, high = (middle, high) if worth(middle) > 0 else (low, middle)
    return low * 100
