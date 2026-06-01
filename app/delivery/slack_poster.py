"""Post competitor job postings as a formatted Slack message to a channel."""
import logging
import os

from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError

from app.models.schemas import CompetitorCompany, JobPosting

logger = logging.getLogger(__name__)

_MAX_JOBS_PER_COMPANY = 10   # cap displayed per company to avoid flooding
_SLACK_BLOCK_LIMIT = 50      # Slack's hard limit per message; chunk beneath it


def _build_blocks(
    your_company: str,
    competitors: list[CompetitorCompany],
    jobs: list[JobPosting],
) -> list[dict]:
    """Build Slack Block Kit blocks for the full job report."""

    # Group jobs by company name
    by_company: dict[str, list[JobPosting]] = {}
    for job in jobs:
        by_company.setdefault(job.company, []).append(job)

    blocks: list[dict] = []

    # ── Header ────────────────────────────────────────────────
    blocks.append({
        "type": "header",
        "text": {
            "type": "plain_text",
            "text": f"Competitor Job Postings — {your_company}",
            "emoji": True,
        },
    })
    blocks.append({"type": "divider"})

    # ── Per-company sections ──────────────────────────────────
    for comp in competitors:
        comp_jobs = by_company.get(comp.name, [])[:_MAX_JOBS_PER_COMPANY]
        if not comp_jobs:
            continue

        desc_part = f"  _{comp.description}_" if comp.description else ""
        header_text = f"*{comp.name}*{desc_part}  •  {len(comp_jobs)} open role(s)"

        blocks.append({
            "type": "section",
            "text": {"type": "mrkdwn", "text": header_text},
        })

        job_lines: list[str] = []
        for job in comp_jobs:
            parts = [f"• <{job.url}|{job.title}>"]
            if job.department:
                parts.append(f"[{job.department}]")
            if job.location:
                parts.append(f"`{job.location}`")
            job_lines.append("  ".join(parts))

        blocks.append({
            "type": "section",
            "text": {"type": "mrkdwn", "text": "\n".join(job_lines)},
        })
        blocks.append({"type": "divider"})

    # ── Footer context ────────────────────────────────────────
    total_shown = sum(
        min(len(v), _MAX_JOBS_PER_COMPANY) for v in by_company.values()
    )
    blocks.append({
        "type": "context",
        "elements": [{
            "type": "mrkdwn",
            "text": (
                f"Showing *{total_shown}* role(s) across *{len(by_company)}* competitor(s).  "
                "Sources: Greenhouse & Lever public job boards."
            ),
        }],
    })

    return blocks


def post_jobs_to_slack(
    channel: str,
    your_company: str,
    competitors: list[CompetitorCompany],
    jobs: list[JobPosting],
) -> None:
    """Build blocks and post them to the given Slack channel.

    Chunks the block list to stay under Slack's 50-block limit.
    """
    token = os.getenv("SLACK_BOT_TOKEN")
    if not token:
        raise ValueError("SLACK_BOT_TOKEN is not set. Add it to your .env file.")

    client = WebClient(token=token)
    blocks = _build_blocks(your_company, competitors, jobs)

    # Post in chunks so we never exceed the block limit
    for i in range(0, len(blocks), _SLACK_BLOCK_LIMIT - 2):
        chunk = blocks[i : i + _SLACK_BLOCK_LIMIT - 2]
        try:
            client.chat_postMessage(
                channel=channel,
                blocks=chunk,
                text=f"Competitor job postings — {your_company}",
            )
        except SlackApiError as exc:
            logger.error(f"Slack API error: {exc.response['error']}")
            raise
