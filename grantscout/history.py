"""Award history: what each agency has already won, by assistance listing number (ALN).
Only awards dated BEFORE the as-of date count, so backtests cannot leak the future."""
from __future__ import annotations
from collections import defaultdict
from datetime import date
from .awards import Award


class History:
    def __init__(self, awards: dict[str, list[Award]]):
        self.by: dict[str, dict[str, list[Award]]] = {c: defaultdict(list) for c in awards}
        for c, aws in awards.items():
            for a in aws:
                if a.start:
                    self.by[c][a.aln].append(a)

    def prior(self, agency: str, alns: set[str], asof: date) -> list[Award]:
        return [a for k in alns for a in self.by.get(agency, {}).get(k, []) if a.start < asof]
