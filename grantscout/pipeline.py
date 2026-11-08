from __future__ import annotations
from datetime import date
from .models import Opportunity, AgencyProfile, Match, Evidence
from .eligibility import reject_reasons, find_blockers, missing_fields, days_left
from .scoring import Scorer
from .history import History
from .feedback import FeedbackModel

# Percentile thresholds chosen on the 2022-23 tune years of the backtest, then measured on 2024-25 (see README).
RECOMMEND_Q = 0.995      # text-only recommend: top 0.5% of the reference pool
SURFACE_Q = 0.97         # text-only "consider": top 3%
from dataclasses import dataclass


@dataclass(frozen=True)
class Rules:
    min_overlap: int = 2          # distinct shared words between grant and the matched plan item
    need_phrase: bool = False     # also require >=1 shared two-word phrase (cuts generic one-word overlap)
    history_sim: float = 0.10     # a prior win counts only if the grant resembles what the agency won (award description)


CRITICAL_MISSING = ("eligibility", "cost-share", "firm deadline")


def aln_set(o: Opportunity) -> set[str]:
    return {x.split("|")[0].strip() for x in o.assistance_listings.split(";") if x.strip()}


HISTORY_Q = 0.0          # history-only matches must still score above this percentile of text similarity


def thresholds(scorer: Scorer, profiles: dict[str, AgencyProfile], reference: list[Opportunity],
               recommend_q=RECOMMEND_Q, surface_q=SURFACE_Q, history_q=HISTORY_Q) -> dict[str, tuple]:
    """Per agency: (recommend score, surface score, history floor). Broad program numbers (e.g. FDA research) cover
    unrelated grants, so a prior win alone is not enough: the text must also be at least somewhat relevant."""
    return {c: (scorer.calibrate(reference, p, recommend_q), scorer.calibrate(reference, p, surface_q),
                scorer.calibrate(reference, p, history_q) if history_q > 0 else -1.0)
            for c, p in profiles.items()}


def evaluate(o: Opportunity, profiles: dict[str, AgencyProfile], scorer: Scorer, today: date,
             th: dict[str, tuple[float, float]], history: History | None = None, rules: Rules = Rules(),
             feedback: FeedbackModel | None = None, cats: dict[str, set[str]] | None = None) -> dict[str, Match]:
    """Score one opportunity against every agency as of `today`. Returns {agency_code: Match} for surfaced ones.
    Relevance (tier) and verification (needs_verification) are separate: missing data never hides a good match,
    but it is always shown."""
    if reject_reasons(o, today):
        return {}
    blockers, missing = find_blockers(o), missing_fields(o)
    verify = [f"{b.message}: \"{b.evidence.quote[:140]}\"" if b.evidence else b.message for b in blockers if b.severity == "hard"]
    verify += [f"missing: {m}" for m in missing if m.startswith(CRITICAL_MISSING)]
    out = {}
    for code, prof in profiles.items():
        score, item, overlap = scorer.best_item(o, prof)
        rec_t, sur_t = th[code][:2]
        floor = th[code][2] if len(th[code]) > 2 else -1.0
        prior = history.prior(code, aln_set(o), today) if history else []
        if prior and score < floor:
            prior = []                                 # prior win under a broad program, but this grant is off-topic
        if prior and rules.history_sim > 0:
            sims = scorer.similarity_to_awards(o, [f"{a.program}. {a.description}" for a in prior])
            prior = [a for a, x in zip(prior, sims) if x >= rules.history_sim]
        fb_state, fb_why = feedback.program_state(code, aln_set(o)) if feedback else ("none", "")
        if feedback and item is not None:
            score = score * feedback.item_weight(code, item.id)
        if fb_state == "suppress":
            continue                                   # hidden, but the vote trail explains why
        if cats and cats.get(code) and o.funding_categories and not (set(o.funding_categories) & cats[code]):
            text_ok_blocked = True                     # text-only match in a funding category this agency has never won in
        else:
            text_ok_blocked = False
        text_ok = (item is not None and not text_ok_blocked and score >= sur_t and len(overlap) >= rules.min_overlap
                   and (not rules.need_phrase or bool(scorer.last_phrases)))
        if not (prior or text_ok or fb_state == "boost"):
            continue
        ev = []
        if item is not None and (text_ok or prior):
            g = scorer.evidence_sentence(o, item)
            if g and text_ok:
                ev.append(g)
            if text_ok:
                ev.append(Evidence("need" if item.kind == "project_need" else "plan", item.text, item.source))
        if prior:
            progs = sorted({a.program for a in prior})
            ev.append(Evidence("history", f"{prof.name} received {len(prior)} award(s) under this program "
                               f"({'; '.join(progs)[:120]}), most recent {max(a.start for a in prior)}", "USAspending.gov"))
        if fb_state == "boost":
            ev.append(Evidence("feedback", fb_why, "staff feedback"))
        via = "both" if (prior and text_ok) else ("history" if prior else ("feedback" if not text_ok else "text"))
        tier = "recommend" if (prior or fb_state == "boost" or score >= rec_t) else "consider"
        out[code] = Match(o, code, round(score, 3), tier, item, ev, blockers, missing, days_left=days_left(o, today),
                          via=via, history_wins=len(prior), needs_verification=verify)
    return out


def run(opps: list[Opportunity], profiles: dict[str, AgencyProfile], today: date, history: History | None = None,
        reference: list[Opportunity] | None = None, th: dict | None = None, rules: Rules = Rules(),
        feedback: FeedbackModel | None = None, cats: dict | None = None, fitted: dict | None = None) -> dict[str, list[Match]]:
    """`fitted` is an optional dict used as a cache for the expensive parts (scorer, thresholds); votes and claims
    don't change them, project needs do (the caller clears it)."""
    fitted = fitted if fitted is not None else {}
    if "scorer" not in fitted:
        fitted["scorer"] = Scorer((reference or []) + opps, list(profiles.values()))
    scorer = fitted["scorer"]
    if th is None:
        if "th" not in fitted:
            fitted["th"] = thresholds(scorer, profiles, reference or opps)
        th = fitted["th"]
    results: dict[str, list[Match]] = {c: [] for c in profiles}
    for o in opps:
        for code, m in evaluate(o, profiles, scorer, today, th, history, rules, feedback, cats).items():
            results[code].append(m)
    for v in results.values():
        v.sort(key=lambda m: (m.tier != "recommend", bool(m.needs_verification), -m.score))
    return results


def agency_categories(opps: list[Opportunity], positives_by_agency: dict[str, dict]) -> dict[str, set[str]]:
    """Funding categories of the grants each agency actually won (opportunity-level positives)."""
    byid = {o.id: o for o in opps}
    return {a: {c for i in pos for c in byid[i].funding_categories if i in byid} for a, pos in positives_by_agency.items()}
