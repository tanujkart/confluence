"""Deadline-aware alerts. Pure functions: they produce alert objects and a plain-text digest; sending is a separate
(human or scheduled) step. Opportunities an agency already applied to / declined are not nagged about."""
from __future__ import annotations
from dataclasses import dataclass
from datetime import date
from .models import Match

LEVELS = [(1, "URGENT"), (3, "URGENT"), (7, "HIGH"), (14, "HIGH"), (30, "NOTICE")]   # (days_left <=, label)
QUIET = ("applied", "declined", "awarded")


@dataclass
class Alert:
    agency: str
    opportunity_id: str
    title: str
    level: str
    days_left: int | None
    message: str
    needs_verification: bool
    claimed_by: list[str]


def level_for(days: int) -> str | None:
    for limit, label in LEVELS:
        if days <= limit:
            return label
    return None


def alerts_for(results: dict[str, list[Match]], claims=None, today: date | None = None) -> list[Alert]:
    out = []
    for agency, ms in results.items():
        for m in ms:
            o = m.opportunity
            status = {c.agency: c.status for c in (claims.for_opp(o.id) if claims else [])}
            if status.get(agency) in QUIET:
                continue
            claimed = [a for a, s in status.items() if s == "pursuing" and a != agency]
            if m.days_left is None:
                if o.is_forecast and o.effective_close:
                    out.append(Alert(agency, o.id, o.title, "FORECAST", None,
                                     f"Forecast only: expected to close around {o.effective_close:%m/%d/%y}. Start planning, not applying.",
                                     bool(m.needs_verification), claimed))
                continue
            lvl = level_for(m.days_left)
            if not lvl or m.days_left < 0:
                continue
            when = "closes today" if m.days_left == 0 else f"closes in {m.days_left} day{'s' if m.days_left != 1 else ''}"
            msg = f"{when}"
            if m.needs_verification:
                msg += f"; {len(m.needs_verification)} requirement(s) still unverified"
            if status.get(agency) != "pursuing":
                msg += "; nobody on the team has claimed it" if not claimed else f"; {', '.join(claimed)} is already pursuing it"
            out.append(Alert(agency, o.id, o.title, lvl, m.days_left, msg, bool(m.needs_verification), claimed))
    order = {"URGENT": 0, "HIGH": 1, "NOTICE": 2, "FORECAST": 3}
    return sorted(out, key=lambda a: (order[a.level], a.days_left if a.days_left is not None else 9999))


def digest(alerts: list[Alert], agency: str | None = None) -> str:
    rows = [a for a in alerts if agency in (None, a.agency)]
    if not rows:
        return "No upcoming deadlines need attention."
    return "\n".join(f"[{a.level}] {a.agency}: {a.title[:70]} - {a.message}" for a in rows)
