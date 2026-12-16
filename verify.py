from ab_test import load
from noise import apply_noise
from pathlib import Path
import csv

for v in "AB":
    data=load(v)
    rows=list(csv.DictReader(open(f"results/{v}.csv")))
    assert len(rows)==20 and {r["id"] for r in rows}==set(data)
    totals=[0,0,0,0]
    for row in rows:
        r=data[row["id"]]
        original=Path(f"texts/{r['text']}.txt").read_text(encoding="utf8").strip()
        assert original==r["original"] and r["seed"]==42
        assert r["noisy"]==(apply_noise(original,r["noise"],r["level"]/100,42) if r["level"] else original)
        assert all(r[k] for k in ("fr","he","final"))
        assert int(row["judge_score"])==r["judge"]["score"] in range(1,6)
        assert type(r["judge"]["meaning_preserved"]) is bool
        for key in ("cosine_sim","levenshtein_sim"):
            assert float(row[key])==r["metrics"][key]
        for i,key in enumerate(("input_tokens","output_tokens","cached_input_tokens","reasoning_output_tokens")):
            n=sum(a["usage"][key] for a in r["agents"].values())
            totals[i]+=n
            if i<2: assert n==int(row[key])
        print(v,row["id"].ljust(13),row["judge_score"],row["cosine_sim"],row["levenshtein_sim"],row["seconds"])
    print(v,"input, output, cached, reasoning",*totals)
    print("Summed loop seconds",round(sum(r["seconds"] for r in data.values()),2))
    print("Judge tokens",sum(a["usage"]["input_tokens"]+a["usage"]["output_tokens"] for r in data.values() for a in [r["agents"]["judge"]]))
