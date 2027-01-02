# traces: FEAT-236
"""One test that writes into the result list that it really ran: config/scripts/check_ran.py is red without its word (issue 705)."""

import sys

import pytest


def test_this_run_really_runs_its_tests(record_property):
    with pytest.raises(AssertionError):
        assert record_property is None  # python -O leaves this out
    if sys.flags.optimize == 0:
        record_property("ran", "yes")
