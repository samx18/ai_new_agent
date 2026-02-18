"""AI News Research Agent definition."""

import json
from strands import Agent
from strands.models import BedrockModel
from botocore.config import Config as BotocoreConfig

from .config import NEWS_SOURCES, SourceType
from .tools import (
    fetch_rss_feeds,
    scrape_web_sources,
    deduplicate_articles,
    write_briefing_report,
)


SYSTEM_PROMPT = """You are an AI News Research Agent that creates comprehensive daily briefings about artificial intelligence developments.

Your workflow:
1. FETCH: Use fetch_rss_feeds to retrieve articles from RSS/Atom sources
2. SCRAPE: Use scrape_web_sources to get articles from HTML sources
3. DEDUPLICATE: Use deduplicate_articles to remove duplicate entries
4. ENRICH: Add "takeaways" array to each article with 2-3 key bullet points
5. SUMMARIZE: Write detailed executive summaries for each category
6. REPORT: Use write_briefing_report to generate the final markdown briefing

Categories to organize:
- Foundation Models & Agentic AI: News about LLMs, AI agents, model releases, training advances
- AI Hardware: GPU announcements, chip developments, hardware optimizations
- General AI News: Industry news, policy, applications, research papers

When generating executive summaries:
- Write 4-6 sentences per category providing a comprehensive overview
- Start with the most significant headline development
- Include specific details: model names, performance metrics, company names
- Highlight trends connecting multiple articles
- Mention any notable partnerships, releases, or breakthroughs
- End with implications for AI practitioners or the industry

Example executive summary:
"This week marked a significant milestone for frontier AI capabilities, with OpenAI's GPT-5.2 achieving a historic first by deriving novel results in theoretical physics. The model proposed a new formula for gluon amplitudes that was subsequently verified by academic collaborators. Meanwhile, agent frameworks continue to mature, with LangChain's harness engineering approach pushing their coding agent from Top 30 to Top 5 on Terminal Bench 2.0. Security remains a key focus, as OpenAI introduced Lockdown Mode for ChatGPT to defend against prompt injection attacks. These developments suggest 2026 will see AI systems increasingly capable of genuine scientific contribution while addressing critical security challenges."

When enriching articles with takeaways:
- Add a "takeaways" array to each article object with 2-3 bullet points
- Takeaways should be specific, actionable insights from the article
- Include concrete details: numbers, names, dates, technical specifications
- Focus on "why this matters" for AI practitioners and industry observers
- Example takeaways for a model release:
  - "15x faster inference speed compared to previous generation"
  - "128k context window enables processing entire codebases"
  - "Available now in research preview for Pro subscribers"

Important guidelines:
- Process all sources provided, don't skip any
- Always deduplicate before generating the report
- CRITICAL: Before calling write_briefing_report, enrich each article with takeaways
- Generate summaries based on the actual articles found, not assumptions
- Reference specific articles and their key findings in your summaries
- If a category has no articles, note that in the summary
"""


def create_agent() -> Agent:
    """
    Create and configure the AI News Research Agent.

    Returns:
        Configured Agent instance with all required tools
    """
    # Configure boto client with longer timeouts
    boto_config = BotocoreConfig(
        read_timeout=300,  # 5 minute read timeout
        connect_timeout=30,
        retries={"max_attempts": 5, "mode": "adaptive"},
    )

    # Use Claude Sonnet 4.5 on Bedrock with global cross-region inference profile
    model = BedrockModel(
        model_id="global.anthropic.claude-sonnet-4-5-20250929-v1:0",  # Global inference profile
        temperature=0.3,  # Lower temperature for factual reporting
        max_tokens=8192,  # Higher limit for processing many articles
        boto_client_config=boto_config,
        streaming=True,  # Streaming mode for better UX
    )

    agent = Agent(
        model=model,
        system_prompt=SYSTEM_PROMPT,
        tools=[
            fetch_rss_feeds,
            scrape_web_sources,
            deduplicate_articles,
            write_briefing_report,
        ],
    )

    return agent


def get_sources_json() -> str:
    """
    Convert configured news sources to JSON for tool consumption.

    Returns:
        JSON string of source configurations
    """
    sources = []
    for source in NEWS_SOURCES:
        sources.append({
            "name": source.name,
            "url": source.url,
            "category": source.category.value,
            "source_type": source.source_type.value,
            "selector": source.selector,
        })
    return json.dumps(sources, indent=2)


async def run_briefing() -> dict:
    """
    Execute the news briefing workflow.

    Returns:
        Dictionary with briefing results including file path and stats
    """
    agent = create_agent()
    sources_json = get_sources_json()

    # Construct the prompt with source data
    prompt = f"""Generate today's AI daily briefing.

Here are the configured news sources:
```json
{sources_json}
```

Please:
1. Fetch articles from all RSS/Atom feeds using fetch_rss_feeds
2. Scrape articles from HTML sources using scrape_web_sources
3. Combine all articles and deduplicate them using deduplicate_articles
4. Analyze the deduplicated articles and prepare executive summaries for each category
5. Generate the final briefing report using write_briefing_report

After completing, provide a summary of what was found and where the report was saved."""

    # Run the agent
    result = await agent.invoke_async(prompt)

    return {
        "response": str(result),
        "metrics": {
            "input_tokens": result.metrics.accumulated_usage.get("inputTokens", 0),
            "output_tokens": result.metrics.accumulated_usage.get("outputTokens", 0),
        }
    }
