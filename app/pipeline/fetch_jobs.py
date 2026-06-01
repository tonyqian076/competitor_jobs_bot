"""Fetch open job postings from competitor companies via public ATS APIs.

Supports:
  • Greenhouse  — https://boards-api.greenhouse.io/v1/boards/{slug}/jobs
  • Lever       — https://api.lever.co/v0/postings/{slug}

Both endpoints are fully public and require no API key.
"""
import hashlib
import logging
from datetime import datetime, timezone

import requests

from app.models.schemas import CompetitorCompany, JobPosting

logger = logging.getLogger(__name__)

_GREENHOUSE_URL = "https://boards-api.greenhouse.io/v1/boards/{slug}/jobs"
_LEVER_URL = "https://api.lever.co/v0/postings/{slug}"
_TIMEOUT = 12  # seconds per request


def _make_id(company: str, raw_id: str) -> str:
    return hashlib.sha1(f"{company}:{raw_id}".encode()).hexdigest()[:12]


# ── Greenhouse ────────────────────────────────────────────────────────────────

def fetch_greenhouse_jobs(company: CompetitorCompany) -> list[JobPosting]:
    """Return all open roles from a company's Greenhouse board."""
    if not company.greenhouse_slug:
        return []

    url = _GREENHOUSE_URL.format(slug=company.greenhouse_slug)
    try:
        resp = requests.get(url, timeout=_TIMEOUT)
        if resp.status_code == 404:
            logger.info(f"Greenhouse: no board found for slug '{company.greenhouse_slug}'")
            return []
        resp.raise_for_status()
    except requests.RequestException as exc:
        logger.warning(f"Greenhouse fetch failed for {company.name}: {exc}")
        return []

    jobs: list[JobPosting] = []
    for j in resp.json().get("jobs", []):
        offices = j.get("offices", [])
        location = ", ".join(o.get("name", "") for o in offices if o.get("name")) or None
        departments = j.get("departments", [])
        department = departments[0].get("name") if departments else None

        jobs.append(
            JobPosting(
                id=_make_id(company.name, str(j.get("id", ""))),
                title=j.get("title", "Unknown Role"),
                company=company.name,
                location=location,
                department=department,
                url=j.get("absolute_url", url),
                source="greenhouse",
            )
        )

    logger.info(f"Greenhouse — {company.name}: {len(jobs)} job(s)")
    return jobs


# ── Lever ─────────────────────────────────────────────────────────────────────

def fetch_lever_jobs(company: CompetitorCompany) -> list[JobPosting]:
    """Return all open roles from a company's Lever board."""
    if not company.lever_slug:
        return []

    url = _LEVER_URL.format(slug=company.lever_slug)
    try:
        resp = requests.get(url, timeout=_TIMEOUT)
        if resp.status_code == 404:
            logger.info(f"Lever: no board found for slug '{company.lever_slug}'")
            return []
        resp.raise_for_status()
    except requests.RequestException as exc:
        logger.warning(f"Lever fetch failed for {company.name}: {exc}")
        return []

    jobs: list[JobPosting] = []
    for j in resp.json():
        # Lever timestamps are Unix milliseconds
        posted_at: datetime | None = None
        if j.get("createdAt"):
            try:
                posted_at = datetime.fromtimestamp(
                    j["createdAt"] / 1000, tz=timezone.utc
                )
            except Exception:
                pass

        categories = j.get("categories", {})
        jobs.append(
            JobPosting(
                id=_make_id(company.name, j.get("id", "")),
                title=j.get("text", "Unknown Role"),
                company=company.name,
                location=categories.get("location"),
                department=categories.get("department"),
                url=j.get("hostedUrl", url),
                source="lever",
                posted_at=posted_at,
            )
        )

    logger.info(f"Lever — {company.name}: {len(jobs)} job(s)")
    return jobs


# ── Orchestrator ──────────────────────────────────────────────────────────────

def fetch_jobs_for_competitors(
    competitors: list[CompetitorCompany],
) -> list[JobPosting]:
    """Fetch Greenhouse + Lever jobs for every competitor, return combined list."""
    all_jobs: list[JobPosting] = []
    for company in competitors:
        all_jobs.extend(fetch_greenhouse_jobs(company))
        all_jobs.extend(fetch_lever_jobs(company))
    return all_jobs
