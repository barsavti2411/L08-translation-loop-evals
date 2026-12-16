# Product requirements · Translation robustness

## Decision

Determine whether explicit verification improves meaning retention after noisy round-trip translation. Keep the baseline unless the paired results support switching. The observed judge change was −0.20 and cosine change was −0.01099. Retain A.

## Pipeline and acceptance

- Run four English texts through five matched conditions for each version. Inject noise once with seed 42. Change only translator prompts.
- The runner dispatches four concurrent loops, reducing to two on throttling. Each translation and judgment starts in a separate temporary directory with ephemeral Codex state and ChatGPT login.
- Compute normalized edit similarity and multilingual MiniLM cosine locally. Give the judge the clean source, final English and metrics. Store all intermediate text, scores, reported usage and timing per loop. Leave unavailable costs empty.
- Persist completed JSONL records and export 20 unique CSV rows per version. Verify paired inputs and model identities before testing. Report one-sided sign-flip tests and [noise curves](results/noise-A.png).
- Draw ten blind A examples with seed 1. Accept genuine binary labels only. Compare both classifiers using confusion counts, accuracy, precision and recall.

## Submission evidence

All 40 loops completed. Mean judge scores were 2.15 for A and 1.95 for B. Mean cosine was 0.75029 and 0.73930 respectively. Neither [paired test](ab.md) supported switching. Dollar costs are N/A under subscription-based usage. See the [token audit](evals.md).

The judge’s meaning-preserved flag and cosine ≥ 0.85 each matched all ten [blind human labels](human.csv) from A. Each had 3 true positives, 7 true negatives and no errors. Accuracy, precision and recall were all 100% for both methods. All three positives were clean inputs, so this sample cannot show how well either method recognizes preserved meaning under noise.

[Human comparison](confusion.md) · [Matrices](confusion.png) · [Execution screenshot](screenshots/confusion.png)

[Verification screenshot](screenshots/loops.png) · [Analysis screenshot](screenshots/analysis.png) · [Reproduction instructions](README.md)
