import datetime as dt

import pytest
import web_double
from backend.src.features.sync.gateways.feeds import news
from backend.src.features.sync.rules import SourceFailed, Subject, moment
from sources import SAMPLES, ask, engine

SUBJECT = Subject("INE053F09EO6", "INDIAN RAILWAY FINANCE CORPORATION LIMITED")
FILES = {"pressreleases": "press.xml", "notifications": "notifications.xml", "sebirss": "news.xml"}
XML = {"Content-Type": "text/xml"}
NAMES = ["rbi", "sebi"]


def website(name):
    def answer(request):
        file = next(file for part, file in FILES.items() if part in str(request.url))
        return web_double.Response(200, content=(SAMPLES / name / file).read_bytes(), headers=XML)

    return answer


def feed(name, title="News", date="23 Dec 2026 10:00:00 +0530", link=None, before=""):
    link = link or engine(name).config.field("link_start") + "a"
    item = f"<item><title>{title}</title><link>{link}</link><pubDate>{date}</pubDate></item>" if title else ""
    page = f"{before}<rss><channel><title>Feed</title>{item}</channel></rss>"
    return lambda request: web_double.Response(200, text=page, headers=XML)


@pytest.mark.parametrize(("name", "count"), [("rbi", 20), ("sebi", 30)])
def test_FEAT237_every_news_item_is_read(name, count):
    facts, _ = ask(name, SUBJECT, website(name))
    assert len(facts.news) == count
    assert all(item.title and item.link.startswith("https://") and item.published_at for item in facts.news)
    assert not any("&#" in item.title for item in facts.news)
    assert facts.isin is None


@pytest.mark.parametrize("name", NAMES)
def test_FEAT237_news_about_the_company_is_marked(name):
    facts, _ = ask(name, SUBJECT, feed(name, "Order on Indian Railway Finance Corporation Ltd"))
    assert facts.news[0].names_company
    facts, _ = ask(name, Subject(SUBJECT.isin), feed(name))
    assert not facts.news[0].names_company


@pytest.mark.parametrize("name", NAMES)
@pytest.mark.parametrize(
    "case",
    [
        {"title": ""},
        {"date": "soon"},
        {"link": "https://example.org/a"},
        {"before": "<!DOCTYPE rss [<!ENTITY a 'b'>]>"},
    ],
)
def test_FEAT237_a_strange_feed_is_layout_changed(name, case):
    with pytest.raises(SourceFailed) as failed:
        ask(name, SUBJECT, feed(name, **case))
    assert failed.value.kind == "layout_changed"


@pytest.mark.parametrize("name", NAMES)
def test_FEAT237_the_hidden_mark_at_the_start_of_a_feed_is_skipped(name):
    facts, _ = ask(name, SUBJECT, feed(name, before="\ufeff"))
    assert facts.news[0].title == "News"


@pytest.mark.parametrize("name", NAMES)
def test_FEAT237_a_broken_feed_is_layout_changed(name):
    with pytest.raises(SourceFailed) as failed:
        ask(name, SUBJECT, lambda request: web_double.Response(200, text="<rss><item>", headers=XML))
    assert failed.value.kind == "layout_changed"


@pytest.mark.parametrize(
    ("written", "read"),
    [
        ("Wed, 23 Dec 2026 15:40:00", dt.datetime(2026, 12, 23, 10, 10, tzinfo=dt.UTC)),
        ("23 Dec 2026 14:00:05 +0530", dt.datetime(2026, 12, 23, 8, 30, 5, tzinfo=dt.UTC)),
        ("Wed, 23 Dec 2026 10:00:00 GMT", dt.datetime(2026, 12, 23, 10, 0, tzinfo=dt.UTC)),
        ("22 Dec, 2026 +0530", dt.date(2026, 12, 22)),
        ("", None),
    ],
)
def test_FEAT237_times_are_read_as_india_time_unless_a_zone_is_written(written, read):
    assert moment(written) == read


@pytest.mark.parametrize(
    ("title", "named"),
    [("Superpower Corp notice", False), ("Power supply rules", False), ("Order on Power Limited", True)],
)
def test_FEAT237_a_short_company_name_is_not_found_inside_other_words(title, named):
    facts, _ = ask("sebi", Subject("INE000A00006", "POWER LTD"), feed("sebi", title))
    assert facts.news[0].names_company is named


def test_FEAT237_a_link_to_a_look_alike_address_is_refused():
    with pytest.raises(SourceFailed):
        news(
            "<rss><channel><item><title>A</title><link>https://www.sebi.gov.in.evil.com/x</link>"
            "<pubDate>23 Dec 2026</pubDate></item></channel></rss>",
            SUBJECT,
            "https://www.sebi.gov.in",
        )


@pytest.mark.parametrize(
    ("title", "named"),
    [
        ("Order on Tata Motors Finance Ltd", False),
        ("ORDER ON TATA MOTORS FINANCE LIMITED", False),
        ("Order on Tata Motors Ltd", True),
        ("Order on Tata Motors Limited and Others", True),
        ("Tata Motors is fined", True),
    ],
)
def test_FEAT237_a_sister_company_is_not_the_company(title, named):
    facts, _ = ask("sebi", Subject("INE000A00006", "TATA MOTORS LTD"), feed("sebi", title))
    assert facts.news[0].names_company is named
