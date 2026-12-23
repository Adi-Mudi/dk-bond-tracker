from backend.src.features.sync.gateways.config import SourceConfig
from backend.src.features.sync.gateways.engine import Pages, cell
from backend.src.features.sync.gateways.tables import named_rows, rows_of_bond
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
    if subject.isin not in pages["document"]:
        return None
    bonds = list(named_rows(pages["document"], config.table("columns")))
    if not bonds:
        raise SourceFailed("layout_changed", "columns")
    found = rows_of_bond(bonds, subject.isin)
    if not found:
        return None
    bond = next((one for one in found if grade(one["rating"])), found[0])
    letters = grade(bond["rating"])
    rated_on = day(cell(pages["row"], config, "rated_on"))
    rating = Rating(letters, config.field("agency"), outlook(bond["rating"]), rated_on) if letters else None
    return SourceFacts(
        source=config.code,
        isin=subject.isin,
        company=text(cell(pages["row"], config, "company")),
        coupon_percent=percent(bond["rate"]),
        start_on=day(bond["start_on"]),
        maturity_on=day(bond["maturity_on"]),
        ratings=(rating,) if rating else (),
    )
