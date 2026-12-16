"""Helpers for running isolated Codex translation loops, logging, and checkpointing."""

from __future__ import annotations

import csv
import json
import pathlib
import re
import subprocess
import tempfile
import threading
import time
from typing import Any

from sentence_transformers import SentenceTransformer

from judge_tools import DEFAULT_MODEL, compute_metrics
from noise import apply_noise

CSV_FIELDS = [
    "id",
    "text",
    "noise",
    "level",
    "cosine_sim",
    "levenshtein_sim",
    "judge_score",
    "meaning_preserved",
    "input_tokens",
    "output_tokens",
    "cost_usd",
    "seconds",
]

CONDITIONS: list[tuple[str, int]] = [
    ("none", 0),
    ("char", 20),
    ("char", 40),
    ("word", 20),
    ("word", 40),
]

TEXT_IDS: list[str] = ["t1", "t2", "t3", "t4"]

RATE_LIMIT_RE = re.compile(r"(429|rate[ _-]?limit|resource_exhausted|quota)", re.IGNORECASE)


class RateLimitError(RuntimeError):
    """Raised when Codex signals a rate limit or quota throttle."""


def run_codex(prompt: str, model: str) -> dict[str, Any]:
    import os
    import shutil

    env = {k:v for k,v in os.environ.items() if k not in ("OPENAI_API_KEY","CODEX_API_KEY")}
    cli = shutil.which("codex.cmd" if os.name == "nt" else "codex")
    auth = subprocess.run([cli,"login","status"], capture_output=True, env=env)
    if b"Logged in using ChatGPT" not in auth.stdout + auth.stderr:
        raise RuntimeError("ChatGPT login required")
    started = time.perf_counter()
    with tempfile.TemporaryDirectory() as temp:
        res = subprocess.run(
            [cli,"exec","--ignore-user-config","--ephemeral","--skip-git-repo-check",
             "-s","read-only","-m",model,"--json","-"],
            cwd=temp, input=prompt.encode(), capture_output=True, env=env, timeout=240)
    events = [json.loads(line) for line in res.stdout.splitlines() if line.strip()]
    if res.returncode or not events or events[-1]["type"] != "turn.completed":
        error = (res.stderr + res.stdout).decode(errors="replace")[-800:]
        raise (RateLimitError if RATE_LIMIT_RE.search(error) else RuntimeError)(error)
    messages = [e["item"]["text"] for e in events if e["type"]=="item.completed"
                and e["item"]["type"]=="agent_message"]
    return {"response": messages[-1].strip(), "model":model, "cost_usd":None,
            "duration_seconds":round(time.perf_counter()-started,3),
            "usage":events[-1]["usage"]}


def parse_judge_json(raw: str) -> dict[str, Any]:
    """Parse JSON emitted by the judge agent, stripping optional markdown fences."""
    text = raw.strip()
    match = re.match(r"^```(?:json)?\s*(.*?)\s*```$", text, flags=re.DOTALL)
    if match:
        text = match.group(1).strip()
    return json.loads(text)


def load_checkpoints(jsonl_path: pathlib.Path) -> dict[str, dict[str, Any]]:
    """Load completed loop records keyed by loop id."""
    completed: dict[str, dict[str, Any]] = {}
    if not jsonl_path.exists():
        return completed
    for line in jsonl_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        record = json.loads(line)
        if record.get("id") and record.get("judge") and record.get("final"):
            completed[record["id"]] = record
    return completed


def append_jsonl(jsonl_path: pathlib.Path, record: dict[str, Any], lock: threading.Lock) -> None:
    """Thread-safe append and flush of one JSONL checkpoint line."""
    line = json.dumps(record, ensure_ascii=False) + "\n"
    with lock:
        jsonl_path.parent.mkdir(parents=True, exist_ok=True)
        with jsonl_path.open("a", encoding="utf-8") as fh:
            fh.write(line)
            fh.flush()


def _sum_usage(agents: dict[str, dict[str, Any]], key: str) -> int | str:
    vals = [agent.get("usage", {}).get(key) for agent in agents.values()]
    if any(v is None for v in vals):
        return ""
    return int(sum(vals))


def execute_single_loop(
    text_id: str,
    noise: str,
    level: int,
    seed: int,
    prompts: dict[str, str],
    translator_model: str,
    judge_model: str,
    embedder: SentenceTransformer,
    embed_lock: threading.Lock,
) -> dict[str, Any]:
    """Run one complete EN -> FR -> HE -> EN -> Judge loop and return its full log record."""
    t0 = time.perf_counter()
    loop_id = f"{text_id}-{noise}-{level}"
    original = pathlib.Path(f"texts/{text_id}.txt").read_text(encoding="utf-8").strip()
    noisy = original if noise == "none" else apply_noise(original, noise, level / 100.0, seed=seed)

    fr_res = run_codex(f"{prompts['fr']}\n\n{noisy}", model=translator_model)
    he_res = run_codex(f"{prompts['he']}\n\n{fr_res['response']}", model=translator_model)
    en_res = run_codex(f"{prompts['en']}\n\n{he_res['response']}", model=translator_model)
    final_text = en_res["response"]

    with embed_lock:
        metrics = compute_metrics(original, final_text, model_name=DEFAULT_MODEL, model=embedder)

    judge_input = (
        f"{prompts['judge']}\n\n"
        f"Original: {original}\n"
        f"Final: {final_text}\n"
        f"Metrics: cosine_sim={metrics['cosine_sim']}, levenshtein_sim={metrics['levenshtein_sim']}\n"
    )
    judge_res = run_codex(judge_input, model=judge_model)
    judge_parsed = parse_judge_json(judge_res["response"])

    elapsed = round(time.perf_counter() - t0, 3)
    agents = {
        "translator_fr": {k: v for k, v in fr_res.items() if k != "response"},
        "translator_he": {k: v for k, v in he_res.items() if k != "response"},
        "translator_en": {k: v for k, v in en_res.items() if k != "response"},
        "judge": {k: v for k, v in judge_res.items() if k != "response"},
    }
    return {
        "id": loop_id,
        "text": text_id,
        "noise": noise,
        "level": level,
        "seed": seed,
        "original": original,
        "noisy": noisy,
        "fr": fr_res["response"],
        "he": he_res["response"],
        "final": final_text,
        "metrics": metrics,
        "judge": judge_parsed,
        "agents": agents,
        "cost_usd": None,
        "seconds": elapsed,
    }


def write_csv_from_records(csv_path: pathlib.Path, records: list[dict[str, Any]]) -> None:
    """Write sorted evaluation records to CSV without fabricating missing usage fields."""
    order = {f"{t}-{n}-{lvl}": idx for idx, (t, (n, lvl)) in enumerate((t, c) for t in TEXT_IDS for c in CONDITIONS)}
    ordered = sorted(records, key=lambda r: order.get(r["id"], 9999))
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    with csv_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=CSV_FIELDS)
        writer.writeheader()
        for rec in ordered:
            metrics = rec["metrics"]
            judge = rec["judge"]
            agents = rec["agents"]
            writer.writerow(
                {
                    "id": rec["id"],
                    "text": rec["text"],
                    "noise": rec["noise"],
                    "level": rec["level"],
                    "cosine_sim": metrics["cosine_sim"],
                    "levenshtein_sim": metrics["levenshtein_sim"],
                    "judge_score": judge["score"],
                    "meaning_preserved": judge["meaning_preserved"],
                    "input_tokens": _sum_usage(agents, "input_tokens"),
                    "output_tokens": _sum_usage(agents, "output_tokens"),
                    "cost_usd": "",
                    "seconds": rec["seconds"],
                }
            )
