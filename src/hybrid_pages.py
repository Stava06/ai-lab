"""Strategy D2: search in small chunks, but send the full pages they came from."""
import json
from functools import lru_cache
from pathlib import Path

from hybrid_search import hybrid_search
from llm import ask
from strategies.base import SYSTEM_PROMPT, StrategyResult

NAME = "D2_hybrid_pages"
PAGES_FILE = Path("data/processed/pages.jsonl")
TOP_PAGES = 4


@lru_cache(maxsize=1)
def load_pages() -> dict[int, str]:
    with PAGES_FILE.open(encoding="utf-8") as f:
        return {p["page"]: p["text"] for p in map(json.loads, f)}


def run(question: str) -> StrategyResult:
    # Several chunks can share a page, so take extra and keep each page once
    hits = hybrid_search(question, k=30)
    pages = list(dict.fromkeys(hit["page"] for hit in hits))[:TOP_PAGES]
    context = "\n\n".join(f"[Page {p}]\n{load_pages()[p]}" for p in pages)

    prompt = f"Owner's manual:\n<manual>\n{context}\n</manual>\n\nQuestion: {question}"
    result = ask(prompt, system=SYSTEM_PROMPT)
    return StrategyResult(answer=result.text, llm=result, pages_used=pages)