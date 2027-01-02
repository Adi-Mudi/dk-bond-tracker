"""The mask of the log (PG-21): a mail name of any length goes, and the work grows only with the length of the text."""

import itertools
import re
import time

import pytest
from backend.src.shared import logging as log

# The mask of release 3.5.0. It hid names of any length, but needed minutes for a long text.
OLD_MASKS = re.compile(r"\b[A-Z]{2}[A-Z0-9]{9}[0-9]\b|[\w.+-]+@[\w-]+\.[\w.]+|ya29\.[\w-]+|1//[\w-]+")
ISIN = "INE0A0A0A0B7"
MAIL = "@home.in"
KEYS = ["1//", "1//key", "ya29.", "ya29.key", ISIN]
PARTS = ["a", "1", ".", "-", "@", " ", "/", "home.in", MAIL, *KEYS]
MORE = ["B", "0", "_", ",", "+", "x1", "é", "n" * 70]


@pytest.mark.parametrize("letters", [1, 64, 65, 80, 5_000, 200_000])
def test_FEAT033_TC98_a_mail_name_of_any_length_leaves_nothing(letters):
    name = "n" * letters
    assert log.clean(f"to {name}{MAIL} now") == "to *** now"
    assert log.error_fields(ValueError(f"to {name}{MAIL} now"))["stack"] == "to *** now"


@pytest.mark.parametrize(
    ("text", "stays"),
    [
        (f"{ISIN}+{'n' * 80}{MAIL}", "***"),
        (f"{'n' * 80}-{ISIN}{MAIL}", "***"),
        (f"ya29.key.{'n' * 80}{MAIL}", "***"),
        (f"1//key.{'n' * 80}{MAIL}", "***"),
        (f"{'n' * 80}{MAIL}-{'m' * 80}{MAIL}", "***"),
        (f"{'n' * 80}{MAIL}1//key", "***"),
        (f"{ISIN} {'n' * 80}{MAIL},ya29.key", "*** ***,***"),
        ("a name of 80 letters without a sign " + "n" * 80, "a name of 80 letters without a sign " + "n" * 80),
    ],
    ids=[*"12345678"],
)
def test_FEAT033_TC99_a_name_that_touches_an_isin_or_a_key_goes_too(text, stays):
    assert re.sub(r"(\*\*\*)+", "***", log.clean(text)) == stays


@pytest.mark.parametrize("letters", [200_000, 1_000_000])
@pytest.mark.parametrize("part", ["x", "a.", "a@", "a@b.c-", "a@b.c-d.", "1//", "ya29.x.", f"{ISIN}-", "a "])
def test_FEAT033_TC100_a_long_text_is_cleaned_at_once(part, letters):
    text = part * (letters // len(part))
    for one in (text, text + MAIL, "a@" + text):
        began = time.perf_counter()
        log.clean(one)
        assert time.perf_counter() - began < 2


def test_FEAT033_TC101_everything_that_was_hidden_stays_hidden():
    """Every row of up to three parts and every row of four of the parts that matter most, place by place."""
    rows = [itertools.product(PARTS + MORE, repeat=count) for count in (1, 2, 3)]
    for row in itertools.chain(*rows, itertools.product(PARTS, repeat=4)):
        text = "".join(row)
        hidden = {place for start, end in log.private_places(text) for place in range(start, end)}
        before = {place for one in OLD_MASKS.finditer(text) for place in range(*one.span())}
        assert before <= hidden, text
        stays = "".join(sign for place, sign in enumerate(text) if place not in hidden)
        assert log.clean(text).replace("*", "") == stays, text


@pytest.mark.parametrize("domain", ["mail.my-company.com", "a.b-c.co-op.in", "x-y.my--z.in", "mail.in-"])
def test_FEAT033_TC105_the_whole_domain_goes(domain):
    """PG-45: a sign "-" after the first point left the rest of the address in the log."""
    assert log.clean(f"to owner@{domain} now") == "to *** now"
    assert log.clean(f"to owner@{domain},me@{domain} now") == "to ***,*** now"
