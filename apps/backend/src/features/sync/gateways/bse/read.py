from collections.abc import Mapping

from backend.src.features.sync.gateways.config import SourceConfig, choose
from backend.src.features.sync.gateways.engine import Pages, cell
from backend.src.features.sync.rules import SourceFacts, SourceFailed, Subject, minor_units
from backend.src.shared.texts import text


def read(pages: Pages, subject: Subject, config: SourceConfig) -> SourceFacts | None:
    bonds = pages["bonds"]
    if not isinstance(bonds, list) or not bonds or not all(isinstance(row, Mapping) for row in bonds):
        raise SourceFailed("layout_changed", "bonds")
    row = next((one for one in bonds if cell(one, config, "isin") == subject.isin), None)
    if row is None:
        return None
    return SourceFacts(
        source=config.code,
        isin=subject.isin,
        company=text(cell(row, config, "company")),
        bond_name=text(cell(row, config, "bond_name")),
        exchange=config.field("exchange"),
        face_value_minor=minor_units(cell(row, config, "face_value")),
        listing_status=choose(config.table("listing"), cell(row, config, "status")) or "unknown",
    )
