from pathlib import Path
import json
import numpy as np

def load(version):
    records = [json.loads(s) for s in Path(f"runs/log-{version}.jsonl").read_text(encoding="utf8").splitlines()]
    indexed = {r["id"]: r for r in records}
    if len(records) != 20 or len(indexed) != 20:
        raise ValueError("Expected 20 distinct loops")
    return indexed

def main():
    a, b = load("A"), load("B")
    ids = sorted(a)
    for key in ids:
        for field in ("seed", "original", "noisy"):
            if a[key][field] != b[key][field]:
                raise ValueError(f"Unmatched input {key}")
        for agent in a[key]["agents"]:
            if a[key]["agents"][agent]["model"] != b[key]["agents"][agent]["model"]:
                raise ValueError(f"Unmatched models {key}")
    signs = np.random.default_rng(0).choice([-1, 1], (10000, len(ids)))
    lines = ["# Paired prompt comparison", "",
             "H0 states that B is no better than A. Each test uses 20 matched loops, 10,000 random sign flips (seed 0), an upper tail including ties and a plus-one correction. Paired Cohen’s dz divides the mean change by its sample standard deviation.", "",
             "| Metric | A | B | B − A | p | dz | Decision at 5% |",
             "|---|---:|---:|---:|---:|---:|---|"]
    for name, group, field in [("Judge (1–5)","judge","score"), ("Cosine","metrics","cosine_sim")]:
        x,y = [np.array([data[k][group][field] for k in ids]) for data in (a,b)]
        d = y-x
        p = (1 + np.count_nonzero((signs*d).mean(axis=1) >= d.mean()-1e-12))/10001
        dz = f"{d.mean()/d.std(ddof=1):.4f}" if d.std(ddof=1) else "undefined"
        decision = "Reject H0" if p < .05 else "Fail to reject H0"
        lines.append(f"| {name} | {x.mean():.5f} | {y.mean():.5f} | {d.mean():+.5f} | {p:.5f} | {dz} | {decision} |")
    lines.extend(["", "Judge scores use the raw 1–5 scale. Tests assume exchangeable signs under the null. Reusing four texts across conditions can violate independence. Both tests are exploratory and unadjusted."])
    Path("ab.md").write_text("\n".join(lines)+"\n", encoding="utf8")
    print(*lines[4:7],sep="\n")

if __name__ == "__main__":
    main()
