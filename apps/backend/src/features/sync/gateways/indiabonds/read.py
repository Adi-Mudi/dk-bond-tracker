import itertools
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from html.parser import HTMLParser

from backend.src.features.sync.gateways.config import SourceConfig
from backend.src.features.sync.gateways.engine import Pages, issuer_type
from backend.src.features.sync.gateways.rating_rows import Said, Split, rating_row, split_ended
from backend.src.features.sync.gateways.tables import SILENT, word_after
from backend.src.features.sync.rules import (
    SourceFacts,
    SourceFailed,
    Subject,
    cycle,
    day,
    endless,
    minor_units,
    percent,
)
from backend.src.shared.texts import text

CHOICE, BOX = "choice", "box"  # the kinds of page elements, named in tables.elements of source.json


@dataclass
class Block:
    name: str
    classes: Sequence[str]
    words: str = ""


@dataclass
class Fact:
    main: str = ""
    small: list[str] = field(default_factory=list)


class BlockReader(HTMLParser):
    def __init__(self, elements: Mapping[str, str]) -> None:
        super().__init__(convert_charrefs=True)
        self._elements = elements
        self.blocks = [Block("", ())]
        self._silent = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._silent = tag in SILENT
        if tag in self._elements:
            given = dict(attrs)
            name = given.get("id") or (CHOICE if self._elements[tag] == CHOICE else "")
            self.blocks.append(Block(name, (given.get("class") or "").split()))

    def handle_endtag(self, tag: str) -> None:
        if tag in SILENT:
            self._silent = False
        elif self._elements.get(tag) == BOX:
            self.blocks.append(Block("", ()))

    def handle_data(self, data: str) -> None:
        if not self._silent:
            self.blocks[-1].words += data


def read_blocks(page: str, elements: Mapping[str, str]) -> list[Block]:
    reader = BlockReader(elements)
    reader.feed(page)
    reader.close()
    for block in reader.blocks:
        block.words = " ".join(block.words.split())
    return reader.blocks


def read_facts(blocks: Sequence[Block], config: SourceConfig) -> dict[str, Fact]:
    facts: dict[str, Fact] = {}
    now = Fact()
    for block in blocks:
        if config.field("title_class") in block.classes:
            now = Fact()
            facts.setdefault(block.words.lower(), now)
        elif config.field("value_class") in block.classes:
            now.main = now.main or block.words
        elif config.field("small_class") in block.classes:
            now.small.append(block.words)
    return facts


def fact(facts: dict[str, Fact], config: SourceConfig, name: str, needed: bool = False) -> Fact:
    title = config.field(name)
    if needed and title.lower() not in facts:
        raise SourceFailed("layout_changed", title)
    return facts.get(title.lower(), Fact())


def read_agencies(blocks: Sequence[Block], config: SourceConfig) -> list[str]:
    starts = [place for place, block in enumerate(blocks) if block.name == config.field("agencies")]
    if not starts:
        raise SourceFailed("layout_changed", config.field("agencies"))
    names = []
    for block in blocks[starts[0] + 1 :]:
        if block.name != CHOICE:
            break
        names.append(block.words)
    return names


def read_ratings(blocks: Sequence[Block], config: SourceConfig) -> Split:
    found = []
    agencies = read_agencies(blocks, config)
    names = [config.field("agency_block").replace("#", str(number + 1)) for number in range(len(agencies))]
    for wanted, name in zip(names, agencies, strict=True):
        starts = [place for place, block in enumerate(blocks) if block.name == wanted]
        if not starts:
            raise SourceFailed("layout_changed", wanted)
        own = itertools.takewhile(lambda block: block.name not in names, blocks[starts[0] + 1 :])
        words = [block.words for block in own if block.words]
        letters, on, view = after(words, config, "rating_label", 2) + after(words, config, "outlook_label", 1)
        watch = word_after(words, config.field("watch_label"))
        found.append(rating_row(Said(letters, name, view, day(on.strip("()")), watch=watch)))
    return split_ended(found)


def after(words: Sequence[str], config: SourceConfig, name: str, count: int) -> list[str]:
    label = config.field(name)
    found = list(words[words.index(label) + 1 :][:count]) if label in words else []
    if len(found) < count:
        raise SourceFailed("layout_changed", label)
    return found


def read_secured(words: str) -> bool | None:
    if re.search(r"\bUN-?\s?SECURED\b", words, re.IGNORECASE):
        return False
    return True if re.search(r"\bSECURED\b", words, re.IGNORECASE) else None


def read(pages: Pages, subject: Subject, config: SourceConfig) -> SourceFacts | None:
    blocks = read_blocks(pages["bond"], config.table("elements"))
    shown = next((block.words for block in blocks if block.name == config.field("isin")), None)
    if shown != subject.isin:
        raise SourceFailed("layout_changed", config.field("isin"))
    facts = read_facts(blocks, config)
    company = text(fact(facts, config, "company", needed=True).main)
    coupon = fact(facts, config, "coupon", needed=True).main
    pays = cycle(fact(facts, config, "frequency", needed=True).main)
    rate = percent(coupon)
    ends = [fact(facts, config, "ends_in"), fact(facts, config, "ends_on")]
    if not any(one.main for one in ends):
        raise SourceFailed("layout_changed", config.field("ends_in"))
    told = [words for one in ends for words in (one.main, *one.small[:1])]
    ending = next((on for words in told if (on := day(words))), None)
    described = " ".join(
        block.words
        for block in blocks
        if config.field("description_class") in block.classes or block.words.startswith(config.field("essentials"))
    )
    next_on = day(fact(facts, config, "next_interest_on").main) if pays not in (None, "atMaturity") else None
    exchanges = [name for name in ("NSE", "BSE") if name in fact(facts, config, "listing").main.split()]
    listed = bool(exchanges) or fact(facts, config, "listing").main == config.field("listed")
    ratings, ended_ratings = read_ratings(blocks, config)
    return SourceFacts(
        source=config.code,
        isin=subject.isin,
        company=company,
        exchange=", ".join(exchanges) or None,
        issuer_type=issuer_type(fact(facts, config, "kind").main, described),
        secured=read_secured(described),
        face_value_minor=minor_units(fact(facts, config, "face_value").main),
        coupon_percent=rate,
        payout_cycle="atMaturity" if rate == 0 else pays,
        credit_day=next_on.day if next_on else None,
        interest_on=(next_on,) if next_on else (),
        start_on=day(fact(facts, config, "start_on").main),
        maturity_on=ending,
        no_end_date=None if ending else endless(*told),
        listing_status="listed" if listed else "unknown",
        ratings=ratings,
        ended_ratings=ended_ratings,
    )
