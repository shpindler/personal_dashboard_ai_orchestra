from typing import List, Dict, Any
from dataclasses import dataclass

@dataclass
class NewsSource:
    name: str
    url: str
    category: str
    language: str = "ru"
    enabled: bool = True

# Список RSS-источников
NEWS_SOURCES: List[NewsSource] = [
    NewsSource(
        name="Habr",
        url="https://habr.com/ru/rss/all/all/?fl=ru",
        category="tech",
        language="ru"
    ),
    NewsSource(
        name="Habr (IT)",
        url="https://habr.com/ru/rss/feed/all/",
        category="tech",
        language="ru"
    ),
    NewsSource(
        name="VC.ru",
        url="https://vc.ru/feed",
        category="business",
        language="ru"
    ),
    NewsSource(
        name="CyberLeninka",
        url="https://cyberleninka.ru/api/v1/search?q=AI",
        category="science",
        language="ru"
    ),
    NewsSource(
        name="BBC News",
        url="http://feeds.bbci.co.uk/news/rss.xml",
        category="world",
        language="en"
    ),
    NewsSource(
        name="TechCrunch",
        url="https://techcrunch.com/feed/",
        category="tech",
        language="en"
    ),
    NewsSource(
        name="The Verge",
        url="https://www.theverge.com/rss/index.xml",
        category="tech",
        language="en"
    ),
    NewsSource(
        name="Reuters",
        url="https://www.reuters.com/arc/outboundfeeds/rss/?outputType=xml",
        category="world",
        language="en"
    ),
]

# Настройки для извлечения контента
CONTENT_EXTRACTION_CONFIG = {
    "fetch_images": True,
    "fetch_videos": False,
    "language": "ru",
    "memoize_articles": True,
    "remove_bad_links": True,
    "min_text_length": 100,
    "max_text_length": 10000,
}

# Категории для фильтрации
INTERESTING_CATEGORIES = ["tech", "business", "science", "world", "ai"]