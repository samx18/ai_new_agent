"""RSS/Atom feed fetching tool with caching support."""

import asyncio
import json
from datetime import datetime, timedelta
from typing import Any

import feedparser
import httpx
from strands import tool

from ..config import NewsSource, Settings, SourceType
from ..utils.article import Article
from ..utils.cache import HTTPCache
from ..utils.rate_limiter import RateLimiter, exponential_backoff


# Global instances
_cache = HTTPCache(cache_dir=".cache/feeds", ttl_seconds=Settings.CACHE_TTL)
_rate_limiter = RateLimiter(requests_per_second=2.0)


def _strip_html(text: str) -> str:
    """Remove HTML tags from text."""
    import re
    # Remove HTML tags
    clean = re.sub(r'<[^>]+>', '', text)
    # Normalize whitespace
    clean = re.sub(r'\s+', ' ', clean)
    return clean.strip()


def _parse_date(entry: dict) -> datetime | None:
    """Parse date from feed entry."""
    for date_field in ["published_parsed", "updated_parsed", "created_parsed"]:
        if date_field in entry and entry[date_field]:
            try:
                from time import mktime
                return datetime.fromtimestamp(mktime(entry[date_field]))
            except (TypeError, ValueError, OverflowError):
                continue
    return None


def _is_within_lookback(date: datetime | None, lookback_days: int) -> bool:
    """Check if date is within lookback period."""
    if date is None:
        return True  # Include articles with unknown dates
    cutoff = datetime.now() - timedelta(days=lookback_days)
    return date >= cutoff


@exponential_backoff(
    max_retries=Settings.MAX_RETRIES,
    base_delay=Settings.BASE_DELAY,
    exceptions=(httpx.HTTPError, httpx.TimeoutException),
)
async def _fetch_feed(
    client: httpx.AsyncClient,
    source: NewsSource,
) -> list[Article]:
    """
    Fetch and parse a single RSS/Atom feed.

    Args:
        client: HTTP client
        source: News source configuration

    Returns:
        List of Article objects from the feed
    """
    articles = []

    # Check cache first
    cached = _cache.get(source.url)
    if cached:
        feed = feedparser.parse(cached.content)
    else:
        # Rate limit and fetch
        async with _rate_limiter:
            headers = _cache.get_conditional_headers(source.url)
            response = await client.get(
                source.url,
                headers=headers,
                timeout=Settings.REQUEST_TIMEOUT,
                follow_redirects=True,
            )

            # Handle 304 Not Modified
            if response.status_code == 304 and cached:
                feed = feedparser.parse(cached.content)
            else:
                response.raise_for_status()
                content = response.text

                # Cache the response
                etag = response.headers.get("ETag")
                last_modified = response.headers.get("Last-Modified")
                _cache.set(source.url, content, etag, last_modified)

                feed = feedparser.parse(content)

    # Parse entries
    for entry in feed.entries[: Settings.MAX_ARTICLES_PER_SOURCE]:
        pub_date = _parse_date(entry)

        # Skip articles outside lookback period
        if not _is_within_lookback(pub_date, Settings.LOOKBACK_DAYS):
            continue

        # Extract article data
        title = entry.get("title", "").strip()
        link = entry.get("link", "").strip()
        summary = entry.get("summary", entry.get("description", "")).strip()
        author = entry.get("author", "")

        if title and link:
            # Clean and truncate summary
            clean_summary = None
            if summary:
                clean_summary = _strip_html(summary)[:500]  # Longer summaries for better context

            article = Article(
                title=_strip_html(title),
                url=link,
                source_name=source.name,
                category=source.category.value,
                published_date=pub_date,
                summary=clean_summary,
                author=author if author else None,
            )
            articles.append(article)

    return articles


@tool
async def fetch_rss_feeds(sources_json: str) -> str:
    """
    Fetch articles from RSS and Atom feeds.

    This tool fetches news articles from configured RSS/Atom feed sources,
    parsing the entries and returning them as a JSON array of articles.
    Includes HTTP caching with ETag/If-Modified-Since support and
    rate limiting to avoid overloading servers.

    Args:
        sources_json: JSON string containing list of source configurations.
            Each source should have: name, url, category, source_type.
            Only sources with source_type "rss" or "atom" will be processed.

    Returns:
        JSON string containing array of fetched articles with fields:
        title, url, source_name, category, published_date, summary, author,
        canonical_id, content_hash.
    """
    # Parse sources
    sources_data = json.loads(sources_json)
    sources = []
    for src in sources_data:
        source_type = SourceType(src["source_type"])
        if source_type in (SourceType.RSS, SourceType.ATOM):
            from ..config import SourceCategory
            sources.append(NewsSource(
                name=src["name"],
                url=src["url"],
                category=SourceCategory(src["category"]),
                source_type=source_type,
            ))

    if not sources:
        return json.dumps([])

    # Fetch all feeds concurrently
    all_articles = []
    async with httpx.AsyncClient() as client:
        tasks = [_fetch_feed(client, source) for source in sources]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        for source, result in zip(sources, results):
            if isinstance(result, Exception):
                # Log error but continue with other sources
                print(f"Error fetching {source.name}: {result}")
            else:
                all_articles.extend(result)

    # Convert to JSON (no indent to reduce token usage)
    return json.dumps([article.to_dict() for article in all_articles])
