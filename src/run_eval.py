"""Run every golden-set question through every strategy and save raw results."""
import json
import subprocess
import sys
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

from golden_set import GOLDEN_SET, HOLDOUT_SET, load_golden_set
from llm import DEFAULT_MODEL, ask
from strategies import ALL as STRATEGIES
from strategies.base import SYSTEM_PROMPT

RESULTS_DIR = Path("results")


def git_commit() -> str:
    # Record which version of the code produced these results
    try:
        commit = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], text=True
        ).strip()
        # Uncommitted changes mean the commit alone can't reproduce this run
        dirty = subprocess.check_output(
            ["git", "status", "--porcelain", "--", "src", "eval"], text=True
        ).strip()
        return commit + ("-dirty" if dirty else "")
    except Exception:
        return "unknown"


def run_one(strategy, item: dict) -> dict:
    try:
        result = strategy.run(item["question"])
        return {
            "answer": result.answer,
            "skipped_reason": result.skipped_reason,
            "pages_used": result.pages_used,
            "steps": result.steps,
            "llm": asdict(result.llm) if result.llm else None,
            "error": None,
        }
    except Exception as e:
        # One failure should not stop the whole run
        return {"answer": "", "skipped_reason": None, "pages_used": [],
                "llm": None, "error": repr(e)}


def main():
    holdout = "--holdout" in sys.argv
    questions = load_golden_set(HOLDOUT_SET if holdout else GOLDEN_SET)
    # Optional: names of strategies to run. Without names, run all of them
    strategies_to_run = [s for s in STRATEGIES if s.NAME in sys.argv[1:]] or STRATEGIES
    run_id = datetime.now().strftime("%Y%m%d-%H%M%S")
    RESULTS_DIR.mkdir(exist_ok=True)
    out_file = RESULTS_DIR / f"run_{run_id}{'_holdout' if holdout else ''}.jsonl"

    # Warm-up: load the model before measuring (see FINDINGS #3)
    print("Warming up the model...")
    ask("Hello")

    # Saved with every result, so each line explains how it was produced
    config = {
        "run_id": run_id,
        "model": DEFAULT_MODEL,
        "git_commit": git_commit(),
        "system_prompt": SYSTEM_PROMPT,
    }

    total = len(strategies_to_run) * len(questions)
    count = 0
    with out_file.open("w", encoding="utf-8") as f:
        for strategy in strategies_to_run:
            for item in questions:
                count += 1
                print(f"[{count}/{total}] {strategy.NAME} {item['id']}")
                record = {
                    **config,
                    "strategy": strategy.NAME,
                    "question_id": item["id"],
                    "type": item["type"],
                    **run_one(strategy, item),
                }
                # Write each result right away, so a crash keeps what we have
                f.write(json.dumps(record, ensure_ascii=False) + "\n")
                f.flush()

    print(f"\nSaved {count} results to {out_file}")


if __name__ == "__main__":
    main()