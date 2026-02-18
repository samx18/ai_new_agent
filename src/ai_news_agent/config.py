"""Configuration module for AI News Agent."""

from dataclasses import dataclass
from enum import Enum
from typing import Optional


class SourceCategory(Enum):
    """Categories for news sources."""
    FOUNDATION_MODELS = "Foundation Models & Agentic AI"
    AI_HARDWARE = "AI Hardware"
    GENERAL_NEWS = "General AI News"


class SourceType(Enum):
    """Type of news source."""
    RSS = "rss"
    ATOM = "atom"
    HTML_SCRAPE = "html_scrape"


@dataclass
class NewsSource:
    """Configuration for a news source."""
    name: str
    url: str
    category: SourceCategory
    source_type: SourceType
    selector: Optional[str] = None  # CSS selector for HTML scraping


# News sources configuration
NEWS_SOURCES: list[NewsSource] = [
    # Foundation Models & Agentic AI
    NewsSource(
        name="OpenAI Blog",
        url="https://openai.com/blog/rss.xml",
        category=SourceCategory.FOUNDATION_MODELS,
        source_type=SourceType.RSS,
    ),
    NewsSource(
        name="Mistral AI Blog",
        url="https://mistral.ai/feed.xml",
        category=SourceCategory.FOUNDATION_MODELS,
        source_type=SourceType.ATOM,
    ),
    NewsSource(
        name="Google AI Blog",
        url="https://blog.google/technology/ai/rss/",
        category=SourceCategory.FOUNDATION_MODELS,
        source_type=SourceType.RSS,
    ),
    NewsSource(
        name="Hugging Face Blog",
        url="https://huggingface.co/blog/feed.xml",
        category=SourceCategory.FOUNDATION_MODELS,
        source_type=SourceType.ATOM,
    ),
    NewsSource(
        name="LangChain Blog",
        url="https://blog.langchain.dev/rss/",
        category=SourceCategory.FOUNDATION_MODELS,
        source_type=SourceType.RSS,
    ),

    # AI Hardware
    NewsSource(
        name="NVIDIA Blog",
        url="https://blogs.nvidia.com/feed/",
        category=SourceCategory.AI_HARDWARE,
        source_type=SourceType.RSS,
    ),
    NewsSource(
        name="AMD AI Blog",
        url="https://community.amd.com/t5/ai/bg-p/amd-ai/label-name/blog",
        category=SourceCategory.AI_HARDWARE,
        source_type=SourceType.HTML_SCRAPE,
        selector="article.lia-blog-article",
    ),
    NewsSource(
        name="Intel AI",
        url="https://www.intel.com/content/www/us/en/artificial-intelligence/blog.html",
        category=SourceCategory.AI_HARDWARE,
        source_type=SourceType.HTML_SCRAPE,
        selector="div.blog-item",
    ),

    # General AI News
    NewsSource(
        name="MIT Technology Review AI",
        url="https://www.technologyreview.com/topic/artificial-intelligence/feed",
        category=SourceCategory.GENERAL_NEWS,
        source_type=SourceType.RSS,
    ),
    NewsSource(
        name="Wired AI",
        url="https://www.wired.com/feed/tag/ai/latest/rss",
        category=SourceCategory.GENERAL_NEWS,
        source_type=SourceType.RSS,
    ),
    NewsSource(
        name="The Verge AI",
        url="https://www.theverge.com/rss/ai-artificial-intelligence/index.xml",
        category=SourceCategory.GENERAL_NEWS,
        source_type=SourceType.RSS,
    ),
    NewsSource(
        name="Ars Technica AI",
        url="https://feeds.arstechnica.com/arstechnica/technology-lab",
        category=SourceCategory.GENERAL_NEWS,
        source_type=SourceType.RSS,
    ),
]


# Settings
class Settings:
    """Agent settings."""
    CACHE_TTL: int = 3600  # Cache TTL in seconds (1 hour)
    LOOKBACK_DAYS: int = 7  # How far back to look for articles
    MAX_ARTICLES_PER_SOURCE: int = 3  # Max articles to fetch per source
    REQUEST_TIMEOUT: int = 30  # HTTP request timeout in seconds
    MAX_RETRIES: int = 3  # Max retries for failed requests
    BASE_DELAY: float = 1.0  # Base delay for exponential backoff
    OUTPUT_DIR: str = "output"  # Directory for generated reports
