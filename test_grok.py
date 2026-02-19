#!/usr/bin/env python
"""Test script for Grok X discussions functionality."""

import json
from ai_news_agent.tools.x_discussions import fetch_x_discussions, append_x_discussions_to_report


def main():
    print("=" * 60)
    print("Testing Grok X Discussions")
    print("=" * 60)

    # Test fetching discussions
    print("\n1. Fetching top AI discussions from X via Grok...")
    result = fetch_x_discussions(
        query="What were the top AI related discussions and posts today, prioritize trusted handles and engagements",
    )

    data = json.loads(result)

    if not data.get("success"):
        print(f"\nError: {data.get('error')}")
        print("\nMake sure to:")
        print("  1. Get an API key from https://console.x.ai")
        print("  2. Add it to secrets.env: XAI_API_KEY=your_key_here")
        return

    print("\nSuccess! Grok response preview:")
    content = data.get("content", "")
    print(content[:500] + "..." if len(content) > 500 else content)

    # Test appending to report
    print("\n" + "=" * 60)
    print("2. Appending to today's report...")

    append_result = append_x_discussions_to_report(result)
    append_data = json.loads(append_result)

    if append_data.get("success"):
        print(f"\nSuccess! Updated report: {append_data.get('file_path')}")
    else:
        print(f"\nError: {append_data.get('error')}")

    print("\n" + "=" * 60)
    print("Test complete!")
    print("=" * 60)


if __name__ == "__main__":
    main()
