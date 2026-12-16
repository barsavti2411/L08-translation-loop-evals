"""Execute translation-loop evaluation matrix for version A or B."""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import pathlib
import sys
import threading
import time

from sentence_transformers import SentenceTransformer

from judge_tools import DEFAULT_MODEL
from translation_loop_evals.loop_runner import (
    CONDITIONS,
    RateLimitError,
    TEXT_IDS,
    append_jsonl,
    execute_single_loop,
    load_checkpoints,
    write_csv_from_records,
)


def load_prompts(version: str) -> dict[str, str]:
    """Load saved translator prompts for the given version and the fixed judge prompt."""
    vdir = pathlib.Path(f"versions/{version}")
    return {
        "fr": (vdir / "translator-fr.md").read_text(encoding="utf-8").strip(),
        "he": (vdir / "translator-he.md").read_text(encoding="utf-8").strip(),
        "en": (vdir / "translator-en.md").read_text(encoding="utf-8").strip(),
        "judge": pathlib.Path("versions/judge.md").read_text(encoding="utf-8").strip(),
    }


def run_batch(
    tasks: list[tuple[str, str, int]],
    workers: int,
    seed: int,
    prompts: dict[str, str],
    translator_model: str,
    judge_model: str,
    embedder: SentenceTransformer,
    embed_lock: threading.Lock,
    jsonl_path: pathlib.Path,
    log_lock: threading.Lock,
    completed: dict[str, dict],
) -> list[tuple[str, str, int]]:
    """Run tasks in parallel and return any tasks that hit a rate limit."""
    rate_limited: list[tuple[str, str, int]] = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        future_map = {
            pool.submit(
                execute_single_loop,
                text_id,
                noise,
                level,
                seed,
                prompts,
                translator_model,
                judge_model,
                embedder,
                embed_lock,
            ): (text_id, noise, level)
            for text_id, noise, level in tasks
        }
        for future in as_completed(future_map):
            task = future_map[future]
            loop_id = f"{task[0]}-{task[1]}-{task[2]}"
            if future.cancelled():
                rate_limited.append(task)
                continue
            try:
                record = future.result()
            except RateLimitError as exc:
                for queued in future_map:
                    queued.cancel()
                print(f"[RATE_LIMIT] {loop_id}: {exc}", flush=True)
                rate_limited.append(task)
                continue
            except Exception as exc:
                print(f"[ERROR] {loop_id}: {exc}", flush=True)
                continue
            record["signature"] = prompts["signature"]
            append_jsonl(jsonl_path, record, log_lock)
            completed[loop_id] = record
            print(
                f"[DONE] {loop_id} score={record['judge']['score']} "
                f"cos={record['metrics']['cosine_sim']} lev={record['metrics']['levenshtein_sim']}",
                flush=True,
            )
    return rate_limited


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Run translation-loop experiments.")
    parser.add_argument("--version", choices=["A", "B"], default="A")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--translator-model", default="gpt-6-luna")
    parser.add_argument("--judge-model", default="gpt-6-astra")
    args = parser.parse_args()

    jsonl_path = pathlib.Path(f"runs/log-{args.version}.jsonl")
    csv_path = pathlib.Path(f"results/{args.version}.csv")
    prompts = load_prompts(args.version)

    import hashlib
    signature = hashlib.sha256(str((prompts,args.seed,args.translator_model,args.judge_model,
        [pathlib.Path(f"texts/{t}.txt").read_bytes() for t in TEXT_IDS])).encode()).hexdigest()
    prompts["signature"] = signature
    completed = load_checkpoints(jsonl_path)
    if any(r.get("signature") != signature for r in completed.values()):
        raise ValueError("Archive incompatible checkpoints first")
    all_tasks = [(t, n, lvl) for t in TEXT_IDS for n, lvl in CONDITIONS]
    pending = [task for task in all_tasks if f"{task[0]}-{task[1]}-{task[2]}" not in completed]
    print(f"Version {args.version}: {len(completed)} cached, {len(pending)} pending.", flush=True)

    if pending:
        embedder = SentenceTransformer(DEFAULT_MODEL)
        embed_lock = threading.Lock()
        log_lock = threading.Lock()
        workers = args.workers
        for attempt in range(4):
            retry_tasks = run_batch(
                pending,
                workers,
                args.seed,
                prompts,
                args.translator_model,
                args.judge_model,
                embedder,
                embed_lock,
                jsonl_path,
                log_lock,
                completed,
            )
            if not retry_tasks:
                break
            workers = min(workers, 2)
            print(f"Reducing concurrency to {workers} workers and retrying {len(retry_tasks)} tasks...", flush=True)
            time.sleep(5)
            pending = retry_tasks

    write_csv_from_records(csv_path, list(completed.values()))
    if len(completed)!=20:
        raise SystemExit("Incomplete matrix")
    print(f"Wrote {len(completed)} rows to {csv_path}.", flush=True)


if __name__ == "__main__":
    import os
    with open("experiment.lockfile", "a+b") as lock:
        if os.name == "nt":
            import msvcrt
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        main()
