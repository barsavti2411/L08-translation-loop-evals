"""Deterministic similarity metrics for translation-loop evaluation."""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
from typing import Any

import numpy as np
from rapidfuzz.distance import Levenshtein
from sentence_transformers import SentenceTransformer

DEFAULT_MODEL = "paraphrase-multilingual-MiniLM-L12-v2"


def levenshtein_similarity(original: str, candidate: str) -> float:
    """Return normalized Levenshtein similarity in [0.0, 1.0]."""
    return float(Levenshtein.normalized_similarity(original, candidate))


def compute_metrics(
    original: str,
    candidate: str,
    model_name: str = DEFAULT_MODEL,
    model: SentenceTransformer | None = None,
) -> dict[str, Any]:
    """Compute normalized Levenshtein similarity, cosine similarity, and cosine distance."""
    embedder = model or SentenceTransformer(model_name)
    embeddings = embedder.encode([original, candidate], normalize_embeddings=True)
    emb_a, emb_b = embeddings[0], embeddings[1]
    denom = float(np.linalg.norm(emb_a) * np.linalg.norm(emb_b))
    cosine_sim = float(np.dot(emb_a, emb_b) / denom) if denom else 0.0
    cosine_dist = float(1.0 - cosine_sim)
    lev_sim = levenshtein_similarity(original, candidate)

    return {
        "levenshtein_sim": round(lev_sim, 6),
        "cosine_sim": round(cosine_sim, 6),
        "cosine_dist": round(cosine_dist, 6),
    }


def _load_text(inline: str | None, file_path: str | None, positional: str | None, label: str) -> str:
    if inline is not None:
        return inline
    if file_path is not None:
        return pathlib.Path(file_path).read_text(encoding="utf-8").strip()
    if positional is not None:
        return positional
    raise ValueError(f"Missing {label} text.")


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Compute Levenshtein and embedding cosine metrics.")
    parser.add_argument("original_pos", nargs="?", help="Original text.")
    parser.add_argument("candidate_pos", nargs="?", help="Candidate/final text.")
    parser.add_argument("--original", help="Original text string.")
    parser.add_argument("--candidate", help="Candidate/final text string.")
    parser.add_argument("--original-file", help="Path to UTF-8 original text file.")
    parser.add_argument("--candidate-file", help="Path to UTF-8 candidate text file.")
    parser.add_argument("--model", default=DEFAULT_MODEL, help="SentenceTransformer model name.")
    args = parser.parse_args()

    original = _load_text(args.original, args.original_file, args.original_pos, "original")
    candidate = _load_text(args.candidate, args.candidate_file, args.candidate_pos, "candidate")

    metrics = compute_metrics(original, candidate, model_name=args.model)
    print(json.dumps(metrics, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
