"""Historical backtest. For each past opportunity, ask: as of its post date, would we have surfaced it for an agency
that later WON that same program (same assistance listing number) within the award window?
Wins only are public, so recall is trustworthy but precision is a LOWER BOUND (a surfaced grant the agency never won
may still have been a good match)."""
from __future__ import annotations
from collections import defaultdict
from dataclasses import replace
from datetime import timedelta
from .models import Opportunity, AgencyProfile
from .awards import Award, NCEM_FUNDERS
from .scoring import Scorer
from .eligibility import names_other_state
from .pipeline import Rules, evaluate, thresholds, RECOMMEND_Q, SURFACE_Q, HISTORY_Q
from .history import History

AWARD_WINDOW_DAYS = 730      # award start within this long after the opportunity closes counts as a win from it


def alns(o: Opportunity) -> set[str]:
    return {x.split("|")[0].strip() for x in o.assistance_listings.split(";") if x.strip()}


def positives(opps: list[Opportunity], awards: list[Award]) -> dict[str, list[Award]]:
    """opportunity id -> awards it plausibly led to for this agency."""
    by_aln = defaultdict(list)
    for a in awards:
        by_aln[a.aln].append(a)
    out = {}
    for o in opps:
        if not o.post_date:
            continue
        end = (o.close_date or o.post_date) + timedelta(days=AWARD_WINDOW_DAYS)
        hits = [a for k in alns(o) for a in by_aln.get(k, []) if a.start and o.post_date <= a.start <= end]
        if hits:
            out[o.id] = hits
    return out


def backtest(opps: list[Opportunity], profiles: dict[str, AgencyProfile], awards: dict[str, list[Award]],
             tune_years=(2022, 2023), test_years=(2024, 2025), use_history: bool = True,
             recommend_q=RECOMMEND_Q, surface_q=SURFACE_Q, th: dict | None = None, rules=Rules(), feedback=None, history_q=HISTORY_Q, category_prior: bool = False) -> dict:
    """Thresholds are calibrated on tune-year opportunities ONLY, then applied to everything; results are reported
    separately for tune and test years so tuning can never grade itself."""
    opps = [o for o in opps if o.post_date and not names_other_state(o)]   # state-specific grants are not NC opportunities
    scorer = Scorer(opps, list(profiles.values()))
    tune_pool = [o for o in opps if o.post_date.year in tune_years]
    th = th or thresholds(scorer, profiles, tune_pool or opps, recommend_q, surface_q, history_q)
    hist = History(awards) if use_history else None
    cats = None
    if category_prior:   # learned from TUNE-year wins only, so test years stay untouched
        tune_ids = {o.id for o in tune_pool}
        cats = {c: {k for i, a in positives(opps, awards.get(c, [])).items() if i in tune_ids
                    for k in next(o for o in tune_pool if o.id == i).funding_categories} for c in profiles}
    surfaced: dict[str, dict] = {c: {} for c in profiles}
    for o in opps:
        asof = replace(o, status="forecasted" if o.is_forecast else "posted")   # as-of its post date it was open
        for code, m in evaluate(asof, profiles, scorer, o.post_date, th, hist, rules, feedback, cats).items():
            m.opportunity = o
            surfaced[code][o.id] = m
    byid = {o.id: o for o in opps}
    report = {}
    for code in profiles:
        pos_all = positives(opps, awards.get(code, []))
        report[code] = {"_matches": surfaced[code], "_positives": pos_all}
        for split, years in (("tune", tune_years), ("test", test_years)):
            ids = {o.id for o in opps if o.post_date.year in years}
            pos = {i: a for i, a in pos_all.items() if i in ids}
            got = {i for i in surfaced[code] if i in ids}
            hit = [i for i in pos if i in got]
            missed = [i for i in pos if i not in got]
            rec_hit = [i for i in hit if surfaced[code][i].tier == "recommend"]
            rec_all = [i for i in got if surfaced[code][i].tier == "recommend"]
            new_pos = [i for i in pos if not any(a.start and a.start < byid[i].post_date for a in pos[i]) and
                       not History(awards).prior(code, alns(byid[i]), byid[i].post_date)]
            report[code][split] = {
                "pool": len(ids), "positives": len(pos), "surfaced": len(got), "recommended": len(rec_all),
                "recall": len(hit) / len(pos) if pos else None,
                "recall_recommended": len(rec_hit) / len(pos) if pos else None,
                "precision_lower_bound": len(hit) / len(got) if got else None,
                "precision_recommended": len([i for i in rec_all if i in pos]) / len(rec_all) if rec_all else None,
                "base_rate": len(pos) / len(ids) if ids else None,
                "new_program_positives": len(new_pos),
                "new_program_recall": len([i for i in new_pos if i in got]) / len(new_pos) if new_pos else None,
                "missed": [(byid[i].title, sorted(alns(byid[i])), pos[i][0].amount) for i in missed],
                "false_alarms": [(surfaced[code][i].opportunity.title, surfaced[code][i].score, surfaced[code][i].via)
                                 for i in got if i not in pos],
                "caught": [(byid[i].title, surfaced[code][i].score, surfaced[code][i].tier, surfaced[code][i].via) for i in hit],
            }
    return report


def exact_wins(raw: dict, details: dict, opps: list[Opportunity]) -> dict[str, set[str]]:
    """STRICT truth: awards whose recipient-reported funding opportunity number matches a pulled opportunity exactly.
    Sparse (many awards report none) but independent of program-number noise."""
    real = lambda n: n and n.upper() not in ("NOT APPLICABLE", "N/A", "NONE", "")
    bynum = {o.number.strip().upper(): o.id for o in opps if o.number}
    pairs = [(k, "NCEM" if k == "DPS" else k) for k in raw]
    out = {code: set() for _, code in pairs}
    for rec, code in pairs:
        for r in raw.get(rec, []):
            d = details.get(r.get("generated_internal_id"))
            if d and real(d["opp_number"]) and d["opp_number"].strip().upper() in bynum:
                if code == "NCEM" and r.get("Awarding Sub Agency") not in NCEM_FUNDERS:
                    continue
                out[code].add(bynum[d["opp_number"].strip().upper()])
    return out
