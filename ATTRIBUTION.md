# Attribution

This solution is derived from Zubair Jashim's public MIT-licensed
[`zubalr/mib-intake`](https://github.com/zubalr/mib-intake), initially imported
at commit `f8563c6`. The upstream Git history and root `LICENSE` are retained.

Ideas or code adapted from additional public competition entries must be added
here before shipping, together with the source repository, license, files
changed, and an experiment result showing whether the adaptation was retained.

No participant prediction file, validation answer, case-ID lookup, or hidden
answer-key value may be copied into this repository.

## Local changes

- Added `OMP_THREAD_LIMIT=1` to keep Tesseract from oversubscribing the four-CPU
  scoring allocation.
- Made JSONL publication atomic so an interrupted run cannot leave a partially
  replaced final artifact.

## Additional public MIT sources

- Adapted the general hard/soft home-world embargo idea from Marina Zarras's
  MIT-licensed
  [`mzarras/mib-doc-challenge`](https://github.com/mzarras/mib-doc-challenge),
  particularly `AUDIT.md`, `mib/extract.py`, and `mib/pipeline.py`. The code here
  is independently implemented against this repository's evidence model. World
  rules were re-measured over all 1,000 public training rows.
- Adapted the confidence-only post-ensemble architecture from Avinash Mohan's
  MIT-licensed [`mohavinash/mib-doc-challenge`](https://github.com/mohavinash/mib-doc-challenge),
  specifically `src/post_ensemble_confidence.py`. This implementation uses our
  identity-free evidence features and a separately fitted artifact; no model,
  prediction, case key, or participant artifact was copied.
