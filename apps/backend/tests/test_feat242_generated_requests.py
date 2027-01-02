"""Requests made from the contract itself, good and broken ones, sent to the running engine (test plan 8.6).

DKBT_REQUESTS is the number for each operation: 100 in the checks of a change."""

import copy
import itertools
import json
import os
import re
import uuid
from collections import Counter

import pytest
import schemathesis
import yaml
from backend.src.features.portfolio import round as refreshes
from backend.src.features.sync.market import Market
from contract_help import CONTRACTS
from goals_help import GOAL, a_goal
from hypothesis import HealthCheck, given, settings
from request_double import Response
from schemathesis.core.failures import FailureGroup
from stored import ISIN, d, rated, whole_bond
from watchlist_help import isin_of, running

BUILT = (
    "archiveGoal",
    "createBond",
    "createGoal",
    "createPayment",
    "deleteWatchBond",
    "dismissAlert",
    "getAlerts",
    "getBondDetail",
    "getBonds",
    "getCashflowMatrix",
    "getGoalDetail",
    "getGoals",
    "getHealth",
    "getLiquidity",
    "getPayments",
    "getPlannedPayouts",
    "getPrefs",
    "getSyncState",
    "getWatchDetail",
    "getWatchMonths",
    "linkGoal",
    "lookupIsin",
    "markChangesSeen",
    "moveBond",
    "refreshBondFacts",
    "refreshWatchlist",
    "restoreGoal",
    "setWatchSort",
    "updateBond",
    "updateGoal",
    "updatePrefs",
)
OWN_VERSION = ("PATCH /goals/{goalId}", "PATCH /prefs")
REQUESTS = int(os.environ.get("DKBT_REQUESTS", "100"))
BEFORE = whole_bond("nse", rated("AA", "care", d(1, 1)))
LOWERED = whole_bond("nse", rated("AA-", "care", d(1, 11)))
HELD_ISIN = isin_of("HELD")
HELD = whole_bond("nse", rated("AA", "care", d(1, 1)), isin=HELD_ISIN, company="Held Example Limited")
OF_A_HOLDING = ("/detail", "/payments", "/refresh")
RUNNING, NUMBERS = [], itertools.count(1)
WATCHED = "SELECT id FROM bond_position WHERE id NOT IN (SELECT bond_position_id FROM holding)"
WRITTEN = yaml.safe_load((CONTRACTS / "openapi.yaml").read_text(encoding="utf-8"))
MANY = settings(max_examples=REQUESTS, deadline=None, database=None, suppress_health_check=list(HealthCheck))


def running_engine(environ, start):
    """The contract is read before a test starts, the engine only for it."""
    return RUNNING[0].app(environ, start)


CONTRACT = schemathesis.openapi.from_path(CONTRACTS / "openapi.yaml")
CONTRACT.app = running_engine
CONTRACT.config.generation.update(deterministic=True)
# a rule between two fields stands only in the words of the contract: refused_by_a_rule looks at these refusals
CONTRACT.config.checks.positive_data_acceptance.enabled = False


@pytest.fixture(scope="module")
def saved(tmp_path_factory):
    """One engine for all requests, so that each finds what the earlier ones left."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(Market, "start", lambda *_: None)
        patch.setattr(refreshes, "clock", itertools.count(step=60).__next__)  # each refresh comes a minute later
        with running(tmp_path_factory.mktemp("generated"), patch) as engine:
            hold_one(engine)
            RUNNING[:] = [engine]
            yield engine


def hold_one(engine):
    """A bought bond with more due payouts than payments are made here; no request can remove it."""
    row = engine.saved(HELD, isin=HELD_ISIN)["id"]
    engine.phone.run(
        "INSERT INTO holding (bond_position_id, invested_minor, quantity, purchase_on) VALUES (?, 10000000, 1, ?)",
        row,
        "2010-01-20",
    )


def held(engine):
    """The bond of hold_one, not one that a request has moved."""
    return engine.rows("SELECT v.bond_position_id FROM v_bond_position v WHERE v.isin = ?", HELD_ISIN)[0][0]


def to_move(engine):
    """A watched bond of a company of its own: a moved bond stays, and its company gets no second one."""
    isin = isin_of(f"{next(NUMBERS):04}")
    bond = whole_bond("nse", rated("AA", "care", d(1, 1)), isin=isin, company=f"Example {isin} Limited")
    return engine.saved(bond, isin=isin)["id"]


def to_link(engine):
    """A bought bond without a goal; a link stays too."""
    row = to_move(engine)
    engine.buy(row)
    return row


def form_of_the_move(engine, body):
    """The form as the app sends it for a bond without old payouts to tick, one of many days and amounts."""
    return body | {"executionDate": "2026-12-01", "goalId": None, "payouts": []}


def due_payment(engine, _):
    """The first payout that is still due, as the app sends it."""
    payouts = engine.ask("getBondDetail", "GET", f"/bonds/{held(engine)}/detail").json["payouts"]
    one = next(one for one in payouts if one["state"] == "due")
    return {"month": one["month"], "amount": one["amount"], "remarksChip": "onTime"}


def lowered_bond(engine):
    engine.saved(BEFORE)
    engine.phone.now += engine.phone.step
    engine.fetch(LOWERED)


def there(engine, table):
    """The number of a bond or an alert that is there, also after a request removed the last one."""
    wanted = WATCHED if table == "bond_position" else "SELECT id FROM alert"
    if not engine.rows(wanted):
        nothing_watched(engine)
        lowered_bond(engine)
    return engine.rows(f"{wanted} ORDER BY id DESC")[0][0]


def nothing_watched(engine):
    for (bond,) in engine.rows(WATCHED):
        engine.remove(bond)


def ready_to_save(engine, body):
    """The app saves what a Fetch has found, with the risk that the owner has confirmed."""
    nothing_watched(engine)
    engine.fetch(LOWERED)
    body.pop("ownValues", None)
    return body | {"isin": ISIN, "watchState": "watching", "confirmedRisk": "high"}


BODIES = {
    "POST /bonds": ready_to_save,
    "POST /bonds/{bondId}/payments": due_payment,
    "POST /bonds/{bondId}/move": form_of_the_move,
    "POST /bonds/{bondId}/goal": lambda engine, _: {"goalId": a_goal(engine)},
}
ONCE = {"POST /bonds/{bondId}/move": to_move, "POST /bonds/{bondId}/goal": to_link}


def half(value):
    """The same half of all values in each run: the others stay as they were made."""
    return len(str(value)) % 2 == 0


def for_goals_and_settings(case, engine):
    """A goal that exists, days in their order, and a change without an old version."""
    if "goalId" in case.path_parameters and half(case.path_parameters["goalId"]):
        case.path_parameters["goalId"] = a_goal(engine)
    if case.operation.label in OWN_VERSION and half(case.body):
        case.headers.pop("If-Match", None)
        allowed = ("name", "monthlyAmount", "hideAmounts", "startupHideAmounts")
        case.body = {name: value for name, value in case.body.items() if name in allowed}
    if case.operation.label == "POST /goals" and half(case.body):
        case.body |= {"startDate": GOAL["start_on"], "endDate": GOAL["end_on"]}


def as_the_app_sends_it(case, engine):
    """What no schema can say: a number that exists, a new key for each tap, a decimal without an exponent."""
    for name, table in (("bondId", "bond_position"), ("alertId", "alert")):
        if name in case.path_parameters and half(case.path_parameters[name]):
            label = case.operation.label
            chosen = ONCE.get(label) or (held if label.endswith(OF_A_HOLDING) else None)
            case.path_parameters[name] = chosen(engine) if chosen else there(engine, table)
    for_goals_and_settings(case, engine)
    if "Idempotency-Key" in case.headers:
        case.headers["Idempotency-Key"] = str(uuid.uuid4())
    if case.operation.label == "PATCH /bonds/{bondId}":
        case.headers["If-Match"] = engine.version(case.path_parameters["bondId"])
    if "isin" in case.query and half(case.query["isin"]):
        case.query["isin"] = f"IN{case.query['isin'][2:]}"
    if "cursor" in case.query and half(case.query["cursor"]):
        del case.query["cursor"]
    if isinstance(case.query.get("couponPercent"), float):
        case.query["couponPercent"] = f"{case.query['couponPercent']:.4f}"
    if "purchaseDate" in case.query and half(case.query["quantity"]):
        case.query["purchaseDate"] = "2026-01-10"
    change = BODIES.get(case.operation.label)
    if change and half(case.body):
        case.body = change(engine, case.body)


def refused_by_a_rule(ctx, response, case):
    """A request that is right by the contract is never refused by the engine's own copy of the schemas."""
    if case.meta.generation.mode.is_positive and response.status_code in (400, 422):
        reasons = [one["message"] for one in response.json().get("errors", [])]
        assert reasons and not [one for one in reasons if "does not meet the rule" in one], reasons


def names_in(contract, app):
    """The operationId that the contract has for each address of the engine; None where it has no such address."""
    return {
        contract["paths"]
        .get(re.sub(r"<(?:\w+:)?(\w+)>", r"{\1}", rule.rule), {})
        .get(verb.lower(), {})
        .get("operationId")
        for rule in app.url_map.iter_rules()
        for verb in rule.methods - {"HEAD", "OPTIONS"}
    }


def ask(case, engine, answers, **more):
    if case.meta.generation.mode.is_positive:
        as_the_app_sends_it(case, engine)
    answer = case.call_and_validate(headers=engine.nonce, additional_checks=[refused_by_a_rule], **more)
    answers[answer.status_code] += 1


def must_succeed(operation, answers):
    """Refusals alone prove nothing: the documented success must be among the answers."""
    name = operation.definition.raw["operationId"]
    good = [int(status) for status in operation.definition.raw["responses"] if str(status).startswith("2")]
    assert good and sum(answers[status] for status in good), f"{name} never gave {good}, only {dict(answers)}"


@pytest.fixture
def answers(request):
    """How often each status came for one operation; at its end the success must be among them."""
    counted = Counter()
    yield counted
    must_succeed(request.getfixturevalue("operation_of")[0], counted)


@pytest.fixture
def operation_of():
    return []


def test_FEAT242_XC25_TC109_every_operation_of_the_engine_is_asked(saved):
    assert {rule.endpoint for rule in saved.app.url_map.iter_rules()} == set(BUILT)
    assert names_in(WRITTEN, saved.app) == set(BUILT)


@CONTRACT.include(operation_id=list(BUILT)).parametrize()
@MANY
def test_FEAT242_XC25_TC109_the_answer_is_one_of_the_contract(case, saved, operation_of, answers):
    operation_of[:] = [case.operation]
    ask(case, saved, answers)


def test_FEAT242_XC25_TC129_an_engine_that_refuses_every_request_is_found(saved):
    """Each refusal alone is an answer of the contract; only the missing success tells it."""
    refusal = {"code": "validationError", "title": "Not valid", "status": 400, "detail": "Not valid"}
    refusal |= {"correlationId": "0" * 26, "errors": [{"field": "view", "message": "not allowed"}]}

    def refusing(environ, start):
        return Response(json.dumps(refusal), 400, content_type="application/problem+json")(environ, start)

    operation, counted = CONTRACT["/bonds"]["GET"], Counter()

    @MANY
    @given(case=operation.as_strategy())
    def every_request(case):
        ask(case, saved, counted, app=refusing)

    every_request()
    assert set(counted) == {400}
    with pytest.raises(AssertionError, match="getBonds never gave"):
        must_succeed(operation, counted)


def test_FEAT242_XC25_TC130_a_renamed_operation_is_found(saved):
    renamed = copy.deepcopy(WRITTEN)
    renamed["paths"]["/bonds"]["get"]["operationId"] = "getBonds2"
    assert names_in(renamed, saved.app) ^ set(BUILT) == {"getBonds", "getBonds2"}


def test_FEAT242_XC25_TC110_a_changed_field_is_found(saved):
    def changed(environ, start):
        answer = Response.from_app(saved.app, environ)
        body = json.loads(answer.get_data())
        body["state"] = body.pop("status")
        answer.set_data(json.dumps(body))
        return answer(environ, start)

    case = CONTRACT["/health"]["GET"].Case()
    with pytest.raises(FailureGroup) as found:
        case.call_and_validate(headers=saved.nonce, app=changed)
    assert '"status" is a required property' in str(found.value)
