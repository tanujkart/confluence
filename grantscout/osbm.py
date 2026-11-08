"""OSBM 'Notification of Grant Application/Awards' draft (31-line form).
Per OSBM: the agency completes the form, emails it to its Budget Execution Analyst, and states internal
sign-offs are done; on award, line 29 gets the actual amount and the form is resubmitted. No portal.
So this module only PREFILLS a draft. A human completes the human-only lines and sends it."""
from __future__ import annotations
import re
from dataclasses import dataclass, field
from datetime import date
from .models import Opportunity

HUMAN_LINES = {
    2: "Division", 3: "Contact name", 4: "Contact phone", 5: "Contact email",
    14: "Budget code (5 digits)", 15: "Fund code (6 digits)",
    19: "Maintenance of effort required?", 20: "Maintenance of effort detail",
    21: "Additional General Fund need", 22: "Pass-through to other entities?", 23: "Pass-through detail",
    24: "Expect continuation after grant?", 25: "Continuation detail", 26: "New FTEs?", 27: "New FTE detail",
}
_PREFILLED_LABELS = {6: "Funding entity", 7: "Assistance listing number", 8: "Grant title", 9: "Application deadline",
                     10: "Project start date", 11: "Project end date", 16: "State match required?",
                     28: "Amount applied for", 29: "Amount awarded", 30: "Purpose"}
DATE_RE, BUDGET_RE, FUND_RE = re.compile(r"^\d{2}/\d{2}/\d{2}$"), re.compile(r"^\d{5}$"), re.compile(r"^\d{6}$")


def fmt_date(d: date | None) -> str:
    return d.strftime("%m/%d/%y") if d and d.year < 2090 else ""


@dataclass
class Line:
    n: int
    label: str
    value: str = ""
    origin: str = "human"        # prefilled | human | award
    note: str = ""


@dataclass
class Draft:
    opportunity_id: str
    agency: str
    lines: dict[int, Line] = field(default_factory=dict)
    signoff_confirmed: bool = False

    def problems(self, awarded: bool = False) -> list[str]:
        p = []
        for n, ln in sorted(self.lines.items()):
            if n == 29 and not awarded:
                continue
            if n in (10, 11) :
                continue                       # dates only where known; optional if source has none
            if not ln.value.strip() and n in (HUMAN_LINES.keys() | {6, 8, 9, 16, 28, 30}):
                p.append(f"line {n} ({ln.label}) is empty")
        v = self.lines
        for n, rx, fmt in ((9, DATE_RE, "MM/DD/YY"), (10, DATE_RE, "MM/DD/YY"), (11, DATE_RE, "MM/DD/YY"),
                           (14, BUDGET_RE, "5 digits"), (15, FUND_RE, "6 digits")):
            if v[n].value and not rx.match(v[n].value):
                p.append(f"line {n} must be {fmt}, got '{v[n].value}'")
        if not self.signoff_confirmed:
            p.append("internal sign-offs not confirmed (required statement in the email)")
        return p

    def ready_to_send(self, awarded: bool = False) -> bool:
        return not self.problems(awarded)

    def render(self) -> str:
        rows = [f"Notification of Grant Application/Awards: DRAFT ({self.agency})", ""]
        for n in sorted(self.lines):
            ln = self.lines[n]
            flag = {"prefilled": "[auto]", "human": "[HUMAN]", "award": "[AWARD]"}[ln.origin]
            rows.append(f"{n:>2}. {ln.label}: {ln.value or '________'}  {flag} {ln.note}".rstrip())
        return "\n".join(rows)


def prefill(o: Opportunity, agency: str) -> Draft:
    d = Draft(o.id, agency)
    sc = "Yes" if o.cost_sharing else ("No" if o.cost_sharing is False else "")
    pre = {
        6: o.funder, 7: o.assistance_listings.split("|")[0].strip() if o.assistance_listings else "",
        8: o.title, 9: fmt_date(o.effective_close), 10: fmt_date(o.project_start_date), 11: fmt_date(o.project_end_date),
        16: sc, 28: f"{int(o.award_ceiling):,}" if o.award_ceiling else "", 30: o.summary[:600],
    }
    notes = {28: "from award CEILING; confirm the amount you will actually request",
             16: "" if sc else "source did not state; read the announcement",
             11: "" if pre[11] else "end date not in source", 10: "" if pre[10] else "start date not in source"}
    for n, label in _PREFILLED_LABELS.items():
        if n == 29:
            d.lines[n] = Line(n, label, "", "award", "enter actual amount when the award arrives, then resubmit")
        else:
            d.lines[n] = Line(n, label, pre.get(n, ""), "prefilled", notes.get(n, ""))
    for n, label in HUMAN_LINES.items():
        d.lines[n] = Line(n, label, "", "human")
    return d
