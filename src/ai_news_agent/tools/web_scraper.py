"""HTML web scraping tool for non-RSS sources."""

import asyncio
import json
from datetime import datetime
from typing import Any

import httpx
from bs4 import BeautifulSoup
from strands import tool

from ..config import NewsSource, Settings, SourceType
from ..utils.article import Article
from ..utils.cache import HTTPCache
from ..utils.rate_limiter import RateLimiter, exponential_backoff


# Global instances
_cache = HTTPCache(cache_dir=".cache/scrape", ttl_seconds=Settings.CACHE_TTL)
_rate_limiter = RateLimiter(requests_per_second=1.0)  # Slower for scraping


def _extract_article_from_element(
    element: BeautifulSoup,
    source: NewsSource,
    base_url: str,
) -> Article | None:
    """
    Extract article data from an HTML element.

    Args:
        element: BeautifulSoup element containing article data
        source: News source configuration
        base_url: Base URL for resolving relative links

    Returns:
        Article object if extraction successful, None otherwise
    """
    # Try common patterns for title extraction
    title_element = (
        element.find("h2") or
        element.find("h3") or
        element.find("h1") or
        element.find(class_=lambda x: x and "title" in str(x).lower()) or
        element.find("a")
    )

    if not title_element:
        return None

    title = title_element.get_text(strip=True)
    if not title:
        return None

    # Extract URL
    link_element = title_element if title_element.name == "a" else title_element.find("a")
    if link_element and link_element.get("href"):
        url = link_element["href"]
        # Handle relative URLs
        if url.startswith("/"):
            from urllib.parse import urlparse
            parsed = urlparse(base_url)
            url = f"{parsed.scheme}://{parsed.netloc}{url}"
        elif not url.startswith("http"):
            url = f"{base_url.rstrip('/')}/{url}"
    else:
        return None

    # Extract summary/description
    summary_element = (
        element.find(class_=lambda x: x and any(
            term in str(x).lower() for term in ["summary", "excerpt", "description", "teaser"]
        )) or
        element.find("p")
    )
    summary = summary_element.get_text(strip=True) if summary_element else None

    # Extract date if available
    date_element = element.find("time") or element.find(
        class_=lambda x: x and "date" in str(x).lower()
    )
    published_date = None
    if date_element:
        datetime_attr = date_element.get("datetime")
        if datetime_attr:
            try:
                from dateutil import parser
                published_date = parser.parse(datetime_attr)
            except (ValueError, TypeError):
                pass

    return Article(
        title=title,
        url=url,
        source_name=source.name,
        category=source.reference_category,  # Agent will re-categorize based on content
        published_date=published_date,
        summary=summary[:500] if summary else None,
    )


@exponential_backoff(
    max_retries=Settings.MAX_RETRIES,
    base_delay=Settings.BASE_DELAY,
    exceptions=(httpx.HTTPError, httpx.TimeoutException),
)
async def _scrape_source(
    client: httpx.AsyncClient,
    source: NewsSource,
) -> list[Article]:
    """
    Scrape articles from a single HTML source.

    Args:
        client: HTTP client
        source: News source configuration

    Returns:
        List of Article objects from the source
    """
    articles = []

    # Check cache first
    cached = _cache.get(source.url)
    if cached:
        html_content = cached.content
    else:
        # Rate limit and fetch
        async with _rate_limiter:
            headers = {
                "User-Agent": "Mozilla/5.0 (compatible; AINewsBot/1.0)",
                **_cache.get_conditional_headers(source.url),
            }
            response = await client.get(
                source.url,
                headers=headers,
                timeout=Settings.REQUEST_TIMEOUT,
                follow_redirects=True,
            )

            if response.status_code == 304 and cached:
                html_content = cached.content
            else:
                response.raise_for_status()
                html_content = response.text

                # Cache the response
                etag = response.headers.get("ETag")
                last_modified = response.headers.get("Last-Modified")
                _cache.set(source.url, html_content, etag, last_modified)

    # Parse HTML
    soup = BeautifulSoup(html_content, "html.parser")

    # Find article elements using configured selector
    if source.selector:
        elements = soup.select(source.selector)
    else:
        # Fallback to common article patterns
        elements = (
            soup.find_all("article") or
            soup.find_all(class_=lambda x: x and "post" in str(x).lower()) or
            soup.find_all(class_=lambda x: x and "article" in str(x).lower())
        )

    # Extract articles from elements
    for element in elements[: Settings.MAX_ARTICLES_PER_SOURCE]:
        article = _extract_article_from_element(element, source, source.url)
        if article:
            articles.append(article)

    return articles


@tool
async def scrape_web_sources(sources_json: str) -> str:
    """
    Scrape articles from HTML web sources.

    This tool scrapes news articles from web pages that don't have RSS feeds,
    using BeautifulSoup for HTML parsing. Includes CSS selector support for
    targeting specific article elements, HTTP caching, and rate limiting.

    Args:
        sources_json: JSON string containing list of source configurations.
            Each source should have: name, url, category, source_type, selector.
            Only sources with source_type "html_scrape" will be processed.

    Returns:
        JSON string containing array of scraped articles with fields:
        title, url, source_name, category, published_date, summary,
        canonical_id, content_hash.
    """
    # Parse sources
    sources_data = json.loads(sources_json)
    sources = []
    for src in sources_data:
        source_type = SourceType(src["source_type"])
        if source_type == SourceType.HTML_SCRAPE:
            sources.append(NewsSource(
                name=src["name"],
                url=src["url"],
                reference_category=src.get("reference_category", "General"),
                source_type=source_type,
                selector=src.get("selector"),
            ))

    if not sources:
        return json.dumps([])

    # Scrape all sources concurrently
    all_articles = []
    async with httpx.AsyncClient() as client:
        tasks = [_scrape_source(client, source) for source in sources]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        for source, result in zip(sources, results):
            if isinstance(result, Exception):
                print(f"Error scraping {source.name}: {result}")
            else:
                all_articles.extend(result)

    # Convert to JSON
    return json.dumps([article.to_dict() for article in all_articles], indent=2)
