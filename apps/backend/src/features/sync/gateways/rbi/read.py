from backend.src.features.sync.gateways.config import SourceConfig
from backend.src.features.sync.gateways.engine import Pages
from backend.src.features.sync.gateways.feeds import news
from backend.src.features.sync.rules import SourceFacts, Subject


def read(pages: Pages, subject: Subject, config: SourceConfig) -> SourceFacts | None:
    start = config.field("link_start")
    items = news(pages["press"], subject, start) + news(pages["notifications"], subject, start)
    return SourceFacts(source=config.code, news=tuple(items))
