"""Application service: one place that wires data, profiles, pipeline, claims, feedback, alerts and OSBM drafts.
The UI (and later the Azure API) only talk to this class."""
from __future__ import annotations
import json, os, sqlite3
from datetime import date
from .agencies import load_profiles, add_project_need
from . import cache
from .alerts import alerts_for
from .awards import by_agency
from .coordination import Claims, corout
from .coverage import live_coverage
from .feedback import FeedbackStore, FeedbackModel
from .history import History
from .models import Match, Opportunity
from .backtest import positives
from .pipeline import run, agency_categories


class Service:
    def __init__(self, data_dir: str | None = None, db: str | None = None):
        data_dir = data_dir or os.environ.get("GRANTSCOUT_DATA", "data")
        self.dir = data_dir
        self.db_path = db or os.environ.get("GRANTSCOUT_DB") or os.path.join(data_dir, "app.sqlite")
        os.makedirs(os.path.dirname(os.path.abspath(self.db_path)), exist_ok=True)
        self.claims = Claims(self.db_path)
        self.store = FeedbackStore(self.db_path)
        self.db = sqlite3.connect(self.db_path, check_same_thread=False)
        self.db.execute("create table if not exists needs(agency text, text text, who text, ts text default current_timestamp)")
        self.db.execute("create table if not exists manual_opps(id text primary key, agency text, who text, body text, ts text default current_timestamp)")
        self.profiles = load_profiles(os.path.join(data_dir, "agencies"))
        for agency, text, who in self.db.execute("select agency,text,who from needs"):
            if agency in self.profiles:
                add_project_need(self.profiles[agency], text, who)
        self.live = self._opps("cache/live_opps.json")
        self.entries = self._load_entries()
        self.live = self.live + [o for o, _, _ in self.entries]
        self.reference = self._opps("cache/hist_opps.json") or self.live[:len(self.live) - len(self.entries)]
        raw = os.path.join(data_dir, "cache/awards_raw.json")
        awards = by_agency(json.load(open(raw))) if os.path.exists(raw) else None
        self.history = History(awards) if awards else None
        # Funding categories each agency has actually won in (text-only matches elsewhere are suspect)
        self.cats = (agency_categories(self.reference, {a: positives(self.reference, awards.get(a, [])) for a in self.profiles})
                     if awards and self.reference else None)
        self.today = date.today()
        self._results = None
        self._fitted: dict = {}
        self.source_note = ("live Simpler.Grants.gov pull" if self.live else "no data loaded")

    def _opps(self, rel):
        p = os.path.join(self.dir, rel)
        return cache.load(p) if os.path.exists(p) else []

    def _load_entries(self):
        return [(cache.from_dict(json.loads(body)), agency, who)
                for agency, who, body in self.db.execute("select agency,who,body from manual_opps order by ts")]

    def add_entry(self, who: str, agency: str, title: str, funder: str, summary: str, close_date=None,
                  award_ceiling=None, url: str = "", eligibility_text: str = "", cost_sharing=None) -> str:
        """A grant the staff found that the feed did not show. Saved, then matched like any other grant."""
        import uuid
        o = Opportunity(id="manual-" + uuid.uuid4().hex[:10], number="", title=title.strip(), status="posted", funder=funder.strip() or "Not stated",
                        agency_code="", summary=summary.strip(), eligibility_text=eligibility_text.strip(),
                        applicant_types=("state_governments",), cost_sharing=cost_sharing, award_ceiling=award_ceiling or None,
                        post_date=date.today(), close_date=close_date, url=url.strip(), full_announcement_url=url.strip(), source="manual")
        self.db.execute("insert into manual_opps(id,agency,who,body) values(?,?,?,?)", (o.id, agency, who, cache.to_json(o)))
        self.db.commit()
        self.entries.append((o, agency, who))
        self.live.append(o)
        self._results = None          # scoring setup is reused; the new grant is matched against it
        return o.id

    def entry_outcome(self, opp_id: str) -> dict[str, str]:
        """Which agencies the tool surfaced this entry for (agency -> tier)."""
        return {a: m.tier for a, ms in self.results().items() for m in ms if m.opportunity.id == opp_id}

    # ---- reads
    def results(self) -> dict[str, list[Match]]:
        if self._results is None:
            fb = FeedbackModel(self.store.votes())
            self._results = run(self.live, self.profiles, self.today, self.history, self.reference, feedback=fb, cats=self.cats, fitted=self._fitted)
        return self._results

    def routing(self):
        return corout(self.results(), self.claims)

    def alerts(self):
        return alerts_for(self.results(), self.claims, self.today)

    def coverage(self):
        return live_coverage(self.results())

    def eval_summary(self) -> dict | None:
        p = os.path.join(self.dir, "eval_summary.json")
        return json.load(open(p)) if os.path.exists(p) else None

    # ---- writes (each invalidates the cached results)
    def vote(self, m: Match, label: str, who: str, reason: str = "other", comment: str = ""):
        self.store.vote(m, label, who, reason, comment)
        self._results = None

    def claim(self, opp_id: str, agency: str, status: str, who: str):
        self.claims.set(opp_id, agency, status, who)
        self._results = None

    def add_need(self, agency: str, text: str, who: str):
        add_project_need(self.profiles[agency], text, who)
        self.db.execute("insert into needs(agency,text,who) values(?,?,?)", (agency, text, who))
        self.db.commit()
        self._fitted.clear()      # project needs change the scorer's vocabulary and thresholds
        self._results = None
