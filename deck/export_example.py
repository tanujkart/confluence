"""Export one real match (with its rationale) for the deck's demo slide, so the slide can't drift from the app.
Usage: PYTHONPATH=. python deck/export_example.py"""
import json, os, tempfile
from grantscout.service import Service
from grantscout import rationale
from grantscout.rationale import BARRIER_PHRASE, money, cap1

S = Service("data", os.path.join(tempfile.mkdtemp(), "x.sqlite"))
ms = S.results()["DACS"]
m = next((x for x in ms if "specialty crop" in x.opportunity.title.lower()), None) or next(x for x in ms if x.tier == "recommend")
R = rationale.build(m, "DACS"); o = m.opportunity
plan = next((e for e in m.evidence if e.source in ("plan", "need")), None)
BRIEF = {"cost_share": "Match", "multi_state": "multi-state partners", "prerequisite": "prerequisite",
         "membership": "network members only", "narrow_applicants": "limited applicants", "limited_submission": "limited submissions",
         "pre_application": "pre-application"}
barr = [BRIEF[b.code] for b in m.blockers if b.code in BRIEF]
short = {
    "Eligible": "State governments listed" if R.criteria[0].status == "ok" else "Confirm NC qualifies",
    "Fits a priority": (plan.where if plan else f"{m.history_wins} prior awards"),
    "Low barriers": (cap1(" + ".join(dict.fromkeys(barr))) if barr else "None found"),
    "Workable deadline": "Forecast" if m.days_left is None else f"{m.days_left} days left",
    "Worth the money": cap1(money(o.award_ceiling)),
}
from grantscout.alerts import alerts_for
AL = alerts_for(S.results(), S.claims)
ev = json.load(open("data/eval_summary.json"))
json.dump({"alerts": {"count": len(AL), "within_14": sum(1 for a in AL if a.days_left is not None and a.days_left <= 14),
                      "example": next((a.message for a in AL if a.days_left is not None), "")},
           "agencies": len(S.profiles), "title": o.title, "status": R.status, "days_left": m.days_left, "line": R.line,
           "criteria": [{"name": c.name, "status": c.status, "short": short[c.name]} for c in R.criteria]},
          open("deck/example_match.json", "w"), indent=1)
print(R.status, "|", R.line)
for c in R.criteria: print(f"  {c.status:7} {c.name}: {short[c.name]}")
