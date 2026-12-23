from backend.src.features.sync.gateways.config import SourceConfig
from backend.src.features.sync.gateways.engine import Pages, cell
from backend.src.features.sync.gateways.tables import named_rows
from backend.src.features.sync.rules import Rating, SourceFacts, SourceFailed, Subject, grade, outlook, text


def read(pages: Pages, subject: Subject, config: SourceConfig) -> SourceFacts | None:
    rows = list(named_rows(pages["page"], config.table("columns")))
    if not rows:
        raise SourceFailed("layout_changed", "columns")
    order = config.table("bond_words")
    found = []
    for row in rows:
        rank = next((place for word, place in order.items() if word in row["name"].lower()), None)
        letters = grade(row["rating"])
        if rank and letters and "unrated" not in row["name"].lower():
            found.append((rank, letters, outlook(row["rating"])))
    if not found:
        return None
    ratings = [
        Rating(letters, config.field("agency"), view) for _, letters, view in sorted(found, key=lambda one: one[0])
    ]
    return SourceFacts(
        source=config.code,
        company=text(cell(pages["company"], config, "company")),
        ratings=tuple(dict.fromkeys(ratings)),
    )
