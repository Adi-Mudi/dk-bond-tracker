from backend.src.features.sync.gateways.config import SourceConfig
from backend.src.features.sync.gateways.engine import Pages, issuer_type
from backend.src.features.sync.gateways.tables import read_words, word_after
from backend.src.features.sync.rules import (
    Rating,
    SourceFacts,
    SourceFailed,
    Subject,
    agency,
    cycle,
    day,
    ended,
    grade,
    minor_units,
    outlook,
    percent,
    text,
)


def read_ratings(line: str) -> tuple[Rating, ...]:
    ratings = []
    for one in line.split("·"):
        name, _, letters = one.partition("(")[0].strip().rpartition(" ")
        found, who = grade(letters), agency(name)
        if found and who and not ended(one):
            ratings.append(Rating(found, who, outlook(one)))
    return tuple(ratings)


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
        ratings=read_ratings(" ".join(facts[rated + 2 : rated + 3])),
    )
