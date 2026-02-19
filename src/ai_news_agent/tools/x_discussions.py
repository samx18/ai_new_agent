"""Tool for fetching top AI discussions from X using Grok API."""

import json
import os
from datetime import datetime, timedelta
from pathlib import Path
from strands import tool

try:
    from openai import OpenAI
except ImportError:
    OpenAI = None


def _load_api_key() -> str | None:
    """Load XAI API key from secrets file or environment."""
    # Check environment first
    api_key = os.environ.get("XAI_API_KEY")
    if api_key and api_key != "your_xai_api_key_here":
        return api_key

    # Check secrets file
    project_root = Path(__file__).parent.parent.parent.parent
    secrets_file = project_root / "secrets.env"

    if secrets_file.exists():
        content = secrets_file.read_text()
        for line in content.split("\n"):
            line = line.strip()
            if line.startswith("XAI_API_KEY=") and not line.endswith("your_xai_api_key_here"):
                return line.split("=", 1)[1].strip()

    return None


@tool
def fetch_x_discussions(
    query: str = "What were the top AI related discussions and posts today, prioritize trusted handles and engagements",
) -> str:
    """
    Fetch top AI discussions from X (Twitter) using Grok API with X Search.

    Sends the query to Grok which searches X and returns a curated summary
    of the top AI discussions.

    Args:
        query: The prompt for Grok. Defaults to AI discussions prompt.

    Returns:
        JSON string with:
        - success: Boolean indicating if fetch was successful
        - content: Grok's response summarizing top X discussions
        - error: Error message if fetch failed
    """
    api_key = _load_api_key()
    if not api_key:
        return json.dumps({
            "success": False,
            "error": "XAI_API_KEY not found. Add it to secrets.env or set as environment variable.",
            "content": "",
        })

    try:
        import httpx

        today = datetime.now().strftime("%Y-%m-%d")

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

        payload = {
            "model": "grok-4",
            "tools": [{"type": "x_search"}],
            "input": [
                {"role": "user", "content": query}
            ],
            "temperature": 0.3,
        }

        with httpx.Client(timeout=180.0) as http_client:
            response = http_client.post(
                "https://api.x.ai/v1/responses",
                headers=headers,
                json=payload,
            )
            response.raise_for_status()
            result = response.json()

        # Extract response content
        content = ""
        if "output" in result:
            for item in result.get("output", []):
                if "content" in item:
                    for content_item in item.get("content", []):
                        if content_item.get("type") == "output_text":
                            content += content_item.get("text", "")

        return json.dumps({
            "success": True,
            "content": content,
            "source": "X via Grok API",
            "date": today,
        })

    except Exception as e:
        return json.dumps({
            "success": False,
            "error": str(e),
            "content": "",
        })


@tool
def append_x_discussions_to_report(
    discussions_json: str,
    report_path: str | None = None,
) -> str:
    """
    Append X discussions to an existing briefing report.

    Args:
        discussions_json: JSON string from fetch_x_discussions
        report_path: Path to the report file. Defaults to today's report.

    Returns:
        JSON string with success status and updated file path.
    """
    from ..config import Settings

    # Parse response
    data = json.loads(discussions_json)

    if not data.get("success") or not data.get("content"):
        return json.dumps({
            "success": False,
            "error": data.get("error", "No content to append"),
        })

    # Find report path
    if report_path:
        file_path = Path(report_path)
    else:
        output_dir = Path(Settings.OUTPUT_DIR)
        today = datetime.now().strftime("%Y-%m-%d")
        file_path = output_dir / f"AI_Daily_Briefing_{today}.md"

    if not file_path.exists():
        return json.dumps({
            "success": False,
            "error": f"Report not found: {file_path}",
        })

    # Read existing report
    report_content = file_path.read_text(encoding="utf-8")

    # Generate X discussions section with Grok's response
    grok_content = data["content"]
    section_lines = [
        "",
        "## Top AI Discussions on X",
        "",
        f"*Sourced from X via Grok API on {data.get('date', 'today')}*",
        "",
        grok_content,
        "",
        "---",
        "",
    ]

    # Insert before Statistics section
    stats_marker = "## Statistics"
    if stats_marker in report_content:
        parts = report_content.split(stats_marker)
        new_content = parts[0] + "\n".join(section_lines) + stats_marker + parts[1]
    else:
        # Append to end if no Statistics section
        new_content = report_content + "\n".join(section_lines)

    # Write updated report
    file_path.write_text(new_content, encoding="utf-8")

    return json.dumps({
        "success": True,
        "file_path": str(file_path),
    })
