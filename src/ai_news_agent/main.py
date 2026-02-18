"""Entry point for AI News Research Agent."""

import asyncio
import sys


def main():
    """Run the AI News Research Agent."""
    from .agent import run_briefing

    print("=" * 60)
    print("AI News Research Agent")
    print("=" * 60)
    print()
    print("Starting daily briefing generation...")
    print()

    try:
        result = asyncio.run(run_briefing())

        print()
        print("=" * 60)
        print("Briefing Complete")
        print("=" * 60)
        print()
        print(f"Token usage:")
        print(f"  Input tokens: {result['metrics']['input_tokens']}")
        print(f"  Output tokens: {result['metrics']['output_tokens']}")
        print()
        print("Agent response:")
        print("-" * 40)
        print(result["response"])

    except KeyboardInterrupt:
        print("\nBriefing generation cancelled.")
        sys.exit(1)
    except Exception as e:
        print(f"\nError generating briefing: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
