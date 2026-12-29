"""The storing rule: every sentence of every website can be read back (FEAT-237 §11, AC-5)."""

import datetime as dt
import random
from contextlib import closing
from dataclasses import replace

import pytest
from backend.src.features.sync import repository
from backend.src.features.sync.rules import Rating, SourceFailed
from evidence_help import answer, as_said, care, end, look, other, said_at, table
from stored import ISIN, Phone, bond_a, d, rated

WEBSITES = ("nse", "grip", "bse")
GRADES = ("AAA", "AA+", "AA", "AA-", "A+", "BB", None)


@pytest.fixture
def phone(tmp_path, monkeypatch):
    return Phone(tmp_path, monkeypatch)


def stamp(phone):
    return phone.rows("SELECT max(last_seen_at) FROM instrument_rating")[0][0]


def times(phone):
    return [row[-2:] for row in table(phone)]


def any_rating(r, kind):
    agency, name = r.choice([("care", None), ("crisil", None), ("other", "bwr"), ("other", "ivr"), ("other", None)])
    letters = r.choice(GRADES)
    return Rating(
        letters,
        agency,
        r.choice([None, "Stable", "No Outlook"]),
        r.choice([None, d(1), d(5), d(28)]),
        name,
        r.choice([None, "Reaffirm", "Downgrade"]),
        r.choice([None, "Watch negative"]),
        None if kind == "ended" and r.random() < 0.5 else f"x {letters or 'A1+'}",
    )


def any_answer(r, source, pool):
    def some(kind, most):
        return tuple(r.sample(pool[kind], r.randint(0, most)))

    return answer(source, *some("valid", 3), earlier=some("earlier", 2), ended=some("ended", 2))


@pytest.mark.parametrize("seed", range(12))
def test_FEAT237_AC5_TC80_every_answer_of_every_website_can_be_rebuilt(phone, seed):
    r, log = random.Random(seed), []  # noqa: S311 - test data
    pools = {
        source: {kind: [any_rating(r, kind) for _ in range(4)] for kind in ("valid", "earlier", "ended")}
        for source in WEBSITES
    }
    for _ in range(8):
        phone.step = dt.timedelta(minutes=r.choice([0, 0, 1, 90_000, -5]))
        answers = [any_answer(r, source, pools[source]) for source in r.sample(WEBSITES, r.randint(1, 3))]
        if not any(as_said(one) for one in answers):
            continue
        phone.fetch(*answers)
        log.append((stamp(phone), answers))
    assert [at for at, _ in log] == sorted({at for at, _ in log})
    for at, answers in log:
        rebuilt = said_at(phone, at)
        for one in answers:
            if as_said(one):
                assert rebuilt[one.source] == as_said(one)


def test_FEAT237_AC5_TC80_the_same_fetch_twice_moves_only_the_last_time(phone):
    both = answer("nse", care("AA", d(1)), other("brickwork", "A")), answer("bse", care("AA"), ended=[end(d(2))])
    first = phone.fetch(*both)
    before = table(phone)
    second = phone.fetch(*both)
    after = table(phone)
    assert [row[:-1] for row in after] == [row[:-1] for row in before]
    assert {row[-1] for row in after} == {stamp(phone)} and stamp(phone) > before[0][-1]
    assert (first.rating, first.story, first.older) == (second.rating, second.story, second.older)


def test_FEAT237_AC5_TC80_the_order_of_the_websites_changes_no_row(tmp_path, monkeypatch):
    answers = [answer("nse", care("AA", d(1))), answer("bse", care("A+"), ended=[end()]), answer("grip", care("AA"))]
    kept = []
    for name, order in (("a", answers), ("b", answers[::-1])):
        (tmp_path / name).mkdir()
        phone = Phone(tmp_path / name, monkeypatch)
        phone.fetch(*order)
        kept.append(sorted(table(phone), key=str))
    assert kept[0] == kept[1]


@pytest.mark.parametrize("on", [None, d(1)], ids=["without a day", "with a day"])
def test_FEAT237_AC5_TC80_valid_ended_valid_ended_are_four_runs(phone, on):
    for _ in range(2):
        phone.fetch(answer("nse", care("AA", on)))
        phone.fetch(answer("nse", ended=[end(on)]))
    assert [row[3] for row in table(phone)] == ["valid", "ended"] * 2
    assert all(first == last for first, last in times(phone))
    assert len({first for first, _ in times(phone)}) == 4


def test_FEAT237_AC5_TC80_two_ratings_of_one_agency_in_one_answer_are_two_sentences(phone):
    twice = care("AA", d(1), text="ICRA AA/Stable")
    phone.fetch(answer("grip", twice, replace(twice, text="ICRA AA (Stable)"), twice))
    assert [row[5] for row in table(phone)] == ["ICRA AA/Stable", "ICRA AA (Stable)"]


def test_FEAT237_AC5_TC80_a_corrected_day_or_word_is_another_sentence(phone):
    for rating in (care("AA", d(1)), care("AA", d(2)), care("AA", d(2), action="Reaffirm")):
        phone.fetch(answer("nse", rating))
    assert [(row[9], row[7]) for row in table(phone)] == [
        ("2026-12-01", None),
        ("2026-12-02", None),
        ("2026-12-02", "Reaffirm"),
    ]


def test_FEAT237_AC5_TC108_a_row_without_a_grade_of_an_older_reader_does_no_harm(phone):
    """The same text read better is one new row; the old row stays, counts for nothing and never comes again."""
    old, now = rated(None, "crisil", d(1), text="CrisilD"), rated("D", "crisil", d(1), text="CrisilD")
    better = rated("AA", "care", d(1))
    phone.fetch(bond_a("nse", old), bond_a("bse", better))
    found = [phone.fetch(bond_a("nse", now), bond_a("bse", better)) for _ in range(2)]
    silent = phone.fetch(bond_a("bse", better), nse=SourceFailed("unreachable", "nse"))
    assert [one.rating.grade for one in (*found, silent)] == ["D", "D", "D"]
    rows = phone.rows("SELECT grade FROM instrument_rating WHERE sent_grade = 'CrisilD' ORDER BY rowid")
    assert rows == [(None,), ("D",)]


def test_FEAT237_AC5_TC80_a_clock_that_goes_back_keeps_the_order(phone):
    phone.fetch(answer("nse", care("AA")))
    first = stamp(phone)
    phone.step = -dt.timedelta(days=3)
    phone.fetch(bond_a("nse", care("A+")))
    assert times(phone) == [(first, first), (first + 1, first + 1)]
    fetched = phone.rows("SELECT last_fetched_at FROM bond_instrument")[0][0]
    assert fetched < first
    assert (fetched,) in phone.rows("SELECT fetched_at FROM source_snapshot")


def test_FEAT237_AC5_TC80_a_website_without_a_rating_changes_no_row(phone):
    phone.fetch(answer("nse", care("AA")))
    before = table(phone)
    phone.fetch(bond_a("nse"))
    assert table(phone) == before


def test_FEAT237_AC5_TC80_a_failed_write_leaves_no_sentence(phone, monkeypatch):
    phone.fetch(answer("nse", care("AA")))
    before = table(phone)
    monkeypatch.setattr(repository, "add_snapshots", lambda *_: 1 // 0)
    with pytest.raises(ZeroDivisionError):
        phone.fetch(answer("nse", care("A+")))
    assert table(phone) == before


def test_FEAT237_AC5_TC81_texts_are_cleaned_before_they_are_compared(phone, log_lines):
    long = "x" * 100
    same = care("AA", text=long + "y", outlook=" ", action="", watch="w" * 120)
    phone.fetch(answer("nse", same, care("AA", text=long + "z", watch="w" * 101), other(" ", "A+")))
    assert [row[1:9] for row in table(phone)] == [
        ("care", None, "valid", "AA", long, None, None, "w" * 100),
        ("other", None, "valid", "A+", "A+", None, None, None),
    ]
    assert "data_rejected" not in log_lines()


@pytest.mark.parametrize("letters", ["A1+", "nAAA", "AAA-", "D+", "AAAA", "PP-MLD AA", "BB+(XX)"])
def test_FEAT237_AC5_TC81_an_unknown_grade_is_kept_as_text_only(phone, letters):
    found = phone.fetch(answer("nse", care(letters)))
    assert [(row[4], row[5]) for row in table(phone)] == [(None, letters)]
    assert (found.rating, found.unrated) == (None, None)


def test_FEAT237_AC5_TC81_a_rating_without_a_text_or_with_a_strange_agency_is_refused(phone, log_lines):
    phone.fetch(answer("nse", care("AA"), care("A", text=None), Rating("A", "brickwork", text="A"), ended=[end()]))
    assert [(row[1], row[3], row[4]) for row in table(phone)] == [("care", "valid", "AA"), ("care", "ended", None)]
    assert [text in log_lines() for text in ("grade text", "known agency")] == [True, True]
    assert log_lines().count('"data_rejected"') == 2


def test_FEAT237_AC5_TC80_the_stored_rows_are_what_the_joining_answers_with(phone):
    phone.fetch(answer("nse", care("AA", d(1)), earlier=[care("AAA", d(1, 1))]), answer("bse", ended=[end()]))
    with closing(phone.database.connect(read_only=True)) as conn:
        kept = repository.read_bond(conn, ISIN).ratings
    [found] = look([answer("nse", care("AA", d(1)), earlier=[care("AAA", d(1, 1))]), answer("bse", ended=[end()])])
    assert found.rating.grade == "AA"
    assert [(one.source, one.kind, one.rating.grade) for one in kept] == [
        ("nse", "valid", "AA"),
        ("nse", "earlier", "AAA"),
        ("bse", "ended", None),
    ]
