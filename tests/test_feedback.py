import pytest
from datetime import date
from grantscout.models import AgencyProfile, ProfileItem, Match
from grantscout.feedback import FeedbackStore, FeedbackModel
from grantscout.pipeline import run
from tests.test_core import opp, TODAY

PLANT = "Protects plant health by keeping nursery stock and crops free of pest and disease. " * 3
TH = {"A": (0.1, 0.05)}


def profs():
    return {"A": AgencyProfile("A", "A", [ProfileItem("g", "plant health pest and disease protection for crops and nursery stock")])}


def mk(i, aln="10.025|x"):
    return opp(id=i, title="Plant pest disease program", summary=PLANT, assistance_listings=aln)


def test_validation():
    s = FeedbackStore()
    m = Match(mk("1"), "A", .3, "recommend", profs()["A"].items[0])
    with pytest.raises(ValueError):
        s.vote(m, "meh", "ann")
    with pytest.raises(ValueError):
        s.vote(m, "bad", "ann", reason="because")


def test_bad_votes_suppress_program_and_good_votes_boost():
    s = FeedbackStore()
    item = profs()["A"].items[0]
    for who, opp_id in (("ann", "1"), ("bob", "2")):
        s.vote(Match(mk(opp_id), "A", .3, "recommend", item), "bad", who, "wrong_topic")
    model = FeedbackModel(s.votes())
    assert run([mk("3")], profs(), TODAY, th=TH, feedback=model)["A"] == []        # suppressed
    assert run([mk("3")], profs(), TODAY, th=TH)["A"]                               # without feedback: surfaced
    s2 = FeedbackStore(); s2.vote(Match(mk("1", "99.999|y"), "A", .3, "recommend", item), "good", "ann")
    boosted = run([opp(id="9", title="Zebra unrelated", summary="nothing alike here at all " * 5, assistance_listings="99.999|y")],
                  profs(), TODAY, th=TH, feedback=FeedbackModel(s2.votes()))["A"]
    assert boosted and boosted[0].via == "feedback" and boosted[0].evidence[-1].where == "staff feedback"


def test_item_weight_bounded_and_needs_enough_votes():
    s = FeedbackStore(); item = profs()["A"].items[0]
    for k in range(2):
        s.vote(Match(mk(str(k), f"1.{k}|x"), "A", .3, "recommend", item), "bad", f"u{k}", "wrong_topic")
    assert FeedbackModel(s.votes()).item_weight("A", "g") == 1.0                    # 2 votes: not enough evidence
    for k in range(2, 40):
        s.vote(Match(mk(str(k), f"1.{k}|x"), "A", .3, "recommend", item), "bad", f"u{k}", "wrong_topic")
    assert FeedbackModel(s.votes()).item_weight("A", "g") == pytest.approx(0.5 + 0.0, abs=0.06) or \
        0.5 <= FeedbackModel(s.votes()).item_weight("A", "g") < 0.6


def test_category_prior_blocks_text_only_match_in_unseen_category_but_not_history():
    from grantscout.history import History
    from grantscout.awards import Award
    o = opp(id="c", title="Plant pest disease program", summary=PLANT, assistance_listings="10.025|x",
            funding_categories=("income_security",))
    cats = {"A": {"agriculture", "environment"}}
    assert run([o], profs(), TODAY, th=TH, cats=cats)["A"] == []                          # text-only, wrong category
    assert run([mk("d")], profs(), TODAY, th=TH, cats=cats)["A"]                           # no category info: never blocked
    ok = opp(id="e", title="Plant pest disease program", summary=PLANT, funding_categories=("agriculture",))
    assert run([ok], profs(), TODAY, th=TH, cats=cats)["A"]                                # category the agency has won in
    h = History({"A": [Award("NC", "10.025", "PLANT", 1e6, date(2023, 6, 1), "USDA", "plant pest disease program nursery", "x")]})
    assert run([o], profs(), TODAY, history=h, th=TH, cats=cats)["A"]                      # track record overrides the prior
