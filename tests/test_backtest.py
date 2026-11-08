from datetime import date
from grantscout.models import AgencyProfile, ProfileItem
from grantscout.awards import Award
from grantscout.backtest import backtest, positives
from tests.test_core import opp


def award(aln, start):
    return Award("NC", aln, "p", 1e6, start, "USDA", "", "x")


def test_backtest_recall_precision_and_windows():
    plant = "Protects plant health by keeping nursery stock and crops free of pest and disease. " * 3
    o1 = opp(id="1", title="Plant pest disease program", summary=plant, assistance_listings="10.025|x", status="closed",
             post_date=date(2023, 1, 1), close_date=date(2023, 3, 1))
    o2 = opp(id="2", title="Freight rail safety", summary="Rail crossing grade separation and locomotive upgrades. " * 4,
             assistance_listings="20.999|x", post_date=date(2023, 1, 1), close_date=date(2023, 3, 1))
    o3 = opp(id="3", title="Plant pest disease early", summary=plant, assistance_listings="10.025|x",
             post_date=date(2020, 1, 1), close_date=date(2020, 3, 1))   # win in 2023 is outside this opp's window
    awards = {"A": [award("10.025", date(2023, 6, 1)), award("20.999", date(2000, 1, 1))]}
    profs = {"A": AgencyProfile("A", "A", [ProfileItem("g", "plant health pest and disease protection for crops and nursery stock")])}
    assert set(positives([o1, o2, o3], awards["A"])) == {"1"}          # o2 award predates it; o3 outside window
    r = backtest([o1, o2, o3], profs, awards, tune_years=(2020,), test_years=(2023,), use_history=False,
                 th={"A": (0.1, 0.05)})["A"]["test"]
    assert r["positives"] == 1 and r["recall"] == 1.0
    assert r["surfaced"] == 1 and r["precision_lower_bound"] == 1.0     # test years = 2023 only: o1 caught, o2 gated out
    assert r["missed"] == [] and r["false_alarms"] == []


def test_history_signal_is_leak_free_and_surfaces_known_program():
    from grantscout.history import History
    h = History({"A": [award("10.025", date(2023, 6, 1))]})
    o = opp(id="x", title="Unrelated words zebra", assistance_listings="10.025|x")
    assert len(h.prior("A", {"10.025"}, date(2023, 7, 1))) == 1
    assert h.prior("A", {"10.025"}, date(2023, 5, 1)) == []             # future awards never count as history


def test_history_requires_resemblance_to_what_was_won():
    from grantscout.history import History
    from grantscout.pipeline import run
    a = Award("NC", "93.103", "FDA RESEARCH", 1e6, date(2023, 6, 1), "FDA", "ISO 17025 accreditation for food testing laboratory", "x")
    profs = {"A": AgencyProfile("A", "A", [ProfileItem("g", "totally unrelated aquaculture")])}
    lab = opp(id="1", title="Food testing laboratory accreditation", summary="Supports food testing laboratory ISO 17025 accreditation. " * 3,
              assistance_listings="93.103|x")
    als = opp(id="2", title="Rare neurodegenerative disease studies ALS", summary="Research on amyotrophic lateral sclerosis therapies. " * 3,
              assistance_listings="93.103|x")
    got = run([lab, als], profs, date(2026, 1, 1), History({"A": [a]}), th={"A": (9, 9, -1)})["A"]
    assert [m.opportunity.id for m in got] == ["1"]      # same program number, but only the resembling grant gets credit
