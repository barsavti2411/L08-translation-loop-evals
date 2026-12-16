"""Plot evaluation metrics across noise types and percentages for Version A/B."""

from __future__ import annotations

import argparse
import csv
import pathlib
from statistics import mean

import matplotlib.pyplot as plt

LEVELS = [0, 20, 40]


def load_rows(csv_path: pathlib.Path) -> list[dict[str, float | str]]:
    """Read CSV rows and parse numeric evaluation fields."""
    rows: list[dict[str, float | str]] = []
    with csv_path.open("r", encoding="utf-8", newline="") as fh:
        for raw in csv.DictReader(fh):
            rows.append(
                {
                    "noise": raw["noise"],
                    "level": int(float(raw["level"])),
                    "cosine_sim": float(raw["cosine_sim"]),
                    "levenshtein_sim": float(raw["levenshtein_sim"]),
                    "judge_norm": float(raw["judge_score"]) / 5.0,
                }
            )
    return rows


def series_for_noise(rows: list[dict[str, float | str]], noise_type: str) -> dict[str, list[float]]:
    """Compute mean metrics across texts at 0%, 20%, and 40% for a noise type."""
    cos_means: list[float] = []
    lev_means: list[float] = []
    judge_means: list[float] = []
    for lvl in LEVELS:
        subset = [
            r
            for r in rows
            if (lvl == 0 and r["noise"] == "none" and r["level"] == 0)
            or (lvl > 0 and r["noise"] == noise_type and r["level"] == lvl)
        ]
        if not subset:
            raise ValueError(f"No rows found for noise={noise_type}, level={lvl}")
        cos_means.append(mean(float(r["cosine_sim"]) for r in subset))
        lev_means.append(mean(float(r["levenshtein_sim"]) for r in subset))
        judge_means.append(mean(float(r["judge_norm"]) for r in subset))
    return {"cosine": cos_means, "levenshtein": lev_means, "judge": judge_means}


def build_plot(csv_path: pathlib.Path, out_path: pathlib.Path, title: str) -> None:
    """Create and save the two-panel noise degradation figure."""
    rows = load_rows(csv_path)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.8), sharey=True)

    panels = [("char", "Character Noise"), ("word", "Word Replacement Noise")]
    for ax, (noise_type, panel_title) in zip(axes, panels):
        data = series_for_noise(rows, noise_type)
        ax.plot(LEVELS, data["cosine"], marker="o", linewidth=2, label="Mean Cosine Similarity")
        ax.plot(LEVELS, data["levenshtein"], marker="s", linewidth=2, label="Mean Levenshtein Similarity")
        ax.plot(LEVELS, data["judge"], marker="^", linewidth=2, label="Mean Judge Score / 5")
        ax.set_title(panel_title)
        ax.set_xlabel("Noise Percentage (%)")
        ax.set_xticks(LEVELS)
        ax.set_xticklabels(["0%", "20%", "40%"])
        ax.set_ylim(0.0, 1.05)
        ax.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
        ax.grid(True, linestyle="--", alpha=0.4)
        ax.legend(loc="lower left", frameon=True)

    axes[0].set_ylabel("Score / Similarity (0–1)")
    fig.suptitle(title, fontsize=13, fontweight="bold")
    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description="Plot translation-loop noise results.")
    parser.add_argument("--input", default="results/A.csv", help="Input CSV path.")
    parser.add_argument("--output", default="results/noise-A.png", help="Output PNG path.")
    parser.add_argument("--title", default="Version A: Translation Loop Quality vs. Input Noise")
    args = parser.parse_args()

    build_plot(pathlib.Path(args.input), pathlib.Path(args.output), args.title)
    print(f"Saved plot to {args.output}")


if __name__ == "__main__":
    main()
