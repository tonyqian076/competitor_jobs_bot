from typing import Optional
from datetime import datetime
from pydantic import BaseModel, Field


class CompetitorCompany(BaseModel):
    name: str
    description: Optional[str] = None
    greenhouse_slug: Optional[str] = None   # e.g. "stripe"
    lever_slug: Optional[str] = None        # e.g. "airbnb"
    careers_url: Optional[str] = None       # fallback careers page URL


class JobPosting(BaseModel):
    id: str
    title: str
    company: str
    location: Optional[str] = None
    department: Optional[str] = None
    url: str
    source: str   # "greenhouse" | "lever"
    posted_at: Optional[datetime] = None
    fetched_at: datetime = Field(default_factory=datetime.utcnow)
