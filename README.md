# AI News Research Agent

A daily AI briefing agent that aggregates news from RSS feeds and websites, deduplicates content, and generates a formatted markdown report.

## Features

- Fetches articles from RSS/Atom feeds and HTML web pages
- HTTP caching with ETag/If-Modified-Since support
- Rate limiting with exponential backoff
- Two-level deduplication (URL + content hash)
- Categorized reports with executive summaries
- Built with [Strands Agents SDK](https://strandsagents.com/)

## Installation

```bash
# Install with uv
uv sync
```

## Usage

```bash
# Run the agent
uv run python -m ai_news_agent.main
```

Or using the installed script:

```bash
uv run ai-news-agent
```

## Configuration

Edit `src/ai_news_agent/config.py` to:
- Add or modify news sources
- Adjust cache TTL and lookback period
- Configure rate limiting settings

## Requirements

- Python 3.10+
- AWS credentials configured for Amazon Bedrock access

## Output

The agent generates daily briefings in the `output/` directory:
- `AI_Daily_Briefing_YYYY-MM-DD.md`
