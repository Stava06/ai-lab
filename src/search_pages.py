"""Find pages that mention a phrase (helper for writing the golden set)."""
import json
import sys

# The phrase to search for, from the command line
query = sys.argv[1].lower()

with open("data/processed/pages.jsonl", encoding="utf-8") as f:
    idx = 1
    for line in f:
        page = json.loads(line)
        text = page["text"]
        pos = text.lower().find(query)
        if pos != -1:
            # Show a short snippet around the first match
            snippet = text[max(0, pos - 80): pos + 120].replace("\n", " ")
            print(f"No.{idx}:\np.{page['page']}: ...{snippet}...")
            idx += 1
        