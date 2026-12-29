"""The list asks only "is it in Danger?": the answer is always the one of the whole rating story (DBC-29)."""

import datetime as dt
import random
from dataclasses import replace

import pytest
from backend.src.features.sync.evidence import Sentence
from backend.src.features.sync.rating_story import in_danger, tell
from backend.src.features.sync.rules import Rating
from stored import INDIA, d, rated, whole_bond

SEED, BONDS = 22, 1_500
TODAY = dt.date(2026, 12, 29)
GRADES = ("AAA", "AA+", "AA", "AA-", "A+", "A", "A-", "BBB+", "BBB-", "BB", "C", "D", "AA(CE)", "A(SO)", None)
WEBSITES = (None, "nse", "care", "goldenpi", "bondcentral", "nsdl")
KINDS = ("valid", "valid", "valid", "earlier", "ended")
AGENCIES = ("care", "crisil", "icra", "acuite", "other", "other")


def at(day):
    return int(dt.datetime.combine(day, dt.time(9), INDIA).timestamp() * 1000)


def said(grade, on, agency="care", *, kind="valid", name=None):
    seen = at(d(20))
    return Sentence("nse", kind, Rating(grade, agency, None, on, name), seen, seen)


def falls_in_the_story(rows, today=TODAY):
    return any(one.word in ("lowered", "belowFirst") for one in tell(rows, None, today).signals)


def crowd(count):
    """As many agencies without a code, each with one good rating of this year."""
    return [said("AA", d(1, 6), "other", name=f"Agency {number}") for number in range(count)]


def fall(high, low):
    return [said(high, d(1, 1, 2025), kind="earlier"), said(low, d(1, 1))]


def old_app():
    """Two ratings of the old app without an agency, the later one lower."""
    return [replace(one, source=None, rating=replace(one.rating, agency="other")) for one in fall("AA", "A")]


NAMED = {
    "more than 20 sentences, the lowered agency is told": (crowd(24) + fall("AA", "A"), True),
    "more than 20 sentences, the lowered agency is cut off": (crowd(24) + fall("AAA", "AA+"), False),
    "exactly 20 sentences": (crowd(18) + fall("AAA", "AA+"), True),
    "withdrawn after a lowering": ([*fall("AA", "A"), said(None, d(1, 11), kind="ended")], True),
    "withdrawn without a lowering": ([said("AA", d(1, 1)), said(None, d(1, 11), kind="ended")], False),
    "only withdrawn": ([said("AA", d(1, 11), kind="ended")], False),
    "two lowerings on one day": (
        [said("AA", d(1, 1, 2025), kind="earlier"), said("A+", d(1, 11), kind="earlier"), said("A", d(1, 11))],
        True,
    ),
    "two agencies lower on one day": (
        [
            said(*one, agency, kind=kind)
            for agency in ("care", "icra")
            for *one, kind in (("AA", d(1, 1, 2025), "earlier"), ("A", d(1, 11), "valid"))
        ],
        True,
    ),
    "lowered and raised again to the first grade": (
        [said("AA", d(1, 1, 2025), kind="earlier"), said("A", d(1, 1), kind="earlier"), said("AA", d(1, 11))],
        False,
    ),
    "raised, but below the first grade": (
        [said("AA+", d(1, 1, 2024), kind="earlier"), said("A", d(1, 1, 2025), kind="earlier"), said("AA", d(1, 11))],
        True,
    ),
    "the old app's rating without an agency beside a website": (
        [*old_app(), said("AA", d(1, 11))],
        False,
    ),
    "the old app's rating without an agency alone": (
        old_app(),
        True,
    ),
    "no rating at all": ([], False),
}


@pytest.mark.parametrize("name", NAMED)
def test_FEAT022_AC2_TC50_the_named_ratings_give_the_danger_of_their_story(name):
    rows, danger = NAMED[name]
    assert (in_danger(rows, TODAY), falls_in_the_story(rows)) == (danger, danger)


def some_ratings(chance):
    rows = []
    for _ in range(chance.choice((1, 2, 3, 4, 6, 9, 14, 20, 21, 30, 45))):
        first = TODAY - dt.timedelta(chance.randrange(900))
        last = min(TODAY, first + dt.timedelta(chance.randrange(200)))
        days = (None, first - dt.timedelta(chance.randrange(60)), first + dt.timedelta(chance.randrange(40)))
        agency = chance.choice(AGENCIES)
        name = chance.choice((None, "Brickwork", *(f"Agency {n}" for n in range(30)))) if agency == "other" else None
        action = chance.choice((None, None, "Downgraded", "Reaffirmed"))
        rating = Rating(chance.choice(GRADES), agency, None, chance.choice(days), name, action)
        rows.append(Sentence(chance.choice(WEBSITES), chance.choice(KINDS), rating, at(first), at(last)))
    return rows


def test_FEAT022_AC2_TC51_random_ratings_give_the_danger_of_their_story():
    chance, found = random.Random(SEED), []  # noqa: S311 - invented ratings, no secret
    for number in range(BONDS):
        rows = some_ratings(chance)
        found.append(in_danger(rows, TODAY))
        assert found[-1] == falls_in_the_story(rows), f"seed {SEED}, bond {number}: {rows}"
    assert BONDS / 10 < sum(found) < BONDS * 9 / 10, f"seed {SEED}: both answers come often"


def lowered_bond():
    return whole_bond("nse", rated("AA", "care", d(1, 1)), rated("A", "care", d(1, 11)))


def test_FEAT022_AC2_TC52_a_dismissed_alert_leaves_the_bond_in_danger_in_the_list(engine):
    bond = engine.saved(lowered_bond())["id"]
    (alert,) = engine.alerts().json["items"]
    before = engine.bonds(status="Danger").json
    assert [one["id"] for one in before["items"]] == [bond]
    assert engine.ask("dismissAlert", "POST", f"/alerts/{alert['id']}").status_code == 204
    after = engine.bonds(status="Danger").json
    assert engine.alerts().json["items"] == []
    assert (after["items"], after["counts"]) == (before["items"], before["counts"])


def test_FEAT022_AC2_TC53_a_lowered_bond_at_two_brokers_is_in_danger_at_both(engine):
    engine.saved(lowered_bond(), broker="Grip")
    engine.saved(broker="Wint", expectedYieldPercent=10.5)
    body = engine.bonds(status="Danger").json
    assert [(one["broker"], one["status"]) for one in body["items"]] == [("Wint", "Danger"), ("Grip", "Danger")]
    assert (body["counts"]["danger"], body["counts"]["ratingLowered"]) == (2, 1)
