"""Hard gates, blocker detection, and requirements-completeness. Deterministic and auditable on purpose:
nothing here is decided by a model, so every rejection has a stated reason."""
from __future__ import annotations
import re
from datetime import date
from .models import Opportunity, Blocker, Evidence
from .text import sentences

PLACEHOLDER_YEAR = 2090          # source data uses 2099-01-01 for "no fixed deadline"
RESEARCH_RE = re.compile(
    r"^(RFA|PAR|PA)-[A-Z0-9]|\b(R01|R03|R21|R15|R34|R43|R44|U01|U19|K\d\d|F\d\d|T32|P01|P30|SBIR|STTR)\b|"
    r"\b(research project grant|career development|fellowship|clinical trials?|training grant)\b", re.I)

# (code, severity, regex, message). Regexes use \b so they match whole words only.
BLOCKER_RULES = [
    ("cost_share", "soft", r"\b(cost[- ]shar\w*|matching (funds|requirement|share)|match(ing)? of \d+|\d+ ?% match|non-federal match)\b",
     "Cost share / match required"),
    ("multi_state", "hard", r"\b(two or more states|multi-?state|multiple states|consortium of states|at least (two|2|three|3) states)\b",
     "Needs partners in multiple states"),
    ("prerequisite", "hard", r"\b(accredit\w+|ISO[ /]?17025|inspection contract|must (hold|have|possess)|prerequisite|prior award|existing (cooperative )?agreement)\b",
     "Has a prerequisite the agency may not already hold"),
    ("membership", "hard", r"\b(only\b[^.]{0,60}\b(network|members?)\b|must be a member|member (labs?|institutions?) (only|are eligible))",
     "Limited to members of a specific network"),
    ("limited_submission", "soft", r"\b(limited to (one|1) (application|submission)|one application per)\b",
     "Limited submission per organization"),
    ("pre_application", "soft", r"\b(letter of intent|pre-?application|notice of intent|intent to apply)\b",
     "Pre-application / letter of intent step"),
    ("narrow_applicants", "hard", r"\b(applicants? (are|is) limited to|eligibility is limited to|only [^.]{0,80} (are|is) eligible)\b",
     "Applicant list is explicitly limited; confirm a NC state agency qualifies"),
]
_COMPILED = [(c, s, re.compile(p, re.I), m) for c, s, p, m in BLOCKER_RULES]

OTHER_STATES = ("Alabama Alaska Arizona Arkansas California Colorado Connecticut Delaware Florida Georgia Hawaii Idaho Illinois "
                "Indiana Iowa Kansas Kentucky Louisiana Maine Maryland Massachusetts Michigan Minnesota Mississippi Missouri "
                "Montana Nebraska Nevada|New Hampshire|New Jersey|New Mexico|New York|North Dakota|Ohio Oklahoma Oregon "
                "Pennsylvania|Rhode Island|South Carolina|South Dakota|Tennessee Texas Utah Vermont Virginia|West Virginia|"
                "Washington State|Wisconsin Wyoming")
_ST = []
for chunk in OTHER_STATES.split("|"):
    _ST += chunk.split() if " " in chunk and chunk.count(" ") > 1 else [chunk]
OTHER_STATE_RE = re.compile(r"\b(" + "|".join(sorted(set(_ST), key=len, reverse=True)) + r")\b")


_CODES = "AK AL AR AZ CA CO CT DE FL GA HI IA ID IL IN KS KY LA MA MD ME MI MN MO MS MT ND NE NH NJ NM NV NY OH OK OR PA RI SC SD TN TX UT VA VT WA WI WV WY".split()
# BLM-style region tags: "(AK)", "OR/WA", "(CO)". NC is deliberately absent from the list.
POSTAL_TAG_RE = re.compile(r"\((" + "|".join(_CODES) + r")\)|\b(" + "|".join(_CODES) + r")/(" + "|".join(_CODES) + r")\b")


def names_other_state(o: Opportunity) -> str | None:
    """Title names a specific non-NC state (e.g. 'USDA NRCS California Conservation Cooperative Agreements')."""
    if re.search(r"\bNorth Carolina\b", o.title):
        return None
    m = OTHER_STATE_RE.search(o.title)
    if m:
        return m.group(1)
    m = POSTAL_TAG_RE.search(o.title)
    return m.group(0) if m else None


STATE_TYPES = {"state_governments", "unrestricted"}
STATE_TEXT = re.compile(r"\b(state (government|agenc\w+|department\w*)|departments? of agriculture|state governments?)\b", re.I)


def days_left(o: Opportunity, today: date) -> int | None:
    d = o.effective_close
    if d is None or d.year >= PLACEHOLDER_YEAR:
        return None
    return (d - today).days


def reject_reasons(o: Opportunity, today: date) -> list[str]:
    why = []
    if o.status in ("closed", "archived"):
        why.append(f"status is {o.status}")
    dl = days_left(o, today)
    if dl is not None and dl < 0:
        why.append(f"deadline passed {-dl} days ago")
    state_ok = bool(STATE_TYPES & set(o.applicant_types)) or bool(STATE_TEXT.search(o.eligibility_text))
    if o.applicant_types or o.eligibility_text:
        if not state_ok:
            why.append("state governments not listed as eligible applicants")
    st = names_other_state(o)
    if st:
        why.append(f"title names a different state ({st})")
    if RESEARCH_RE.search(o.title) or RESEARCH_RE.search(o.number):
        why.append("research/training award, not a program grant")
    return why


def find_blockers(o: Opportunity) -> list[Blocker]:
    out, seen = [], set()
    if o.cost_sharing and "cost_share" not in seen:
        out.append(Blocker("cost_share", "soft", "Cost share / match required (structured field)",
                           Evidence("grant", "is_cost_sharing = true", "structured data")))
        seen.add("cost_share")
    for where, text in (("eligibility", o.eligibility_text), ("summary", o.summary)):
        for sent in sentences(text):
            for code, sev, rx, msg in _COMPILED:
                if code not in seen and rx.search(sent):
                    out.append(Blocker(code, sev, msg, Evidence("grant", sent[:300], where)))
                    seen.add(code)
    return out


def missing_fields(o: Opportunity) -> list[str]:
    """Requirements we could NOT verify. A tiny missing requirement can invalidate an application,
    so absence of data is surfaced, never silently treated as 'no requirement'."""
    m = []
    if not o.eligibility_text:
        m.append("eligibility text (read full announcement)")
    if o.cost_sharing is None:
        m.append("cost-share requirement")
    if o.award_ceiling is None:
        m.append("award ceiling")
    if o.effective_close is None or o.effective_close.year >= PLACEHOLDER_YEAR:
        m.append("firm deadline")
    if not (o.full_announcement_url or o.url):
        m.append("link to full announcement")
    if len(o.summary) < 80:
        m.append("substantive description")
    return m
