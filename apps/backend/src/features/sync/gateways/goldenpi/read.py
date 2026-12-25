from backend.src.features.sync.gateways.config import SourceConfig, choose
from backend.src.features.sync.gateways.engine import Pages
from backend.src.features.sync.gateways.tables import read_words, word_after
from backend.src.features.sync.rules import (
    Rating,
    SourceFacts,
    SourceFailed,
    Subject,
    agency,
    cycle,
    grade,
    percent,
    text,
)


def read(pages: Pages, subject: Subject, config: SourceConfig) -> SourceFacts | None:
    words = read_words(pages["bond"])
    title = [one.strip() for one in (words[0] if words else "").split("|")]
    if len(title) < 3 or title[1] != subject.isin:
        raise SourceFailed("layout_changed", "title")
    for name in ("agency", "rating", "payout"):
        if config.field(name) not in words:
            raise SourceFailed("layout_changed", config.field(name))
    start = words.index(config.field("agency"))
    named = word_after(words, config.field("agency"), start)
    letters = grade(word_after(words, config.field("rating"), start))
    who = choose(config.table("agencies"), named) or agency(named)
    secured = choose(config.table("security"), word_after(words, config.field("security"), start))
    rate = percent(title[2].removeprefix(config.field("title_coupon")))
    return SourceFacts(
        source=config.code,
        isin=subject.isin,
        company=text(title[0]),
        secured={"yes": True, "no": False}.get(secured or ""),
        coupon_percent=rate,
        payout_cycle="atMaturity" if rate == 0 else cycle(word_after(words, config.field("payout"))),
        ratings=(Rating(letters, who),) if letters and who else (),
    )
