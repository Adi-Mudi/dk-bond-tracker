"""How a bond ends: a last payout after the sale, a maturity of the old app, and principal that came early (FEAT-098)."""

from contextlib import closing

import pytest
from backend.src.features.goals.rules import Linked, Paid, Side, by_month
from backend.src.features.portfolio import repository
from backend.src.features.portfolio.limits import new_payment
from backend.src.features.portfolio.plan import Terms
from backend.src.features.portfolio.rules import Saved, left_of, worked_out
from portfolio_engine import GOAL, buy, detail, portfolio, rupees
from portfolio_help import d
from watchlist_help import money

ENDED = "2026-11-15"  # 45 days before today


@pytest.fixture
def engine(tmp_path, monkeypatch):
    with portfolio(tmp_path, monkeypatch) as one:
        yield one


def own(coupon, end=ENDED):
    """A monthly bond of 1,000 rupees; the coupon has four decimals."""
    return f'{{"coupon_percent":{coupon * 10_000},"maturity_on":"{end}"}}'


def pay(engine, month, amount, kind=None, **more):
    body = {"month": month, "amount": money(amount), "remarksChip": "onTime", "paymentType": kind} | more
    return engine.ask("createPayment", "POST", f"/bonds/{engine.bond['finance']}/payments", body)


def sell(engine, month, on, proceeds):
    body = {"month": month, "paymentType": "earlyExit", "exitDate": on, "liquidationProceeds": money(proceeds)}
    body |= {"exitReasonChip": "issuerCallOption", "exitRemark": "sold"}
    return engine.ask("createPayment", "POST", f"/bonds/{engine.bond['finance']}/payments", body)


def states(engine):
    return {one["month"]: one["state"] for one in detail(engine, "finance").json["payouts"]}


def goal_months(engine):
    answer = engine.ask("getGoalDetail", "GET", f"/goals/{GOAL}").json
    return rupees(answer["goal"]["savedAmount"]), sum(
        rupees(one["totalInterestReceived"]) for one in answer["linkedBonds"]
    )


def refused(answer, status, *fields):
    return (answer.status_code, [one["field"] for one in answer.json.get("errors", [])]) == (status, list(fields))


@pytest.fixture
def sold_at_the_end(engine):
    """1,000 rupees at 96 percent: 80 of interest and 72 after TDS. 950 came back in October, so 50 are left.

    The interest of the last payout is more than that. The bond was sold five days after its end."""
    buy(engine, "finance", "2026-09-20", 1, own(96))
    assert pay(engine, "2026-10", 1_022, "interestPlusPrincipal").status_code == 201
    answer = sell(engine, "2026-11", "2026-11-20", 50)
    assert (answer.status_code, answer.json["month"]) == (201, "2026-12")
    return engine


@pytest.mark.parametrize(
    ("kind", "amount", "tds"), [("interestAfterTds", 72, 8), ("grossInterest", 80, 0), (None, 72, 8), (None, 80, 0)]
)
def test_FEAT098_TC80_the_last_payout_after_an_exit_is_interest(sold_at_the_end, kind, amount, tds):
    last = next(one for one in detail(sold_at_the_end, "finance").json["payouts"] if one["month"] == "2026-11")
    assert (last["state"], rupees(last["scheduledPrincipal"]), rupees(last["amount"])) == ("due", 0, 72)
    answer = pay(sold_at_the_end, "2026-11", amount, kind)
    assert answer.status_code == 201, answer.json
    assert [rupees(answer.json[name]) for name in ("interest", "principal", "tds")] == [80, 0, tds]
    told = detail(sold_at_the_end, "finance").json
    assert (told["bond"]["status"], told["payoutCounts"]["due"]) == ("Matured", 0)


def test_FEAT098_TC80_it_brings_no_principal_any_more(sold_at_the_end):
    before = sold_at_the_end.everything()
    for kind, amount in (("principalOnly", 50), ("interestPlusPrincipal", 122)):
        assert refused(pay(sold_at_the_end, "2026-11", amount, kind), 422, "/amount")
    again = pay(sold_at_the_end, "2026-11", 122, "maturityRedemption")
    assert (again.status_code, again.json["detail"]) == (409, "This bond is finished already.")
    assert sold_at_the_end.everything() == before


def test_FEAT098_TC80_an_older_payout_still_brings_principal_after_an_exit(engine):
    buy(engine, "finance", "2026-09-20", 1, own(96))
    sell(engine, "2026-12", "2026-11-20", 500)
    assert pay(engine, "2026-10", 572, "interestPlusPrincipal").status_code == 201


def test_FEAT098_TC89_the_saved_last_payout_has_the_day_of_its_money(sold_at_the_end):
    """Its month still names the last payout: the app must not look for it by the day. Saved, nothing more is accepted."""
    answer = pay(sold_at_the_end, "2026-11", 72, creditDate="2026-11-17")
    assert answer.status_code == 201, answer.json
    told = detail(sold_at_the_end, "finance").json
    last = next(one for one in told["payouts"] if one["month"] == told["bond"]["maturityDate"][:7])
    assert (told["bond"]["maturityDate"], last["date"], last["state"]) == (ENDED, "2026-11-17", "paid")
    assert (last["cycleNumber"], rupees(last["scheduledPrincipal"])) == (2, 0)
    before = sold_at_the_end.everything()
    for kind, amount in ((None, 72), ("grossInterest", 80), ("principalOnly", 50), ("maturityRedemption", 122)):
        assert pay(sold_at_the_end, "2026-11", amount, kind).status_code == 409, kind
    assert sold_at_the_end.everything() == before


@pytest.fixture
def old(engine):
    """The old app saved the maturity of 2,000 rupees without its principal and without a day. September is missing."""
    buy(engine, "finance", "2026-08-20", 2, own(12))
    row = engine.bond["finance"]
    engine.phone.run("UPDATE bond_position SET goal_id = ? WHERE id = ?", GOAL, row)
    rows = [
        {
            "payout_month": month,
            "cycle_number": cycle,
            "payment_type": kind,
            "received_minor": amount,
            "tds_minor": 2_00,
        }
        | {"holding_id": row, "principal_minor": 0, "remarks_chip": "other", "recorded_at": engine.now_ms()}
        for month, cycle, kind, amount in (
            ("2026-10", 2, "interestAfterTds", 18_00),
            ("2026-11", 3, "maturityRedemption", 2_018_00),
        )
    ]
    with closing(engine.phone.database.connect()) as conn:
        repository.add_old_payments(conn, rows, engine.now_ms())
    engine.start()
    return engine


def test_FEAT098_TC81_a_maturity_of_the_old_app_brought_all_the_principal(old):
    assert states(old) == {"2026-09": "due", "2026-10": "paid", "2026-11": "paid"}
    before, goal = old.everything(), goal_months(old)
    for kind, amount in (("principalOnly", 2_000), ("principalOnly", 0.01), ("interestPlusPrincipal", 2_018)):
        assert refused(pay(old, "2026-09", amount, kind), 422, "/amount")
    assert (old.everything(), goal_months(old)) == (before, goal)
    assert pay(old, "2026-09", 18).status_code == 201
    assert goal_months(old) == (goal[0] + 18, goal[1] + 18)


def test_FEAT060_TC62_principal_in_an_older_month_changes_no_maturity_of_the_old_app(old):
    """Such a row could be saved before PG-42: the goal still counts the invested amount as the principal (D-07)."""
    goal = goal_months(old)
    old.phone.run(
        "INSERT INTO monthly_payment (id, holding_id, payout_month, cycle_number, payment_type, received_minor, tds_minor,"
        " principal_minor, credit_on, remarks_chip, recorded_at)"
        " VALUES (?, ?, '2026-09', 1, 'principalOnly', 200000, 0, 200000, '2026-09-15', 'onTime', 1)",
        "P" * 26,
        old.bond["finance"],
    )
    old.start()
    assert goal_months(old) == goal


def test_FEAT060_TC63_the_goal_and_its_bond_say_the_same_interest(engine):
    """All principal came in October, so the maturity of this app is nothing but interest."""
    buy(engine, "finance", "2026-09-20", 2, own(12))
    engine.phone.run("UPDATE bond_position SET goal_id = ? WHERE id = ?", GOAL, engine.bond["finance"])
    saved, interest = goal_months(engine)
    assert pay(engine, "2026-10", 2_018, "interestPlusPrincipal").status_code == 201
    assert pay(engine, "2026-11", 18).json["paymentType"] == "maturityRedemption"
    assert goal_months(engine) == (saved + 36, interest + 36)


def test_FEAT098_TC81_the_day_tells_the_old_app_from_this_one():
    old, new = Saved("2026-11", "maturityRedemption", 90_00, 0, 10_00), Saved("2026-10", "principalOnly", 4_00, 4_00, 0)
    assert (left_of(10_00, [old]), left_of(10_00, [old, new]), left_of(10_00, [old, new], "2026-11")) == (0, 0, 6_00)
    ours = Saved("2026-11", "maturityRedemption", 90_00, 0, 10_00, d("2026-11-15"))
    assert left_of(10_00, [ours, new]) == 6_00
    for credit_on, returns in ((None, 0), (d("2026-11-15"), 90_00)):
        bond = Linked(d("2026-08-20"), 1_000_00, (Paid("2026-11", "maturityRedemption", 90_00, 0, credit_on),))
        assert by_month([bond])["2026-11"] == Side(0, returns)


@pytest.fixture
def without_interest(engine):
    """1,000 rupees at 0 percent until 15 November: its only payout is the principal."""
    buy(engine, "finance", "2026-08-20", 1, own(0))
    assert states(engine) == {"2026-11": "due"}
    return engine


@pytest.mark.parametrize(
    "steps", [[("2026-10", 1_000)], [("2026-09", 400), ("2026-10", 600)], [("2026-10", 600), ("2026-09", 400)]]
)
def test_FEAT098_TC82_a_bond_without_interest_ends_when_all_its_principal_came(without_interest, steps):
    for month, amount in steps:
        assert detail(without_interest, "finance").json["bond"]["status"] == "Danger"
        assert pay(without_interest, month, amount, "principalOnly").status_code == 201
    told = detail(without_interest, "finance").json
    bond, returns = told["bond"], told["returnsOverview"]
    assert (bond["status"], bond["payoutsDue"], bond["payoutBlock"]["label"]) == ("Matured", 0, "last")
    assert [one["state"] for one in told["payouts"]] == ["paid"] * len(steps)
    assert (told["next12Months"], told["payoutCounts"]["total"], returns["xirrPercent"]) == (None, None, 0)


def test_FEAT098_TC82_the_bond_is_finished_for_every_later_payment(without_interest):
    pay(without_interest, "2026-10", 1_000, "principalOnly")
    before = without_interest.everything()
    for answer in (pay(without_interest, "2026-11", 5), sell(without_interest, "2026-11", "2026-11-20", 5)):
        assert (answer.status_code, answer.json["detail"][:22]) == (409, "This bond is finished.") or (
            answer.status_code, answer.json["detail"]
        ) == (409, "This bond is finished already.")  # fmt: skip
    assert without_interest.everything() == before


def test_FEAT098_TC82_after_a_sale_a_payout_of_nothing_is_not_due(without_interest):
    assert sell(without_interest, "2026-11", "2026-11-20", 900).status_code == 201
    assert "due" not in states(without_interest).values()
    assert detail(without_interest, "finance").json["bond"]["status"] == "Matured"


def test_FEAT098_TC82_with_interest_still_to_come_the_bond_goes_on(engine):
    buy(engine, "finance", "2026-09-20", 1, own(12, "2027-06-15"))
    assert pay(engine, "2026-10", 1_000, "principalOnly").status_code == 201
    told = detail(engine, "finance").json
    assert (told["bond"]["status"], told["payoutCounts"]["due"]) == ("Danger", 2)
    assert rupees(told["payouts"][-1]["amount"]) == 9


RANDOM = [  # of 20,000 random bonds beside sums of their own: terms, today, what was saved, and the payouts still open
    # plan 5: sold after its end
    (
        ("2024-09-29", 1, 10000000, 833820, "quarterly", 21, "2025-05-09"),
        "2025-05-16",
        [
            ("2025-02", "interestAfterTds", 1876095, 0, 208455, "2025-02-21"),
            ("2025-03", "earlyExit", 1, 0, 0, "2025-05-09"),
        ],
        [("2024-11", 1876095, 0), ("2025-05", 1876095, 0)],
    ),
    # plan 77: sold after its end
    (
        ("2025-03-29", 2, 100, 80000, "halfYearly", 16, "2025-11-04"),
        "2026-01-15",
        [
            ("2025-06", "earlyExit", 200, 0, 0, "2026-01-15"),
        ],
        [("2025-05", 7, 0), ("2025-11", 7, 0)],
    ),
    # plan 94: sold after its end
    (
        ("2024-07-13", 10, 10000000, 95000, "monthly", 22, "2024-10-18"),
        "2025-07-28",
        [
            ("2024-08", "interestAfterTds", 712500, 0, 79167, "2024-08-22"),
            ("2024-11", "earlyExit", 1, 0, 0, "2024-10-18"),
        ],
        [("2024-07", 712500, 0), ("2024-09", 712500, 0), ("2024-10", 712500, 0)],
    ),
    # plan 322: 0 percent, all principal came
    (
        ("2025-06-13", 2, 100000, 0, "halfYearly", 19, "2029-08-17"),
        "2029-09-06",
        [
            ("2027-10", "interestPlusPrincipal", 200000, 200000, 0, "2029-09-06"),
        ],
        [],
    ),
    # plan 339: 0 percent, all principal came
    (
        ("2023-05-25", 1, 100000, 0, "annual", 27, "2027-07-11"),
        "2024-11-01",
        [
            ("2027-07", "principalOnly", 50000, 50000, 0, "2024-11-01"),
            ("2023-09", "principalOnly", 50000, 50000, 0, "2024-11-01"),
        ],
        [],
    ),
    # plan 367: ended in the old app
    (
        ("2023-02-05", 2, 100, 120000, "halfYearly", 30, "2025-05-16"),
        "2025-07-07",
        [
            ("2024-05", "interestAfterTds", 11, 0, 1, None),
            ("2025-05", "maturityRedemption", 211, 0, 1, None),
            ("2023-05", "interestAfterTds", 11, 0, 1, "2023-05-30"),
        ],
        [("2023-11", 11, 0), ("2024-11", 11, 0)],
    ),
    # plan 376: ended in the old app
    (
        ("2024-11-19", 2, 100, 95000, "annual", 13, "2029-01-22"),
        "2029-02-15",
        [
            ("2025-01", "interestAfterTds", 17, 0, 2, None),
            ("2026-01", "interestAfterTds", 17, 0, 2, None),
            ("2029-01", "maturityRedemption", 217, 0, 2, None),
        ],
        [("2027-01", 17, 0), ("2028-01", 17, 0)],
    ),
    # plan 476: ended in the old app
    (
        ("2024-05-24", 10, 10000000, 120000, "annual", 8, "2028-08-08"),
        "2028-10-04",
        [
            ("2028-08", "maturityRedemption", 110800000, 0, 1200000, None),
            ("2024-08", "interestAfterTds", 10800000, 0, 1200000, "2024-08-08"),
        ],
        [("2025-08", 10800000, 0), ("2026-08", 10800000, 0), ("2027-08", 10800000, 0)],
    ),
    # plan 504: 0 percent, all principal came
    (
        ("2024-04-19", 2, 100, 0, "quarterly", 6, "2026-07-21"),
        "2026-03-25",
        [
            ("2024-10", "interestPlusPrincipal", 200, 200, 0, "2026-03-25"),
        ],
        [],
    ),
]


@pytest.mark.parametrize(("facts", "today", "saved", "still_open"), RANDOM)
def test_FEAT098_TC83_what_a_finished_bond_still_waits_for(facts, today, saved, still_open):
    """Each open payout with its amount after TDS and its principal; every one of these bonds is over."""
    bought, quantity, face, coupon, cycle, credit_day, end = facts
    terms = Terms(d(bought), quantity, face, coupon, cycle, credit_day, None, d(end))
    came = [Saved(*one, on and d(on)) for *one, on in saved]
    found = worked_out(terms, came, (), d(today))
    told = [(one.month, one.amount_minor, one.planned.principal_minor) for one in found.lines if not one.saved]
    assert (told, found.state.name) == (still_open, "Matured")
    for month, amount, _ in still_open:
        sent = {"month": month, "amount": money(amount / 100), "remarksChip": "onTime"}
        assert new_payment(sent, found, d(today))["principal_minor"] == 0
