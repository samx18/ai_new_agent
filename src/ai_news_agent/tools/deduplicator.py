"""Article deduplication tool."""

import json
from strands import tool

from ..utils.article import Article


@tool
def deduplicate_articles(articles_json: str) -> str:
    """
    Deduplicate articles using URL canonical ID and content hash.

    This tool performs two-level deduplication:
    1. URL-based: Removes articles with the same canonical URL (after normalization)
    2. Content-based: Removes cross-posts with identical title+summary combinations

    When duplicates are found, the article with the most recent published date
    is kept. If dates are not available, the first occurrence is kept.

    Args:
        articles_json: JSON string containing array of articles to deduplicate.
            Each article should have: title, url, source_name, category,
            published_date, summary, canonical_id, content_hash.

    Returns:
        JSON string containing array of deduplicated articles with same fields,
        plus a 'stats' object with deduplication statistics:
        - total_input: Number of articles before deduplication
        - total_output: Number of unique articles
        - url_duplicates: Number removed due to same URL
        - content_duplicates: Number removed due to same content
    """
    articles_data = json.loads(articles_json)
    articles = [Article.from_dict(a) for a in articles_data]

    if not articles:
        return json.dumps({
            "articles": [],
            "stats": {
                "total_input": 0,
                "total_output": 0,
                "url_duplicates": 0,
                "content_duplicates": 0,
            }
        })

    # Track statistics
    url_duplicates = 0
    content_duplicates = 0

    # First pass: URL-based deduplication
    url_seen: dict[str, Article] = {}
    for article in articles:
        if article.canonical_id in url_seen:
            existing = url_seen[article.canonical_id]
            # Keep the one with more recent date
            if article.published_date and existing.published_date:
                if article.published_date > existing.published_date:
                    url_seen[article.canonical_id] = article
            url_duplicates += 1
        else:
            url_seen[article.canonical_id] = article

    # Second pass: Content-based deduplication
    content_seen: dict[str, Article] = {}
    unique_articles: list[Article] = []

    for article in url_seen.values():
        if article.content_hash in content_seen:
            existing = content_seen[article.content_hash]
            # Keep the one with more recent date
            if article.published_date and existing.published_date:
                if article.published_date > existing.published_date:
                    # Replace in unique_articles
                    unique_articles = [
                        a if a.canonical_id != existing.canonical_id else article
                        for a in unique_articles
                    ]
                    content_seen[article.content_hash] = article
            content_duplicates += 1
        else:
            content_seen[article.content_hash] = article
            unique_articles.append(article)

    # Sort by published date (most recent first)
    unique_articles.sort(
        key=lambda a: a.published_date or datetime.min,
        reverse=True,
    )

    return json.dumps({
        "articles": [a.to_dict() for a in unique_articles],
        "stats": {
            "total_input": len(articles),
            "total_output": len(unique_articles),
            "url_duplicates": url_duplicates,
            "content_duplicates": content_duplicates,
        }
    }, indent=2)


# Import datetime for sorting
from datetime import datetime
