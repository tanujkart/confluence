"""Scorer: TF-IDF cosine over whole-word unigrams+bigrams, sentence-level evidence. Bigrams were chosen on the
2022-23 tune years of the backtest (experiments/scorers.py). Kept behind a small interface so Azure OpenAI
embeddings can replace it without touching callers."""
from __future__ import annotations
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from .models import Opportunity, AgencyProfile, ProfileItem, Evidence
from .text import tokens, sentences


def analyzer(text: str) -> list[str]:
    w = tokens(text)
    return w + [a + "_" + b for a, b in zip(w, w[1:])]


def opp_text(o: Opportunity) -> str:
    return f"{o.title}. {o.title}. {' '.join(o.funding_categories)}. {o.summary[:2500]}"


class Scorer:
    def __init__(self, corpus: list[Opportunity], profiles: list[AgencyProfile]):
        docs = [opp_text(o) for o in corpus] + [i.text for p in profiles for i in p.items]
        self.vec = TfidfVectorizer(analyzer=analyzer, sublinear_tf=True)
        self.vec.fit(docs)
        self._item_m = {}

    def _m(self, texts):
        return self.vec.transform(texts)

    def _items(self, profile: AgencyProfile):
        if profile.code not in self._item_m or self._item_m[profile.code][0] != len(profile.items):
            self._item_m[profile.code] = (len(profile.items), self._m([i.text for i in profile.items]),
                                          np.array([i.weight for i in profile.items]))
        return self._item_m[profile.code][1:]

    def score_all(self, opps: list[Opportunity], profile: AgencyProfile):
        """Vectorized: (best score per opp, index of best profile item per opp)."""
        if not profile.items or not opps:
            return np.zeros(len(opps)), np.zeros(len(opps), dtype=int)
        im, w = self._items(profile)
        S = (self._m([opp_text(o) for o in opps]) @ im.T).toarray() * w
        return S.max(1), S.argmax(1)

    def similarity_to_awards(self, o: Opportunity, award_texts: list[str]) -> list[float]:
        if not award_texts:
            return []
        return (self._m(award_texts) @ self._m([opp_text(o)]).T).toarray().ravel().tolist()

    def calibrate(self, reference: list[Opportunity], profile: AgencyProfile, q: float) -> float:
        """Score at percentile q of a reference pool (e.g. the historical pool), so thresholds mean 'top x%'."""
        s, _ = self.score_all(reference, profile)
        return float(np.quantile(s, q))

    def best_item(self, o: Opportunity, profile: AgencyProfile):
        """(score, item, overlap_terms) for one opportunity."""
        if not profile.items:
            return 0.0, None, []
        s, k = self.score_all([o], profile)
        item = profile.items[int(k[0])]
        otok = set(tokens(opp_text(o)))
        overlap = sorted(otok & set(tokens(item.text)))
        self.last_phrases = sorted((set(analyzer(opp_text(o))) & set(analyzer(item.text))) - set(overlap))   # shared bigrams
        if item.keywords:  # optional anchor terms must appear as whole words, else the match is rejected
            if not ({t for kw in item.keywords for t in tokens(kw)} & otok):
                return 0.0, item, overlap
        return float(s[0]), item, overlap

    def evidence_sentence(self, o: Opportunity, item: ProfileItem) -> Evidence | None:
        cands = sentences(o.summary) or [o.title]
        s = (self._m(cands) @ self._m([item.text]).T).toarray().ravel()
        k = int(s.argmax())
        return Evidence("grant", o.title, "title") if s[k] <= 0 else Evidence("grant", cands[k][:300], "summary")
