from backend.src.features.sync.gateways.config import SourceConfig
from backend.src.features.sync.gateways.engine import Pages
from backend.src.features.sync.gateways.feeds import news
from backend.src.features.sync.rules import SourceFacts, Subject


def read(pages: Pages, subject: Subject, config: SourceConfig) -> SourceFacts | None:
    return SourceFacts(source=config.code, news=tuple(news(pages["news"], subject, config.field("link_start"))))
