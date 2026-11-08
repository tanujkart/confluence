from datetime import date
from grantscout.models import Match
from grantscout.alerts import alerts_for, level_for, digest
from grantscout.coordination import Claims
from grantscout.coverage import live_coverage
from tests.test_core import opp


def m(agency, days, **kw):
    return Match(opp(id=f"o{days}{agency}", title=f"Grant {days}"), agency, .3, "recommend", days_left=days, **kw)


def test_levels():
    assert level_for(1) == "URGENT" and level_for(10) == "HIGH" and level_for(25) == "NOTICE" and level_for(90) is None


def test_alert_messages_and_ordering():
    res = {"A": [m("A", 10), m("A", 2, needs_verification=["missing: eligibility"]), m("A", 200)]}
    al = alerts_for(res)
    assert [a.days_left for a in al] == [2, 10]                      # 200 days: no alert yet
    assert al[0].level == "URGENT" and "closes in 2 days" in al[0].message and "unverified" in al[0].message
    assert "nobody on the team has claimed it" in al[1].message


def test_claimed_and_applied_are_handled():
    res = {"A": [m("A", 5)], "B": [m("B", 5)]}
    c = Claims()
    c.set(res["A"][0].opportunity.id, "A", "applied")
    c.set(res["B"][0].opportunity.id, "A", "pursuing")
    al = alerts_for(res, c)
    assert all(a.agency != "A" for a in al)                           # applied: quiet
    assert "A is already pursuing" in al[0].message


def test_forecast_alert_and_coverage():
    f = Match(opp(id="f", is_forecast=True, status="forecasted", close_date=None, forecast_close_date=date(2027, 5, 1)),
              "A", .3, "consider", days_left=None)
    assert alerts_for({"A": [f]})[0].level == "FORECAST"
    cov = live_coverage({"A": [m("A", 5, history_wins=3), m("A", 6)]})
    assert cov["A"]["known_programs"] == 1 and cov["A"]["new_to_agency"] == 1 and cov["A"]["share_new"] == 0.5
