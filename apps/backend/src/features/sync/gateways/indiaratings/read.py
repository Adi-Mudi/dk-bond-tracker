from backend.src.features.sync.gateways.config import SourceConfig
from backend.src.features.sync.gateways.engine import Pages, cell
from backend.src.features.sync.gateways.tables import named_rows
from backend.src.features.sync.rules import (
    Rating,
    SourceFacts,
    SourceFailed,
    Subject,
    day,
    grade,
    outlook,
    percent,
    text,
)


def read(pages: Pages, subject: Subject, config: SourceConfig) -> SourceFacts | None:
    bonds = list(named_rows(pages["bonds"], config.table("columns")))
    found = [bond for bond in bonds if bond["isin"].startswith(subject.isin)]
    if not found:
        raise SourceFailed("layout_changed", "columns")
    bond = next((one for one in found if grade(one["rating"])), found[0])
    letters = grade(bond["rating"])
    rating = Rating(letters, config.field("agency"), outlook(bond["rating"]), pages["released_on"]) if letters else None
    return SourceFacts(
        source=config.code,
        isin=subject.isin,
        company=text(cell(pages["issuer"], config, "issuer_name")),
        coupon_percent=percent(bond["rate"]),
        start_on=day(bond["start_on"]),
        maturity_on=day(bond["maturity_on"]),
        ratings=(rating,) if rating else (),
    )
