# Evaluation brief

## Design

Four passages × five input conditions × two prompts yielded 40 loops. Seed 42 controlled corruption before English → French only. Clean, 20% and 40% character edits, and 20% and 40% unrelated word replacements were paired across prompts. B added a professional role and silent checks of names, numbers, dates and negations. Both required translation alone.

## Results and limits

| Prompt | Judge (1–5) | MiniLM cosine | Levenshtein | Summed loop seconds |
|---|---:|---:|---:|---:|
| A | 2.15 | 0.75029 | 0.61157 | 473.21 |
| B | 1.95 | 0.73930 | 0.58505 | 470.31 |

Keep A for now. Neither [paired test](ab.md) supported B. One B output (t3, 40% character noise) reported that faithful translation was impossible. We retained it as an outcome. Cosine can miss polarity or factual errors. Character similarity penalizes paraphrases. The judge sees both metrics and may be influenced by them. Its ordinal scores lack human calibration. Four repeatedly measured passages, a single corruption seed and one generation per cell limit generalization.

## 10/90 audit

| Version | Input | Cached subset | Output | Judge input + output |
|---|---:|---:|---:|---:|
| A | 1,102,523 | 851,712 | 11,746 | 294,742 |
| B | 1,109,024 | 907,776 | 11,256 | 296,044 |

The first two completed loops per version (10%) consumed 222,991 tokens. The remaining 90% consumed 2,011,558. Across 160 calls, input accounted for 98.97% and output 1.03%. Translation used 73.56% and judging 26.44%. Cached input and reasoning are already included. The standalone probe is excluded. **Dollar costs and cost split (USD) — N/A.** Subscription-based ChatGPT usage provided no per-call charges. Parallel loop seconds overlap.

[Noise graph](results/noise-A.png) · [Verification screenshot](screenshots/loops.png) · [Analysis screenshot](screenshots/analysis.png)

## Homework

Collect ten blind labels, compare judge meaning preservation and cosine ≥ 0.85 with human decisions, then inspect false positives for changed facts. Repeat with more independent texts and seeds before changing prompts.
