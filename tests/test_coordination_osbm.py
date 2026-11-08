from datetime import date
import pytest
from grantscout.models import AgencyProfile, ProfileItem
from grantscout.pipeline import run
from grantscout.coordination import corout, Claims, stamp_hint
from grantscout import osbm
from tests.test_core import opp, TODAY

FLOOD = dict(title="Flood Mitigation Assistance",
             summary="Funds flood mitigation and storm damage resilience projects for watershed and farmland. " * 3)


TH = {"DACS": (0.05, 0.03), "DEQ": (0.05, 0.03), "DOT": (0.05, 0.03)}


def _profs():
    mk = lambda c, t: AgencyProfile(c, c, [ProfileItem("i", t)])
    return {"DACS": mk("DACS", "flood control and watershed resilience on agricultural land"),
            "DEQ": mk("DEQ", "flood mitigation and watershed storm damage resilience"),
            "DOT": mk("DOT", "highway bridge maintenance and paving")}


def test_corouting_lead_partners_and_no_joint_application():
    res = run([opp(id="f", **FLOOD)], _profs(), TODAY, th=TH)
    r = corout(res)["f"]
    assert set([r.lead] + r.partners) == {"DACS", "DEQ"} and "DOT" not in r.partners
    assert "own application" in r.note


def test_pursuing_agency_becomes_lead_and_conflicts_detected():
    res = run([opp(id="f", **FLOOD)], _profs(), TODAY, th=TH)
    c = Claims()
    c.set("f", "DEQ", "pursuing", "ann")
    assert corout(res, c)["f"].lead == "DEQ"
    assert not c.conflicts()
    c.set("f", "DACS", "pursuing", "bob")
    assert c.conflicts() == {"f": ["DEQ", "DACS"]} or set(c.conflicts()["f"]) == {"DEQ", "DACS"}
    with pytest.raises(ValueError):
        c.set("f", "DACS", "bogus")


def test_stamp_hint():
    from grantscout.models import Match
    assert stamp_hint(Match(opp(summary="Funded by the Bipartisan Infrastructure Law " * 3), "X", .3, "verify"))
    assert not stamp_hint(Match(opp(), "X", .3, "verify"))


def test_osbm_prefill_and_validation():
    o = opp(funder="USDA", assistance_listings="10.311|Beginning Farmer", award_ceiling=3.5e6, cost_sharing=False,
            close_date=date(2026, 12, 4))
    d = osbm.prefill(o, "DACS")
    assert d.lines[7].value == "10.311" and d.lines[9].value == "12/04/26" and d.lines[28].value == "3,500,000"
    assert d.lines[16].value == "No" and d.lines[29].origin == "award"
    assert not d.ready_to_send() and any("line 3" in p for p in d.problems())
    for n, v in {2: "Marketing", 3: "A", 4: "919", 5: "a@x.gov", 14: "12345", 15: "123456", 19: "No", 20: "n/a",
                 21: "None", 22: "No", 23: "n/a", 24: "No", 25: "n/a", 26: "No", 27: "n/a"}.items():
        d.lines[n].value = v
    d.lines[10].value = ""   # start/end optional when source lacks them
    assert d.problems() == ["internal sign-offs not confirmed (required statement in the email)"]
    d.signoff_confirmed = True
    assert d.ready_to_send()
    d.lines[14].value = "1234"
    assert any("5 digits" in p for p in d.problems())
    assert "[HUMAN]" in d.render()


def test_lead_is_agency_with_track_record_over_higher_text_score():
    from grantscout.models import Match
    o = opp(id="z")
    hi_text = Match(o, "DEQ", 0.30, "recommend")
    track = Match(o, "NCEM", 0.05, "recommend", history_wins=9, via="history")
    r = corout({"DEQ": [hi_text], "NCEM": [track]})["z"]
    assert r.lead == "NCEM" and "won this program 9x" in r.note
