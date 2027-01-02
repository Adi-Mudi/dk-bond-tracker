"""The asset cover of a secured bond, from India Bond Info to the form (FEAT-240 XC-17)."""

import json
import sqlite3
from decimal import Decimal

import pytest
from backend.src.features.sync import cover, limits, rules
from backend.src.features.sync.rules import SourceFacts, SourceFailed, Subject
from backend.src.features.watchlist.schemas import lookup_body
from backend.src.features.watchlist.service import Lookup
from sources import ask
from stored import ISIN, Phone, bond_a, says
from test_feat009_indiabondinfo import BONDS, sample, website

TEXT = "First charge on the receivables."
COVERED = {"secured": True, "cover_percent": Decimal(110), "cover_kind": "principal", "cover_text": TEXT}
COLUMNS = "is_secured, cover_percent, cover_kind, cover_description"


@pytest.fixture
def phone(tmp_path, monkeypatch):
    return Phone(tmp_path, monkeypatch)


def kept(phone, table="bond_instrument"):
    return phone.rows(f"SELECT {COLUMNS} FROM {table} ORDER BY rowid")  # noqa: S608 - fixed names


def form(phone, found):
    body = lookup_body(Lookup(ISIN, found, fetched_at=phone.now))
    return body["assetCover"], body["factSources"]["assetCover"], body["olderFacts"]


def of_bond(facts):
    return facts.cover_percent, facts.cover_kind, facts.cover_text


def bond_with(percent="110.0", covers="Principal", text=TEXT, listed=None):
    def change(page, body):
        if page == "instruments":
            found = body["instrumentsVo"]
            found["instruments"]["securedDetails"] = text
            found["assetCover"] = {
                "assetCvrPercent": percent,
                "assetCvge": covers,
                "assetList": [{"securityDetails": one} for one in listed or []],
            }

    return limits.checked(ask("indiabondinfo", Subject("INE04HY07344"), website("twelve_times", change))[0])


@pytest.mark.parametrize("bond", BONDS)
def test_FEAT240_XC17_TC56_every_saved_answer(bond, phone):
    raw = sample(bond, "instruments")["body"]["instrumentsVo"]
    isin, secured = BONDS[bond][0], BONDS[bond][6]
    facts, _ = ask("indiabondinfo", Subject(isin), website(bond))
    found = phone.fetch(facts, isin=isin)
    body = lookup_body(Lookup(isin, found, fetched_at=phone.now))
    if not secured:
        assert (body["assetCover"], body["factSources"]["assetCover"]) == (None, None)
        assert kept(phone) == [(0, None, None, None)]
        assert not any(row[1] or row[2] or row[3] for row in kept(phone, "source_snapshot"))
        return
    assert body["assetCover"] == {
        "percent": float(raw["assetCover"]["assetCvrPercent"]),
        "covers": {"Principal": "principal", "Principal + Interest": "principalAndInterest"}[
            raw["assetCover"]["assetCvge"]
        ],
        "text": " ".join(raw["instruments"]["securedDetails"].split()),
    }
    assert body["factSources"]["assetCover"] == "indiabondinfo"
    [row] = kept(phone)
    assert row in kept(phone, "source_snapshot")
    assert row[1] == raw["assetCover"]["assetCvrPercent"] * 10_000


@pytest.mark.parametrize("percent", ["abc", "-5", 0, "0", "1.1", "9.9999", "9.99999", "1000.0001", "1,000.1", True])
def test_FEAT240_XC17_TC57_a_percentage_outside_its_rule_counts_as_not_known(percent):
    facts, refused = bond_with(percent)
    assert of_bond(facts) == (None, None, TEXT)
    assert facts.secured and facts.coupon_percent == 12
    assert [(one.field, one.rule) for one in refused] == [("cover_percent", "10 to 1000")]


@pytest.mark.parametrize(
    ("covers", "rule"),
    [("Interest", "known word"), (None, "known beside the percentage"), ("N.A.", "known beside the percentage")],
)
def test_FEAT240_XC17_TC57_a_percentage_of_something_unknown_counts_as_not_known(covers, rule):
    facts, refused = bond_with(covers=covers)
    assert of_bond(facts) == (None, None, TEXT)
    assert [(one.field, one.rule) for one in refused] == [("cover_kind", rule)]


def test_FEAT240_XC17_TC57_the_log_names_field_and_rule_but_not_the_value(phone, log_lines):
    phone.fetch(bond_a(**(COVERED | {"cover_percent": Decimal("3.25")})))
    said = [json.loads(line) for line in log_lines().splitlines() if "data_rejected" in line]
    assert [(one["field"], one["rule"]) for one in said] == [("cover_percent", "10 to 1000")]
    assert "3.25" not in json.dumps([one | {"ts": None} for one in said])


@pytest.mark.parametrize(
    ("percent", "want"),
    [
        ("10", "10"),
        ("1,000", "1000"),
        ("110 %", "110"),
        ("99.99999", "99.9999"),
        (74.9999, "74.9999"),
        (75, "75"),
    ],
)
def test_FEAT240_XC17_TC58_the_borders_and_never_rounded_up(percent, want):
    facts, refused = bond_with(percent)
    assert (facts.cover_percent, refused) == (Decimal(want), ())


@pytest.mark.parametrize(
    ("said", "want"),
    [
        ("  FRIST <b>CHARGE</b> &amp; MORE\r\n\x07see https://example.com ", "FRIST CHARGE & MORE see https://example.com"),
        ("&lt;b&gt;Assets&lt;/b&gt; of 5 < 6", "Assets of 5 < 6"),
        ("broken \ufffd sign\u200b", "broken sign"),
        ("आस्ति 🏠", "आस्ति 🏠"),
        ("Not Applicable", None),
        ("<br>", None),
        (None, None),
    ],
)  # fmt: skip
def test_FEAT240_edge9_TC58_the_text_is_plain(said, want):
    assert cover.cover_text(said) == want


def test_FEAT240_edge6_TC58_a_long_text_is_cut_between_two_words():
    exact = "word " * 199 + "words"
    assert (len(exact), cover.cover_text(exact)) == (1000, exact)
    cut = cover.cover_text("word " * 199 + "words1")
    assert cut == "word " * 198 + "word …"
    assert len(cover.cover_text("x" * 1001)) == 1000
    assert len(cover.cover_text("word " * 198 + "wordy wor " * 3)) <= 1000


def test_FEAT240_XC17_TC56_the_first_filled_text_of_the_list_stands_in():
    facts, _ = bond_with(text=None, listed=[None, "N.A.", "Book debts", "Land"])
    assert facts.cover_text == "Book debts"
    assert bond_with(text="N.A.")[0].cover_text is None


@pytest.mark.parametrize("shape", [None, {}, {"assetList": None}])
def test_FEAT240_XC17_TC59_an_answer_without_the_part_is_no_failure(shape):
    def change(page, body):
        if page == "instruments":
            body["instrumentsVo"].pop("assetCover")
            body["instrumentsVo"]["instruments"].pop("securedDetails")
            if shape is not None:
                body["instrumentsVo"]["assetCover"] = shape

    facts, _ = ask("indiabondinfo", Subject("INE04HY07344"), website("twelve_times", change))
    assert facts.secured and of_bond(facts) == (None, None, None)


def test_FEAT240_XC17_TC57_never_for_an_unsecured_bond(phone):
    found = phone.fetch(bond_a(**(COVERED | {"secured": False})))
    assert form(phone, found) == (None, None, [])
    found = phone.fetch(bond_a(**COVERED), says("nse", secured=False))
    assert form(phone, found) == (None, None, [])
    assert kept(phone) == [(0, None, None, None)]


def test_FEAT240_XC17_TC59_kept_changed_and_gone(phone):
    all_known = {"percent": 110.0, "covers": "principal", "text": TEXT}
    assert form(phone, phone.fetch(bond_a(**COVERED))) == (all_known, "indiabondinfo", [])
    # the website is down, and another one still says that the bond is secured
    found = phone.fetch(bond_a("nse", secured=True))
    assert form(phone, found) == (all_known, "indiabondinfo", ["secured"])
    # the website answers without the cover facts: it changes nothing
    assert form(phone, phone.fetch(bond_a(secured=True)))[0] == all_known
    new = COVERED | {"cover_percent": Decimal("60.5"), "cover_kind": "principalAndInterest", "cover_text": None}
    want = {"percent": 60.5, "covers": "principalAndInterest", "text": None}
    assert form(phone, phone.fetch(bond_a(**new))) == (want, "indiabondinfo", [])
    assert phone.history("cover_percent") == [("cover_percent", "1100000", "605000", "indiabondinfo")]
    assert phone.history("cover_kind") == [("cover_kind", "principal", "principalAndInterest", "indiabondinfo")]
    assert phone.history("cover_description") == []
    assert form(phone, phone.fetch(bond_a(secured=False))) == (None, None, [])
    assert kept(phone) == [(0, None, None, None)]
    assert phone.history("cover_percent")[1:] == [("cover_percent", "605000", None, "indiabondinfo")]


def test_FEAT240_XC17_TC56_only_the_text_is_known(phone):
    found = phone.fetch(bond_a(**(COVERED | {"cover_percent": None, "cover_kind": None})))
    assert form(phone, found) == ({"percent": None, "covers": None, "text": TEXT}, "indiabondinfo", [])


@pytest.mark.parametrize("table", ["bond_instrument", "source_snapshot"])
@pytest.mark.parametrize(
    "wrong",
    [
        "cover_percent = 99999",
        "cover_percent = 10000001",
        "cover_kind = NULL",
        "cover_percent = NULL",
        "cover_kind = 'interest'",
        "cover_description = ' '",
        "cover_description = printf('%.1001c', 'x')",
        "is_secured = 0",
        "is_secured = NULL",
    ],
)
def test_FEAT240_XC17_TC58_the_database_refuses_what_the_engine_refuses(phone, table, wrong):
    phone.fetch(bond_a(**COVERED))
    phone.run("DROP TRIGGER tr_source_snapshot_bu_b12")
    with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
        phone.run(f"UPDATE {table} SET {wrong} WHERE cover_percent IS NOT NULL")  # noqa: S608 - fixed names
    longest = "cover_percent = 100000, cover_description = printf('%.1000c', 'x')"
    phone.run(f"UPDATE {table} SET {longest} WHERE is_secured = 1")  # noqa: S608 - fixed names
    phone.run(f"UPDATE {table} SET cover_percent = 10000000 WHERE is_secured = 1")  # noqa: S608 - fixed names


def test_FEAT240_XC17_TC57_the_merge_takes_the_three_from_one_website():
    one = SourceFacts("indiabondinfo", ISIN, secured=True, cover_text=TEXT)
    two = SourceFacts("bondcentral", ISIN, secured=True, cover_percent=Decimal(90), cover_kind="principal")
    merged = rules.merge(ISIN, [one, two])
    assert of_bond(merged.facts) == (None, None, TEXT)
    assert {merged.given_by[name] for name in cover.COVER} == {"indiabondinfo"}


def test_FEAT240_XC17_TC114_the_security_keeps_its_cover(phone):
    own = {"secured": True, "cover_percent": Decimal(125), "cover_kind": "principal", "cover_text": "land"}
    phone.fetch(says("cdsl", **own))
    others = own | {"cover_percent": Decimal(200), "cover_text": "shares"}
    found = phone.fetch(says("nsdl", **others), cdsl=SourceFailed("timeout"))
    assert {name: getattr(found.facts, name) for name in own} == own
    found = phone.fetch(says("nsdl", secured=False), cdsl=SourceFailed("timeout"))
    none = {"secured": False, "cover_percent": None, "cover_kind": None, "cover_text": None}
    assert {name: getattr(found.facts, name) for name in none} == none
