from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import List, Optional


@dataclass
class LeadSubmission:
    full_name: str
    email: str
    company_name: str
    website: str
    use_case: str
    pain_points: str
    submitted_at: datetime = field(default_factory=lambda: datetime.now(UTC))


@dataclass
class EnrichedCompanyProfile:
    normalized_website: str
    domain: str
    page_title: str
    meta_description: str
    observed_keywords: List[str]
    inferred_industries: List[str]
    summary: str
    opportunities: List[str]
    risks: List[str]
    source_status: str
    executive_summary: str = ""
    business_understanding: str = ""
    digital_presence: str = ""
    strategic_recommendations: List[str] = field(default_factory=list)
    quick_wins: List[str] = field(default_factory=list)
    growth_opportunities: List[str] = field(default_factory=list)


@dataclass
class WorkflowResult:
    lead_id: int
    report_path: str
    email_status: str
    archive_status: str
    profile: EnrichedCompanyProfile
    generated_outreach: str
    notes: Optional[str] = None
