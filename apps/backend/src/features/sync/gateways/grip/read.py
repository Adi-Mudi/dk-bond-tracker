from backend.src.features.sync.gateways.config import SourceConfig
from backend.src.features.sync.gateways.engine import Pages, issuer_type
from backend.src.features.sync.gateways.rating_rows import Said, Split, rating_row, split_ended
from backend.src.features.sync.gateways.tables import read_words, word_after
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


def read_line(line: str) -> list[tuple[str, Said]]:
    """The visible line, "India Ratings AAA (No Outlook) · CARE AAA (Stable)": the name and the rating of each part."""
    found = []
    for one in filter(None, (part.strip() for part in line.split("·"))):
        name, _, written = one.partition("(")[0].strip().rpartition(" ")
        found.append((name, Said(one.removeprefix(name).strip(), name, one.partition("(")[2].rstrip(") "))))
    return found


def read_ratings(line: str, disclosed: str = "") -> Split:
    """The disclosed text, "IND AAA(CE)/No Outlook;CARE AAA(CE)/Stable", has the whole grade but only short names."""
    seen, told = read_line(line), [one.strip() for one in disclosed.split(";") if text(one)]
    if not told:
        return split_ended(rating_row(said) for _, said in seen)
    names = [name for name, _ in seen] if len(seen) == len(told) else [""] * len(told)
    said = []
    for one, name in zip(told, names, strict=True):
        front, _, view = one.partition("/")
        said.append(Said(one, name or front.rpartition(" ")[0], view))
    return split_ended(rating_row(one) for one in said)


def part(words: list[str], config: SourceConfig, first: str, last: str | None = None) -> list[str]:
    for name in (first, last):
        if name and config.field(name) not in words:
            raise SourceFailed("layout_changed", config.field(name))
    start = words.index(config.field(first))
    end = words.index(config.field(last), start) if last else len(words)
    return words[start:end]


def read(pages: Pages, subject: Subject, config: SourceConfig) -> SourceFacts | None:
    words = read_words(pages["bond"])
    if word_after(words, config.field("isin")) != subject.isin:
        raise SourceFailed("layout_changed", config.field("isin"))
    facts, terms = part(words, config, "facts", "facts_end"), part(words, config, "terms")
    if config.field("ends_on") not in facts:
        raise SourceFailed("layout_changed", config.field("ends_on"))
    issuer = facts.index(config.field("company")) if config.field("company") in facts else len(facts)
    rate = percent(word_after(facts, config.field("coupon")))
    pays = cycle(next((one for one in facts if one.startswith(config.field("cycle_start"))), "").partition("·")[2])
    rated = facts.index(config.field("rating")) if config.field("rating") in facts else len(facts)
    ratings, ended_ratings = read_ratings(
        " ".join(facts[rated + 2 : rated + 3]), word_after(words, config.field("disclosed")) or ""
    )
    return SourceFacts(
        source=config.code,
        isin=subject.isin,
        company=text(" ".join(facts[issuer + 2 : issuer + 3])),
        issuer_type=issuer_type(word_after(terms, config.field("kind")) or "", ""),
        face_value_minor=minor_units(word_after(facts, config.field("face_value"))),
        coupon_percent=rate,
        payout_cycle="atMaturity" if rate == 0 else pays,
        start_on=day(word_after(terms, config.field("start_on"))),
        maturity_on=day(word_after(facts, config.field("ends_on"))),
        no_end_date=endless(word_after(facts, config.field("ends_on"))),
        ratings=ratings,
        ended_ratings=ended_ratings,
    )
