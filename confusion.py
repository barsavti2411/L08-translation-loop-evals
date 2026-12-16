"""Prepare a blind sample, then evaluate only supplied binary labels."""
import csv
import random
from pathlib import Path
from ab_test import load

def main():
    data = load("A")
    sample = random.Random(1).sample(sorted(data), 10)
    path = Path("human.csv")
    if not path.exists():
        with path.open("x", encoding="utf8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["original","final","human_kept"])
            for k in sample:
                writer.writerow([data[k]["original"],data[k]["final"],""])
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    labels = []
    for k,row in zip(sample, rows, strict=True):
        if any(row[field] != data[k][field] for field in ("original","final")):
            raise ValueError("Blind sample order or content changed")
        value = row["human_kept"].strip()
        if value:
            if value not in ("0","1"):
                raise ValueError("Use 1 for kept, 0 for lost")
            labels.append((int(value),data[k]))
    if not labels:
        print("Awaiting human labels in human.csv")
        return
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1,2,figsize=(9,5),layout="constrained")
    lines = [f"# Human comparison ({len(labels)}/10 labeled)", "",
             "| Predictor | TP | FP | FN | TN | Accuracy | Precision | Recall |",
             "|---|---:|---:|---:|---:|---:|---:|---:|"]
    def ratio(n,d):
        return f"{n/d:.3f}" if d else "undefined"
    for ax,name,predict in zip(axes,["Judge meaning preserved","Cosine >= 0.85"],
                                [lambda r:r["judge"]["meaning_preserved"],
                                 lambda r:r["metrics"]["cosine_sim"] >= .85]):
        matrix = [[0,0],[0,0]]
        for truth,r in labels:
            matrix[1-truth][1-int(predict(r))] += 1
        (tp,fn),(fp,tn) = matrix
        lines.append(f"| {name} | {tp} | {fp} | {fn} | {tn} | {ratio(tp+tn,len(labels))} | {ratio(tp,tp+fp)} | {ratio(tp,tp+fn)} |")
        ax.imshow(matrix,cmap="Blues",vmin=0,vmax=len(labels))
        ax.set(title=name, ylabel="Human", xlabel=(
            f"Predicted\nAccuracy {ratio(tp+tn,len(labels))}    "
            f"Precision {ratio(tp,tp+fp)}    Recall {ratio(tp,tp+fn)}"))
        ax.set_xticks([0,1],["Kept","Lost"])
        ax.set_yticks([0,1],["Kept","Lost"])
        for i in range(2):
            for j in range(2):
                label = (("TP","FN"),("FP","TN"))[i][j]
                ax.text(j,i,f"{label}\n{matrix[i][j]}",ha="center",va="center",color="white" if matrix[i][j]>len(labels)/2 else "black")
    Path("confusion.md").write_text("\n".join(lines)+"\n",encoding="utf8")
    fig.savefig("confusion.png",dpi=150)
    print("\n".join(lines))

if __name__ == "__main__":
    main()
