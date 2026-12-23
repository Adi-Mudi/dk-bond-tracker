from backend.src.features.sync.gateways.config import SourceConfig
from backend.src.features.sync.gateways.engine import Pages, cell
from backend.src.features.sync.rules import Rating, SourceFacts, Subject, day, grade, outlook, text


def read(pages: Pages, subject: Subject, config: SourceConfig) -> SourceFacts | None:
    ratings = []
    for row in pages["companies"]:
        written = str(cell(row, config, "rating"))
        letters = grade(written)
        if letters:
            rated_on = day(str(cell(row, config, "rated_on"))[:10])
            ratings.append(Rating(letters, config.field("agency"), outlook(written), rated_on))
    return SourceFacts(
        source=config.code, company=text(cell(pages["companies"][0], config, "company")), ratings=tuple(ratings)
    )
