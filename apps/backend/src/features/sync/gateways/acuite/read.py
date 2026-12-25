from backend.src.features.sync.gateways.config import SourceConfig, choose
from backend.src.features.sync.gateways.engine import Pages, cell
from backend.src.features.sync.gateways.rating_rows import own_rating
from backend.src.features.sync.gateways.tables import named_rows
from backend.src.features.sync.rules import SourceFacts, SourceFailed, Subject, day, text


def read(pages: Pages, subject: Subject, config: SourceConfig) -> SourceFacts | None:
    bonds = list(named_rows(pages["instruments"], config.table("columns")))
    if not bonds:
        raise SourceFailed("layout_changed", "columns")
    bond = next((one for one in bonds if one["isin"] == subject.isin), None)
    if bond is None:
        return None
    ratings, ended_ratings = own_rating(bond["rating"], config.field("agency"), day(bond["rated_on"]))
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
