"""Strategy D1: like C, but the chunks come from hybrid search."""
from hybrid_search import hybrid_search
from llm import ask
from progress import report
from strategies.base import SYSTEM_PROMPT, StrategyResult

NAME = "D1_hybrid_chunks"
TOP_K = 5  # Same as C, so only the search is different


def run(question: str) -> StrategyResult:
    chunks = hybrid_search(question, k=TOP_K)
    pages = dict.fromkeys(str(c["page"]) for c in chunks)  # Each page once
    report(f"Picked {len(chunks)} chunks, from pages {', '.join(pages)}")
    context = "\n\n".join(f"[Page {c['page']}]\n{c['text']}" for c in chunks)

    prompt = f"Owner's manual:\n<manual>\n{context}\n</manual>\n\nQuestion: {question}"
    result = ask(prompt, system=SYSTEM_PROMPT)
    return StrategyResult(
        answer=result.text,
        llm=result,
        pages_used=[c["page"] for c in chunks],
    )
    