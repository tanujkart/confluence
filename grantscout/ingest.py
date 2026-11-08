"""Source connectors. Every source normalizes into Opportunity; add new sources here only."""
from __future__ import annotations
from datetime import date
import pandas as pd
from .models import Opportunity
from .text import clean


def _d(v):
    return None if pd.isna(v) else pd.Timestamp(v).date()


def _f(v):
    return None if pd.isna(v) else float(v)


def _s(v):
    return "" if pd.isna(v) else clean(str(v))


def _tup(v):
    return () if pd.isna(v) else tuple(x for x in str(v).split(";") if x)


def load_xlsx(path: str) -> list[Opportunity]:
    """Grants.gov / Simpler.Grants.gov export (the competition's starter file)."""
    df = pd.read_excel(path)
    out = []
    for r in df.itertuples(index=False):
        cs = r.is_cost_sharing
        out.append(Opportunity(
            id=str(r.opportunity_id), number=_s(r.opportunity_number), title=_s(r.opportunity_title),
            status=_s(r.opportunity_status), funder=_s(r.top_level_agency_name) or _s(r.agency_name),
            agency_code=_s(r.agency_code), summary=_s(r.summary_description),
            eligibility_text=_s(r.applicant_eligibility_description),
            applicant_types=_tup(r.applicant_types), funding_instruments=_tup(r.funding_instruments),
            funding_categories=_tup(r.funding_categories),
            cost_sharing=None if pd.isna(cs) else bool(cs),
            award_floor=_f(r.award_floor), award_ceiling=_f(r.award_ceiling),
            post_date=_d(r.post_date), close_date=_d(r.close_date), forecast_close_date=_d(r.forecasted_close_date),
            is_forecast=bool(r.is_forecast), assistance_listings=_s(r.opportunity_assistance_listings),
            project_start_date=_d(r.forecasted_project_start_date), url=_s(r.url), full_announcement_url=_s(r.additional_info_url),
            source="xlsx",
        ))
    return out
