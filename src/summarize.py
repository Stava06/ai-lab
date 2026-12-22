"""Turn a graded run into a comparison table (Markdown)."""
import json
import sys
from pathlib import Path
from statistics import mean, median


def main():
    records = []
    for file in sys.argv[1:]:  # Several files can be compared in one table
        with Path(file).open(encoding="utf-8") as f:
            records += [json.loads(line) for line in f]
    strategies = list(dict.fromkeys(r["strategy"] for r in records))  # Keep run order
    types = list(dict.fromkeys(r["type"] for r in records))

    print("| Strategy | Graded | Score | Hallucinated | Refused | Median latency | Avg tokens in/out |")
    print("|---|---|---|---|---|---|---|")
    for s in strategies:
        rows = [r for r in records if r["strategy"] == s]
        # Skipped or failed questions have no score, so keep them out of the averages
        graded = [r for r in rows if r["grade"]["score"] is not None]
        count = f"{len(graded)}/{len(rows)}"
        if not graded:
            print(f"| {s} | {count} | - | - | - | - | - |")
            continue
        score = mean(r["grade"]["score"] for r in graded)
        hallucinated = sum(r["grade"]["hallucination"] for r in graded)
        refused = sum(r["grade"]["status"] == "refused" for r in graded)
        latency = median(r["llm"]["latency_s"] for r in graded)
        tokens_in = mean(r["llm"]["input_tokens"] for r in graded)
        tokens_out = mean(r["llm"]["output_tokens"] for r in graded)
        print(f"| {s} | {count} | {score:.0%} | {hallucinated}/{len(graded)} | "
              f"{refused}/{len(graded)} | {latency:.2f}s | {tokens_in:.0f}/{tokens_out:.0f} |")

    # Where does each strategy win or lose?
    print("\n| Question type | " + " | ".join(strategies) + " |")
    print("|---|" + "---|" * len(strategies))
    for t in types:
        cells = []
        for s in strategies:
            scores = [r["grade"]["score"] for r in records
                      if r["strategy"] == s and r["type"] == t
                      and r["grade"]["score"] is not None]
            cells.append(f"{mean(scores):.0%}" if scores else "-")
        print(f"| {t} | " + " | ".join(cells) + " |")


if __name__ == "__main__":
    main()