from backend.src.features.sync.gateways.config import SourceConfig, choose
from backend.src.features.sync.gateways.engine import Pages, cell
from backend.src.features.sync.gateways.tables import named_rows
from backend.src.features.sync.rules import Rating, SourceFacts, SourceFailed, Subject, day, grade, outlook, text


def read(pages: Pages, subject: Subject, config: SourceConfig) -> SourceFacts | None:
    bonds = list(named_rows(pages["instruments"], config.table("columns")))
    if not bonds:
        raise SourceFailed("layout_changed", "columns")
    bond = next((one for one in bonds if one["isin"] == subject.isin), None)
    if bond is None:
        return None
    letters = grade(bond["rating"])
    rating = (
        Rating(letters, config.field("agency"), outlook(bond["rating"]), day(bond["rated_on"])) if letters else None
    )
    return SourceFacts(
        source=config.code,
        isin=subject.isin,
        company=text(cell(pages["company"], config, "company")),
        bond_name=text(bond["name"]),
        issuer_type="ncd" if "non-convertible deb" in bond["name"].lower() else None,
        listing_status=choose(config.table("listing"), bond["listing"]) or "unknown",
        ratings=(rating,) if rating else (),
    )
