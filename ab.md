# Paired prompt comparison

H0 states that B is no better than A. Each test uses 20 matched loops, 10,000 random sign flips (seed 0), an upper tail including ties and a plus-one correction. Paired Cohen’s dz divides the mean change by its sample standard deviation.

| Metric | A | B | B − A | p | dz | Decision at 5% |
|---|---:|---:|---:|---:|---:|---|
| Judge (1–5) | 2.15000 | 1.95000 | -0.20000 | 1.00000 | -0.3823 | Fail to reject H0 |
| Cosine | 0.75029 | 0.73930 | -0.01099 | 0.58154 | -0.0491 | Fail to reject H0 |

Judge scores use the raw 1–5 scale. Tests assume exchangeable signs under the null. Reusing four texts across conditions can violate independence. Both tests are exploratory and unadjusted.
