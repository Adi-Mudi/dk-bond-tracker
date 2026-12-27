from backend.src.features.sync.gateways.config import SourceConfig, choose
from backend.src.features.sync.gateways.engine import Pages, cell
from backend.src.features.sync.gateways.rating_rows import Said, rating_row, split_ended
from backend.src.features.sync.gateways.tables import named_rows
from backend.src.features.sync.rules import SourceFacts, SourceFailed, Subject, day
from backend.src.shared.texts import text


def read(pages: Pages, subject: Subject, config: SourceConfig) -> SourceFacts | None:
    bonds = list(named_rows(pages["instruments"], config.table("columns"), config.table("more_columns")))
    if not bonds:
        raise SourceFailed("layout_changed", "columns")
    own = [one for one in bonds if one["isin"] == subject.isin]
    if not own:
        return None
    bond = own[0]
    ratings, ended_ratings = split_ended(
        rating_row(Said(one["rating"], config.field("agency"), None, day(one["rated_on"]), one["status"]))
        for one in own
    )
    return SourceFacts(
        source=config.code,
        isin=subject.isin,
        company=text(cell(pages["company"], config, "company")),
        bond_name=text(bond["name"]),
        issuer_type="ncd" if "non-convertible deb" in bond["name"].lower() else None,
        listing_status=choose(config.table("listing"), bond["listing"]) or "unknown",
        ratings=ratings,
        ended_ratings=ended_ratings,
    )
