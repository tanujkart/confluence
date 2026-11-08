"""Public ground truth: federal assistance awards to NC agencies from USAspending.gov (no API key needed).
Only WINS are public; losing or never-filed applications are not. Backtest conclusions must say so."""
from __future__ import annotations
import json, urllib.request
from dataclasses import dataclass
from datetime import date

API = "https://api.usaspending.gov"
RECIPIENTS = {
    "DACS": "NORTH CAROLINA DEPARTMENT OF AGRICULTURE & CONSUMER SERVICES",
    "DEQ": "NORTH CAROLINA DEPARTMENT OF ENVIRONMENTAL QUALITY",
    "DPS": "NORTH CAROLINA DEPARTMENT OF PUBLIC SAFETY",
    "DHHS": "NORTH CAROLINA DEPARTMENT OF HEALTH & HUMAN SERVICES",
    "DOT": "NORTH CAROLINA DEPARTMENT OF TRANSPORTATION",
    "DPI": "NORTH CAROLINA DEPARTMENT OF PUBLIC INSTRUCTION",
    "COMMERCE": "NORTH CAROLINA DEPARTMENT OF COMMERCE",
    "DNCR": "NORTH CAROLINA DEPARTMENT OF NATURAL AND CULTURAL RESOURCES",
    "WRC": "NORTH CAROLINA WILDLIFE RESOURCES COMMISSION",
}
# NCEM is a DPS division and is not its own recipient. Its wins are DPS awards funded by FEMA.
NCEM_FUNDERS = {"Federal Emergency Management Agency"}


@dataclass
class Award:
    recipient: str
    aln: str
    program: str
    amount: float
    start: date | None
    funder: str
    description: str
    award_id: str


def _post(path, body):
    req = urllib.request.Request(API + path, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=90))


def fetch(recipient_name: str, start="2019-10-01", end="2026-09-30", max_pages=20) -> list[dict]:
    rows, page = [], 1
    while page <= max_pages:
        r = _post("/api/v2/search/spending_by_award/", {
            "filters": {"recipient_search_text": [recipient_name], "award_type_codes": ["02", "03", "04", "05"],
                        "time_period": [{"start_date": start, "end_date": end}]},
            "fields": ["Award ID", "Recipient Name", "Award Amount", "Description", "Awarding Agency", "Awarding Sub Agency",
                       "Assistance Listings", "Start Date", "End Date"],
            "limit": 100, "page": page, "sort": "Award Amount", "order": "desc"})
        rows += r["results"]
        if not r["page_metadata"]["hasNext"]:
            break
        page += 1
    return rows


def to_awards(rows: list[dict]) -> list[Award]:
    out = []
    for r in rows:
        sd = date.fromisoformat(r["Start Date"][:10]) if r.get("Start Date") else None
        for l in r.get("Assistance Listings") or [{"cfda_number": "", "cfda_program_title": ""}]:
            if l["cfda_number"]:
                out.append(Award(r["Recipient Name"], l["cfda_number"], l["cfda_program_title"], r["Award Amount"] or 0.0,
                                 sd, r.get("Awarding Sub Agency") or "", r.get("Description") or "", str(r["Award ID"])))
    return out


def by_agency(raw: dict[str, list[dict]]) -> dict[str, list[Award]]:
    """Map recipient-level awards onto our agency codes (DPS awards split out to NCEM by funder)."""
    out = {k: to_awards(v) for k, v in raw.items()}
    out["NCEM"] = [a for a in out.get("DPS", []) if a.funder in NCEM_FUNDERS]
    return out
