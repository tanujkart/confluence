# Confluence

Finds federal grants that NC state agencies can actually apply for, explains each recommendation with quotes from
the grant and the agency's own strategic plan, flags requirements that could sink an application, coordinates across
agencies, and prepares the OSBM notification draft. Humans make every final decision.

## Run it

```
pip install -r requirements.txt
cp .env.example .env            # add SIMPLER_GRANTS_API_KEY (free, via simpler.grants.gov/developer)
streamlit run app.py            # UI
python -m pytest -q             # tests
PYTHONPATH=. python -m grantscout.build_eval   # rebuild accuracy numbers (data/eval_summary.json)
```

Deploying to Azure: see `docs/AZURE.md` (`infra/package.sh`, `infra/deploy.sh`, `Dockerfile`).

## Pipeline (each module is independent and tested)

| Module | Job |
|---|---|
| `sources.py`, `ingest.py` | Normalize Simpler.Grants.gov API / starter xlsx into `Opportunity` |
| `agencies.py`, `data/agencies/*.yaml` | Agency profiles: verbatim strategic-plan quotes with page citations + employee project needs |
| `eligibility.py` | Deterministic gates (closed, not state-eligible, research, other-state) and blocker detection with quoted evidence; lists unverified requirements |
| `scoring.py`, `pipeline.py` | Text match (TF-IDF uni+bigrams), award-history signal, percentile-calibrated thresholds, evidence trail |
| `history.py`, `awards.py` | USAspending.gov awards each agency actually won (public ground truth + a "track record" signal) |
| `coordination.py` | Co-routing (lead + partners, never a "joint application"), claim tracker, duplicate-effort detection |
| `alerts.py` | Deadline-aware alerts ("closes in 10 days") that respect claims and verification gaps |
| `feedback.py` | Good/bad votes with reasons; bounded, explainable adjustments |
| `coverage.py`, `backtest.py`, `build_eval.py` | Coverage metrics and the held-out historical backtest |
| `osbm.py` | Prefilled draft of OSBM's 31-line Notification of Grant Application/Awards; human-only lines left blank; format validation |
| `service.py`, `app.py` | Service layer and Streamlit UI (light theme in `.streamlit/config.toml`) |
| `cache.py`, `refresh.py` | Portable JSON data caches and the one-command data refresh |

## Design rules we hold ourselves to

* Relevance and verification are separate: a missing requirement never hides a good match, but it is always shown.
* Every plan quote must appear verbatim in the source PDF (`tests/test_plans.py`).
* Thresholds are tuned on 2022-23 only and reported on held-out 2024-25. We do not grade tuning on its own data.
* Nothing is sent to OSBM or anyone else from the tool. It drafts; a person sends.
* STAMP (OSBM's State Technical Assistance and Match Program) covers BIL/CHIPS/IRA funding only and has no joint-agency
  application. We show a "possible STAMP scope" hint and co-route; each agency files its own request.

## Known limits (say these out loud)

* Only awards (wins) are public, so backtest precision is a lower bound. The join is by program, not by application.
* Plan profiles are 2025-2029 and postdate some awards. Test sets are small (9-19 wins per agency).
* Program-number history can mislead for broad programs (e.g. FDA research covers unrelated grants); see `experiments/`.
* Staff feedback numbers in the experiments are simulated from award outcomes, not from real users.
* Eligibility parsing is regex-based and can miss unusual phrasing; the "verify" list exists for that reason.
