"""Refresh the cached data: live opportunities + historical pool, then rebuild eval numbers.
Usage: PYTHONPATH=. python -m grantscout.refresh"""
from .sources import search
from . import cache
from . import build_eval


def main(data="data"):
    live = search(cache_dir=f"{data}/cache")
    cache.dump(live, f"{data}/cache/live_opps.json")
    hist = search(filters={"opportunity_status": {"one_of": ["closed", "archived"]}, "applicant_type": {"one_of": ["state_governments"]},
                           "post_date": {"start_date": "2022-01-01", "end_date": "2025-12-31"}}, max_pages=60, cache_dir=f"{data}/cache")
    cache.dump(hist, f"{data}/cache/hist_opps.json")
    print("live", len(live), "hist", len(hist))
    build_eval.main(data)
    print("eval rebuilt")


if __name__ == "__main__":
    main()
