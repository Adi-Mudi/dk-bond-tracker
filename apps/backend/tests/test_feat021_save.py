import datetime as dt
import json
import threading
from decimal import Decimal

import pytest
from backend.src.features.sync import repository as facts
from backend.src.features.sync import storing
from backend.src.features.sync.gateways.client import SourceFailed
from stored import CODES, ISIN, d, rated, says, whole_bond
from watchlist_help import NO_OWN, isin_of, money, tap

GOOD = rated("AA", "care", d(1))


def refusal(answer, status=409):
    assert answer.status_code == status, answer.json
    return answer.json["refusal"]


def test_FEAT021_AC1_TC1_save_stores_the_entry_with_all_fields_of_the_owner(engine):
    engine.fetch(whole_bond("nsdl", GOOD))
    answer = engine.save(
        risk=None,
        amount=money(100000),
        expectedYieldPercent=9.1234,
        qty=3,
        broker="  Zerodha ",
        sourceNote="line 1\r\nline 2 ",
    )
    body = answer.json
    assert (answer.status_code, answer.headers["Location"], answer.headers["ETag"]) == (
        201,
        f"/bonds/{body['id']}",
        '"1"',
    )
    assert (body["amount"], body["expectedYieldPercent"], body["qty"], body["broker"], body["sourceNote"]) == (
        money(100000),
        9.1234,
        3,
        "Zerodha",
        "line 1\nline 2",
    )
    assert (body["company"], body["rating"], body["agency"], body["couponPercent"]) == (
        "Example Finance Limited",
        "AA",
        "care",
        9.5,
    )
    assert (body["maturityDate"], body["creditDay"], body["ownValues"], body["status"]) == (
        "2032-01-19",
        19,
        None,
        "On-going",
    )
    assert engine.rows("SELECT action_code, changed_field FROM change_log") == [("saved", None)]
    assert engine.fetch().json["duplicateInWatchlist"] is True


def test_FEAT021_AC1_TC2_save_works_after_a_fetch_that_found_nothing_and_without_a_fetch(engine):
    engine.websites()
    found = engine.fetch()
    assert found.json["state"] == "notFound"
    first = engine.saved()
    assert (first["company"], first["rating"], first["unrated"]) == (f"Typed {ISIN} Limited", "AA", False)
    other = isin_of("2B2B")
    assert engine.saved(isin=other)["isin"] == other


def test_FEAT021_AC1_TC3_empty_texts_and_control_signs_never_reach_the_database(engine):
    body = engine.saved(broker=" \t ", sourceNote=" \n ")
    assert (body["broker"], body["sourceNote"]) == (None, None)
    row = engine.change(body["id"], broker="Grip\tInvest\u0000", sourceNote="a\u0007b").json
    assert (row["broker"], row["sourceNote"]) == ("Grip Invest", "a b")


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("amount", money(0)),
        ("amount", {"amountMinor": -1, "currency": "INR"}),
        ("expectedYieldPercent", 9.12345),
        ("expectedYieldPercent", 101),
        ("qty", 0),
        ("sourceNote", "x" * 201),
        ("broker", "x" * 61),
        ("company", "Own Limited"),
        ("watchState", "holding"),
        ("confirmedRisk", "yes"),
        ("isin", "INE000"),
        ("isin", "US0378331005"),
        ("isin", f"{ISIN}\n"),
    ],
)
def test_FEAT021_AC2_TC4_a_value_outside_the_limits_stores_nothing(engine, field, value):
    before = engine.everything()
    sent = {"isin": ISIN, "watchState": "watching", field: value}
    answer = engine.ask("createBond", "POST", "/bonds", sent)
    assert (answer.status_code, answer.json["code"]) == (400, "validationError")
    assert field in answer.get_data(as_text=True) or field == "company"
    assert engine.everything() == before


MOST = 100_000_000_000  # paise: 1,00,00,00,000 rupees


def test_FEAT021_AC2_TC28_one_bond_takes_at_most_100_crore_rupees(engine):
    first = engine.saved(amount={"amountMinor": MOST, "currency": "INR"})
    assert first["amount"]["amountMinor"] == MOST
    before = engine.everything()
    above = {"amountMinor": MOST + 1, "currency": "INR"}
    for answer in (engine.save(isin=isin_of("3C3C"), amount=above), engine.change(first["id"], amount=above)):
        assert (answer.status_code, answer.json["code"]) == (400, "validationError")
        assert "/amount" in answer.get_data(as_text=True)
    assert engine.everything() == before


def test_FEAT021_AC3_TC29_an_amount_saved_before_the_limit_stays_readable(engine):
    bond = engine.saved(amount=money(5))["id"]
    engine.phone.run("UPDATE bond_position SET planned_amount_minor = ?", 2**53 - 1)
    assert [row["amount"]["amountMinor"] for row in engine.bonds().json["items"]] == [2**53 - 1]
    assert engine.detail(bond).json["bond"]["amount"]["amountMinor"] == 2**53 - 1
    changed = engine.change(bond, qty=4)
    assert (changed.status_code, changed.json["amount"]["amountMinor"]) == (200, 2**53 - 1)


@pytest.mark.parametrize("raw", ["", "{", "[]", '"a"', '{"isin": NaN}', '{"isin": "\\ud800"}', "[" * 9000])
def test_FEAT021_AC2_TC5_a_body_that_is_no_object_is_refused(engine, raw):
    answer = engine.ask("createBond", "POST", "/bonds", raw=raw)
    assert (answer.status_code, answer.json["code"]) == (400, "validationError")


MONEY = '{"amountMinor": 100000, "currency": "INR"}'
ONCE = {
    "qty": '"qty": 1',
    "amount": f'"amount": {MONEY}',
    "yield": '"expectedYieldPercent": 9.5',
    "own values": f'"ownValues": {json.dumps(NO_OWN)}',
}
INEXACT = {
    "a name twice": ("qty", '"qty": 1, "qty": 500'),
    "a name twice, the same value": ("qty", '"qty": 1, "qty": 1'),
    "a name twice, one with an escape": ("qty", '"qty": 1, "\\u0071ty": 500'),
    "a name twice inside": ("amount", '"amount": {"amountMinor": 1, "amountMinor": 2, "currency": "INR"}'),
    "a quantity just below 1": ("qty", '"qty": 0.99999999999999999999'),
    "a quantity just above 1": ("qty", '"qty": 1.0000000000000000001'),
    "a part of a paisa": ("amount", '"amount": {"amountMinor": 99999999999.4, "currency": "INR"}'),
    "a yield with 20 decimals": ("yield", '"expectedYieldPercent": 9.50000000000000000001'),
    "a yield just above 100": ("yield", '"expectedYieldPercent": 100.00000000000000000001'),
    "a yield near 0": ("yield", '"expectedYieldPercent": 1e-9999999'),
    "a yield without end": ("yield", '"expectedYieldPercent": 1e99999999999999999999'),
    "a quantity without end": ("qty", '"qty": 1e999999'),
    "a coupon with 20 decimals": (
        "own values",
        f'"ownValues": {json.dumps(NO_OWN)}'.replace(
            '"couponPercent": null', '"couponPercent": 9.50000000000000000001'
        ),
    ),
    "a credit day with a part": (
        "own values",
        f'"ownValues": {json.dumps(NO_OWN)}'.replace('"creditDay": null', '"creditDay": 4.99999999999999999999'),
    ),
}


def in_full(**changed):
    fields = [f'"isin": "{ISIN}"', '"watchState": "watching"', '"confirmedRisk": "high"', *(ONCE | changed).values()]
    return "{" + ", ".join(fields) + "}"


@pytest.mark.parametrize("case", INEXACT)
def test_FEAT021_AC2_TC5_a_value_that_is_not_exact_is_refused_not_rounded(engine, case):
    engine.fetch(whole_bond("nsdl", GOOD))
    before = engine.everything()
    field, wrong = INEXACT[case]
    assert wrong != ONCE[field]
    answer = engine.ask("createBond", "POST", "/bonds", raw=in_full(**{field: wrong}))
    assert (answer.status_code, answer.json["code"]) == (400, "validationError"), case
    assert engine.everything() == before
    good = engine.ask("createBond", "POST", "/bonds", raw=in_full())
    assert (good.status_code, good.json["qty"], good.json["expectedYieldPercent"]) == (201, 1, 9.5)


def test_FEAT021_AC2_TC5_a_whole_number_may_have_a_point_and_an_exponent(engine):
    engine.fetch(whole_bond("nsdl", GOOD))
    raw = in_full(qty='"qty": 5.0', **{"yield": '"expectedYieldPercent": 95e-1'})
    body = engine.ask("createBond", "POST", "/bonds", raw=raw).json
    assert (body["qty"], body["expectedYieldPercent"]) == (5, 9.5)


def test_FEAT021_AC2_TC6_another_kind_of_body_is_415_and_no_nonce_is_401(engine):
    client = engine.app.test_client()
    key = {"Idempotency-Key": tap(0)}
    assert client.post("/bonds", data="{}", headers=engine.nonce | key, content_type="text/plain").status_code == 415
    assert client.post("/bonds", json={"isin": ISIN, "watchState": "watching"}, headers=key).status_code == 401
    assert engine.rows("SELECT count(*) FROM bond_position") == [(0,)]


def test_FEAT011_AC1_TC1_the_same_bond_at_the_same_broker_is_refused(engine):
    first = engine.saved(whole_bond("nsdl", GOOD), broker="Zerodha")
    found = refusal(engine.save(broker="KITE", risk=None))
    assert (found["reason"], found["bondId"], found["isin"], found["broker"], found["company"]) == (
        "alreadyWatched",
        first["id"],
        ISIN,
        "Zerodha",
        "Example Finance Limited",
    )


@pytest.mark.parametrize("again", ["Zerodha", "zerodha ", "Kite", "Zerodha-Kite"])
def test_FEAT011_AC1_TC2_the_names_of_one_broker_count_as_one(engine, again):
    engine.saved(whole_bond("nsdl", GOOD), broker="Zerodha")
    assert refusal(engine.save(broker=again))["reason"] == "alreadyWatched"


def test_FEAT011_AC2_TC3_the_same_bond_at_a_second_broker_and_without_one_is_allowed(engine):
    engine.saved(whole_bond("nsdl", GOOD), broker="Zerodha")
    engine.saved(broker="Grip")
    engine.saved()
    assert refusal(engine.save())["reason"] == "alreadyWatched"
    assert engine.rows("SELECT count(*), count(DISTINCT bond_instrument_id) FROM bond_position") == [(3, 1)]


@pytest.mark.parametrize("company", ["INE0", "IN00", "IN10"])
def test_FEAT011_AC3_TC4_another_bond_of_the_company_is_refused_for_every_issuer(engine, company):
    """One rule for every bond: a government issuer counts like a company."""
    one, two = (ISIN[:0] + code for code in codes_of(company))
    first = engine.saved(whole_bond("nsdl", GOOD, isin=one, issuer_type="government"), isin=one)
    engine.fetch(whole_bond("nsdl", GOOD, isin=two, issuer_type="government"), isin=two)
    found = refusal(engine.save(two, risk=None))
    assert (found["reason"], found["bondId"], found["isin"]) == ("companyWatched", first["id"], one)


def codes_of(start):
    found = [f"{start}00X0{number}" for number in ("123", "124")]
    return [with_check_digit(f"{one:0<11}"[:11]) for one in found]


def with_check_digit(body):
    digits = "".join(str(int(sign, 36)) for sign in body)
    total = sum(sum(divmod(int(n) * (2 - place % 2), 10)) for place, n in enumerate(reversed(digits)))
    return f"{body}{-total % 10}"


def test_FEAT011_AC3_TC5_one_company_with_two_codes_is_found_by_its_name(engine):
    one, two = isin_of("1A1A"), isin_of("2B2B")
    engine.saved(whole_bond("nsdl", GOOD, isin=one, company="Example Finance Ltd."), isin=one)
    engine.fetch(whole_bond("nsdl", GOOD, isin=two, company="EXAMPLE FINANCE PRIVATE LIMITED"), isin=two)
    assert refusal(engine.save(two))["reason"] == "companyWatched"


def test_FEAT011_AC3_TC6_an_own_company_name_counts_only_when_no_website_gave_one(engine):
    one, two, three = isin_of("1A1A"), isin_of("2B2B"), isin_of("3C3C")
    engine.saved(whole_bond("nsdl", GOOD, isin=one), isin=one)
    own = NO_OWN | {"company": "Example Finance Pvt. Ltd."}
    assert refusal(engine.save(two, ownValues=own))["reason"] == "companyWatched"
    engine.fetch(whole_bond("nsdl", GOOD, isin=three, company="Other Works Limited"), isin=three)
    assert engine.save(three, ownValues=own).status_code == 201


ALPHA, OTHER = "Alpha Works Limited", isin_of("2B2B")


def raw_answers_gone(engine):
    """The clean-up after midnight in India, 23 hours after the Fetch: the bond stays, its raw answers go."""
    later = storing.now() + dt.timedelta(hours=23)
    with engine.phone.database.write() as conn:
        facts.clear_snapshots(conn, storing.in_ms(later))
    storing.clean_up(engine.phone.database, later)
    assert engine.rows("SELECT count(*) FROM source_snapshot") == [(0,)]


@pytest.mark.parametrize("own", [None, "Quite Another Limited", ALPHA])
def test_FEAT011_AC8_TC11_the_left_out_name_counts_after_the_raw_answers_are_gone(engine, own):
    first = engine.saved(whole_bond("nsdl", GOOD, company=ALPHA))
    engine.fetch(whole_bond("nsdl", GOOD, isin=OTHER, company=ALPHA), isin=OTHER)
    before = refusal(engine.save(OTHER))
    raw_answers_gone(engine)
    named = {"ownValues": NO_OWN | {"company": own}} if own else {}
    found = refusal(engine.save(OTHER, **named))
    assert found == before
    assert (found["reason"], found["bondId"]) == ("companyWatched", first["id"])


def test_FEAT011_AC8_TC12_the_code_of_the_isin_counts_after_the_raw_answers_are_gone(engine):
    one, two = codes_of("INE0")
    engine.saved(whole_bond("nsdl", GOOD, isin=one), isin=one)
    engine.fetch(whole_bond("nsdl", GOOD, isin=two), isin=two)
    raw_answers_gone(engine)
    assert refusal(engine.save(two))["reason"] == "companyWatched"


def test_FEAT011_AC8_TC13_a_name_that_a_sync_left_out_counts_for_the_next_bond(engine):
    """Watched without a name; a Sync brings the name of a watched company, which is then removed."""
    third = isin_of("3C3C")
    first = engine.saved(whole_bond("nsdl", GOOD, company=ALPHA))
    second = engine.saved(isin=OTHER)
    engine.websites(whole_bond("nsdl", GOOD, isin=OTHER, company=ALPHA))
    engine.phone.service(engine.answers).look_up(OTHER, "refreshIcon")
    raw_answers_gone(engine)
    engine.remove(first["id"])
    engine.fetch(whole_bond("nsdl", GOOD, isin=third, company=ALPHA), isin=third)
    found = refusal(engine.save(third))
    assert (found["reason"], found["bondId"]) == ("companyWatched", second["id"])


def test_FEAT011_AC8_TC14_a_left_out_name_is_kept_once_and_goes_when_it_is_free(engine):
    first = engine.saved(whole_bond("nsdl", GOOD, company=ALPHA))
    kept = "SELECT new_value FROM instrument_change WHERE changed_field = 'company_name'"
    for _ in range(3):
        engine.phone.now += engine.phone.step
        engine.fetch(whole_bond("nsdl", GOOD, isin=OTHER, company=ALPHA), isin=OTHER)
    assert engine.rows(kept) == [(ALPHA,)]
    engine.remove(first["id"])
    raw_answers_gone(engine)
    engine.phone.now += engine.phone.step
    engine.fetch(whole_bond("nsdl", GOOD, isin=OTHER, company=ALPHA), isin=OTHER)
    assert engine.saved(isin=OTHER)["company"] == ALPHA


def test_FEAT011_AC8_TC15_two_websites_with_names_of_two_watched_companies(engine):
    beta, third = "Beta Works Limited", isin_of("3C3C")
    first = engine.saved(whole_bond("nsdl", GOOD, company=ALPHA))
    engine.phone.now += engine.phone.step
    engine.saved(whole_bond("nsdl", GOOD, isin=third, company=beta), isin=third)
    both = [whole_bond(code, GOOD, isin=OTHER, company=name) for code, name in (("nsdl", ALPHA), ("indiabonds", beta))]
    engine.fetch(*both, isin=OTHER)
    raw_answers_gone(engine)
    assert refusal(engine.save(OTHER))["bondId"] == first["id"]
    engine.remove(first["id"])
    assert refusal(engine.save(OTHER))["isin"] == third


def test_FEAT011_AC4_TC7_a_bought_bond_of_the_company_is_refused_and_a_finished_one_is_not(engine):
    first = engine.saved(whole_bond("nsdl", GOOD))
    engine.buy(first["id"])
    found = refusal(engine.save(broker="Grip", risk=None))
    assert (found["reason"], found["bondId"]) == ("companyBought", first["id"])
    engine.finish(first["id"])
    second = isin_of("1A1A")
    engine.fetch(whole_bond("nsdl", GOOD, isin=second), isin=second)
    assert engine.save(second, risk=None).status_code == 201


def test_FEAT011_AC5_TC8_an_ended_bond_is_refused_the_last_day_is_not(engine):
    engine.fetch(whole_bond("nsdl", GOOD, maturity_on=d(19)))
    found = refusal(engine.save(risk=None))
    assert (found["reason"], found["endedOn"]) == ("bondEnded", "2026-12-19")
    engine.fetch(whole_bond("nsdl", GOOD, maturity_on=d(20)))
    body = engine.saved()
    assert (body["daysToMaturity"], body["status"]) == (0, "Maturing")


def test_FEAT011_AC5_TC9_the_maturity_date_that_counts_decides(engine):
    engine.fetch(whole_bond("nsdl", GOOD))
    ended = NO_OWN | {"maturityDate": "2024-03-14"}
    assert refusal(engine.save(ownValues=ended))["endedOn"] == "2024-03-14"
    engine.fetch(whole_bond("nsdl", GOOD, maturity_on=d(19)))
    assert engine.save(ownValues=NO_OWN | {"noEndDate": True}).status_code == 201


def test_FEAT011_AC6_TC10_the_refusals_come_in_one_order_and_the_risk_is_last(engine):
    weak = rated("BB", "care", d(1))
    one, two = isin_of("1A1A"), isin_of("1A1A", 2)
    first = engine.saved(whole_bond("nsdl", weak, isin=one), isin=one, broker="Grip")
    engine.fetch(whole_bond("nsdl", weak, isin=two, maturity_on=d(1)), isin=two)
    assert refusal(engine.save(one, risk=None, broker="grip"))["reason"] == "alreadyWatched"
    assert refusal(engine.save(two, risk=None))["reason"] == "companyWatched"
    engine.remove(first["id"])
    assert refusal(engine.save(two, risk=None))["reason"] == "bondEnded"
    engine.fetch(whole_bond("nsdl", weak, isin=two), isin=two)
    assert refusal(engine.save(two, risk=None))["reason"] == "riskNotConfirmed"


GROUPS = [
    ("AAA", "none"),
    ("A-", "none"),
    ("A-(CE)", "none"),
    ("BBB+", "raised"),
    ("BBB", "raised"),
    ("BBB-", "raised"),
    ("BBB-(SO)", "raised"),
    ("BB+", "high"),
    ("BB+(CE)", "high"),
    ("C-", "high"),
    ("D", "high"),
]
SECONDS = {"none": 0, "raised": 15, "high": 30}


@pytest.mark.parametrize("isin", [ISIN, with_check_digit("IN000000X01"), with_check_digit("IN100000X01")])
@pytest.mark.parametrize(("grade", "level"), GROUPS)
def test_FEAT243_AC1_TC1_the_rating_decides_the_wait_for_every_bond(engine, isin, grade, level):
    engine.fetch(whole_bond("nsdl", rated(grade, "care", d(1)), isin=isin, issuer_type="government"), isin=isin)
    answer = engine.save(isin, risk=None)
    if level == "none":
        assert answer.status_code == 201
        return
    found = refusal(answer)
    assert (found["reason"], found["risk"], found["waitSeconds"], found["rating"], found["agency"]) == (
        "riskNotConfirmed",
        level,
        SECONDS[level],
        grade,
        "care",
    )
    assert engine.save(isin, risk=level).status_code == 201


@pytest.mark.parametrize("isin", [ISIN, with_check_digit("IN000000X01"), with_check_digit("IN100000X01")])
@pytest.mark.parametrize("unrated", [None, True], ids=["not known", "unrated"])
def test_FEAT243_AC1_TC2_no_rating_is_high_for_every_bond(engine, isin, unrated):
    engine.fetch(whole_bond("nsdl", isin=isin, issuer_type="government", unrated=unrated), isin=isin)
    found = refusal(engine.save(isin, risk="raised"))
    assert (found["reason"], found["risk"], found["waitSeconds"], found["rating"], found["unrated"]) == (
        "riskNotConfirmed",
        "high",
        30,
        None,
        bool(unrated),
    )


@pytest.mark.parametrize(
    ("website", "own", "level", "counts"),
    [
        ("AA", "BB+", "high", "BB+"),
        ("BB+", "AAA", "high", "BB+"),
        ("AA", "BBB", "raised", "BBB"),
        ("BBB", "AA", "raised", "BBB"),
        ("AA", None, "high", None),
        (None, "AA", "high", None),
        ("AAA", "A-", "none", None),
    ],
)
def test_FEAT243_AC2_TC3_the_worse_of_website_and_own_rating_counts(engine, website, own, level, counts):
    engine.fetch(whole_bond("nsdl", *([rated(website, "care", d(1))] if website else [])))
    pair = {"rating": own, "agency": "icra"} if own else {"unrated": True}
    answer = engine.save(risk=None, ownValues=NO_OWN | pair)
    if level == "none":
        assert answer.status_code == 201
        return
    found = refusal(answer)
    assert (found["risk"], found["rating"]) == (level, counts)


def test_FEAT243_AC3_TC4_a_lower_confirmation_does_not_open_a_higher_risk(engine):
    engine.fetch(whole_bond("nsdl", rated("BB", "care", d(1))))
    before = engine.everything()
    for sent in (None, "none", "raised"):
        assert refusal(engine.save(risk=sent))["risk"] == "high"
    assert engine.everything() == before
    assert engine.save(risk="high").status_code == 201


def test_FEAT243_AC4_TC5_a_change_of_a_saved_bond_needs_no_wait(engine):
    body = engine.saved(whole_bond("nsdl", rated("BB", "care", d(1))))
    answer = engine.change(body["id"], ownValues=NO_OWN | {"rating": "D", "agency": "care"})
    assert (answer.status_code, answer.json["rating"]) == (200, "D")


@pytest.mark.parametrize("own", [None, {"maturityDate": "2032-01-19"}], ids=["alone", "beside an own date"])
def test_FEAT243_AC10_TC6_a_bond_without_an_end_date_is_high_with_every_rating(engine, own):
    engine.fetch(whole_bond("nsdl", rated("AAA", "care", d(1)), maturity_on=None, no_end_date=True))
    more = {"ownValues": NO_OWN | own} if own else {}
    for sent in (None, "raised"):
        found = refusal(engine.save(risk=sent, **more))
        assert (found["reason"], found["risk"], found["waitSeconds"], found["noEndDate"], found["rating"]) == (
            "riskNotConfirmed",
            "high",
            30,
            True,
            "AAA",
        )
    body = engine.save(risk="high", **more)
    assert body.status_code == 201
    assert engine.change(body.json["id"], amount=money(7)).status_code == 200, "only the first Save waits"


def test_FEAT243_AC10_TC7_the_own_no_end_date_counts_and_a_date_does_not(engine):
    engine.fetch(whole_bond("nsdl", rated("AAA", "care", d(1))))
    never = NO_OWN | {"noEndDate": True}
    found = refusal(engine.save(risk=None, ownValues=never))
    assert (found["risk"], found["noEndDate"]) == ("high", True)
    body = engine.save(risk=None).json
    assert body["status"] == "On-going"
    assert engine.change(body["id"], ownValues=never).status_code == 200


def test_FEAT243_AC10_TC8_a_low_rating_alone_names_no_end_date(engine):
    engine.fetch(whole_bond("nsdl", rated("BB", "care", d(1))))
    assert refusal(engine.save(risk=None))["noEndDate"] is False


def test_FEAT021_XC1_TC7_a_double_tap_saves_once(engine):
    engine.fetch(whole_bond("nsdl", GOOD))
    key, found = tap(1), []
    taps = [threading.Thread(target=lambda: found.append(engine.save(key=key))) for _ in range(4)]
    for one in taps:
        one.start()
    for one in taps:
        one.join(20)
    assert [one.status_code for one in found] == [201] * 4
    assert len({one.json["id"] for one in found}) == 1
    assert engine.rows("SELECT count(*) FROM bond_position") == [(1,)]


def test_FEAT021_XC1_TC8_two_taps_with_two_keys_save_once_too(engine):
    engine.fetch(whole_bond("nsdl", GOOD))
    found = []
    taps = [threading.Thread(target=lambda: found.append(engine.save().status_code)) for _ in range(4)]
    for one in taps:
        one.start()
    for one in taps:
        one.join(20)
    assert sorted(found) == [201, 409, 409, 409]


def test_FEAT021_XC2_TC9_a_bond_cleaned_up_between_fetch_and_save_is_saved_by_its_isin(engine):
    engine.fetch(whole_bond("nsdl", GOOD))
    bond = engine.rows("SELECT id FROM bond_instrument")[0][0]
    with engine.phone.database.write() as conn:
        facts.drop_bond(conn, bond)
    found = refusal(engine.save(risk=None))
    assert (found["reason"], len(found["missing"])) == ("detailsMissing", 11)
    assert engine.saved()["company"] == f"Typed {ISIN} Limited"


def test_FEAT021_XC3_TC10_fetch_and_save_at_the_same_moment_lose_nothing(engine):
    engine.fetch(whole_bond("nsdl", GOOD))
    engine.websites(whole_bond("nsdl", GOOD, coupon_percent=Decimal("9.75")))
    found = {}
    both = [
        threading.Thread(target=lambda: found.update(fetch=engine.fetch().status_code)),
        threading.Thread(target=lambda: found.update(save=engine.save(broker="Grip").status_code)),
    ]
    for one in both:
        one.start()
    for one in both:
        one.join(20)
    assert found == {"fetch": 200, "save": 201}
    [row] = engine.bonds().json["items"]
    assert (row["couponPercent"], row["broker"]) == (9.75, "Grip")


def test_FEAT021_XC4_TC11_a_failed_write_leaves_nothing_and_the_same_key_tries_again(engine, monkeypatch):
    engine.fetch(whole_bond("nsdl", GOOD))
    before, key = engine.everything(), tap(2)

    def full(*_):
        raise OSError("disk full")

    with monkeypatch.context() as patch:
        patch.setattr("backend.src.features.watchlist.repository.add_entry", full)
        assert engine.save(key=key, broker="Private Broker").status_code == 500
    assert engine.everything() == before
    assert engine.save(key=key, broker="Private Broker").status_code == 201
    assert "Private Broker" not in engine.log_text()


def test_FEAT021_XC5_TC12_a_wrong_check_digit_can_be_saved_and_removed(engine):
    wrong = ISIN[:-1] + str((int(ISIN[-1]) + 1) % 10)
    body = engine.saved(isin=wrong)
    assert body["isin"] == wrong
    assert engine.remove(body["id"]).status_code == 204
    assert engine.rows("SELECT count(*) FROM bond_instrument") == [(0,)]


def test_FEAT021_XC6_TC13_no_website_answers_and_the_bond_can_still_be_saved(engine):
    engine.websites(everyone=SourceFailed("unreachable"))
    assert engine.fetch().status_code == 502
    assert engine.saved()["isin"] == ISIN


def test_FEAT021_AC3_TC14_save_changes_changes_only_what_was_sent(engine):
    body = engine.saved(whole_bond("nsdl", GOOD), broker="Grip", qty=3, amount=money(5), sourceNote="why")
    answer = engine.change(body["id"], qty=None, sourceNote="because", headers={"If-Match": '"1"'})
    assert (answer.status_code, answer.headers["ETag"]) == (200, '"2"')
    assert answer.json["qty"] is None
    assert answer.json == body | {"qty": None, "sourceNote": "because", "updatedAt": answer.json["updatedAt"]} | {
        "fieldSources": body["fieldSources"] | {"qty": None}
    }
    log = "SELECT changed_field, old_value, new_value FROM change_log WHERE action_code = 'fieldFilled' ORDER BY 1"
    assert engine.rows(log) == [("planned_quantity", "3", None), ("source_note", "why", "because")]


def test_FEAT021_AC3_TC15_the_same_values_again_write_nothing(engine):
    body = engine.saved(whole_bond("nsdl", GOOD), broker="Grip", qty=3)
    before = engine.everything()
    answer = engine.change(body["id"], broker=" Grip", qty=3, ownValues=NO_OWN)
    assert (answer.status_code, answer.headers["ETag"]) == (200, '"1"')
    assert engine.everything() == before


def test_FEAT021_AC3_TC16_a_stale_version_and_an_unknown_entry_change_nothing(engine):
    body = engine.saved(broker="Grip")
    engine.change(body["id"], qty=4)
    before = engine.everything()
    stale = engine.change(body["id"], qty=5, headers={"If-Match": '"1"'})
    assert (stale.status_code, stale.json["code"]) == (412, "conflict")
    for sent in ({}, {"If-Match": ""}, {"If-Match": "*"}, {"If-Match": '"99"'}):
        answer = engine.change(body["id"], qty=5, headers=sent)
        assert answer.status_code == (412 if sent.get("If-Match") else 400), sent
    assert engine.change("0" * 26, qty=5).status_code == 404
    assert engine.change(body["id"]).status_code == 400
    assert engine.everything() == before


def test_FEAT021_AC3_TC17_a_broker_that_is_taken_is_refused_and_an_ended_bond_can_be_edited(engine):
    engine.saved(whole_bond("nsdl", GOOD), broker="Grip")
    second = engine.saved(broker="Zerodha")
    assert refusal(engine.change(second["id"], broker="GRIP"))["reason"] == "alreadyWatched"
    engine.fetch(says("nsdl", GOOD, maturity_on=d(1), company="Example Finance Limited"))
    answer = engine.change(second["id"], amount=money(7))
    assert (answer.status_code, answer.json["daysToMaturity"]) == (200, -19)


def test_FEAT021_AC3_TC18_a_bought_bond_can_no_longer_be_edited(engine):
    body = engine.saved(whole_bond("nsdl", GOOD))
    engine.buy(body["id"])
    before = engine.everything()
    assert refusal(engine.change(body["id"], qty=5))["reason"] == "inPortfolio"
    assert engine.everything() == before


def test_FEAT021_XC7_TC19_a_refusal_names_no_bond_in_the_log(engine):
    engine.saved(whole_bond("nsdl", GOOD), broker="Private Broker")
    refusal(engine.save(broker="Private Broker"))
    text = engine.log_text()
    assert not [word for word in (ISIN, "Example Finance", "Private Broker") if word in text]
    assert len(CODES) > 5


def test_FEAT021_AC3_TC20_an_old_second_bond_of_the_company_does_not_block_a_change(engine):
    """The old app allowed two bonds of one company; both entries stay and can be changed."""
    one, two = isin_of("1A1A"), isin_of("2B2B")
    first = engine.saved(whole_bond("nsdl", GOOD, isin=one), isin=one)
    engine.saved(whole_bond("nsdl", GOOD, isin=two, company="Other Works Limited"), isin=two)
    company = engine.rows("SELECT issuer_company_id FROM bond_instrument WHERE isin = ?", one)[0][0]
    engine.phone.run("DROP TRIGGER tr_bond_instrument_bu_identity")  # such a pair can only come from an old file
    engine.phone.run("UPDATE bond_instrument SET issuer_company_id = ? WHERE isin = ?", company, two)
    answer = engine.change(first["id"], broker="Grip")
    assert (answer.status_code, answer.json["broker"]) == (200, "Grip")
