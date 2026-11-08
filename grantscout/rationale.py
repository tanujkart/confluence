"""Plain-language rationale for every match, in the five criteria from our original submission:
Eligible, Fits a priority, Low barriers, Workable deadline, Worth the money.
Every clause is built from a real field (applicant types, plan citation, blockers found, days left, award ceiling),
never free-written, so a rationale cannot claim more than the data supports."""
from __future__ import annotations
from dataclasses import dataclass
from .models import Match
from .eligibility import STATE_TYPES, STATE_TEXT

BARRIER_PHRASE = {
    "cost_share": "match required", "multi_state": "needs partners in multiple states",
    "prerequisite": "has a prerequisite (e.g. accreditation or prior agreement)",
    "membership": "limited to members of a specific network", "narrow_applicants": "applicant list is limited",
    "limited_submission": "limited submissions per organization", "pre_application": "pre-application step",
}


@dataclass
class Criterion:
    name: str
    status: str        # ok | watch | unknown
    text: str


@dataclass
class Rationale:
    status: str        # "Apply" | "Confirm rules"
    line: str
    criteria: list[Criterion]
    confirm: list[str]


def cap1(t: str) -> str:
    return t[:1].upper() + t[1:]          # unlike str.capitalize(), leaves the rest alone ($1M stays $1M)


def money(v) -> str:
    if not v:
        return "award not stated"
    return "up to $" + (f"{v/1e6:.1f}".rstrip("0").rstrip(".") + "M" if v >= 1e6 else f"{v/1e3:.0f}K")


def build(m: Match, agency_name: str = "") -> Rationale:
    o = m.opportunity
    hard = [b for b in m.blockers if b.severity == "hard"]
    confirm = [BARRIER_PHRASE.get(b.code, b.message).replace("match required", "match required") for b in hard]
    for f in m.missing_fields:
        if f.startswith("eligibility"):
            confirm.append("eligibility text missing from the source")
        elif f.startswith("cost-share"):
            confirm.append("match requirement not stated")
        elif f.startswith("firm deadline") and m.days_left is None and not o.is_forecast:
            confirm.append("no firm deadline in the source")

    # 1. Eligible
    state_ok = bool(STATE_TYPES & set(o.applicant_types)) or bool(STATE_TEXT.search(o.eligibility_text))
    narrow = any(b.code in ("narrow_applicants", "membership") for b in hard)
    if state_ok and not narrow:
        elig = Criterion("Eligible", "ok", "State governments are listed as eligible applicants")
    elif state_ok:
        elig = Criterion("Eligible", "watch", "State governments listed, but the applicant list is limited: confirm NC qualifies")
    else:
        elig = Criterion("Eligible", "unknown", "Applicant types not stated: read the full announcement")

    # 2. Fits a priority
    plan = next((e for e in m.evidence if e.source in ("plan", "need")), None)
    if plan is not None:
        label = "a staff project need" if plan.source == "need" else f"the {agency_name or m.agency} plan ({plan.where})"
        fit_short = f"Fits {label}"
        fit = Criterion("Fits a priority", "ok", fit_short + (f", and {m.agency} has won this program {m.history_wins}x before" if m.history_wins else ""))
    elif m.history_wins:
        fit_short = f"{agency_name or m.agency} has won this program {m.history_wins}x before"
        fit = Criterion("Fits a priority", "ok", fit_short)
    else:
        fit_short = "Matched by staff feedback"
        fit = Criterion("Fits a priority", "ok", fit_short)

    # 3. Low barriers
    soft = [BARRIER_PHRASE[b.code] for b in m.blockers if b.severity == "soft" and b.code in BARRIER_PHRASE]
    barriers = [BARRIER_PHRASE.get(b.code, b.message) for b in hard if b.code in BARRIER_PHRASE] + soft
    if barriers:
        low = Criterion("Low barriers", "watch", cap1("; ".join(dict.fromkeys(barriers))))
    elif o.cost_sharing is None:
        low = Criterion("Low barriers", "unknown", "Match requirement not stated in the source")
    else:
        low = Criterion("Low barriers", "ok", "No match, partner or prerequisite requirement found in the text")

    # 4. Workable deadline
    if m.days_left is None:
        d = o.effective_close
        when = f"expected around {d:%b %Y}" if d and d.year < 2090 else "date to be announced"
        dead = Criterion("Workable deadline", "ok", f"Forecast only: {when}. Time to plan, not yet open")
        dshort = "forecast"
    else:
        tight = m.days_left <= 7
        dead = Criterion("Workable deadline", "watch" if tight else "ok",
                         f"Closes in {m.days_left} day{'s' if m.days_left != 1 else ''}" + (": tight for a full application" if tight else ""))
        dshort = "closes today" if m.days_left == 0 else f"closes in {m.days_left} day{'s' if m.days_left != 1 else ''}"

    # 5. Worth the money (shown, never used to select)
    cash = Criterion("Worth the money", "ok" if o.award_ceiling else "unknown", cap1(money(o.award_ceiling)) if o.award_ceiling else "Award ceiling not stated")

    cm = "match required" if o.cost_sharing else "no match" if o.cost_sharing is False else "match not stated"
    line = f"{fit_short}; {money(o.award_ceiling)}, {cm}, {dshort}."
    uniq = list(dict.fromkeys(confirm))
    if uniq:
        line += " Confirm: " + "; ".join(uniq[:2]) + "."
    return Rationale("Confirm rules" if uniq else "Apply", line, [elig, fit, low, dead, cash], uniq)
