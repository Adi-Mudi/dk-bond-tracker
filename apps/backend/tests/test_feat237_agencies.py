import datetime as dt
import json
from decimal import Decimal

import httpx
import pytest
from backend.src.features.sync.rules import Rating, SourceFailed, Subject
from sources import SAMPLES, ask, engine

SHRIRAM = Subject("INE721A07NU1", "SHRIRAM FINANCE LTD")
MUTHOOT = Subject("INE05F407EC8", "MUTHOOT MERCANTILE LIMITED")
SATIN = Subject("INE836B07881", "SATIN CREDITCARE NETWORK LIMITED")
PAGES = {
    "crisil": {"rating_sme_listing": "company.json", "RatingDocs": "document.html"},
    "indiaratings": {
        "GetSearch": "search.json",
        "GetIssuerPressReleases": "releases.json",
        "GetPressreleaseData": "release.json",
    },
    "acuite": {"company-search": "company.json", "latest-intrument": "instruments.html"},
    "care": {"rating-list": "shriram.json"},
    "icra": {"GetRatingCompanys": "companies.json", "RatingDetails": "company.html"},
}
SUBJECTS = {"crisil": SHRIRAM, "indiaratings": SHRIRAM, "acuite": MUTHOOT, "care": SHRIRAM, "icra": SATIN}
NOBODY = {
    "crisil": b"",
    "indiaratings": b'{"issuerList": []}',
    "acuite": b"[]",
    "care": b'{"items": []}',
    "icra": b"[]",
}


def body(name, file):
    return (SAMPLES / name / file).read_bytes()


def website(name, change=None):
    def answer(request):
        file = next(file for part, file in PAGES[name].items() if part in str(request.url))
        content = body(name, file)
        kind = "application/json" if file.endswith("json") else "text/html"
        if change:
            content = change(file, content)
        return httpx.Response(200, content=content, headers={"Content-Type": kind})

    return answer


def failure(name, answer, subject=None):
    with pytest.raises(SourceFailed) as failed:
        ask(name, subject or SUBJECTS[name], answer)
    return failed.value


@pytest.mark.parametrize(
    ("name", "agency", "rated_on"),
    [("crisil", "crisil", dt.date(2026, 12, 17)), ("indiaratings", "indiaRatings", dt.date(2026, 4, 10))],
)
def test_FEAT237_an_agency_with_a_bond_table_gives_that_bond(name, agency, rated_on):
    facts, _ = ask(name, SHRIRAM, website(name))
    assert (facts.isin, facts.coupon_percent) == (SHRIRAM.isin, Decimal("9.03"))
    assert (facts.start_on, facts.maturity_on) == (dt.date(2018, 7, 12), dt.date(2028, 7, 12))
    assert facts.ratings == (Rating("AAA", agency, "Stable", rated_on),)


def test_FEAT237_acuite_gives_rating_and_listing_of_the_bond():
    facts, site = ask("acuite", MUTHOOT, website("acuite"))
    assert facts.ratings == (Rating("A-", "acuite", "Stable", dt.date(2026, 12, 8)),)
    assert (facts.isin, facts.listing_status, facts.issuer_type) == (MUTHOOT.isin, "listed", "ncd")
    assert site.calls[1].url.params["company_code"] == "39770"


@pytest.mark.parametrize(
    ("name", "rating"),
    [
        ("care", Rating("AAA", "care", "Stable", dt.date(2026, 5, 14))),
        ("icra", Rating("A", "icra", "Stable")),
    ],
)
def test_FEAT237_a_rating_of_the_company_is_not_shown_as_a_fact_of_the_bond(name, rating):
    facts, _ = ask(name, SUBJECTS[name], website(name))
    assert facts.isin is None
    assert facts.ratings == (rating,)


@pytest.mark.parametrize("name", PAGES)
def test_FEAT237_an_unknown_company_is_not_found(name):
    kind = {"Content-Type": "application/json"}
    facts, _ = ask(name, SUBJECTS[name], lambda request: httpx.Response(200, content=NOBODY[name], headers=kind))
    assert facts is None


@pytest.mark.parametrize("name", PAGES)
def test_FEAT237_a_similar_name_is_never_taken(name):
    subject = Subject(SUBJECTS[name].isin, SUBJECTS[name].company.split()[0] + " HOUSING LIMITED")
    facts, site = ask(name, subject, website(name))
    assert facts is None
    assert all(next(iter(PAGES[name])) in str(call.url) for call in site.calls)


@pytest.mark.parametrize("name", ["crisil", "indiaratings", "acuite"])
def test_FEAT237_a_bond_that_the_agency_does_not_name_is_not_found(name):
    assert ask(name, Subject("INE000A00006", SUBJECTS[name].company), website(name))[0] is None


@pytest.mark.parametrize("name", PAGES)
def test_FEAT237_without_a_company_name_the_engine_says_what_is_missing(name):
    found = failure(name, website(name), Subject("INE721A07NU1"))
    assert (found.kind, found.field) == ("config_error", "company name")


@pytest.mark.parametrize("name", PAGES)
@pytest.mark.parametrize(("status", "kind"), [(403, "blocked"), (404, "layout_changed"), (500, "server_error")])
def test_FEAT237_a_refused_or_broken_agency_is_named(name, status, kind):
    assert failure(name, lambda request: httpx.Response(status)).kind == kind


@pytest.mark.parametrize("name", PAGES)
def test_FEAT237_a_renamed_company_field_is_layout_changed(name):
    old = engine(name).config.field("issuer_name" if name == "indiaratings" else "company")
    first = next(iter(PAGES[name].values()))
    found = failure(
        name, website(name, lambda file, b: b.replace(f'"{old}"'.encode(), b'"other"') if file == first else b)
    )
    assert (found.kind, found.field) == ("layout_changed", old)


@pytest.mark.parametrize(
    ("name", "file", "old"),
    [
        ("crisil", "document.html", b"Coupon"),
        ("indiaratings", "release.json", b"Coupon"),
        ("acuite", "instruments.html", b"Rating"),
        ("icra", "company.html", b"Ratings"),
    ],
)
def test_FEAT237_a_renamed_table_column_is_layout_changed(name, file, old):
    found = failure(name, website(name, lambda one, b: b.replace(old, b"Other") if one == file else b))
    assert (found.kind, found.field) == ("layout_changed", "columns")


def test_FEAT237_crisil_takes_the_document_of_the_company_not_of_a_trust():
    rows = json.loads(body("crisil", "company.json"))["docs"]
    assert "Trust" in rows[0]["ratingFileName"]
    _, site = ask("crisil", SHRIRAM, website("crisil"))
    assert "ShriramFinanceLimited" in str(site.calls[1].url)


def test_FEAT237_a_name_with_and_is_asked_in_both_spellings():
    empty = {"Content-Type": "application/json"}
    subject = Subject("INE774D07AB1", "MAHINDRA & MAHINDRA FINANCIAL SERVICES LTD")
    _, site = ask("crisil", subject, lambda request: httpx.Response(200, headers=empty))
    asked = [json.loads(call.url.params["filters"])["company_name"] for call in site.calls]
    assert asked == [
        "MAHINDRA & MAHINDRA FINANCIAL SERVICES Limited",
        "MAHINDRA and MAHINDRA FINANCIAL SERVICES Limited",
    ]


@pytest.mark.parametrize(
    "rows", [b"<tr><td>NA</td><td>NA</td></tr>", b"<tr><td>Commercial Paper</td><td>[ICRA]A1+</td></tr>"]
)
def test_FEAT237_icra_without_a_bond_rating_is_not_found(rows):
    page = b"<table><tr><th>Instrument</th><th>Ratings</th></tr>" + rows + b"</table>"
    assert ask("icra", SATIN, website("icra", lambda file, b: page if file == "company.html" else b))[0] is None


def test_FEAT237_a_withdrawn_rating_gives_the_dates_but_no_grade():
    def withdrawn(file, content):
        return content.replace(b"Crisil AAA/Stable", b"Withdrawn") if file == "document.html" else content

    facts, _ = ask("crisil", SHRIRAM, website("crisil", withdrawn))
    assert facts.ratings == ()
    assert facts.maturity_on == dt.date(2028, 7, 12)


def test_FEAT237_a_release_without_a_date_does_not_stop_the_others():
    def undated(file, content):
        if file != "releases.json":
            return content
        rows = json.loads(content)
        rows[-1]["effectiveDate"] = None
        return json.dumps(rows).encode()

    facts, _ = ask("indiaratings", SHRIRAM, website("indiaratings", undated))
    assert facts.ratings[0].rated_on == dt.date(2026, 4, 10)


@pytest.mark.parametrize("written", [None, "12/31/9999 12:00:00 AM"])
def test_FEAT237_releases_without_any_date_are_layout_changed(written):
    def undated(file, content):
        rows = json.loads(content) if file == "releases.json" else []
        return json.dumps([{**row, "effectiveDate": written} for row in rows]).encode() if rows else content

    found = failure("indiaratings", website("indiaratings", undated))
    assert (found.kind, found.field) == ("layout_changed", "effectiveDate")


def test_FEAT237_an_isin_only_in_the_text_of_a_document_is_not_found():
    page = b"<p>INE000A00006</p>"
    subject = Subject("INE000A00006", SHRIRAM.company)
    assert (
        ask("crisil", subject, website("crisil", lambda file, b: b + page if file == "document.html" else b))[0] is None
    )


def test_FEAT237_icra_does_not_take_an_unrated_line():
    page = (
        b"<table><tr><th>Instrument</th><th>Ratings</th></tr><tr><td>Unrated Bonds</td><td>[ICRA]AAA</td></tr></table>"
    )
    assert ask("icra", SATIN, website("icra", lambda file, b: page if file == "company.html" else b))[0] is None


@pytest.mark.parametrize("name", ["crisil", "indiaratings"])
def test_FEAT237_the_row_of_the_bond_alone_wins_over_a_shared_row(name):
    file = {"crisil": "document.html", "indiaratings": "release.json"}[name]
    head = ["ISIN", "Name", "Date of Allotment", "Coupon Rate (%)", "Maturity Date", "Rating"]
    shared = [f"{SHRIRAM.isin} (incl. INE721A07NX5)", "NCD", "01-Jan-20", "8.00", "01-Jan-30", "CRISIL AA"]
    alone = [SHRIRAM.isin, "NCD", "01-Jan-20", "9.50", "01-Jan-31", "CRISIL AAA"]
    cells = ["".join(f"<td>{cell}</td>" for cell in row) for row in (head, shared, alone)]
    table = "<table>" + "".join(f"<tr>{row}</tr>" for row in cells) + "</table>"

    def crafted(one, content):
        if one != file:
            return content
        return table.encode() if name == "crisil" else json.dumps([{"annexure": table}]).encode()

    facts, _ = ask(name, SHRIRAM, website(name, crafted))
    assert (facts.coupon_percent, facts.ratings[0].grade) == (Decimal("9.50"), "AAA")


@pytest.mark.parametrize("name", ["crisil", "indiaratings"])
@pytest.mark.parametrize("ratings", [("CRISIL AA+ (Withdrawn)", "CRISIL AA"), ("CRISIL AA", "WD")])
def test_FEAT009_XC42_TC170_one_ended_row_of_a_document_ends_the_rating(name, ratings):
    file = {"crisil": "document.html", "indiaratings": "release.json"}[name]
    head = ["ISIN", "Name", "Date of Allotment", "Coupon Rate (%)", "Maturity Date", "Rating"]
    rows = [head, *([SHRIRAM.isin, "NCD", "01-Jan-20", "9.50", "01-Jan-31", one] for one in ratings)]
    lines = ["".join(f"<td>{cell}</td>" for cell in row) for row in rows]
    table = "<table>" + "".join(f"<tr>{line}</tr>" for line in lines) + "</table>"
    page = table.encode() if name == "crisil" else json.dumps([{"annexure": table}]).encode()
    facts, _ = ask(name, SHRIRAM, website(name, lambda one, content: page if one == file else content))
    assert facts.ratings == ()
    assert len(facts.ended_ratings) == 1


def test_FEAT237_a_release_that_only_speaks_of_the_bond_is_passed_over():
    prose = json.dumps(
        [
            {
                "annexure": "<table><tr><td>ISIN</td><td>Date of Issuance</td><td>Coupon</td><td>Maturity</td>"
                "<td>Rating</td></tr><tr><td>INE000A00006</td><td>-</td><td>9</td><td>-</td><td>IND A</td></tr>"
                f"</table><p>{SHRIRAM.isin}</p>"
            }
        ]
    ).encode()
    facts, site = ask(
        "indiaratings", SHRIRAM, website("indiaratings", lambda f, b: prose if f == "release.json" else b)
    )
    assert facts is None
    assert sum("GetPressreleaseData" in str(call.url) for call in site.calls) == 3


def crisil_with_many_documents(holding):
    row = next(
        one for one in json.loads(body("crisil", "company.json"))["docs"] if "Trust" not in one["ratingFileName"]
    )
    dates = [f"{month} 1, 2026" for month in ("Jan", "Mar", "Feb", "Jun", "May", "Apr", "Aug", "Jul")]
    rows = [row | {"ratingFileName": f"ShriramFinanceLimited_{date[:3]}.html", "ratingDate": date} for date in dates]
    other = body("crisil", "document.html").replace(b"INE721A07NU1", b"INE000A00000")

    def answer(request):
        if "RatingDocs" not in str(request.url):
            return httpx.Response(200, json={"docs": rows})
        page = body("crisil", "document.html") if holding in str(request.url) else other
        return httpx.Response(200, content=page, headers={"Content-Type": "text/html"})

    return answer


def test_FEAT237_crisil_looks_in_older_documents_until_it_finds_the_bond():
    facts, site = ask("crisil", SHRIRAM, crisil_with_many_documents("Jun"))
    assert [str(call.url)[-8:-5] for call in site.calls[1:]] == ["Aug", "Jul", "Jun"]
    assert facts.ratings[0].grade == "AAA"
    assert facts.ratings[0].rated_on == dt.date(2026, 6, 1)


def test_FEAT237_crisil_stops_after_the_set_number_of_documents():
    facts, site = ask("crisil", SHRIRAM, crisil_with_many_documents("Jan"))
    assert facts is None
    assert len(site.calls) == 1 + int(engine("crisil").config.table("limits")["documents"])


def test_FEAT237_crisil_passes_a_document_without_a_table_when_an_older_one_has_it():
    documents = []

    def answer(request):
        if "RatingDocs" not in str(request.url):
            return crisil_with_many_documents("Aug")(request)
        documents.append(1)
        prose = b"<html><p>INE721A07NU1 is rated.</p></html>"
        return httpx.Response(
            200,
            content=prose if len(documents) == 1 else body("crisil", "document.html"),
            headers={"Content-Type": "text/html"},
        )

    facts, _ = ask("crisil", SHRIRAM, answer)
    assert (facts.isin, len(documents)) == (SHRIRAM.isin, 2)
