"""Strategy D2: search in small chunks, but send the full pages they came from."""
from llm import ask
from page_search import find_pages
from strategies.base import SYSTEM_PROMPT, StrategyResult

NAME = "D2_hybrid_pages"


def run(question: str, num_ctx: int = 8192) -> StrategyResult:
    pages, context = find_pages(question)
    prompt = f"Owner's manual:\n<manual>\n{context}\n</manual>\n\nQuestion: {question}"
    result = ask(prompt, system=SYSTEM_PROMPT, num_ctx=num_ctx)
    return StrategyResult(answer=result.text, llm=result, pages_used=pages)