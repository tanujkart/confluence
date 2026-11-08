"""Co-routing and duplicate-effort tracking.
NC's STAMP guidelines describe no formal joint-agency application: each distinct request needs its own
application. So we do NOT model joint applications. We model: one grant, several relevant agencies,
a suggested lead, partners as a note, and who is actually pursuing it."""
from __future__ import annotations
import re, sqlite3
from dataclasses import dataclass
from .models import Match

STAMP_RE = re.compile(r"\b(bipartisan infrastructure law|infrastructure investment and jobs act|IIJA|CHIPS and science|"
                      r"inflation reduction act|\bBIL\b|\bIRA\b)\b", re.I)
STATUSES = ("considering", "pursuing", "applied", "declined", "awarded")


@dataclass
class Routing:
    opportunity_id: str
    title: str
    lead: str
    partners: list[str]
    note: str
    stamp_hint: bool


def stamp_hint(m: Match) -> bool:
    """Possible STAMP scope (BIL/CHIPS/IRA). A hint to confirm with OSBM, not a determination."""
    o = m.opportunity
    return bool(STAMP_RE.search(f"{o.title} {o.summary} {o.eligibility_text}"))


def corout(results: dict[str, list[Match]], claims: "Claims | None" = None) -> dict[str, Routing]:
    by: dict[str, list[Match]] = {}
    for ms in results.values():
        for m in ms:
            by.setdefault(m.opportunity.id, []).append(m)
    out = {}
    for oid, ms in by.items():
        if len(ms) < 2:
            continue
        pursuing = [c.agency for c in claims.for_opp(oid) if c.status in ("pursuing", "applied", "awarded")] if claims else []
        ms.sort(key=lambda m: (-m.history_wins, -m.score))   # track record first, then strength of text fit
        lead = next((m.agency for m in ms if m.agency in pursuing), ms[0].agency)   # an agency already pursuing leads
        partners = [m.agency for m in ms if m.agency != lead]
        top = ms[0]
        why = ("already pursuing" if lead in pursuing else
               f"has won this program {top.history_wins}x before" if top.history_wins else "strongest fit")
        note = (f"Also relevant to {', '.join(partners)}. Suggested lead: {lead} ({why}). "
                "Each agency still files its own application for its own request.")
        out[oid] = Routing(oid, ms[0].opportunity.title, lead, partners, note, stamp_hint(ms[0]))
    return out


@dataclass
class Claim:
    opportunity_id: str
    agency: str
    status: str
    who: str


class Claims:
    def __init__(self, path: str = ":memory:"):
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.execute("create table if not exists claims(opp text, agency text, status text, who text, "
                        "ts text default current_timestamp, primary key(opp, agency))")

    def set(self, opp_id: str, agency: str, status: str, who: str = ""):
        if status not in STATUSES:
            raise ValueError(f"status must be one of {STATUSES}")
        self.db.execute("insert into claims(opp,agency,status,who) values(?,?,?,?) "
                        "on conflict(opp,agency) do update set status=excluded.status, who=excluded.who, ts=current_timestamp",
                        (opp_id, agency, status, who))
        self.db.commit()

    def for_opp(self, opp_id: str) -> list[Claim]:
        return [Claim(o, a, s, w) for o, a, s, w in
                self.db.execute("select opp,agency,status,who from claims where opp=?", (opp_id,))]

    def conflicts(self) -> dict[str, list[str]]:
        """Opportunities where 2+ agencies are both actively pursuing: possible duplicated effort."""
        rows = self.db.execute("select opp, group_concat(agency) from claims where status in ('pursuing','applied') "
                               "group by opp having count(*)>1").fetchall()
        return {o: a.split(",") for o, a in rows}
