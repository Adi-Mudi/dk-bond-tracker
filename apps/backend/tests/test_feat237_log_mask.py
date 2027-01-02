"""FEAT-237 XC-17: the mask of the log hides a mail name of any length, and its work grows only with the text."""

import itertools
import re
import time

import pytest
from backend.src.shared import logging as log

# The mask of release 3.5.1. It hid names of any length, but needed minutes for a long text.
OLD_MASKS = re.compile(r"\b[A-Z]{2}[A-Z0-9]{9}[0-9]\b|[\w.+-]+@[\w-]+\.[\w.]+|ya29\.[\w-]+|1//[\w-]+")
ISIN = "INE0A0A0A0B7"
MAIL = "@home.in"
KEYS = ["1//", "1//key", "ya29.", "ya29.key", ISIN]
PARTS = ["a", "1", ".", "-", "@", " ", "/", "home.in", MAIL, *KEYS]
MORE = ["B", "0", "_", ",", "+", "x1", "é", "n" * 70]
LONG = ["x", "a.", "a@", "a@b.c-", "1//", "ya29.x.", f"{ISIN}-", "a "]
# The same list stands in shell_log_test.dart: the app and the engine hide the same things.
SAME = [
    (f"of {ISIN}, paid", "of ***, paid"),
    ("to me@home.in now", "to *** now"),
    ("to first.last+tag@my-home.co.in now", "to *** now"),
    ("me@home.in,you@home.in", "***,***"),
    ("token=ya29.abc-D_1 and 1//0abc-D_1", "token=*** and ***"),
    (f"{ISIN} me@home.in ya29.abc 1//abc", "*** *** *** ***"),
    ("an @ and a name@ and a 1/2", "an @ and a name@ and a 1/2"),
]


def quickest(text):
    """The best of five runs: what else runs on the computer can only make one slower."""
    runs = []
    for _ in range(5):
        began = time.perf_counter()
        log.clean(text)
        runs.append(time.perf_counter() - began)
    return min(runs)


@pytest.mark.parametrize("letters", [1, 64, 65, 80, 5_000])
def test_FEAT237_XC17_TC118_a_mail_name_of_any_length_leaves_nothing(letters):
    name = "n" * letters
    assert log.clean(f"to {name}{MAIL} now") == "to *** now"
    assert log.error_fields(ValueError(f"to {name}{MAIL} now"))["stack"] == "to *** now"


@pytest.mark.parametrize("part", LONG)
def test_FEAT237_XC17_TC119_four_times_the_text_takes_about_four_times_as_long(part):
    """The old mask needed sixteen times as long. Two times are compared, so a slow computer changes nothing."""
    text = part * (10_000 // len(part))
    for end in ("", MAIL):
        assert quickest(text * 4 + end) < 9 * quickest(text + end)


def test_FEAT237_XC17_TC119_a_text_of_200_000_letters_is_cleaned_at_once():
    """It takes a few thousandths of a second; the old mask needed more than a minute."""
    began = time.perf_counter()
    assert log.clean("x" * 200_000 + " me" + MAIL) == "x" * 200_000 + " ***"
    assert time.perf_counter() - began < 10


def test_FEAT237_XC17_TC120_everything_that_was_hidden_stays_hidden():
    """Every row of up to three parts, every row of four of the parts that matter most and 20,000 rows of five."""
    rows = [itertools.product(PARTS + MORE, repeat=count) for count in (1, 2, 3)]
    longer = itertools.islice(itertools.product(PARTS + MORE, repeat=5), 0, None, 257)
    for row in itertools.chain(*rows, itertools.product(PARTS, repeat=4), longer):
        text = "".join(row)
        hidden = {place for start, end in log.private_places(text) for place in range(start, end)}
        before = {place for one in OLD_MASKS.finditer(text) for place in range(*one.span())}
        assert before <= hidden, text
        stays = "".join(sign for place, sign in enumerate(text) if place not in hidden)
        assert log.clean(text).replace("*", "") == stays, text


@pytest.mark.parametrize(("text", "stays"), SAME, ids=[*"1234567"])
def test_FEAT237_XC17_TC121_the_engine_hides_what_the_app_hides(text, stays):
    assert log.clean(text) == stays
