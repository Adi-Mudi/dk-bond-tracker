"""The check before the import commits (legacy import §2 step 4, FEAT-236 FR-004): every old row is in the new file
or named, and the paise totals of the received payments and of the invested amounts agree."""

import sqlite3

from backend.src.features.maintenance import rules

Left = tuple[str, object, str]  # (bond | goal | payment | incomplete, what names it, why)
HELD: set[object] = set()  # the old ids of the bonds that came in as Holdings; check() sums their old amounts


class CheckFailed(Exception):
    """The count or paise check of legacy import §2 step 4 found a difference: nothing was changed."""


def check(old: sqlite3.Connection, new: sqlite3.Connection, left: list[Left]) -> None:
    """legacy import §2 step 4: every old row is in the new file or on the list, and the paise totals agree."""

    def n(sql: str, c: sqlite3.Connection = old) -> int:
        return int(c.execute(sql).fetchone()[0] or 0)

    def gone(kind: str) -> int:
        return sum(1 for x in left if x[0] == kind)

    ledger = [
        (r[0], r[1], rules.payment_state(r[1], r[2]))
        for r in old.execute("SELECT id, amount, month FROM payment_ledger WHERE paid = 1")
    ]
    if n("SELECT count(*) FROM bonds") != n("SELECT count(*) FROM bond_position", new) + gone("bond"):
        raise CheckFailed("bond count")
    if sum(1 for _, _, state in ledger if state) != n(
        "SELECT count(*) FROM monthly_payment WHERE recorded_at IS NOT NULL", new
    ) + gone("payment"):
        raise CheckFailed("payment count")
    if n("SELECT count(*) FROM financial_goals") != n("SELECT count(*) FROM goal", new) + gone("goal"):
        raise CheckFailed("goal count")
    stays = {x[1] for x in left if x[0] == "payment"}
    money = sum(rules.paise(amount) for i, amount, state in ledger if state == "paid" and i not in stays)
    if money != n("SELECT sum(received_minor) FROM monthly_payment", new):
        raise CheckFailed("payment total")
    invested = [rules.paise(r[1]) for r in old.execute("SELECT id, amount FROM bonds") if r[0] in HELD]
    if len(invested) != n("SELECT count(*) FROM holding", new) or sum(invested) != n(
        "SELECT sum(invested_minor) FROM holding", new
    ):
        raise CheckFailed("invested total")
