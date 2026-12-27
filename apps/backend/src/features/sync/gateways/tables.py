import re
from collections.abc import Iterator, Mapping
from html.parser import HTMLParser

CELLS = {"td", "th"}
SILENT = {"script", "style"}


class TableReader(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.tables: list[list[list[str]]] = []
        self._open: list[list[list[str]]] = []
        self._writing = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "table":
            self._open.append([])
            self.tables.append(self._open[-1])
        elif self._open and tag == "tr":
            self._open[-1].append([])
        elif self._open and tag in CELLS:
            if not self._open[-1]:
                self._open[-1].append([])
            self._open[-1][-1].append("")
            self._writing = True
        elif tag in ("br", "p", "div"):
            self.handle_data(" ")

    def handle_endtag(self, tag: str) -> None:
        if tag == "table" and self._open:
            self._open.pop()
            self._writing = bool(self._open)
        elif tag in CELLS:
            self._writing = False

    def handle_data(self, data: str) -> None:
        if self._writing and self._open and self._open[-1] and self._open[-1][-1]:
            self._open[-1][-1][-1] += data


def read_tables(page: str) -> list[list[list[str]]]:
    reader = TableReader()
    reader.feed(page)
    reader.close()
    return [[[" ".join(cell.split()) for cell in row] for row in table] for table in reader.tables]


def named_rows(
    page: str, columns: Mapping[str, str], optional: Mapping[str, str] | None = None
) -> Iterator[dict[str, str]]:
    """The rows of the tables with all `columns`; an `optional` column that is not there gives an empty text."""
    extra: dict[str, int] = {}
    for table in read_tables(page):
        places: dict[str, int] = {}
        for row in table:
            heads = [cell.lower() for cell in row]
            found = columns_at(heads, columns)
            if len(found) == len(columns):
                places, extra = found, columns_at(heads, optional or {})
            elif places and len(row) > max(places.values()):
                more = {name: "".join(row[extra[name] :][:1]) if name in extra else "" for name in optional or {}}
                yield {name: row[place] for name, place in places.items()} | more


def columns_at(heads: list[str], columns: Mapping[str, str]) -> dict[str, int]:
    return {
        name: next(i for i, head in enumerate(heads) if words in head)
        for name, words in columns.items()
        if any(words in head for head in heads)
    }


def rows_of_bond(rows: list[dict[str, str]], isin: str) -> list[dict[str, str]]:
    exact = [row for row in rows if row["isin"].strip(" *#^$@") == isin]
    return exact or [row for row in rows if re.search(rf"(?<!\w){re.escape(isin)}(?!\w)", row["isin"])]


class LabelReader(HTMLParser):
    def __init__(self, tag: str) -> None:
        super().__init__(convert_charrefs=True)
        self.values: dict[str, str] = {}
        self._tag = tag
        self._depth = 0
        self._name = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == self._tag:
            name = dict(attrs).get("id")
            if name:
                self._name, self._depth = name, 1
                self.values.setdefault(name, "")
            elif self._depth:
                self._depth += 1
        elif tag == "br":
            self.handle_data("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag == self._tag and self._depth:
            self._depth -= 1

    def handle_data(self, data: str) -> None:
        if self._depth and self._name:
            self.values[self._name] += data


def read_labels(page: str, tag: str = "span") -> dict[str, str]:
    reader = LabelReader(tag)
    reader.feed(page)
    reader.close()
    return {
        name: "\n".join(" ".join(line.split()) for line in value.split("\n") if line.strip())
        for name, value in reader.values.items()
    }


class WordReader(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.words: list[str] = []
        self._silent = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._silent = tag in SILENT

    def handle_endtag(self, tag: str) -> None:
        self._silent = False

    def handle_data(self, data: str) -> None:
        if not self._silent and data.strip():
            self.words.append(" ".join(data.split()))


def read_words(page: str) -> list[str]:
    reader = WordReader()
    reader.feed(page)
    reader.close()
    return reader.words


def word_after(words: list[str], label: str, start: int = 0) -> str | None:
    if label not in words[start:-1]:
        return None
    return words[words.index(label, start) + 1]
