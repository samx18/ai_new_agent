"""Configuration module for AI News Agent."""

import re
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Optional


class SourceCategory(Enum):
    """Categories for news sources (reference only - agent determines actual placement)."""
    FOUNDATION_MODELS = "Foundation Models & Agentic AI"
    AI_INFRASTRUCTURE = "AI Infrastructure"
    AI_BUSINESS = "AI Business & Economy"
    AI_DISCUSSIONS = "Top AI Discussions"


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
    reference_category: str  # Reference category from config, agent decides actual placement
    source_type: SourceType
    selector: Optional[str] = None  # CSS selector for HTML scraping


def _detect_source_type(url: str) -> SourceType:
    """Detect the source type based on URL patterns."""
    url_lower = url.lower()
    if any(ext in url_lower for ext in ['.xml', '.rss', '/rss', '/feed', '/atom', 'rss/', 'feed/']):
        if 'atom' in url_lower:
            return SourceType.ATOM
        return SourceType.RSS
    # Default to HTML scrape for non-feed URLs
    return SourceType.HTML_SCRAPE


def _parse_sources_markdown(file_path: Path) -> list[NewsSource]:
    """Parse the sources.md file to extract news sources."""
    sources = []

    if not file_path.exists():
        return sources

    content = file_path.read_text(encoding='utf-8')

    current_category = "General"

    for line in content.split('\n'):
        line = line.strip()

        # Detect category headers (## Category Name)
        if line.startswith('## ') and not line.startswith('## Format'):
            current_category = line[3:].strip()
            continue

        # Skip empty lines, comments, and non-source lines
        if not line or line.startswith('#') or line.startswith('---'):
            continue

        # Parse source lines: "- Name: URL" or "- URL" or just "URL"
        url_match = re.search(r'https?://[^\s\)]+', line)
        if url_match:
            url = url_match.group(0).rstrip('/')

            # Extract name if present (before the URL)
            name_match = re.match(r'^-?\s*([^:]+):\s*https?://', line)
            if name_match:
                name = name_match.group(1).strip()
            else:
                # Generate name from URL
                name = url.split('//')[1].split('/')[0].replace('www.', '').split('.')[0].title()

            source_type = _detect_source_type(url)

            sources.append(NewsSource(
                name=name,
                url=url,
                reference_category=current_category,
                source_type=source_type,
            ))

    return sources


def load_sources() -> list[NewsSource]:
    """Load news sources from the sources.md configuration file."""
    # Look for sources.md in project root (ai_news_agent/)
    # __file__ is src/ai_news_agent/config.py, so go up 3 levels
    project_root = Path(__file__).parent.parent.parent
    sources_file = project_root / "sources.md"

    return _parse_sources_markdown(sources_file)


# Load sources on module import
NEWS_SOURCES: list[NewsSource] = load_sources()


# Settings
class Settings:
    """Agent settings."""
    CACHE_TTL: int = 3600  # Cache TTL in seconds (1 hour)
    LOOKBACK_HOURS: int = 24  # How far back to look for articles (24 hours)
    MAX_ARTICLES_PER_SECTION: int = 10  # Max articles per report section
    MAX_ARTICLES_PER_SOURCE: int = 3  # Max articles to fetch per source (reduced to manage token usage)
    REQUEST_TIMEOUT: int = 30  # HTTP request timeout in seconds
    MAX_RETRIES: int = 3  # Max retries for failed requests
    BASE_DELAY: float = 1.0  # Base delay for exponential backoff
    OUTPUT_DIR: str = "output"  # Directory for generated reports
