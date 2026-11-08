from datetime import date
from grantscout.models import Match, Evidence, Blocker, ProfileItem
from grantscout.rationale import build, money
from tests.test_core import opp


def mk(**kw):
    o = kw.pop("o", opp(award_ceiling=1e6, cost_sharing=False, close_date=date(2027, 1, 1)))
    base = dict(opportunity=o, agency="DACS", score=.3, tier="recommend", days_left=27,
                evidence=[Evidence("plan", "plan text", "Goal 1, p.5")], blockers=[], missing_fields=[], needs_verification=[])
    base.update(kw)
    return Match(**base)


def test_money_formatting():
    assert money(3.5e6) == "up to $3.5M" and money(750000) == "up to $750K" and money(1e6) == "up to $1M" and money(None) == "award not stated"


def test_clean_match_is_apply_with_all_five_criteria():
    r = build(mk(), "DACS")
    assert r.status == "Apply" and [c.name for c in r.criteria] == ["Eligible", "Fits a priority", "Low barriers", "Workable deadline", "Worth the money"]
    assert r.line == "Fits the DACS plan (Goal 1, p.5); up to $1M, no match, closes in 27 days."
    assert all(c.status == "ok" for c in r.criteria)


def test_hard_blocker_becomes_confirm_rules_and_is_in_the_line():
    b = Blocker("multi_state", "hard", "Needs partners in multiple states", Evidence("grant", "two or more states", "eligibility"))
    r = build(mk(blockers=[b], needs_verification=["x"]), "DACS")
    assert r.status == "Confirm rules" and "Confirm: needs partners in multiple states." in r.line
    assert next(c for c in r.criteria if c.name == "Low barriers").status == "watch"


def test_missing_eligibility_text_is_surfaced_not_hidden():
    r = build(mk(missing_fields=["eligibility text (read full announcement)"]), "DACS")
    assert r.status == "Confirm rules" and "eligibility text missing" in r.line


def test_forecast_and_history_only_and_tight_deadline():
    f = build(mk(days_left=None, o=opp(is_forecast=True, close_date=None, forecast_close_date=date(2027, 5, 1))), "DACS")
    assert "forecast" in f.line and next(c for c in f.criteria if c.name == "Workable deadline").text.startswith("Forecast only")
    h = build(mk(evidence=[], history_wins=9, days_left=3), "NCEM")
    assert "has won this program 9x before" in h.line and next(c for c in h.criteria if c.name == "Workable deadline").status == "watch"


def test_money_keeps_its_unit_capitalised():
    r = build(mk(o=opp(award_ceiling=3.5e6, cost_sharing=False)), "DACS")
    assert next(c for c in r.criteria if c.name == "Worth the money").text == "Up to $3.5M"
