import datetime as dt
import json
from decimal import Decimal

import pytest
import web_double
from backend.src.features.sync.gateways.client import Caller
from backend.src.features.sync.rules import SourceFailed, Subject
from sources import SAMPLES, Website, ask, engine, reply

NAME = "nse"
FILE = (SAMPLES / NAME / "bonds_sample.csv").read_text(encoding="utf-8")
REPORTS = json.loads((SAMPLES / NAME / "reports.json").read_text(encoding="utf-8"))
BONDS = {
    "INE053F09EO6": ("10.04", "halfYearly", 15, "2027-06-07", "listed", None),
    "IN0020060045": ("8.33", "halfYearly", 7, "2036-06-07", "listed", "government"),
    "INE091D11147": ("0.40", "annual", 15, "2027-10-15", "listed", None),
    "INE572F11273": ("0", "atMaturity", None, "2027-01-31", "listed", None),
    "INE121A08OI5": ("10.88", "annual", 12, None, "listed", None),
    "INE906B07GL9": (None, "annual", 2, "2048-08-02", "listed", None),
    "INE0RTR15018": ("14.1", "monthly", 12, "2026-12-12", "listed", "sdi"),
    "INE535H07CW9": (None, "quarterly", 13, "2029-08-13", "listed", None),
    "INE725H14DS8": (None, None, None, "2026-12-11", "listed", None),
    "INE134E07DX4": ("0", "atMaturity", None, "2036-03-03", "unknown", None),
    "IN000629C047": (None, None, None, "2029-06-12", "listed", "government"),
}


def website(file=FILE, reports=REPORTS):
    def answer(request):
        if request.url.path == "/api/corporate-credit-rating":
            return reply([])
        if request.url.host == "www.nseindia.in":
            return reply(reports)
        return web_double.Response(200, content=file.encode(), headers={"Content-Type": "text/csv"})

    return answer


@pytest.mark.parametrize("isin", BONDS)
def test_FEAT237_every_kind_of_security_is_read(isin):
    rate, pays, credit_day, ends, listing, kind = BONDS[isin]
    facts, _ = ask(NAME, Subject(isin), website())
    assert facts.coupon_percent == (Decimal(rate) if rate else None)
    assert (facts.payout_cycle, facts.credit_day) == (pays, credit_day)
    assert facts.maturity_on == (dt.date.fromisoformat(ends) if ends else None)
    assert (facts.listing_status, facts.issuer_type) == (listing, kind)


def test_FEAT237_the_newest_file_is_asked():
    row = REPORTS["PreviousDay"][0]
    newer = {**row, "tradingDate": "23-Dec-2026", "fileActlName": "wdmlist_23122026.csv"}
    _, site = ask(NAME, Subject("INE053F09EO6"), website(reports={**REPORTS, "CurrentDay": [newer]}))
    assert str(site.calls[1].url).endswith("/content/historical/WDM/2026/DEC/wdmlist_23122026.csv")


def test_FEAT237_two_lookups_download_the_file_once():
    site = Website(website())
    caller = Caller(web_double.MockTransport(site))
    for isin in ("INE053F09EO6", "INE091D11147"):
        assert engine(NAME).look_up(Subject(isin), caller)
    assert len([call for call in site.calls if "isin" not in call.url.params]) == 2


def test_FEAT237_a_bond_that_is_not_in_the_file_is_not_found():
    assert ask(NAME, Subject("INE000A00006"), website())[0] is None


@pytest.mark.parametrize("folder", ["https://example.org/", "http://nsearchives.nseindia.in/content/"])
def test_FEAT237_a_file_on_another_website_is_refused(folder):
    reports = {"PreviousDay": [{**REPORTS["PreviousDay"][0], "filePath": folder}]}
    with pytest.raises(SourceFailed) as failed:
        ask(NAME, Subject("INE053F09EO6"), website(reports=reports))
    assert failed.value.kind == "config_error"


@pytest.mark.parametrize("reports", [{}, {"PreviousDay": []}, {"PreviousDay": [{"key": 1}]}, []])
def test_FEAT237_a_report_list_of_another_shape_is_layout_changed(reports):
    with pytest.raises(SourceFailed) as failed:
        ask(NAME, Subject("INE053F09EO6"), website(reports=reports))
    assert failed.value.kind == "layout_changed"


@pytest.mark.parametrize("name", ["ISIN NO.", "ISSUE_NAME", "MAT_DATE", "Cpn Freq", "STATUS", "SECTYPE"])
def test_FEAT237_a_renamed_column_is_named(name):
    with pytest.raises(SourceFailed) as failed:
        ask(NAME, Subject("INE053F09EO6"), website(file=FILE.replace(name, "NEW", 1)))
    assert (failed.value.kind, failed.value.field) == ("layout_changed", name)


@pytest.mark.parametrize("file", ["", "<html>Access Denied</html>", "<html>new page</html>", "a,b\n1,2\n"])
def test_FEAT237_another_file_never_gives_facts(file):
    with pytest.raises(SourceFailed) as failed:
        ask(NAME, Subject("INE053F09EO6"), website(file=file))
    assert failed.value.kind == ("blocked" if "Denied" in file else "layout_changed")


def test_FEAT237_the_hidden_mark_at_the_start_of_the_file_is_skipped():
    facts, _ = ask(NAME, Subject("INE053F09EO6"), website("\ufeff" + FILE))
    assert facts.coupon_percent == Decimal("10.04")


def test_FEAT237_a_folder_without_its_last_line_gives_the_same_address():
    row = REPORTS["PreviousDay"][0]
    short = {"PreviousDay": [{**row, "filePath": row["filePath"].rstrip("/")}]}
    _, site = ask(NAME, Subject("INE053F09EO6"), website(reports=short))
    assert str(site.calls[1].url) == row["filePath"].rstrip("/") + "/" + row["fileActlName"]
