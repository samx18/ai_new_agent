"""Tool for reading prior briefing reports to check for duplicates."""

import json
import re
from datetime import datetime, timedelta
from pathlib import Path
from strands import tool

from ..config import Settings


@tool
def read_prior_report(output_dir: str | None = None) -> str:
    """
    Read the most recent prior briefing report to check for duplicate articles.

    This tool finds and reads the most recent AI Daily Briefing report
    (excluding today's date) to help avoid including duplicate stories.

    Args:
        output_dir: Optional output directory path. Defaults to Settings.OUTPUT_DIR.

    Returns:
        JSON string with:
        - found: Boolean indicating if a prior report was found
        - date: Date of the prior report (if found)
        - article_urls: List of article URLs from the prior report
        - article_titles: List of article titles from the prior report
        - content: Full content of the prior report (truncated if very long)
    """
    output_directory = Path(output_dir or Settings.OUTPUT_DIR)

    if not output_directory.exists():
        return json.dumps({
            "found": False,
            "message": "No output directory found"
        })

    # Find all briefing files
    briefing_files = list(output_directory.glob("AI_Daily_Briefing_*.md"))

    if not briefing_files:
        return json.dumps({
            "found": False,
            "message": "No prior briefing reports found"
        })

    # Sort by date (newest first) and exclude today
    today = datetime.now().strftime("%Y-%m-%d")
    prior_reports = []

    for f in briefing_files:
        # Extract date from filename
        match = re.search(r'AI_Daily_Briefing_(\d{4}-\d{2}-\d{2})\.md', f.name)
        if match:
            file_date = match.group(1)
            if file_date != today:
                prior_reports.append((file_date, f))

    if not prior_reports:
        return json.dumps({
            "found": False,
            "message": "No prior reports found (only today's report exists)"
        })

    # Get the most recent prior report
    prior_reports.sort(key=lambda x: x[0], reverse=True)
    report_date, report_path = prior_reports[0]

    # Read the report
    content = report_path.read_text(encoding='utf-8')

    # Extract article URLs using markdown link pattern
    url_pattern = r'\[([^\]]+)\]\((https?://[^\)]+)\)'
    matches = re.findall(url_pattern, content)

    article_titles = [m[0] for m in matches]
    article_urls = [m[1] for m in matches]

    # Truncate content if too long
    max_content_length = 10000
    if len(content) > max_content_length:
        content = content[:max_content_length] + "\n\n[... truncated ...]"

    return json.dumps({
        "found": True,
        "date": report_date,
        "article_count": len(article_urls),
        "article_urls": article_urls,
        "article_titles": article_titles,
        "content": content,
    })
