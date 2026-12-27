import datetime as dt
from decimal import Decimal

import pytest
import sources
from backend.src.features.sync import grades, names, rules
from backend.src.features.sync.limits import checked
from hypothesis import given, settings
from hypothesis import strategies as st

assert sources

WEBSITE_TEXT = st.one_of(
    st.none(),
    st.integers(),
    st.text(max_size=60),
    st.text(alphabet="0123456789-/:., JanFebMarGMT+%", max_size=40),
    st.from_regex(r"[0-9]{1,2} (Jan|Feb|Jun) [0-9]{4} [0-9]{2}:[0-9]{2}:[0-9]{2} ([+-][0-9]{4}|GMT)", fullmatch=True),
    st.from_regex(
        r"(CRISIL|CARE|\[ICRA\]|IND)? ?[ABCD]{1,4}[+-]? ?(\((CE|SO)\))? ?/? ?(Stable|Negative)?", fullmatch=True
    ),
)
READERS = [rules.text, rules.number, rules.percent, rules.minor_units, rules.day, rules.moment, rules.cycle]
READERS += [rules.agency, rules.grade, rules.outlook, names.company_key]
DAYS = st.dates(min_value=dt.date(2000, 1, 1), max_value=dt.date(2090, 12, 31))


@pytest.mark.parametrize("reader", READERS, ids=lambda one: one.__name__)
@settings(max_examples=400, deadline=None, database=None)
@given(raw=WEBSITE_TEXT)
def test_FEAT009_XC15_TC166_a_reader_never_breaks_on_a_text(reader, raw):
    reader(raw)


@settings(max_examples=400, deadline=None, database=None)
@given(raw=WEBSITE_TEXT)
def test_FEAT009_XC15_TC166_a_read_value_is_a_possible_value(raw):
    read = rules.SourceFacts("nse", coupon_percent=rules.percent(raw), face_value_minor=rules.minor_units(raw))
    facts, letters = checked(read)[0], rules.grade(raw)
    rate, amount = facts.coupon_percent, facts.face_value_minor
    assert rate is None or Decimal(0) <= rate <= 100
    assert amount is None or amount >= 0
    assert letters is None or grades.weakness(letters)[0] < len(grades.GRADES)


@settings(max_examples=400, deadline=None, database=None)
@given(on=DAYS, form=st.sampled_from([one for one in rules.DATE_FORMS if "%y" not in one]))
def test_FEAT009_XC15_TC166_every_date_form_is_read_as_the_same_day(on, form):
    assert rules.day(on.strftime(form)) == on


@settings(max_examples=400, deadline=None, database=None)
@given(known=DAYS, today=DAYS, months=st.sampled_from([1, 3, 6, 12]), day=st.integers(1, 31))
def test_FEAT009_XC32_TC169_the_next_payment_is_never_past_and_at_most_one_cycle_away(known, today, months, day):
    on = rules.next_in_cycle(known, months, day, today)
    assert today <= on
    assert (on.year * 12 + on.month) - (today.year * 12 + today.month) <= months
