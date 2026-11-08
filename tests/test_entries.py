import os, tempfile
from grantscout.service import Service


def test_manual_entry_saved_matched_and_persisted(tmp_path):
    db = str(tmp_path / "e.sqlite")
    S = Service("data", db)
    n0 = len(S.live)
    oid = S.add_entry("tester", "DACS", "Farmland Preservation and Conservation Easement Program",
                      "USDA", "Funding to purchase agricultural conservation easements and protect working farmland from development.",
                      award_ceiling=2_000_000)
    assert len(S.live) == n0 + 1
    assert S.entry_outcome(oid).get("DACS") in ("recommend", "consider")      # farmland easements fit DACS
    junk = S.add_entry("tester", "DACS", "Opera Season Sponsorship", "Arts Fund", "Tickets and sponsorship for a concert hall season.")
    assert S.entry_outcome(junk) == {}
    S2 = Service("data", db)                                                  # survives a restart
    assert len(S2.entries) == 2 and S2.entries[0][0].source == "manual" and len(S2.live) == n0 + 2
    assert S2.reference                                                       # entries never leak into the backtest reference pool
