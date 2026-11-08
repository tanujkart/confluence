import os
from datetime import date
import pytest
from grantscout.models import Opportunity, AgencyProfile, ProfileItem
from grantscout.text import tokens
from grantscout import eligibility as el
from grantscout.agencies import load_profiles, add_project_need
from grantscout.pipeline import run

TODAY = date(2026, 11, 7)


def opp(**kw):
    base = dict(id="x", number="N-1", title="Test", status="posted", funder="USDA", agency_code="USDA",
                summary="A long enough description of the program " * 4, eligibility_text="State governments may apply.",
                applicant_types=("state_governments",), cost_sharing=False, award_ceiling=1e6,
                close_date=date(2027, 1, 1), url="u")
    base.update(kw)
    return Opportunity(**base)


def test_whole_word_matching_regression():
    # Qualifier bug: 'rail' matched inside 'trial'. Must never happen.
    assert "rail" not in tokens("clinical trial awards")
    assert "rail" in tokens("freight rail safety")


def test_gate_closed_and_not_state():
    assert el.reject_reasons(opp(close_date=date(2026, 10, 1)), TODAY)
    assert el.reject_reasons(opp(applicant_types=("nonprofits_non_higher_education_with_501c3",),
                                 eligibility_text="Nonprofits only."), TODAY)
    assert not el.reject_reasons(opp(), TODAY)


def test_forecast_kept_and_placeholder_deadline_not_expired():
    assert not el.reject_reasons(opp(close_date=date(2099, 1, 1)), TODAY)
    assert el.days_left(opp(close_date=date(2099, 1, 1)), TODAY) is None


def test_research_award_rejected():
    assert any("research" in r for r in el.reject_reasons(opp(number="PAR-25-051", title="Research Project Grant (R01)"), TODAY))


def test_blockers_found_with_evidence():
    o = opp(eligibility_text="Applicants must partner with institutions in two or more states. A 25% match is required. "
                              "Only Vet-LIRN network member labs are eligible.")
    codes = {b.code: b for b in el.find_blockers(o)}
    assert {"multi_state", "membership"} <= set(codes)
    assert "two or more states" in codes["multi_state"].evidence.quote


def test_missing_fields_surface_unknowns():
    m = el.missing_fields(opp(eligibility_text="", cost_sharing=None, award_ceiling=None))
    assert any("eligibility" in x for x in m) and any("cost-share" in x for x in m)


TH = {"DACS": (0.1, 0.05)}


def _profiles():
    return {"DACS": AgencyProfile("DACS", "DACS", [ProfileItem("g", "plant health pest and disease protection for crops and nursery stock")])}


def test_match_has_evidence_and_unverified_not_recommended():
    good = opp(id="a", title="National Clean Plant Network",
               summary="Protects plant health by keeping nursery stock and crops free of pest and disease. " * 3)
    unknown = opp(id="b", title="Nursery plant pest disease program", eligibility_text="", cost_sharing=None,
                  summary="Protects plant health by keeping nursery stock and crops free of pest and disease. " * 3)
    other = opp(id="c", title="Freight rail safety", summary="Rail crossing grade separation and locomotive safety upgrades. " * 4)
    res = run([good, unknown, other], _profiles(), TODAY, th=TH)["DACS"]
    by = {m.opportunity.id: m for m in res}
    assert by["a"].tier == "recommend" and len(by["a"].evidence) == 2 and not by["a"].needs_verification
    # relevance and verification are separate: a relevant grant with unknown requirements stays visible, flagged
    assert by["b"].tier == "recommend" and by["b"].missing_fields
    assert any("eligibility" in v for v in by["b"].needs_verification)
    assert "c" not in by


def test_project_need_boosts_match():
    p = _profiles()
    o = opp(id="d", title="Apiary hive health", summary="Funding to monitor honey bee colony collapse and hive pests across states. " * 3)
    assert not run([o], p, TODAY, th={"DACS": (0.3, 0.2)})["DACS"]
    add_project_need(p["DACS"], "monitor honey bee hive pests and colony health")
    assert run([o], p, TODAY, th={"DACS": (0.3, 0.2)})["DACS"]


XLSX = os.path.join(os.path.dirname(__file__), "..", "grants-search-202608182008.xlsx")


@pytest.mark.skipif(not os.path.exists(XLSX), reason="starter file not present")
def test_real_file_smoke():
    from grantscout.ingest import load_xlsx
    opps = load_xlsx(XLSX)
    assert len(opps) == 1662
    profs = load_profiles(os.path.join(os.path.dirname(__file__), "..", "data", "agencies"))
    res = run(opps, profs, date(2026, 8, 18), reference=None)["DACS"]
    print([(m.tier, m.score, m.opportunity.title[:60]) for m in res[:12]])
    assert 0 < len(res) < 80   # high-quality only: never a flood


def test_clinical_trials_network_is_research():
    assert any("research" in r for r in el.reject_reasons(opp(title="HIV/AIDS Clinical Trials Network Laboratory Centers"), TODAY))


def test_other_state_title_rejected_but_nc_and_generic_kept():
    from grantscout.eligibility import names_other_state
    assert names_other_state(opp(title="2023 USDA NRCS California Conservation Cooperative Agreements")) == "California"
    assert names_other_state(opp(title="West Virginia Watershed Program")) is not None
    assert names_other_state(opp(title="North Carolina Wildfire Mitigation")) is None
    assert names_other_state(opp(title="National Clean Plant Network")) is None


def test_postal_region_tags_are_other_state():
    from grantscout.eligibility import names_other_state
    assert names_other_state(opp(title="IIJA Bureau of Land Management (AK) Wildlife Resource Management"))
    assert names_other_state(opp(title="BLM OR/WA Rangeland Resource Management"))
    assert names_other_state(opp(title="Emergency Operations Center (EOC) Grant Program")) is None


def test_nih_style_numbers_and_html_cleanup():
    from grantscout.text import clean
    assert any("research" in r for r in el.reject_reasons(opp(number="RFA-RM-28-011", title="Grassroots Rigor Projects"), TODAY))
    assert not el.reject_reasons(opp(number="USDA-AMS-TM-SCBGP-G-25-0004", title="Specialty Crop Block Grant"), TODAY)
    assert clean("<p>Hello &amp; <b>world</b></p>") == "Hello & world"
