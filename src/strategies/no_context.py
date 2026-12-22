"""Strategy A: ask the model with no documents (baseline)."""
from llm import ask
from progress import report
from strategies.base import SYSTEM_PROMPT, StrategyResult

NAME = "A_no_context"


def run(question: str) -> StrategyResult:
    report("No search: the model gets only the question")
    result = ask(question, system=SYSTEM_PROMPT)
    return StrategyResult(answer=result.text, llm=result)