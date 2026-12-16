# Product requirements · Translation robustness

## Decision

Determine whether explicit verification improves meaning retention after noisy round-trip translation. Keep the baseline unless the paired results support switching. The observed judge change was −0.20 and cosine change was −0.01099. Retain A.

## Pipeline and acceptance

- Run four English texts through five matched conditions for each version. Inject noise once with seed 42. Change only translator prompts.
- The runner dispatches four concurrent loops, reducing to two on throttling. Each translation and judgment starts in a separate temporary directory with ephemeral Codex state and ChatGPT login.
- Compute normalized edit similarity and multilingual MiniLM cosine locally. Give the judge the clean source, final English and metrics. Store all intermediate text, scores, reported usage and timing per loop. Leave unavailable costs empty.
- Persist completed JSONL records and export 20 unique CSV rows per version. Verify paired inputs and model identities before testing. Report one-sided sign-flip tests and [noise curves](results/noise-A.png).
- Draw ten blind A examples with seed 1. Accept genuine binary labels only. Compare both classifiers using confusion counts, accuracy, precision and recall. Human review remains pending.

See [reproduction and execution captures](README.md) and [test results](ab.md).
