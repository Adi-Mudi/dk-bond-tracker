import copy
import datetime as dt
import json
from decimal import Decimal

import pytest
from backend.src.features.sync.rules import SourceFailed, Subject
from sources import SAMPLES, ask, engine, reply

NAME = "nsdl"
BONDS = {
    "half_yearly": ("INE053F09EO6", "10.04", "2027-06-07", 100_000_000, "corporate_bond"),
    "yearly": ("INE091D11147", "0.4", "2027-10-15", 100_000_000, "corporate_bond"),
    "zero": ("INE572F11273", None, "2027-01-31", 50_000_000, "corporate_bond"),
    "monthly": ("INE721A07NU1", "9.03", "2028-07-12", 100_000, "ncd"),
    "government": ("IN0020060045", "8.33", None, 10_000, "government"),
}


def sample(bond):
    return json.loads((SAMPLES / NAME / f"{bond}__search.json").read_text(encoding="utf-8"))


def described(words, isin="INE053F09EO6", kind="DEBENTURE"):
    body = copy.deepcopy(sample("half_yearly"))
    body["data"][0].update(field_isin=isin, security_description=kind, name="ACME LTD")
    body["data"][0]["isin_description__value"] = f'"ACME LTD {words}"'
    return ask(NAME, Subject(isin), lambda request: reply(body))[0]


@pytest.mark.parametrize("bond", BONDS)
def test_FEAT009_every_saved_bond_is_read(bond):
    isin, rate, ends, face, kind = BONDS[bond]
    facts, site = ask(NAME, Subject(isin), lambda request: reply(sample(bond)))
    assert facts.coupon_percent == (Decimal(rate) if rate else None)
    assert facts.maturity_on == (dt.date.fromisoformat(ends) if ends else None)
    assert (facts.face_value_minor, facts.issuer_type) == (face, kind)
    assert facts.company and '"' not in facts.company
    assert len(site.calls) == 1 and site.calls[0].url.host == "nsdl.com"


@pytest.mark.parametrize(
    ("words", "ends"),
    [
        ("9 NCD 25JN29 FVRS1LAC", "2029-01-25"),
        ("9 NCD 25JU29 FVRS1LAC", "2029-06-25"),
        ("9 NCD 25JL29 FVRS1LAC", "2029-07-25"),
        ("9 NCD 29FB28 FVRS1LAC", "2028-02-29"),
        ("9 NCD 29FB27 FVRS1LAC", None),
        ("9 NCD 01SEP30 FVRS1LAC", "2030-09-01"),
        ("9 NCD 07JU27 FVRS10LAC LOA UPTO 09JL37", "2027-06-07"),
        ("9 NCD PERPETUAL FVRS10LAC LOA UPTO 16DC12", None),
        ("9 NCD 25JN29 FVRS1LAC LOA UPTO: 09JL37", "2029-01-25"),
        ("9 NCD 25XX29 FVRS1LAC", None),
        ("SR IV ARG25SP81 BR NCD 03NV29 FVRS1LAC", "2029-11-03"),
        ("SR III ARG25SP116 BR NCD FVRS1LAC", None),
        ("STRPP-M 8.8493 BD25MR28FVRS1LAC LOAUPTO03JU10", "2028-03-25"),
        ("SR-BBB 8.5 NCD19MY27FVRS10LACLOAUPTO11JU17", "2027-05-19"),
        ("12 NCD 11JN2027 FVRS1LAC", "2027-01-11"),
    ],
)
def test_FEAT009_the_maturity_codes(words, ends):
    assert described(words).maturity_on == (dt.date.fromisoformat(ends) if ends else None)


@pytest.mark.parametrize(
    ("isin", "words", "kind"),
    [
        ("INE2V2U15015", "SERIES A1 PTC 30APR2026", "sdi"),
        ("INE33W715235", "202611PTC23 PTC 02DEC26", "sdi"),
        ("INE22CX18031", "SECURITY RECEIPT SERIES III 06OCT25", None),
        ("INE607Z18015", "SECURITY RCEIPTS 30DC17", None),
    ],
)
def test_FEAT009_a_name_with_the_issue_date_gives_no_maturity(isin, words, kind):
    facts = described(words, isin=isin, kind="OTHER")
    assert (facts.maturity_on, facts.issuer_type) == (None, kind)


@pytest.mark.parametrize(
    "words",
    [
        "SR BT MTH SCHEME 2 RR NCD 27DC23 FVRS1000",
        "SR-PDI 18 RR LOA PERPETUAL FVRS10LAC",
        "12 RR NCD PERPETUAL FVRS5LAC LOA UPTO 16DC12",
        "SR XXIII OP X 11. 5 NCD 11AP31 FVRS1000",
    ],
)
def test_FEAT009_a_number_that_may_not_be_the_coupon_gives_no_coupon(words):
    assert described(words).coupon_percent is None


@pytest.mark.parametrize(("day", "ends"), [("07", None), ("31", "2036-01-31")])
def test_FEAT009_a_government_date_that_could_be_two_months_stays_empty(day, ends):
    facts = described(f"GOI {day}JN36 8.33 FV RS 100", isin="IN0020060045", kind="GOVERNMENT SECURITIES")
    assert facts.maturity_on == (dt.date.fromisoformat(ends) if ends else None)


@pytest.mark.parametrize(
    ("words", "rate"),
    [
        ("TR-I SR-II 9.03 NCD 12JL28 FVRS1000", "9.03"),
        ("SR V 12 NCD 31DC24 FVRS1", "12"),
        ("SR 5 NCD 31DC24 FVRS1", None),
        ("8.7NCD 23MR29 10LAC", "8.7"),
        ("7.5 OR 8.5 NCD 23MR29", None),
        ("NCD 30JU27 FVRS19428.57", None),
    ],
)
def test_FEAT009_the_coupon_is_read_only_when_it_is_sure(words, rate):
    assert described(words).coupon_percent == (Decimal(rate) if rate else None)


@pytest.mark.parametrize(
    ("words", "face"),
    [("FVRS100", 10_000), ("FV RS.100", 10_000), ("FVRS5LAC", 50_000_000), ("FVRS1CR", 1_000_000_000), ("10LAC", None)],
)
def test_FEAT009_the_face_value_words(words, face):
    assert described(f"9 NCD 25JN29 {words}").face_value_minor == face


def test_FEAT009_an_unknown_bond_is_not_found():
    assert ask(NAME, Subject("INE000A00006"), lambda request: reply(sample("not_found")))[0] is None


def test_FEAT009_a_list_without_the_asked_bond_is_not_found():
    assert ask(NAME, Subject("INE000A00006"), lambda request: reply(sample("monthly")))[0] is None


@pytest.mark.parametrize("body", [{"rows": []}, {"data": "changed"}, {"data": {}}, {"data": None}, [], None])
def test_FEAT009_an_answer_of_another_shape_is_layout_changed(body):
    with pytest.raises(SourceFailed) as failed:
        ask(NAME, Subject("INE053F09EO6"), lambda request: reply(body))
    assert failed.value.kind == "layout_changed"


@pytest.mark.parametrize("key", ["field_isin", "name", "isin_description__value", "security_description"])
def test_FEAT009_a_renamed_field_is_named(key):
    body = sample("half_yearly")
    body["data"][0]["new_" + key] = body["data"][0].pop(key)
    with pytest.raises(SourceFailed) as failed:
        ask(NAME, Subject("INE053F09EO6"), lambda request: reply(body))
    assert (failed.value.kind, failed.value.field) == ("layout_changed", key)


def test_FEAT009_the_month_codes_are_in_the_configuration_file():
    assert engine(NAME).config.table("months")["JN"] == "1"


def test_FEAT009_the_last_allotment_date_glued_to_the_face_value_is_no_maturity():
    words = "9 NCD 07JU27 LOA UPTO 09JL37FVRS10LAC"
    assert described(words).maturity_on == dt.date(2027, 6, 7)


def test_FEAT009_a_security_receipt_has_no_bond_type():
    assert described("SR 12JU27", isin="INE607Z18015").issuer_type is None
