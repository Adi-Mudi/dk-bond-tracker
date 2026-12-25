from backend.src.features.sync.gateways.config import SourceConfig
from backend.src.features.sync.gateways.engine import Pages, cell
from backend.src.features.sync.gateways.rating_rows import split_ended
from backend.src.features.sync.rules import Rating, SourceFacts, Subject, day, ended, grade, outlook, text


def read(pages: Pages, subject: Subject, config: SourceConfig) -> SourceFacts | None:
    found = []
    for row in pages["companies"]:
        written = str(cell(row, config, "rating"))
        letters = grade(written)
        if letters or ended(written):
            rated_on = day(str(cell(row, config, "rated_on"))[:10])
            rating = Rating(letters or "", config.field("agency"), outlook(written), rated_on)
            found.append((rating.agency, ended(written), rating))
    ratings, ended_ratings = split_ended(found)
    return SourceFacts(
        source=config.code,
        company=text(cell(pages["companies"][0], config, "company")),
        ratings=ratings,
        ended_ratings=ended_ratings,
    )
