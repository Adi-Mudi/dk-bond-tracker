from backend.src.features.sync.gateways.config import SourceConfig
from backend.src.features.sync.gateways.engine import Pages, cell
from backend.src.features.sync.gateways.rating_rows import rating_of_rows
from backend.src.features.sync.gateways.tables import named_rows, rows_of_bond
from backend.src.features.sync.rules import SourceFacts, SourceFailed, Subject, day, endless, grade, percent
from backend.src.shared.texts import text


def read(pages: Pages, subject: Subject, config: SourceConfig) -> SourceFacts | None:
    bonds = list(named_rows(pages["bonds"], config.table("columns")))
    found = rows_of_bond(bonds, subject.isin)
    if not found:
        raise SourceFailed("layout_changed", "columns")
    bond = next((one for one in found if grade(one["rating"])), found[0])
    ratings, ended_ratings = rating_of_rows(found, config.field("agency"), pages["released_on"])
    return SourceFacts(
        source=config.code,
        isin=subject.isin,
        company=text(cell(pages["issuer"], config, "issuer_name")),
        coupon_percent=percent(bond["rate"]),
        start_on=day(bond["start_on"]),
        maturity_on=day(bond["maturity_on"]),
        no_end_date=endless(bond["maturity_on"]),
        ratings=ratings,
        ended_ratings=ended_ratings,
    )
