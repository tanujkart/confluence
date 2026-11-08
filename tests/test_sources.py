import json, os
from datetime import date
from grantscout.sources import to_opportunity, load_key

FIX = os.path.join(os.path.dirname(__file__), "fixtures", "simpler_search_sample.json")


def test_mapping_from_recorded_response():
    rows = json.load(open(FIX))["data"]
    opps = [to_opportunity(r) for r in rows]
    o = opps[0]
    assert o.source == "simpler_grants_gov" and o.url.endswith(o.id)
    assert o.close_date == date(2026, 11, 10) and o.cost_sharing is False
    assert o.assistance_listings.startswith("93.866|")
    assert "public_and_state_institutions_of_higher_education" in o.applicant_types


def test_load_key_trims_spaces_around_equals(tmp_path, monkeypatch):
    monkeypatch.delenv("SIMPLER_GRANTS_API_KEY", raising=False)
    f = tmp_path / ".env"
    f.write_text("SIMPLER_GRANTS_API_KEY = abc123 \n")
    assert load_key(str(f)) == "abc123"


def test_json_cache_roundtrip(tmp_path):
    from grantscout import cache
    opps = [to_opportunity(r) for r in json.load(open(FIX))["data"]]
    p = str(tmp_path / "c.json")
    cache.dump(opps, p)
    assert cache.load(p) == opps
