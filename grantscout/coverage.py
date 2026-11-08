"""Coverage metrics: how much are we catching that manual monitoring would miss?
We cannot observe a real agency's manual process, so we use an explicit, stated baseline:
  MANUAL BASELINE = 'watch only the programs (assistance listings) the agency has won before'.
Anything we surface beyond that, via plan/project-need text matching, is incremental coverage. Backtest numbers
show whether that incremental coverage is real (first-time wins we would have caught)."""
from __future__ import annotations
from .models import Match


def live_coverage(results: dict[str, list[Match]]) -> dict:
    out = {}
    all_ids, new_ids = set(), set()
    for agency, ms in results.items():
        hist = [m for m in ms if m.history_wins > 0]
        new = [m for m in ms if m.history_wins == 0]
        out[agency] = {"surfaced": len(ms), "known_programs": len(hist), "new_to_agency": len(new),
                       "share_new": len(new) / len(ms) if ms else None,
                       "verify_flagged": sum(bool(m.needs_verification) for m in ms)}
        all_ids |= {m.opportunity.id for m in ms}
        new_ids |= {m.opportunity.id for m in new}
    out["_all"] = {"unique_opportunities": len(all_ids), "unique_new_to_some_agency": len(new_ids)}
    return out


def backtest_coverage(report: dict, split: str = "test") -> dict:
    """First-time wins the tool would have caught that a 'watch what you've won before' routine cannot."""
    out = {}
    for agency, r in report.items():
        x = r[split]
        out[agency] = {"wins": x["positives"], "caught": len(x["caught"]), "recall": x["recall"],
                       "first_time_wins": x["new_program_positives"], "first_time_recall": x["new_program_recall"]}
    return out
