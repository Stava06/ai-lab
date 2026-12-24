"""Export the graded results to the frontend."""
import json
from pathlib import Path
from statistics import mean, median

from golden_set import load_golden_set

RESULTS_DIR = Path("results")
OUTPUT = Path("frontend/src/data.json")

# Short name and one-line explanation for each strategy
LABELS = {
    "A_no_context": ("No manual", "The model answers from memory"),
    "C_basic_rag": ("Basic RAG", "5 text chunks found by meaning"),
    "D1_hybrid_chunks": ("Hybrid search", "Also matches exact words, still 5 chunks"),
    "D2_hybrid_pages": ("Full pages", "Hybrid search, but sends 4 whole pages"),
    "E_agent": ("Agent", "The model decides what to search and calculate"),
    "F_agent_checker": ("Agent + checker", "A second step checks the agent's answer and fixes it"),
}


def load_results() -> dict:
    # Read runs from old to new, so the newest result of each answer wins
    results = {}
    for file in sorted(RESULTS_DIR.glob("judged_claude_*.jsonl")):
        if file.stem.endswith("_holdout"):
            continue  # Not part of the main comparison
        with file.open(encoding="utf-8") as f:
            for r in map(json.loads, f):
                results[r["strategy"], r["question_id"]] = r
    # Skipped strategies have no score, so there is nothing to draw
    return {k: r for k, r in results.items() if r["grade"]["score"] is not None}


def load_holdout() -> list[dict]:
    # The newest run on questions that were not used while building the methods
    files = sorted(RESULTS_DIR.glob("judged_claude_*_holdout.jsonl"))
    if not files:
        return []
    with files[-1].open(encoding="utf-8") as f:
        records = [json.loads(line) for line in f]
    names = dict.fromkeys(r["strategy"] for r in records)
    summary = []
    for name in names:
        rows = [r for r in records if r["strategy"] == name]
        summary.append({
            "id": name, "title": LABELS.get(name, (name, ""))[0], "questions": len(rows),
            "score": mean(r["grade"]["score"] for r in rows),
            "wrong": sum(r["grade"]["hallucination"] for r in rows),
        })
    return summary


def verdict(grade: dict) -> str:
    if grade["hallucination"]:
        return "wrong"  # Contains a false claim, even if part of it is right
    if grade["score"] == 1:
        return "correct"
    return "partial" if grade["score"] > 0 else "none"


def summarize(name: str, rows: list[dict], golden: dict) -> dict:
    title, note = LABELS.get(name, (name, ""))
    # Share of the right pages that reached the model
    recall = [len(set(golden[r["question_id"]]["source_pages"]) & set(r["pages_used"]))
              / len(golden[r["question_id"]]["source_pages"])
              for r in rows if golden[r["question_id"]]["source_pages"]]
    types = list(dict.fromkeys(r["type"] for r in rows))
    return {
        "id": name, "title": title, "note": note,
        "score": mean(r["grade"]["score"] for r in rows),
        "wrong": sum(r["grade"]["hallucination"] for r in rows),
        "refused": sum(r["grade"]["status"] == "refused" for r in rows),
        "latency": median(r["llm"]["latency_s"] for r in rows),
        "tokens": mean(r["llm"]["input_tokens"] for r in rows),
        "recall": mean(recall),
        "byType": {t: mean(r["grade"]["score"] for r in rows if r["type"] == t) for t in types},
    }


def main():
    golden = {q["id"]: q for q in load_golden_set()}
    results = load_results()
    names = sorted({strategy for strategy, _ in results})

    data = {
        "methods": [summarize(n, [r for (s, _), r in results.items() if s == n], golden)
                    for n in names],
        "holdout": load_holdout(),
        "questions": [{
            "id": q["id"], "type": q["type"], "text": q["question"],
            "expected": q["expected_answer"], "pages": q["source_pages"],
            "answers": {n: {
                "verdict": verdict(r["grade"]),
                "score": r["grade"]["score"],
                "text": r["answer"],
                "steps": r.get("steps", []),
                "reason": r["grade"].get("judgment", {}).get("reasoning", ""),
                "latency": r["llm"]["latency_s"],
            } for n in names if (r := results.get((n, q["id"])))},
        } for q in golden.values()],
    }

    OUTPUT.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Saved {OUTPUT}: {len(names)} methods, {len(golden)} questions")


if __name__ == "__main__":
    main()
