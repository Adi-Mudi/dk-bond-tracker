"""The same as tests/integration/test_this_run.py for the run of the engine tests: its word proves that they ran (issue 705)."""

import sys

import pytest


def test_this_run_really_runs_its_tests(record_property):
    with pytest.raises(AssertionError):
        assert record_property is None  # python -O leaves this out
    if sys.flags.optimize == 0:
        record_property("ran", "yes")
