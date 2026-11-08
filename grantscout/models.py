from __future__ import annotations
from dataclasses import dataclass, field
from datetime import date
from typing import Optional


@dataclass
class Opportunity:
    id: str
    number: str
    title: str
    status: str                       # posted | forecasted | closed | archived
    funder: str
    agency_code: str
    summary: str = ""
    eligibility_text: str = ""
    applicant_types: tuple[str, ...] = ()
    funding_instruments: tuple[str, ...] = ()
    funding_categories: tuple[str, ...] = ()
    cost_sharing: Optional[bool] = None
    award_floor: Optional[float] = None
    award_ceiling: Optional[float] = None
    post_date: Optional[date] = None
    close_date: Optional[date] = None
    forecast_close_date: Optional[date] = None
    is_forecast: bool = False
    assistance_listings: str = ""      # e.g. "10.311|Beginning Farmer..."
    project_start_date: Optional[date] = None
    project_end_date: Optional[date] = None
    url: str = ""
    full_announcement_url: str = ""
    source: str = "xlsx"              # provenance: xlsx | simpler_grants_gov | ...

    @property
    def effective_close(self) -> Optional[date]:
        return self.close_date or self.forecast_close_date


@dataclass
class ProfileItem:
    """One thing an agency cares about: a strategic-plan goal or an employee-entered project need."""
    id: str
    text: str
    kind: str = "goal"                # goal | project_need
    weight: float = 1.0
    source: str = ""                  # citation for the evidence trail
    keywords: tuple[str, ...] = ()    # optional anchor terms (whole-word) that must overlap


@dataclass
class AgencyProfile:
    code: str
    name: str
    items: list[ProfileItem] = field(default_factory=list)
    excluded_topics: tuple[str, ...] = ()


@dataclass
class Evidence:
    source: str                       # "grant" | "plan" | "need"
    quote: str
    where: str = ""                   # field / citation


@dataclass
class Blocker:
    code: str                         # cost_share | multi_state | prerequisite | membership | ...
    severity: str                     # hard (must resolve) | soft (be aware)
    message: str
    evidence: Optional[Evidence] = None


@dataclass
class Match:
    opportunity: Opportunity
    agency: str
    score: float
    tier: str                         # recommend | consider  (relevance only; verification is separate)
    profile_item: Optional[ProfileItem] = None
    evidence: list[Evidence] = field(default_factory=list)
    blockers: list[Blocker] = field(default_factory=list)
    missing_fields: list[str] = field(default_factory=list)
    reject_reasons: list[str] = field(default_factory=list)
    days_left: Optional[int] = None
    via: str = "text"                 # text | history | both
    history_wins: int = 0             # prior awards to this agency under the same assistance listing
    needs_verification: list[str] = field(default_factory=list)   # hard blockers + critical unverified requirements
