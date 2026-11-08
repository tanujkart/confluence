import os, pytest
from grantscout.service import Service

DATA = os.path.join(os.path.dirname(__file__), "..", "data")


@pytest.mark.skipif(not os.path.exists(os.path.join(DATA, "cache", "live_opps.json")), reason="no cached data")
def test_write_paths_roundtrip_and_persist(tmp_path):
    db = str(tmp_path / "t.sqlite")
    s = Service(DATA, db)
    ms = s.results()["DEQ"]
    assert ms
    m = ms[0]
    s.vote(m, "bad", "ann", "wrong_topic"); s.vote(m, "bad", "bob", "wrong_topic")
    after = {x.opportunity.id for x in s.results()["DEQ"]}
    assert m.opportunity.id not in after or m.history_wins > 0         # two rejections hide it (unless track record)
    s.claim(m.opportunity.id, "DEQ", "pursuing", "ann")
    s.add_need("DACS", "replace cold storage damaged by Helene at the western NC farmers market", "ann")
    s2 = Service(DATA, db)                                             # new process: everything persisted
    assert s2.claims.for_opp(m.opportunity.id)[0].status == "pursuing"
    assert any(i.kind == "project_need" for i in s2.profiles["DACS"].items)
    assert len(s2.store.votes()) == 2
