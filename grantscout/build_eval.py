"""Run the backtests and write data/eval_summary.json (the numbers shown in the app and the slides).
Usage: python -m grantscout.build_eval"""
import json, os
from datetime import date
from . import cache
from .awards import by_agency
from .agencies import load_profiles
from .backtest import backtest, exact_wins
from .coverage import backtest_coverage


def slim(rep):
    return {c: {sp: {k: v for k, v in r[sp].items() if k not in ("missed", "false_alarms", "caught")} |
                {"n_missed": len(r[sp]["missed"]), "missed_examples": r[sp]["missed"][:6],
                 "false_alarm_examples": sorted(r[sp]["false_alarms"], key=lambda x: -x[1])[:6]}
                for sp in ("tune", "test")} for c, r in rep.items()}


def main(data="data"):
    aw = by_agency(json.load(open(f"{data}/cache/awards_raw.json")))
    opps = cache.load(f"{data}/cache/hist_opps.json")
    P = load_profiles(f"{data}/agencies")
    text = backtest(opps, P, aw, use_history=False, category_prior=True)
    both = backtest(opps, P, aw, use_history=True, category_prior=True)
    raw = json.load(open(f"{data}/cache/awards_raw.json"))
    strict = exact_wins(raw, json.load(open(f"{data}/cache/award_details.json")), opps)
    strict_out = {c: {"confirmed_in_pool": len(ids), "surfaced": len([i for i in ids if i in both[c]["_matches"]])} for c, ids in strict.items()}
    out = {"built": date.today().isoformat(), "method": {
        "pool": "closed/archived opportunities posted 2022-2025 open to state governments (Simpler.Grants.gov)",
        "truth": "federal assistance awards to the agency (USAspending.gov) under the same assistance listing within 2 years of close",
        "tune_years": [2022, 2023], "test_years": [2024, 2025],
        "caveats": ["Only wins are public, so precision is a lower bound.", "Join is by program (assistance listing), not by individual application.",
                    "Plan profiles are 2025-2029 and postdate some awards.", "Test sets are small (9-19 wins per agency).",
                    "ALN-level truth credits any grant under a program the agency won, including off-topic ones, so it overstates the cost of precision gates; the strict exact-opportunity check is sparse but independent.",
                    "A funding-category prior (learned from 2022-23 wins only) removes text-only matches in categories an agency never won in; it cost no recall in either period.",
                    "The award-description resemblance cutoff (0.10) was set by eye on 12 live items and validated against the strict set."]},
        "text_only": slim(text), "text_plus_history": slim(both),
        "coverage_test": backtest_coverage(both, "test"), "strict_exact_opportunity": strict_out}
    json.dump(out, open(f"{data}/eval_summary.json", "w"), indent=1, default=str)
    return out


if __name__ == "__main__":
    main()
