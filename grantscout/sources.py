"""Live source: Simpler.Grants.gov API (https://api.simpler.grants.gov). Key is read from the environment or .env,
never from code. `to_opportunity` is a pure function so it is testable against recorded responses."""
from __future__ import annotations
import json, os, time, urllib.request, urllib.error
from datetime import date
from .models import Opportunity
from .text import clean

BASE = "https://api.simpler.grants.gov"
DEFAULT_FILTERS = {"opportunity_status": {"one_of": ["posted", "forecasted"]},
                   "applicant_type": {"one_of": ["state_governments"]}}


def load_key(env_path: str = ".env") -> str:
    key = os.environ.get("SIMPLER_GRANTS_API_KEY", "")
    if not key and os.path.exists(env_path):
        for line in open(env_path):
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                if k.strip() == "SIMPLER_GRANTS_API_KEY":
                    key = v.strip().strip("\"'")
    if not key:
        raise RuntimeError("SIMPLER_GRANTS_API_KEY not set (environment or .env)")
    return key


def _date(v):
    return date.fromisoformat(v[:10]) if v else None


def to_opportunity(r: dict) -> Opportunity:
    s = r.get("summary") or {}
    listings = "; ".join(f"{a['assistance_listing_number']}|{a.get('program_title','')}"
                         for a in r.get("opportunity_assistance_listings") or [])
    return Opportunity(
        id=r["opportunity_id"], number=r.get("opportunity_number") or "", title=clean(r.get("opportunity_title")),
        status=r.get("opportunity_status") or "", funder=r.get("top_level_agency_name") or r.get("agency_name") or "",
        agency_code=r.get("agency_code") or "", summary=clean(s.get("summary_description")),
        eligibility_text=clean(s.get("applicant_eligibility_description")),
        applicant_types=tuple(s.get("applicant_types") or ()), funding_instruments=tuple(s.get("funding_instruments") or ()),
        funding_categories=tuple(s.get("funding_categories") or ()), cost_sharing=s.get("is_cost_sharing"),
        award_floor=_num(s.get("award_floor")), award_ceiling=_num(s.get("award_ceiling")),
        post_date=_date(s.get("post_date")), close_date=_date(s.get("close_date")), forecast_close_date=_date(s.get("forecasted_close_date")),
        is_forecast=bool(s.get("is_forecast")), assistance_listings=listings,
        project_start_date=_date(s.get("forecasted_project_start_date")),
        url=f"https://simpler.grants.gov/opportunity/{r['opportunity_id']}",
        full_announcement_url=s.get("additional_info_url") or "", source="simpler_grants_gov")


def _num(v):
    return None if v in (None, "") else float(v)


def search(filters: dict | None = None, query: str | None = None, page_size: int = 100, max_pages: int = 50,
           key: str | None = None, cache_dir: str | None = "data/cache", pause: float = 0.3) -> list[Opportunity]:
    key = key or load_key()
    body_base = {"filters": filters or DEFAULT_FILTERS}
    if query:
        body_base["query"] = query
    out, page = [], 1
    while page <= max_pages:
        body = dict(body_base, pagination={"page_offset": page, "page_size": page_size,
                                           "sort_order": [{"order_by": "close_date", "sort_direction": "ascending"}]})
        req = urllib.request.Request(BASE + "/v1/opportunities/search", data=json.dumps(body).encode(),
                                     headers={"X-API-Key": key, "Content-Type": "application/json"})
        try:
            r = json.load(urllib.request.urlopen(req, timeout=60))
        except urllib.error.HTTPError as e:
            raise RuntimeError(f"Simpler.Grants.gov HTTP {e.code} on page {page}: {e.read()[:200]!r}") from None
        out += [to_opportunity(x) for x in r["data"]]
        if page >= r["pagination_info"]["total_pages"]:
            break
        page += 1
        time.sleep(pause)
    if cache_dir:
        os.makedirs(cache_dir, exist_ok=True)
        json.dump({"fetched": date.today().isoformat(), "n": len(out)}, open(os.path.join(cache_dir, "last_pull.json"), "w"))
    return out
