"""The contract names every refusal of the writes of Portfolio and Goals (engine plan, part 6) and the limits of their
answers. Each limit is one that the engine or the database keeps already; the test beside it reads that place."""

import datetime as dt

import pytest
from backend.src.features.goals import rules as goal_rules
from backend.src.features.portfolio import money, rules, schemas, service
from backend.src.shared.ids import new_id
from contract_help import CONTRACTS, answer_place, assert_answer, checker, follow
from goals_help import Goals
from portfolio_engine import detail, portfolio
from portfolio_help import d

OPENAPI = CONTRACTS / "openapi.yaml"
GOAL, GOAL_PAGE, BOND, PAYMENT, MATRIX = (
    CONTRACTS / "schemas" / f"{name}.json"
    for name in ("goal", "goal-detail", "bond-detail", "payment", "portfolio-matrix")
)
MONTHS = (goal_rules.LAST_YEAR - goal_rules.FIRST_YEAR + 1) * 12
CYCLES = (service.LAST_YEAR - service.FIRST_YEAR + 1) * 12
OF_A_BOND, OF_A_ROW = "/properties", "/properties/rows/items/properties"
OF_A_CELL = f"{OF_A_ROW}/cells/items/properties"
IDS = [  # new_id makes 26 characters and the database takes no other length; the contract keeps its 30 of every id
    (GOAL, "/properties/id"),
    (GOAL_PAGE, "/properties/linkedBonds/items/properties/bondId"),
    (BOND, f"{OF_A_BOND}/paymentsMiniLedger/items/properties/paymentId"),
    (BOND, f"{OF_A_BOND}/payouts/items/properties/paymentId"),
    (BOND, f"{OF_A_BOND}/goal/oneOf/0/properties/id"),
    (PAYMENT, "/properties/id"),
    (PAYMENT, "/properties/bondId"),
    (MATRIX, f"{OF_A_ROW}/bondId"),
    (MATRIX, f"{OF_A_CELL}/paymentId"),
]
NUMBERS = [  # the highest number and the next one
    (GOAL, "/properties/totalMonths", MONTHS, MONTHS + 1),
    (GOAL, "/properties/completedMonths", MONTHS, MONTHS + 1),
    (GOAL, "/properties/missedMonthsCount", MONTHS, MONTHS + 1),
    (GOAL_PAGE, "/properties/missedMonthsCount", MONTHS, MONTHS + 1),
    (GOAL_PAGE, "/properties/totals/properties/months", MONTHS, MONTHS + 1),
    (GOAL_PAGE, "/properties/totals/properties/completed", MONTHS, MONTHS + 1),
    (PAYMENT, "/properties/cycleNumber", schemas.MOST_LINES, schemas.MOST_LINES + 1),
    (MATRIX, f"{OF_A_CELL}/cycleNumber", CYCLES, CYCLES + 1),
    (BOND, f"{OF_A_BOND}/payoutCounts/properties/notForMe", 1, 2),
    (BOND, f"{OF_A_BOND}/next12Months/oneOf/0/properties/payouts", 13, 14),
    (BOND, f"{OF_A_BOND}/returnsOverview/properties/xirrPercent", money.HIGHEST * 100, money.HIGHEST * 100 + 0.01),
    (BOND, f"{OF_A_BOND}/returnsOverview/properties/xirrPercent", money.LOWEST * 100, money.LOWEST * 100 - 0.01),
]


@pytest.fixture
def engine(tmp_path, monkeypatch):
    with portfolio(tmp_path, monkeypatch) as one:
        yield one


def refuses(file, place, value):
    return [one.validator for one in checker(file, place).iter_errors(value)]


def items_of(operation):
    return answer_place(operation, 200) + "/properties/items"


@pytest.mark.parametrize(
    ("operation", "status", "code"),
    [
        ("createPayment", 404, "notFound"),
        ("createPayment", 409, "conflict"),
        ("archiveGoal", 422, "validationError"),
        ("restoreGoal", 422, "validationError"),
        ("refreshBondFacts", 422, "validationError"),
    ],
)
def test_FEAT098_TC32_FEAT070_TC27_the_contract_names_each_refusal(operation, status, code):
    place = answer_place(operation, status)
    example = follow(OPENAPI, f"#{place.removesuffix('/schema')}")[1]["example"]
    assert (example["status"], example["code"]) == (status, code)
    checker(OPENAPI, place).validate(example)


@pytest.mark.parametrize(
    ("operation", "status"),
    [
        ("archiveGoal", 409),
        ("restoreGoal", 409),
        ("refreshBondFacts", 409),
        ("moveBond", 429),
        ("getCashflowMatrix", 429),
        ("getGoals", 429),
    ],
)
def test_FEAT033_TC95_the_contract_promises_no_answer_that_never_comes(operation, status):
    """Why each of them never comes is shown in test_feat033_declared_answers.py."""
    with pytest.raises(KeyError, match=str(status)):
        answer_place(operation, status)


@pytest.mark.parametrize(("file", "place"), IDS)
def test_FEAT033_TC94_an_id_of_an_answer_has_at_most_30_characters(file, place):
    assert not refuses(file, place, new_id(1_798_761_600_000))
    assert not refuses(file, place, "x" * 30)
    assert refuses(file, place, "x" * 31)


@pytest.mark.parametrize(("file", "place", "last", "beyond"), NUMBERS)
def test_FEAT033_TC94_a_number_of_an_answer_ends_where_the_engine_ends(file, place, last, beyond):
    assert not refuses(file, place, last)
    assert refuses(file, place, beyond) in (["maximum"], ["minimum"])


@pytest.mark.parametrize(
    ("file", "place", "most"),
    [
        (GOAL_PAGE, "/properties/months", MONTHS),
        (BOND, f"{OF_A_BOND}/paymentsMiniLedger", schemas.MOST_LINES),
        (OPENAPI, "getGoals", 1_000),
        (OPENAPI, "getPayments", 1_000),
    ],
)
def test_FEAT033_TC94_a_list_of_an_answer_ends_where_the_engine_ends(file, place, most):
    place = items_of(place) if file == OPENAPI else place
    assert follow(file, f"#{place}")[1]["maxItems"] == most


def test_FEAT033_TC94_the_longest_goal_keeps_the_limits(engine):
    goals = Goals(engine)
    row = goals.put("Long", "2000-01-01", "2060-12-31", 1)
    page = goals.one(row).json
    assert len(page["months"]) == page["goal"]["totalMonths"] == page["totals"]["months"] == MONTHS
    assert goals.all(limit=1_000).status_code == 200
    assert goals.all(limit=1_001).status_code == 400


def test_FEAT033_TC94_the_page_of_every_bond_keeps_the_limits(engine):
    for name in ("housing", "cement", "roads", "steel", "energy"):
        assert detail(engine, name).status_code == 200  # compared with the contract
    ask = {"operation": "getPayments", "verb": "GET", "path": f"/bonds/{engine.bond['housing']}/payments"}
    assert engine.ask(*ask.values(), query={"limit": 1_000}).status_code == 200
    assert engine.ask(*ask.values(), query={"limit": 1_001}).status_code == 400


def test_FEAT033_TC94_twelve_months_have_at_most_thirteen_payouts():
    """One on the day of today and one on the same day next year, and never two in a month."""
    today, found = d("2026-12-20"), []
    for count in range(rules.month_count(today) - 1, rules.month_count(today) + 20):
        on = dt.date(count // 12, count % 12 + 1, 20)
        planned = money.Payout(len(found) + 1, on, 800, 80, 0)
        found.append(rules.Line(planned.month, on, "due" if on < today else "scheduled", planned))
    assert len(rules.next_12_months(found, today)) == 13


@pytest.mark.parametrize(
    ("operation", "path"),
    [
        ("refreshBondFacts", "/bonds/{bond}/refresh"),
        ("archiveGoal", "/goals/{goal}/archive"),
        ("restoreGoal", "/goals/{goal}/restore"),
    ],
)
def test_FEAT033_TC95_a_tap_without_its_key_is_refused_and_the_contract_says_so(engine, operation, path):
    goals = Goals(engine)
    place = path.format(bond=engine.bond["housing"], goal=goals.put("Trip", "2027-01-01", "2027-12-31", 1))
    before = goals.stored()
    answer = engine.app.test_client().post(place, headers=engine.nonce)
    assert (answer.status_code, answer.json["code"]) == (400, "validationError")
    assert_answer(operation, answer)
    assert goals.stored() == before
