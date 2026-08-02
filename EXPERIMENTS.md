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

## E005: Full-corpus context reproduction

Status: retained as the comparison baseline for subsequent full-train deltas.

The final extraction cache contains all 1,000 packets, zero failures, and was
built in 2,831 seconds (`2.83 s/PDF`). Full-context replay confirms that the
original 200-case cache understated sponsor-derived denials:

| Measure | 200-case local context | 200-case full context | Delta |
| --- | ---: | ---: | ---: |
| Extraction | 44.1278 | 44.2611 | +0.1333 |
| Classification | 68.6500 | 70.4500 | **+1.8000** |
| Calibration | 16.4360 | 16.7555 | **+0.3195** |
| Total | 129.2137 | **131.4666** | **+2.2528** |
| CFA | 11 | **8** | **-3** |

The first full 1,000-case reproduction with E003/E004 scores **133.4197**:
44.2011 extraction, 72.2900 classification, 16.9286 calibration, and 22
catastrophic false approvals. This local Tesseract run is descriptive until the
exact Docker contract can be reproduced.

Scratch artifacts: `cache-train-full.pkl`, `e005-full-train*.json*`, and
`e005-dev200-full-context*.json*`.

## E006: Recover a clipped `Fee Status` label

Status: retained.

The visibly readable receipt in `MIB-000478` OCRs as
`'ee Status: unpaid`; the missing leading `F` prevented label matching and sent
the packet to the `fee_unknown` approval path. A narrow two-word OCR alias now
recovers the field without broadening free-text fee matching.

Fresh extraction changes this case from false `APPROVED` at confidence 0.6611
to correct `DENIED` at 0.8873. Official full-training delta:

| Measure | E005 | E006 | Delta |
| --- | ---: | ---: | ---: |
| Extraction | 44.2011 | 44.2056 | +0.0044 |
| Classification | 72.2900 | 72.4100 | **+0.1200** |
| Calibration | 16.9286 | 16.9455 | **+0.0170** |
| Total | 133.4197 | **133.5611** | **+0.1414** |
| CFA | 22 | **21** | **-1** |

Scratch artifacts: `e006-full-train.jsonl`, `e006-full-train-eval.json`, and
`e006-full-train-cases.jsonl`.

## E007: Visible home-world embargo recovery

Status: retained.

Public MIT submissions identified a recurring world-level embargo rule. We
independently audited the complete public corpus before implementation:
`Eris Relay` is 18/18 DENIED with `planetary_embargo`, `TRAPPIST-1e` is 32/32,
and all 51 non-DIP `Wolf-1061c` packets are DENIED. Wolf diplomats are mixed,
so the diplomatic exemption is preserved and no planetary output flag is
invented for Wolf.

The stale-cache joint simulation result was **134.7167**: 44.2944 extraction,
73.3100 classification, 17.1123 calibration, and 16 catastrophic false approvals.
This is +1.1556 points and -5 catastrophic false approvals from E006.

## E008: Concrete staleness outranks review-only evidence

Status: retained.

The policy manual's readable >180-day arrival denial was evaluated below a
weaker `illegible_biometrics` review flag. All 36 public non-DIP stale packets
are DENIED; moving that concrete adverse evidence above review-only flags fixes
the two remaining affected false reviews while preserving the diplomatic-note
exception.

Joint with E007, the stale-cache simulation scores **134.8549**: 44.2944
extraction, 73.4300 classification, 17.1305 calibration, and 16 catastrophic
false approvals. Scratch artifacts: `e008-full-train*.json*`.

## E009: SAMPLE-page output-only fills

Status: rejected.

The experiment kept visible values read from a `SAMPLE DENIAL`-watermarked scan
in a separate low-trust channel. They could replace a modal serialization
fallback but never enter resolved evidence, `Record`, flags, or adjudication.
The full 1,000-PDF cache rebuild completed with zero failures, but this
Tesseract reader recovered zero usable values through the quarantined channel.
The code was removed rather than shipping an unproductive second path.

## E010: Fresh full-cache verification and model refit

Status: old adjudicator retained; refit rejected.

A complete post-change extraction rebuilt all 1,000 packets with zero failures
in 1,832 seconds (1.83 s/PDF). Replaying the shipped adjudicator scores
**134.2090**: 44.2811 extraction, 72.9500 classification, 16.9779 calibration,
and 16 catastrophic false approvals. This is the trustworthy current local
measurement; E007/E008 used a stale cache plus targeted evidence mutations and
therefore remain useful deltas rather than a release score.

The adjudicator was retrained on the fresh cache. Repeated 5x5-fold selection
estimated +0.86 on its trainable subset, but the full official replay fell to
130.0082 with 20 catastrophic false approvals. The new artifact was rejected;
`policy/adjudicator.joblib` remains unchanged.

## E011: Identity-free post-decision confidence

Status: retained.

An HGB correctness model runs after every decision stage and may change only
`confidence`. Case IDs, filenames, free-form applicant names, and sponsor IDs
are excluded. Five-fold calibration improves Brier 0.075552 -> 0.062828
(calibration 16.9779 -> 17.4869). The full fitted replay scores **135.1574**,
up +0.9484 from E010, with all non-confidence fields byte-identical.

## E012/E013: Selective RapidOCR and trust quarantine

Status: rejected.

Broad RapidOCR was rejected at 5.18 s/PDF on eight oversubscribed workers. An
applicant-gated version runs only on identity-bearing scan pages where
Tesseract did not recover the applicant. Promoting those reads into evidence
improved extraction but lost -0.282 total and added one CFA, so that design was
rejected. A second version placed every RapidOCR read in an output-only channel
that never reached `Record`, risk flags, features, or adjudication.

On a matched 200-case slice with full-corpus context it runs in 4.14 s/PDF with
zero failures and scores 134.3045 versus 133.4312 for the Tesseract cache:
+0.1056 extraction, +0.6000 classification, +0.1677 calibration, +0.8733 total,
and no CFA change. Classification/calibration include fresh-OCR variance, so a
full 1,000-case run is required before claiming that delta.

The required full 1,000-case four-worker rehearsal completed with zero failures
but took 83,219 seconds (83.22 s/PDF), catastrophically beyond both the 6-second
average and 90-minute total limits. All RapidOCR code and dependencies were
removed. The 200-case result was a misleading warm-cache/runtime sample and is
not part of the submission.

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
