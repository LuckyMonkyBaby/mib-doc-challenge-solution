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
