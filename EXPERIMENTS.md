# Experiment Ledger

Every score-affecting change must be evaluated against frozen data. Record the
exact commit, configuration, input split, runtime, score components, and
catastrophic false approvals. Full-training scores are descriptive and must not
be presented as estimates of private-test performance.

`tools/make_frozen_split.py` creates the local 80/20 adjudication-stratified
gate. Because the inherited model saw all public labels, this holdout measures
variant deltas only; it is not an unbiased absolute-score estimate. Do not open
its results during iteration.

## Baseline

Inherited upstream release at `f8563c6`:

| Measure | Reported result |
| --- | ---: |
| Public training | 133.93 / 150 |
| Repeated out-of-fold | 128.53 / 150, SE 0.16 |
| Validation runtime | 2.11 seconds/PDF |

These are upstream reports and still need reproduction from this checkout with
the official Docker runner.

## E002: Model routing and subset-context audit

Official evaluator on the first 200 records of frozen development split v1:

| Variant | Extraction | Classification | Calibration | Total | CFA |
| --- | ---: | ---: | ---: | ---: | ---: |
| Shipped model, all paths | 44.13 | 68.65 | 16.44 | **129.21** | 11 |
| Deterministic policy only | 44.13 | 63.85 | 16.01 | 123.98 | 11 |
| Model only on missing-evidence paths | 44.13 | 68.65 | 16.20 | 128.98 | 11 |
| Model on missing-evidence + clean paths | 44.13 | 68.65 | 16.34 | 129.12 | 11 |

Decision routing did not change a decision and reduced calibration score. Keep
the shipped all-path model.

The CFA audit found several subset errors whose sponsors become frequency-
derived revoked IDs only in a full corpus. Replaying 200 records discarded that
context because the statistic intentionally disables itself below 400 distinct
sponsors. `tools/predict_from_cache.py` now accepts `--context-cache`; future
slice measurements must use a full-corpus cache before sponsor deltas count.

Five other CFA cases had disqualifying flags in label truth but no visible risk
page. One fee miss (`MIB-000192`) was a fully rasterized, physically blurred
receipt whose status was unreadable both visually and by OCR. These are missing
evidence, not extraction targets; do not encode their labels or case answers.

## E003: Waiver-backed fee recovery

Status: retained.

`MIB-000219` has a readable `DIP-WAIVER` code while its fee-status cell is
damaged. The policy record already trusted the waiver, but the printable field
fell back to `paid`. Treating the visible waiver as `waived` makes output and
policy evidence consistent.

Official evaluator on the same 200-record development slice:

| Measure | E002 shipped | E003 | Delta |
| --- | ---: | ---: | ---: |
| Extraction | 44.1278 | 44.1500 | **+0.0222** |
| Classification | 68.6500 | 68.6500 | 0 |
| Calibration | 16.4360 | 16.4360 | 0 |
| Total | 129.2137 | **129.2360** | **+0.0222** |
| CFA | 11 | 11 | 0 |

Verification: targeted regression test passes and fresh extraction of the real
packet produces `waived`, with both hardship and diplomatic waiver evidence
set. Scratch artifacts: `dev200-waiver.jsonl`, `dev200-waiver-eval.json`, and
`dev200-waiver-cases.jsonl`.

## E004: Do not promote `EMBARGO REVIEW` to a disqualifying flag

Status: retained.

Three false `planetary_embargo` outputs (`MIB-000067`, `MIB-000077`, and
`MIB-000178`) came from a registry status that literally read `EMBARGO REVIEW`.
That status calls for review; it does not assert the disqualifying biometric
flag. Registry review, clear, and negated statuses are now non-adverse, while an
explicit active embargo remains adverse.

The learned model's adjudication and confidence for all three cases remain
unchanged (`0.9972`); their visible adjudicator findings settle the outcomes.
Official evaluator for E003 + E004 on the same 200-record slice:

| Measure | E002 shipped | E003 + E004 | Delta |
| --- | ---: | ---: | ---: |
| Extraction | 44.1278 | **44.2833** | **+0.1556** |
| Classification | 68.6500 | 68.6500 | 0 |
| Calibration | 16.4360 | 16.4360 | 0 |
| Total | 129.2137 | **129.3693** | **+0.1556** |
| CFA | 11 | 11 | 0 |

Scratch artifacts: `dev200-e004.jsonl`, `dev200-e004-eval.json`, and
`dev200-e004-cases.jsonl`.

## E001: Runtime and artifact hardening

Status: retained, score-neutral by construction.

- Set `OMP_THREAD_LIMIT=1` alongside the existing numerical-library thread
  limits.
- Publish JSONL through a same-directory temporary file, `fsync`, and atomic
  replacement.
- Verification: unit suite passes; exact-contract runtime remains pending the
  public dataset download.

## Candidate queue

1. Census extraction failures by field and decision path from a reproduced
   baseline run.
2. Improve risk-panel and signed-note recovery using direction-asymmetric
   region OCR; new reads may deny or review aggressively but must not create an
   approval without positive clean evidence.
3. Improve fee evidence from visible receipt amount and waiver rows.
4. Refit extraction-aware confidence strictly out of fold.
5. Add perturbation and hidden-content twin tests before final validation.
