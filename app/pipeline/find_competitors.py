"""Use OpenAI to discover competitors of a given company."""
import json
import logging
import os

from openai import OpenAI

from app.models.schemas import CompetitorCompany

logger = logging.getLogger(__name__)


def find_competitors(
    company_name: str,
    company_description: str = "",
) -> list[CompetitorCompany]:
    """Ask the LLM to return 5-8 direct competitors with ATS board slugs.

    Returns an empty list on any failure so the caller can handle gracefully.
    """
    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    model = os.getenv("OPENAI_MODEL", "gpt-4.1")

    description_part = (
        f"\nCompany description: {company_description}" if company_description else ""
    )

    system_prompt = (
        "You are a business intelligence analyst. "
        "When asked about a company's competitors you return ONLY valid JSON — no markdown, no extra text."
    )

    user_prompt = f"""Identify 5-8 direct competitors of the company below.

Company name: {company_name}{description_part}

For each competitor provide:
- name: the company name
- description: one concise sentence about what they do
- greenhouse_slug: their Greenhouse job board slug (e.g. "stripe", "airbnb") or null if unknown
- lever_slug: their Lever job board slug or null if unknown

Return a JSON object with a single key "competitors" whose value is an array of objects matching the fields above.
If you are not sure about an ATS slug set it to null — do NOT guess."""

    try:
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            response_format={"type": "json_object"},
            temperature=0.2,
        )
        raw = response.choices[0].message.content
        data = json.loads(raw)

        # Normalise: accept {"competitors": [...]} or a bare list at the top level
        if isinstance(data, list):
            items = data
        elif "competitors" in data:
            items = data["competitors"]
        else:
            # Fall back: take the first list value in the dict
            items = next(
                (v for v in data.values() if isinstance(v, list)), []
            )

        competitors: list[CompetitorCompany] = []
        for item in items:
            competitors.append(
                CompetitorCompany(
                    name=item.get("name", "Unknown"),
                    description=item.get("description"),
                    greenhouse_slug=item.get("greenhouse_slug") or None,
                    lever_slug=item.get("lever_slug") or None,
                )
            )
        return competitors

    except Exception as exc:
        logger.error(f"Failed to find competitors via OpenAI: {exc}")
        return []
