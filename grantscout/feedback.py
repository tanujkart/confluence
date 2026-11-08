"""Feedback loop. Staff mark a match good/bad (with a reason); future recommendations adapt in three small,
explainable ways, each bounded so a few clicks cannot wreck the ranking:
  1. plan-item weight: items whose matches keep getting rejected are down-weighted (and vice versa)
  2. program suppression: a program (assistance listing) rejected by >=2 staff and never approved is hidden
  3. program boost: a program approved by staff is surfaced even when text similarity is low
Every adjustment is written into the match evidence, so users can see WHY a ranking changed."""
from __future__ import annotations
import sqlite3
from dataclasses import dataclass
from .models import Opportunity, Match

REASONS = ("wrong_topic", "not_eligible", "too_small", "match_too_burdensome", "already_applying_elsewhere",
           "deadline_unworkable", "other")
MIN_VOTES_ITEM = 3
SUPPRESS_BAD = 2


def aln_set(o: Opportunity) -> set[str]:
    return {x.split("|")[0].strip() for x in o.assistance_listings.split(";") if x.strip()}


@dataclass
class Vote:
    opportunity_id: str
    agency: str
    label: str            # good | bad
    reason: str
    who: str
    item_id: str
    alns: str
    via: str
    score: float


class FeedbackStore:
    def __init__(self, path: str = ":memory:"):
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.execute("create table if not exists votes(opp text, agency text, label text, reason text, who text, "
                        "item text, alns text, via text, score real, comment text, ts text default current_timestamp, "
                        "primary key(opp, agency, who))")

    def vote(self, m: Match, label: str, who: str, reason: str = "other", comment: str = ""):
        if label not in ("good", "bad"):
            raise ValueError("label must be 'good' or 'bad'")
        if label == "bad" and reason not in REASONS:
            raise ValueError(f"reason must be one of {REASONS}")
        self.db.execute("insert or replace into votes(opp,agency,label,reason,who,item,alns,via,score,comment) values(?,?,?,?,?,?,?,?,?,?)",
                        (m.opportunity.id, m.agency, label, reason if label == "bad" else "", who,
                         m.profile_item.id if m.profile_item else "", ";".join(sorted(aln_set(m.opportunity))),
                         m.via, m.score, comment))
        self.db.commit()

    def votes(self) -> list[Vote]:
        return [Vote(*r) for r in self.db.execute("select opp,agency,label,reason,who,item,alns,via,score from votes")]


class FeedbackModel:
    def __init__(self, votes: list[Vote]):
        self.item: dict[tuple[str, str], list[int]] = {}      # (agency,item) -> [good,bad]
        self.aln: dict[tuple[str, str], list[int]] = {}       # (agency,aln)  -> [good,bad]
        self.opp: dict[tuple[str, str], str] = {}
        for v in votes:
            i = 0 if v.label == "good" else 1
            if v.item_id:
                self.item.setdefault((v.agency, v.item_id), [0, 0])[i] += 1
            for a in filter(None, v.alns.split(";")):
                self.aln.setdefault((v.agency, a), [0, 0])[i] += 1
            self.opp[(v.agency, v.opportunity_id)] = v.label

    def item_weight(self, agency: str, item_id: str) -> float:
        g, b = self.item.get((agency, item_id), (0, 0))
        if g + b < MIN_VOTES_ITEM:
            return 1.0
        return min(1.5, max(0.5, 1.0 + 0.5 * (g - b) / (g + b + 2)))     # smoothed, bounded

    def program_state(self, agency: str, alns: set[str]) -> tuple[str, str]:
        """('suppress'|'boost'|'none', explanation)"""
        good = sum(self.aln.get((agency, a), (0, 0))[0] for a in alns)
        bad = sum(self.aln.get((agency, a), (0, 0))[1] for a in alns)
        if bad >= SUPPRESS_BAD and good == 0:
            return "suppress", f"{bad} staff marked this program as not relevant"
        if good >= 1 and good > bad:
            return "boost", f"{good} staff marked this program as relevant"
        return "none", ""
