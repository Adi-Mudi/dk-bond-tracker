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
LONG = ["x", "@", ".", "-", "1,", "é", ISIN, "a.", "a@", "a@b.c-", "a@b.c-d.", "1//", "ya29.x.", f"{ISIN}-", "a "]
# The same list stands in shell_log_test.dart: the app and the engine hide the same things.
SAME = [
    (f"of {ISIN}, paid", "of ***, paid"),
    ("to me@home.in now", "to *** now"),
    ("to first.last+tag@my-home.co.in now", "to *** now"),
    ("me@home.in,you@home.in", "***,***"),
    ("token=ya29.abc-D_1 and 1//0abc-D_1", "token=*** and ***"),
    (f"{ISIN} me@home.in ya29.abc 1//abc", "*** *** *** ***"),
    ("an @ and a name@ and a 1/2", "an @ and a name@ and a 1/2"),
    # An address beside a key: no half of the key and no half of the address stays.
    ("1//key@home.in", "***"),
    ("1//key@home.in1//key", "***"),
    ("me@home.in1//key", "***"),
    (f"{ISIN}@home.in1//key", "***"),
    ("1//key.me@home.in ya29.key@home.in", "*** ***"),
    # The whole domain, also after a "-" and in an address that hangs on another.
    ("to owner@mail.my-company.com now", "to *** now"),
    ("to owner@a.b-c.co-op.in,me@x-y.my--z.in now", "to ***,*** now"),
    ("to owner@mail.in-@mail.in now", "to *** now"),
    # An ISIN that touches a number, a word, a key or another ISIN.
    (f"12{ISIN}", "12***"),
    (f"of {ISIN}/34 and {ISIN}.5", "of ***/34 and ***.5"),
    (f"{ISIN}{ISIN}", "******"),
    (f"{ISIN}ya29.abc", "******"),
    (f"file {ISIN}_old.csv", "file ***_old.csv"),
    # Two keys without a space.
    ("1//abc1//def ya29.abcya29.def 1//abcya29.def", "*** *** ***"),
    # Letters of every language, also a letter with its mark apart, and a "'" in a name.
    ("to jörg@home.in and jo\u0308rg@home.in now", "to *** and *** now"),
    ("to me@höme.in and ज@home.in१२ now", "to *** and *** now"),
    (f"ya29.é1 1//é1 é{ISIN}é", "*** *** é***é"),
    ("to o'brien@home.in now", "to *** now"),
    ("éXS0A1B2C3D45", "é***"),
    # A key with more than one dot.
    ("token=ya29.a.b and ya29.a.b-c.D_1, done", "token=*** and ***, done"),
    ("ya29.a.b1//c.d", "***.d"),
    ("of US0378331005 now", "of *** now"),
    # Our own ids and error texts stay as they are.
    ("job 01JFDKBTSRC000000000000001", "job 01JFDKBTSRC000000000000001"),
    ("UNIQUE constraint failed: bond_position.id", "UNIQUE constraint failed: bond_position.id"),
    ("GET /api/v1/bonds of api.bondcentral.in: TLSV1_ALERT", "GET /api/v1/bonds of api.bondcentral.in: TLSV1_ALERT"),
]
# The same list stands in shell_log_test.dart: an error text loses its numbers too.
SAME_ERRORS = [
    (f"12{ISIN}", "#***"),
    (f"{ISIN}345", "***#"),
    (f"{ISIN}.50 and 1,00,000.50{ISIN}", "***# and #***"),
    ("ya29.key1,1 and 1//key1,1", "***# and ***#"),
    ("12XSA1B2C3D4E6", "#***"),
    ("11//key 1//key9 3.1//é", "#*** *** #***"),
    ("paid १२३ of 7", "paid # of 7"),
    ("no such column: units at line 3", "no such column: units at line 3"),
]
NUMBER = re.compile(r"\d[\d,.]*\d")


def times_the_work(part, end):
    """The time of one text of 20,000 letters, in times of the same letters in sixteen short texts: about 1 when each
    letter is read once. The two are measured in turns, the best of five each, and only the time of this thread
    counts, so the time in which another program runs is not in it."""
    short = part * (1_250 // len(part)) + end
    long = part * (1_250 // len(part)) * 16 + end
    whole, pieces = [], []
    for _ in range(5):
        for texts, runs in (([long], whole), ([short] * 16, pieces)):
            began = time.thread_time()
            for text in texts:
                log.clean(text)
                log.error_fields(ValueError(text))
            runs.append(time.thread_time() - began)
        if whole[-1] > 1:  # a mask that reads letters again: one run says enough
            break
    return min(whole) / min(pieces)


@pytest.mark.parametrize("letters", [1, 64, 65, 80, 5_000])
def test_FEAT237_XC17_TC118_a_mail_name_of_any_length_leaves_nothing(letters):
    name = "n" * letters
    assert log.clean(f"to {name}{MAIL} now") == "to *** now"
    assert log.error_fields(ValueError(f"to {name}{MAIL} now"))["stack"] == "to *** now"


@pytest.mark.parametrize("part", LONG)
def test_FEAT237_XC17_TC119_four_times_the_text_takes_about_four_times_as_long(part):
    """Measured with sixteen times the text, so that a slow mask stands out more: about sixteen times too slow."""
    for end in ("", MAIL):
        assert times_the_work(part, end) < 4


@pytest.mark.parametrize("sign", ["x", "@", ".", "-"])
def test_FEAT237_XC17_TC119_a_text_of_200_000_letters_is_cleaned_at_once(sign):
    """It takes a few hundredths of a second; the old mask needed more than a minute."""
    # The shorter text comes first, with its part of the 5 seconds: a mask that reads letters again is red there and
    # does not hold the run.
    for letters in (20_000, 200_000):
        began = time.perf_counter()
        assert log.clean(sign * letters + " me" + MAIL) == sign * letters + " ***"
        log.error_fields(ValueError(sign * letters))
        assert time.perf_counter() - began < 5 * letters / 200_000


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


@pytest.mark.parametrize(("text", "stays"), SAME, ids=range(len(SAME)))
def test_FEAT237_XC17_TC121_the_engine_hides_what_the_app_hides(text, stays):
    assert log.clean(text) == stays


@pytest.mark.parametrize(("text", "stays"), SAME_ERRORS, ids=range(len(SAME_ERRORS)))
def test_FEAT237_XC17_TC121_an_error_text_of_the_engine_and_the_app_is_the_same(text, stays):
    assert log.error_fields(ValueError(text))["stack"] == stays


def test_FEAT237_XC17_TC123_an_error_text_is_hidden_first_and_cut_afterwards():
    """Cut first, the half of an address at the limit is no address any more and stays."""
    for private in ("owner" + MAIL, ISIN, "ya29.key.key", "1//keykey"):
        text = "x" * (log.STACK_CHARS - 7) + " " + private
        assert log.error_fields(ValueError(text))["stack"] == text[: -len(private)] + "***", private
    # Only the second look sees this one. Cut between the two looks, its half stays.
    before = "x" * (log.STACK_CHARS - 7) + " "
    assert log.error_fields(ValueError(f"{before}12XSA1B2C3D4E6"))["stack"] == f"{before}#***"


def test_FEAT237_XC17_TC122_an_error_text_shows_nothing_new():
    """An error text loses its numbers too. What its old form hid stays hidden, and an ISIN beside a number goes."""
    assert log.error_fields(ValueError(f"12{ISIN} ya29.key1,1 and 1//key1,1"))["stack"] == "#*** ***# and ***#"
    for row in itertools.chain(*(itertools.product(PARTS + MORE, repeat=count) for count in (1, 2, 3))):
        text = "".join(row)
        now = log.error_fields(ValueError(text))["stack"]
        before = NUMBER.sub("#", OLD_MASKS.sub("***", text))
        rest = iter(re.sub(r"[*#]", "", before))
        assert all(sign in rest for sign in re.sub(r"[*#]", "", now)), text
