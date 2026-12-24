"""Load and validate the golden question set."""
import json
from pathlib import Path

GOLDEN_SET = Path("eval/golden_set.jsonl")
# New questions, never used while building the strategies
HOLDOUT_SET = Path("eval/holdout_set.jsonl")
VALID_TYPES = {"simple", "multi_section", "calculation", "unanswerable", "trap"}


def load_golden_set(path: Path = GOLDEN_SET) -> list[dict]:
    items = []
    with path.open(encoding="utf-8") as f:
        for line_no, line in enumerate(f, start=1):
            if not line.strip():
                continue  # Skip blank lines
            item = json.loads(line)

            # Catch mistakes early, with the line number
            if item["type"] not in VALID_TYPES:
                raise ValueError(f"Line {line_no}: unknown type '{item['type']}'")
            if item["type"] == "unanswerable" and item["source_pages"]:
                raise ValueError(f"Line {line_no}: unanswerable question has pages")
            if item["type"] != "unanswerable" and not item["source_pages"]:
                raise ValueError(f"Line {line_no}: missing source_pages")

            items.append(item)
    return items


if __name__ == "__main__":
    items = load_golden_set()
    print(f"Loaded {len(items)} questions")
    # Count per type, to keep the set balanced
    for t in sorted(VALID_TYPES):
        print(f"  {t}: {sum(i['type'] == t for i in items)}")