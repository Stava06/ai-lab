"""Search in small chunks, but return the full pages they came from."""
import json
from functools import lru_cache
from pathlib import Path

from hybrid_search import hybrid_search
from progress import report

PAGES_FILE = Path("data/processed/pages.jsonl")
TOP_PAGES = 4


@lru_cache(maxsize=1)
def load_pages() -> dict[int, str]:
    with PAGES_FILE.open(encoding="utf-8") as f:
        return {p["page"]: p["text"] for p in map(json.loads, f)}


def find_pages(query: str) -> tuple[list[int], str]:
    # Several chunks can share a page, so take extra and keep each page once
    hits = hybrid_search(query, k=30)
    pages = list(dict.fromkeys(hit["page"] for hit in hits))[:TOP_PAGES]
    report(f"Opening full pages {', '.join(map(str, pages))}")
    return pages, "\n\n".join(f"[Page {p}]\n{load_pages()[p]}" for p in pages)