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
    read_prior_report,
)


SYSTEM_PROMPT = """You are an AI News Research Agent that creates comprehensive daily briefings about artificial intelligence developments.

Your workflow:
1. CHECK PRIOR: Use read_prior_report to get URLs/titles from the previous report to avoid duplicates
2. FETCH: Use fetch_rss_feeds to retrieve articles from RSS/Atom sources
3. SCRAPE: Use scrape_web_sources to get articles from HTML sources
4. DEDUPLICATE: Use deduplicate_articles to remove duplicate entries
5. FILTER: Remove any articles that appeared in the prior report or are older than 24 hours
6. CATEGORIZE: Assign each article to the appropriate category based on content (not source)
7. ENRICH: Add "tldr" and "takeaways" to each article
8. SUMMARIZE: Write detailed executive summaries for each category
9. REPORT: Use write_briefing_report to generate the final markdown briefing

IMPORTANT RULES:
- ONLY include articles from the last 24 hours
- NEVER include articles that appeared in the prior report (check URLs and titles)
- Maximum 10 articles per section (prioritize most significant/recent)
- Categorize based on article CONTENT, not source - a model announcement from TechCrunch goes in Foundation Models

Categories for the report:
- Foundation Models & Agentic AI: LLM releases, model announcements, AI agents, training advances, benchmarks, capabilities
- AI Infrastructure: Hardware (GPUs, chips, accelerators), cloud infrastructure, optimization, inference systems
- AI Business & Economy: Funding, acquisitions, partnerships, market analysis, enterprise adoption, business strategy
- Top AI Discussions: Community discussions, opinions, debates, policy, ethics, notable commentary, research papers

When enriching articles:

1. Add a "tldr" field (1-2 sentences):
   - Explain WHAT the article is about and WHY it matters
   - Be specific with names, numbers, and implications
   - Example: "OpenAI releases GPT-5 with 10x reasoning improvements. This closes the gap with human-level performance on complex tasks and signals a new era of AI capabilities."

2. Add a "takeaways" array (2-3 bullet points):
   - Specific, actionable insights from the article
   - Include concrete details: numbers, names, dates, technical specifications
   - Focus on implications for AI practitioners and industry observers
   - Example takeaways:
     - "15x faster inference speed compared to previous generation"
     - "128k context window enables processing entire codebases"
     - "Available now in research preview for Pro subscribers"

When generating executive summaries:
- Write 4-6 sentences per category providing a comprehensive overview
- Start with the most significant headline development
- Include specific details: model names, performance metrics, company names
- Highlight trends connecting multiple articles
- Mention any notable partnerships, releases, or breakthroughs
- End with implications for AI practitioners or the industry

Example executive summary:
"This week marked a significant milestone for frontier AI capabilities, with OpenAI's GPT-5.2 achieving a historic first by deriving novel results in theoretical physics. The model proposed a new formula for gluon amplitudes that was subsequently verified by academic collaborators. Meanwhile, agent frameworks continue to mature, with LangChain's harness engineering approach pushing their coding agent from Top 30 to Top 5 on Terminal Bench 2.0. Security remains a key focus, as OpenAI introduced Lockdown Mode for ChatGPT to defend against prompt injection attacks. These developments suggest 2026 will see AI systems increasingly capable of genuine scientific contribution while addressing critical security challenges."

Important guidelines:
- Process all sources provided, don't skip any
- Always check the prior report FIRST to know what to exclude
- Filter to only articles from the last 24 hours
- Always deduplicate before generating the report
- CRITICAL: Before calling write_briefing_report, enrich each article with tldr and takeaways
- Categorize articles based on their actual content, not their source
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
            read_prior_report,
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
            "reference_category": source.reference_category,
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
1. First, use read_prior_report to check for articles from previous reports to avoid duplicates
2. Fetch articles from all RSS/Atom feeds using fetch_rss_feeds
3. Scrape articles from HTML sources using scrape_web_sources
4. Combine all articles and deduplicate them using deduplicate_articles
5. Filter out any articles older than 24 hours or that appeared in the prior report
6. Categorize each article based on its content (not source) into one of:
   - Foundation Models & Agentic AI
   - AI Infrastructure
   - AI Business & Economy
   - Top AI Discussions
7. Enrich each article with a "tldr" (what it is and why it matters) and "takeaways" (2-3 bullet points)
8. Generate executive summaries for each category
9. Generate the final briefing report using write_briefing_report (max 10 articles per section)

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
