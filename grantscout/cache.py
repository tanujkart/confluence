"""JSON cache for opportunity lists (portable across Python versions, unlike pickle)."""
from __future__ import annotations
import json
from dataclasses import asdict, fields
from datetime import date
from .models import Opportunity

_DATES = {"post_date", "close_date", "forecast_close_date", "project_start_date", "project_end_date"}
_TUPLES = {"applicant_types", "funding_instruments", "funding_categories"}


def to_json(o: Opportunity) -> str:
    return json.dumps(asdict(o), default=lambda d: d.isoformat() if isinstance(d, date) else str(d))


def from_dict(d: dict) -> Opportunity:
    names = {f.name for f in fields(Opportunity)}
    d = {k: v for k, v in d.items() if k in names}
    for k in _DATES:
        if d.get(k):
            d[k] = date.fromisoformat(d[k])
    for k in _TUPLES:
        d[k] = tuple(d.get(k) or ())
    return Opportunity(**d)


def dump(opps: list[Opportunity], path: str) -> None:
    json.dump([asdict(o) for o in opps], open(path, "w"), default=lambda d: d.isoformat() if isinstance(d, date) else str(d))


def load(path: str) -> list[Opportunity]:
    return [from_dict(d) for d in json.load(open(path))]
