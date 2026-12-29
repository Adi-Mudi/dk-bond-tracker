from backend.src.features.sync.gateways.config import SourceConfig
from backend.src.features.sync.gateways.engine import Pages, cell
from backend.src.features.sync.gateways.rating_rows import Said, rating_row, split_ended
from backend.src.features.sync.gateways.tables import named_rows
from backend.src.features.sync.rules import SourceFacts, SourceFailed, Subject
from backend.src.shared.texts import text


def read(pages: Pages, subject: Subject, config: SourceConfig) -> SourceFacts | None:
    rows = list(named_rows(pages["page"], config.table("columns")))
    if not rows:
        raise SourceFailed("layout_changed", "columns")
    order = config.table("bond_words")
    found = []
    for row in rows:
        rank = next((place for word, place in order.items() if word in row["name"].lower()), None)
        rating = rating_row(Said(row["rating"], config.field("agency")))
        if rank and rating and "unrated" not in row["name"].lower():
            found.append((rank, rating))
    if not found:
        return None
    ratings, ended_ratings = split_ended(dict.fromkeys(row for _, row in sorted(found, key=lambda one: one[0])))
    return SourceFacts(
        source=config.code,
        company=text(cell(pages["company"], config, "company")),
        ratings=ratings,
        ended_ratings=ended_ratings,
    )
