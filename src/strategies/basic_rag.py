"""Strategy C: send only the manual chunks closest to the question."""
from llm import ask
from progress import report
from retrieve import search
from strategies.base import SYSTEM_PROMPT, StrategyResult

NAME = "C_basic_rag"
TOP_K = 5  # How many chunks the model gets


def run(question: str) -> StrategyResult:
    chunks = search(question, k=TOP_K)
    pages = dict.fromkeys(str(c["page"]) for c in chunks)  # Each page once
    report(f"Picked {len(chunks)} chunks, from pages {', '.join(pages)}")
    # Mark each chunk with its page so the model can tell where text came from
    context = "\n\n".join(f"[Page {c['page']}]\n{c['text']}" for c in chunks)

    # Same prompt format as strategy B, only the text inside is different
    prompt = f"Owner's manual:\n<manual>\n{context}\n</manual>\n\nQuestion: {question}"
    result = ask(prompt, system=SYSTEM_PROMPT)
    return StrategyResult(
        answer=result.text,
        llm=result,
        pages_used=[c["page"] for c in chunks],
    )