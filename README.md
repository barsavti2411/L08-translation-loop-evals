# Translation loop evaluations

Can a professional translation prompt protect facts when the input is damaged? Across 20 matched pairs, **B showed no improvement**. Mean judge score fell from 2.15 to 1.95 out of 5 and cosine from 0.75029 to 0.73930. The one-sided p-values were 1.00000 and 0.58154. These tests do not establish that B is worse.

![Mean scores by noise mechanism and probability](results/noise-A.png)

**Dollar costs (USD) — N/A.** Subscription-based ChatGPT usage provided token counts without per-call charges. Blank CSV costs and null log costs mean unavailable.

## Two findings from A

1. Word replacement caused larger losses at 40%. Mean cosine was 0.458 for word noise versus 0.712 for character noise. The corresponding judge scores were 1.00 and 1.75 out of 5.
2. At 20% character noise cosine remained high at 0.912 while the judge fell from 4.25 to 2.50. In t2 the annual interview schedule disappeared despite cosine of 0.964.

## Blind human evaluation

The judge’s meaning-preserved flag and cosine ≥ 0.85 each matched all ten [blind human labels](human.csv) from A. Each had 3 true positives, 7 true negatives and no errors. Accuracy, precision and recall were all 100% for both methods. All three positives were clean inputs, so this sample cannot show how well either method recognizes preserved meaning under noise.

| Predictor | TP | FP | FN | TN | Accuracy | Precision | Recall |
|---|---:|---:|---:|---:|---:|---:|---:|
| Judge meaning preserved | 3 | 0 | 0 | 7 | 1.000 | 1.000 | 1.000 |
| Cosine >= 0.85 | 3 | 0 | 0 | 7 | 1.000 | 1.000 | 1.000 |

![Confusion matrices for the judge and cosine](confusion.png)

## Architecture

Four [English passages](texts) pass through seeded noise once, then English → French → Hebrew → English. Each translator sees only its own instructions and immediate input. Three ephemeral read-only Codex calls use gpt-6-luna. A fourth uses gpt-6-astra to evaluate the clean original, final and local metrics. [A](versions/A) uses the baseline [agents](agents). [B](versions/B) changes only translator instructions. Both use the [same judge](versions/judge.md).

[Design](PRD.md) · [Evaluation and audit](evals.md) · [Paired tests](ab.md) · [A CSV](results/A.csv) · [B CSV](results/B.csv) · [A log](runs/log-A.jsonl) · [B log](runs/log-B.jsonl)

## Reproduce

Use Python 3.13 and uv. From the repository root run the following to verify and analyze the saved experiments. The blind sheet is created only when absent.

    uv sync --locked
    uv run python verify.py
    uv run python plot.py
    uv run python ab_test.py
    uv run python confusion.py

For generation, install Codex CLI, sign in with ChatGPT and allow the initial MiniLM download. These commands resume valid checkpoints. For a fresh run use a separate checkout and move both logs and human.csv aside there first. Model responses can vary. No API key is needed.

    codex login
    uv run python run_loop.py --version A --seed 42 --workers 4
    uv run python run_loop.py --version B --seed 42 --workers 4

The committed sheet contains ten labels in sample order (seed 1). A 1 means preserved and a 0 means lost. Running confusion.py reproduces the [comparison report](confusion.md) and graph from these labels.

## Execution screenshots

The verification window shows version, loop, judge, cosine, Levenshtein and seconds. The analysis capture precedes labeling. The last capture shows the completed evaluation.

![Verification output](screenshots/loops.png)
![Paired tests and plotting before human review](screenshots/analysis.png)
![Final human comparison output](screenshots/confusion.png)
