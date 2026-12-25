import os
import time

import pytest
from backend.src.features.sync.gateways import client, load_engines
from backend.src.features.sync.gateways.client import Caller
from backend.src.features.sync.rules import SourceFailed, Subject
from sources import problems

FOUND = load_engines()
WEBSITES = sorted(
    (
        "acuite",
        "bondcentral",
        "bse",
        "care",
        "cdsl",
        "crisil",
        "ezbond",
        "goldenpi",
        "grip",
        "icra",
        "indiabondinfo",
        "indiabonds",
        "indiaratings",
        "nsdl",
        "nse",
        "rbi",
        "sebi",
    )
)


@pytest.fixture(autouse=True)
def quick_waits(monkeypatch):
    monkeypatch.setattr(client, "time", time)


@pytest.mark.parametrize("name", WEBSITES)
def test_FEAT009_XC15_TC148_the_real_website_gives_its_data(name):
    repair = f"Repair guide: apps/backend/src/features/sync/gateways/{name}/README.md"
    if name not in FOUND.ready:
        pytest.fail(f"{name} is not ready: {FOUND.broken.get(name, 'no such engine')}. {repair}", pytrace=False)
    engine = FOUND.ready[name]
    check = engine.config.check
    if "run_by" in check and os.environ.get("PERSON") != "1":
        pytest.skip(f"{name} was NOT tested: it refuses AI assistants. A person runs: make live-test PERSON=1")
    try:
        facts = engine.look_up(Subject(check["isin"], check.get("company")), Caller())
    except SourceFailed as failure:
        pytest.fail(f"{name} gave NO DATA. Reason: {failure}. {repair}", pytrace=False)
    wrong = problems(check, facts)
    if wrong:
        pytest.fail(f"{name} answered, but: {'; '.join(wrong)}. {repair}", pytrace=False)
