"""Strategy G: a cheap method answers first, only risky questions go to F."""
import re
from dataclasses import replace

from progress import report
from strategies import agent_checker, hybrid_pages
from strategies.agent_checker import CONTEXT, REFUSAL
from strategies.base import StrategyResult

NAME = "G_cascade"


def why_risky(question: str, answer: str) -> str | None:
    # Two signs we can see without knowing the right answer
    if REFUSAL in answer.lower():
        return "it found no answer"
    if len(re.findall(r"\d[\d,.]*", question)) >= 2:
        return "the question has numbers"  # Probably needs a calculation
    return None


def run(question: str) -> StrategyResult:
    report("Cheap method first: full pages")
    # Same context size as F, so the model is not reloaded between the two
    first = hybrid_pages.run(question, num_ctx=CONTEXT)
    reason = why_risky(question, first.answer)
    if reason is None:
        report("Low risk, the answer stays")
        return first

    report(f"Sent to the agent with checker: {reason}")
    second = agent_checker.run(question)

    # The user waits for both methods, so count both
    llm = replace(second.llm,
                  input_tokens=first.llm.input_tokens + second.llm.input_tokens,
                  output_tokens=first.llm.output_tokens + second.llm.output_tokens,
                  latency_s=round(first.llm.latency_s + second.llm.latency_s, 2))
    steps = [{"tool": "escalate", "args": {"reason": reason}}] + second.steps
    return replace(second, llm=llm, steps=steps)
