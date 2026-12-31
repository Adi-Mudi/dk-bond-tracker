import json

import pytest
import web_double
from backend.src.features.sync.gateways.client import Caller
from backend.src.features.sync.rules import SourceFailed, Subject
from sources import SAMPLES, Website, ask, engine, reply

NAME = "bse"
ROWS = json.loads((SAMPLES / NAME / "bonds.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize(
    ("isin", "company", "face"),
    [
        ("INE775A08105", "Samvardhana Motherson International Limited", 10_000_000),
        ("INE891K08166", "Axis Finance Limited", 10_000_000),
    ],
)
def test_FEAT237_a_listed_bond_is_read(isin, company, face):
    facts, site = ask(NAME, Subject(isin), lambda request: reply(ROWS))
    assert (facts.company, facts.face_value_minor) == (company, face)
    assert (facts.exchange, facts.listing_status) == ("BSE", "listed")
    assert site.calls[0].url.params["segment"] == "Debentures and Bonds"
    assert site.calls[0].headers["Referer"] == "https://www.bseindia.com/"


def test_FEAT237_every_row_of_the_list_can_be_read():
    site = Website(lambda request: reply(ROWS))
    caller = Caller(web_double.MockTransport(site))
    bse = engine(NAME)
    for row in ROWS:
        facts = bse.look_up(Subject(row["ISIN_NUMBER"]), caller)
        assert facts.company and facts.face_value_minor
    assert len(site.calls) == 1


def test_FEAT237_a_bond_that_is_not_in_the_list_is_not_found():
    assert ask(NAME, Subject("INE000A00006"), lambda request: reply(ROWS[:3]))[0] is None


def test_FEAT237_a_bond_that_is_not_active_is_not_called_listed():
    row = {**ROWS[0], "Status": "Suspended"}
    facts, _ = ask(NAME, Subject(row["ISIN_NUMBER"]), lambda request: reply([row]))
    assert facts.listing_status == "unknown"


@pytest.mark.parametrize("body", [[], {}, {"rows": []}, ["text"], None, "x"])
def test_FEAT237_an_answer_of_another_shape_is_layout_changed(body):
    with pytest.raises(SourceFailed) as failed:
        ask(NAME, Subject("INE891K08166"), lambda request: reply(body))
    assert failed.value.kind == "layout_changed"


@pytest.mark.parametrize("key", ["ISIN_NUMBER", "Issuer_Name", "FACE_VALUE", "Status"])
def test_FEAT237_a_renamed_field_is_named(key):
    row = {("NEW" if name == key else name): value for name, value in ROWS[0].items()}
    with pytest.raises(SourceFailed) as failed:
        ask(NAME, Subject("INE775A08105"), lambda request: reply([row]))
    assert (failed.value.kind, failed.value.field) == ("layout_changed", key)


def test_FEAT237_a_refusal_is_blocked():
    with pytest.raises(SourceFailed) as failed:
        ask(NAME, Subject("INE891K08166"), lambda request: web_double.Response(403))
    assert failed.value.kind == "blocked"
