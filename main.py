"""
Competitor Jobs Slack Bot
-------------------------
Interactively prompts for your Slack channel and company info,
uses AI to discover competitors, fetches their open job postings,
and posts them directly to your Slack channel.

Usage:
    python main.py
"""
import sys
import logging

from dotenv import load_dotenv

from app.pipeline.find_competitors import find_competitors
from app.pipeline.fetch_jobs import fetch_jobs_for_competitors
from app.delivery.slack_poster import post_jobs_to_slack
from app.utils.logging_config import setup_logging

logger = logging.getLogger(__name__)


def prompt_input(prompt: str, required: bool = True) -> str:
    """Prompt the user for input, re-prompting if required and blank."""
    while True:
        value = input(prompt).strip()
        if value or not required:
            return value
        print("  This field is required. Please try again.")


def main() -> None:
    load_dotenv()
    setup_logging()

    print("\n" + "=" * 50)
    print("  Competitor Job Postings → Slack Bot")
    print("=" * 50 + "\n")

    # ── Step 1: Slack channel ────────────────────────────────
    channel = prompt_input("Enter Slack channel name (e.g. #general): ")
    if not channel.startswith("#") and not channel.startswith("C"):
        channel = f"#{channel}"

    # ── Step 2: Company info ─────────────────────────────────
    company_name = prompt_input("Enter your company name: ")
    company_description = prompt_input(
        "Enter a brief description of your company (or press Enter to skip): ",
        required=False,
    )

    # ── Step 3: Find competitors ─────────────────────────────
    print(f"\nFinding competitors for '{company_name}' …")
    competitors = find_competitors(company_name, company_description)

    if not competitors:
        print("No competitors found. Exiting.")
        sys.exit(1)

    print(f"Found {len(competitors)} competitor(s):")
    for c in competitors:
        sources = []
        if c.greenhouse_slug:
            sources.append(f"Greenhouse:{c.greenhouse_slug}")
        if c.lever_slug:
            sources.append(f"Lever:{c.lever_slug}")
        src_str = f"  [{', '.join(sources)}]" if sources else "  [no ATS slug found]"
        print(f"  • {c.name}{src_str}")

    # ── Step 4: Fetch job postings ───────────────────────────
    print("\nFetching job postings …")
    all_jobs = fetch_jobs_for_competitors(competitors)

    if not all_jobs:
        print("No job postings found across any competitor. Exiting.")
        sys.exit(0)

    print(f"Found {len(all_jobs)} total job posting(s).")

    # ── Step 5: Post to Slack ────────────────────────────────
    print(f"Posting to {channel} …")
    post_jobs_to_slack(channel, company_name, competitors, all_jobs)
    print("\nDone! Check your Slack channel.")


if __name__ == "__main__":
    main()
