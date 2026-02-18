"""Markdown report generation tool."""

import json
import os
from datetime import datetime
from pathlib import Path
from strands import tool

from ..config import Settings, SourceCategory


def _format_date(date_str: str | None) -> str:
    """Format a date string for display."""
    if not date_str:
        return "Unknown date"
    try:
        dt = datetime.fromisoformat(date_str)
        return dt.strftime("%B %d, %Y")
    except (ValueError, TypeError):
        return date_str


def _generate_article_markdown(article: dict) -> str:
    """Generate markdown for a single article."""
    title = article["title"]
    url = article["url"]
    source = article["source_name"]
    date = _format_date(article.get("published_date"))
    summary = article.get("summary", "")
    author = article.get("author", "")
    takeaways = article.get("takeaways", [])

    lines = [
        f"#### [{title}]({url})",
        "",
        f"**Source:** {source} | **Date:** {date}" + (f" | **Author:** {author}" if author else ""),
        "",
    ]

    if summary:
        # Show full summary for better context
        lines.append(f"> {summary}")
        lines.append("")

    # Add key takeaways as bullet points
    if takeaways:
        lines.append("**Key Takeaways:**")
        for takeaway in takeaways:
            lines.append(f"- {takeaway}")
        lines.append("")

    lines.append("")  # Extra spacing between articles
    return "\n".join(lines)


def _categorize_articles(articles: list[dict]) -> dict[str, list[dict]]:
    """Group articles by category."""
    categorized: dict[str, list[dict]] = {
        SourceCategory.FOUNDATION_MODELS.value: [],
        SourceCategory.AI_HARDWARE.value: [],
        SourceCategory.GENERAL_NEWS.value: [],
    }

    for article in articles:
        category = article.get("category", SourceCategory.GENERAL_NEWS.value)
        if category in categorized:
            categorized[category].append(article)
        else:
            categorized[SourceCategory.GENERAL_NEWS.value].append(article)

    return categorized


@tool
def write_briefing_report(
    articles_json: str,
    summaries_json: str,
    output_dir: str | None = None,
) -> str:
    """
    Generate a formatted markdown briefing report.

    Creates an AI Daily Briefing markdown file organized by category,
    with executive summaries and individual article listings.

    Args:
        articles_json: JSON string containing array of deduplicated articles.
            Each article should have: title, url, source_name, category,
            published_date, summary.
        summaries_json: JSON string containing executive summaries per category.
            Should be a dict with category names as keys and summary strings as values.
            Example: {"Foundation Models & Agentic AI": "This week saw...", ...}
        output_dir: Optional output directory path. Defaults to Settings.OUTPUT_DIR.

    Returns:
        JSON string with:
        - file_path: Path to the generated markdown file
        - stats: Object with article counts per category
    """
    articles_data = json.loads(articles_json)
    summaries = json.loads(summaries_json)

    # Categorize articles
    categorized = _categorize_articles(articles_data)

    # Generate report
    today = datetime.now().strftime("%Y-%m-%d")
    report_lines = [
        f"# AI Daily Briefing - {today}",
        "",
        f"*Generated on {datetime.now().strftime('%B %d, %Y at %H:%M')}*",
        "",
        "---",
        "",
    ]

    # Category order for the report
    category_order = [
        SourceCategory.FOUNDATION_MODELS.value,
        SourceCategory.AI_HARDWARE.value,
        SourceCategory.GENERAL_NEWS.value,
    ]

    stats = {}

    for category in category_order:
        articles = categorized[category]
        stats[category] = len(articles)

        report_lines.append(f"## {category}")
        report_lines.append("")

        # Add executive summary if provided
        if category in summaries and summaries[category]:
            report_lines.append("### Executive Summary")
            report_lines.append("")
            report_lines.append(summaries[category])
            report_lines.append("")

        # Add articles
        if articles:
            report_lines.append("### Articles")
            report_lines.append("")
            for article in articles:
                report_lines.append(_generate_article_markdown(article))
        else:
            report_lines.append("*No articles in this category for today.*")
            report_lines.append("")

        report_lines.append("---")
        report_lines.append("")

    # Footer
    report_lines.extend([
        "## Statistics",
        "",
        f"- **Total articles:** {len(articles_data)}",
        f"- **Foundation Models & Agentic AI:** {stats.get(SourceCategory.FOUNDATION_MODELS.value, 0)}",
        f"- **AI Hardware:** {stats.get(SourceCategory.AI_HARDWARE.value, 0)}",
        f"- **General AI News:** {stats.get(SourceCategory.GENERAL_NEWS.value, 0)}",
        "",
        "---",
        "",
        "*This briefing was generated by the AI News Research Agent.*",
    ])

    # Write to file
    output_directory = Path(output_dir or Settings.OUTPUT_DIR)
    output_directory.mkdir(parents=True, exist_ok=True)
    file_path = output_directory / f"AI_Daily_Briefing_{today}.md"

    with open(file_path, "w", encoding="utf-8") as f:
        f.write("\n".join(report_lines))

    return json.dumps({
        "file_path": str(file_path),
        "stats": stats,
    })
