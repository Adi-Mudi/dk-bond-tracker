from backend.src.features.sync.gateways.config import SourceConfig
from backend.src.features.sync.gateways.engine import Pages, cell
from backend.src.features.sync.gateways.rating_rows import Said, rating_row, split_ended
from backend.src.features.sync.rules import SourceFacts, Subject, day
from backend.src.shared.texts import text


def read(pages: Pages, subject: Subject, config: SourceConfig) -> SourceFacts | None:
    ratings, ended_ratings = split_ended(
        rating_row(
            Said(cell(row, config, "rating"), config.field("agency"), on=day(str(cell(row, config, "rated_on"))[:10]))
        )
        for row in pages["companies"]
    )
    return SourceFacts(
        source=config.code,
        company=text(cell(pages["companies"][0], config, "company")),
        ratings=ratings,
        ended_ratings=ended_ratings,
    )
