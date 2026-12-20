"""Strategy B: put the whole manual in the prompt (no retrieval)."""
import json
from functools import lru_cache
from pathlib import Path

from llm import ask
from strategies.base import SYSTEM_PROMPT, StrategyResult

NAME = "B_full_context"
PAGES_FILE = Path("data/processed/pages.jsonl")
MAX_CONTEXT_TOKENS = 32_000  # Context we allow the local model to use


@lru_cache(maxsize=1)  # Read the file once, not once per question
def load_manual() -> tuple[str, list[int]]:
    pages = [json.loads(line) for line in PAGES_FILE.open(encoding="utf-8")]
    # Mark each page so the model can tell where text came from
    text = "\n\n".join(f"[Page {p['page']}]\n{p['text']}" for p in pages)
    return text, [p["page"] for p in pages]


def run(question: str) -> StrategyResult:
    manual, pages = load_manual()
    estimated_tokens = len(manual) // 4  # Rough: ~4 characters per token

    # Fail loudly instead of letting Ollama silently cut the manual
    if estimated_tokens > MAX_CONTEXT_TOKENS:
        return StrategyResult(
            answer="",
            skipped_reason=(
                f"Manual is ~{estimated_tokens:,} tokens, "
                f"limit is {MAX_CONTEXT_TOKENS:,}"
            ),
        )

    prompt = f"Owner's manual:\n<manual>\n{manual}\n</manual>\n\nQuestion: {question}"
    result = ask(prompt, system=SYSTEM_PROMPT, num_ctx=MAX_CONTEXT_TOKENS + 2_000)
    return StrategyResult(answer=result.text, llm=result, pages_used=pages)
