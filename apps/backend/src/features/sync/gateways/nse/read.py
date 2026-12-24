import csv
import io

from backend.src.features.sync.gateways.config import SourceConfig, choose
from backend.src.features.sync.gateways.engine import Pages, cell
from backend.src.features.sync.rules import SourceFacts, SourceFailed, Subject, cycle, day, percent, text


def read(pages: Pages, subject: Subject, config: SourceConfig) -> SourceFacts | None:
    table = csv.DictReader(io.StringIO(pages["bonds"]))
    if config.field("isin") not in (table.fieldnames or ()):
        raise SourceFailed("layout_changed", config.field("isin"))
    row = next((one for one in table if cell(one, config, "isin") == subject.isin), None)
    if row is None:
        return None
    rate = percent(cell(row, config, "rate"))
    pays = "atMaturity" if rate == 0 else cycle(cell(row, config, "frequency"))
    pays_on = day(cell(row, config, "next_payment"))
    status = text(cell(row, config, "status")) or ""
    return SourceFacts(
        source=config.code,
        isin=subject.isin,
        bond_name=text(cell(row, config, "bond_name")),
        exchange=config.field("exchange"),
        issuer_type=config.table("kinds").get(cell(row, config, "kind")),
        coupon_percent=rate,
        payout_cycle=pays,
        credit_day=pays_on.day if pays_on and pays not in (None, "atMaturity") else None,
        interest_on=(pays_on,) if pays_on else (),
        start_on=day(cell(row, config, "start_on")),
        maturity_on=day(cell(row, config, "maturity_on")),
        listing_status=choose(config.table("listing"), status) or "unknown",
    )
