import re
from html import unescape
from xml.parsers import expat

from backend.src.features.sync.names import without_legal_words
from backend.src.features.sync.rules import NewsItem, SourceFailed, Subject, moment
from backend.src.shared.texts import text

OTHER_COMPANY = r"(?!(?-i:(?:\s+(?!Limited|Ltd|LIMITED|LTD)[A-Z][\w&]*){1,3}\s+(?:Limited|Ltd|LIMITED|LTD)\b))"
PARTS = ("title", "link", "pubDate", "description")


def refuse(*_: object) -> None:
    raise SourceFailed("layout_changed", "document type")


class FeedReader:
    def __init__(self) -> None:
        self.items: list[dict[str, str]] = []
        self._path: list[str] = []
        self._parser = expat.ParserCreate()
        self._parser.StartElementHandler = self._start
        self._parser.EndElementHandler = self._end
        self._parser.CharacterDataHandler = self._write
        self._parser.StartDoctypeDeclHandler = refuse
        self._parser.EntityDeclHandler = refuse

    def _start(self, name: str, _: dict[str, str]) -> None:
        self._path.append(name)
        if name == "item":
            self.items.append(dict.fromkeys(PARTS, ""))

    def _end(self, _: str) -> None:
        self._path.pop()

    def _write(self, data: str) -> None:
        if len(self._path) > 1 and self._path[-2] == "item" and self._path[-1] in PARTS:
            self.items[-1][self._path[-1]] += data

    def read(self, page: str) -> list[dict[str, str]]:
        try:
            self._parser.Parse(page.lstrip("\ufeff").encode("utf-8"), True)
        except expat.ExpatError as error:
            raise SourceFailed("layout_changed", "feed") from error
        return self.items


def names_company(company: str | None, said: str) -> bool:
    if not company:
        return False
    name = without_legal_words(company)
    ending = "" if " " in name else r"\s+(?:limited|ltd|private|pvt)"
    return re.search(rf"(?<!\w){re.escape(name)}{ending}(?!\w){OTHER_COMPANY}", said, re.IGNORECASE) is not None


def news(page: str, subject: Subject, start: str) -> list[NewsItem]:
    start = start.rstrip("/") + "/"
    found = []
    for item in FeedReader().read(page):
        title, link, at = text(unescape(item["title"])), item["link"].strip(), moment(item["pubDate"])
        if title is None or at is None or not link.startswith(start):
            raise SourceFailed("layout_changed", "feed item")
        said = f"{title} {item['description']}"
        found.append(NewsItem(title, link, at, names_company(subject.company, said)))
    if not found:
        raise SourceFailed("layout_changed", "feed is empty")
    return found
