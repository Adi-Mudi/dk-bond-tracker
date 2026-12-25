import re

from backend.src.features.sync.gateways.config import SourceConfig, choose
from backend.src.features.sync.gateways.engine import Pages, issuer_type
from backend.src.features.sync.gateways.rating_rows import own_rating
from backend.src.features.sync.gateways.tables import read_words, word_after
from backend.src.features.sync.rules import (
    SourceFacts,
    SourceFailed,
    Subject,
    agency,
    cycle,
    day,
    minor_units,
    percent,
    text,
)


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
    rate, who = percent(found["coupon"]), agency(found["agency"])
    ratings, ended_ratings = own_rating(found["rating"], who, day(found["rated_on"])) if who else ((), ())
    ends = words[words.index(config.field("ends_on"), start) + 1 :][:2]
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
        maturity_on=next((on for one in ends if (on := day(one))), None),
        listing_status=choose(config.table("listing"), found["listing"]) or "unknown",
        ratings=ratings,
        ended_ratings=ended_ratings,
    )
