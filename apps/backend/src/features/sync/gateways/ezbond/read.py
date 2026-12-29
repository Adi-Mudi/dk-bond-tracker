import itertools
import re

from backend.src.features.sync.gateways.config import SourceConfig, choose
from backend.src.features.sync.gateways.engine import Pages, issuer_type
from backend.src.features.sync.gateways.rating_rows import Said, rating_row, split_ended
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


def read_rating(words: list[str], start: int, config: SourceConfig) -> Said:
    """The rating and, directly after it, the website's own word ("Active"); an empty value is followed by a label."""
    place, labels = words.index(config.field("rating"), start) + 1, set(config.fields.values())
    written, action = ([one for one in itertools.takewhile(lambda one: one not in labels, words[place:])] + [""] * 2)[
        :2
    ]
    named = word_after(words, config.field("agency"), start)
    on = day(word_after(words, config.field("rated_on"), start))
    return Said(written, None if named in labels else named, None, on, action)


def read(pages: Pages, subject: Subject, config: SourceConfig) -> SourceFacts | None:
    words = read_words(pages["bond"])
    essentials = config.field("essentials")
    if subject.isin not in words or essentials not in words:
        raise SourceFailed("layout_changed", essentials)
    start = words.index(essentials)
    found = {name: word_after(words, config.field(name), start) for name in config.fields}
    for name in ("coupon", "frequency", "ends_on", "rating", "agency"):
        if found[name] is None:
            raise SourceFailed("layout_changed", config.field(name))
    named = word_after(words, config.field("company"), words.index(subject.isin))
    described = next((one for one in words if config.field("description_end") in one.upper()), "").upper()
    rate = percent(found["coupon"])
    ratings, ended_ratings = split_ended([rating_row(read_rating(words, start, config))])
    ends = words[words.index(config.field("ends_on"), start) + 1 :][:2]
    ending = next((on for one in ends if (on := day(one))), None)
    secured = {"UNSECURED": False, "SECURED": True}
    return SourceFacts(
        source=config.code,
        isin=subject.isin,
        company=text(named),
        issuer_type=issuer_type(found["kind"] or "", described),
        secured=next((yes for word, yes in secured.items() if re.search(rf"\b{word}\b", described)), None),
        face_value_minor=minor_units(found["face_value"]),
        coupon_percent=rate,
        payout_cycle="atMaturity" if rate == 0 else cycle(found["frequency"]),
        start_on=day(found["start_on"]),
        maturity_on=ending,
        no_end_date=None if ending else endless(*ends),
        listing_status=choose(config.table("listing"), found["listing"]) or "unknown",
        ratings=ratings,
        ended_ratings=ended_ratings,
    )
