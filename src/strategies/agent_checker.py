"""Strategy F: the agent answers, then a checker looks for mistakes to fix."""
import re
import time
from dataclasses import replace
from typing import Literal

from pydantic import BaseModel

from llm import ask
from page_search import load_pages
from progress import report
from strategies import agent
from strategies.base import SYSTEM_PROMPT, StrategyResult

NAME = "F_agent_checker"
CONTEXT = 32768  # Same as the agent, so the model is not reloaded
REFUSAL = "i don't know based on the available information"


# The quote comes before the verdict, so the checker looks before it decides
class Claim(BaseModel):
    claim: str
    manual_says: str
    verdict: Literal["supported", "contradicted", "not_in_manual"]


class ClaimCheck(BaseModel):
    claims: list[Claim]


class MathCheck(BaseModel):
    reasoning: str
    own_answer: str
    problems: list[str]


CHECKER_PROMPT = (
    "You check answers about the Tesla Model X against pages from the owner's "
    "manual. Trust only the manual pages, not the answer."
)

# Shared by the three prompts below
PAGES_AND_ANSWER = """Owner's manual:
<manual>
{manual}
</manual>

Question: {question}

<answer>
{answer}
</answer>

"""

CLAIMS_TASK = """List every claim in the answer: facts, advice, comparisons and calculations. For each one:
- manual_says: quote the sentence from the manual about it. For a calculation or a comparison, redo it step by step.
- verdict: "supported" if the manual or your calculation agrees, "contradicted" if it disagrees, "not_in_manual" if the manual does not say it."""

MATH_TASK = """First ignore the answer and solve the question yourself:
- reasoning: quote the manual sentences that matter, then work out the answer step by step, including any calculation or comparison.
- own_answer: your final answer.
- problems: every statement in the answer that conflicts with your answer or with the manual. Say what the right value is. Leave it empty if there are none."""

FIX_TASK = """The answer above is a draft. A checker found possible problems in it:
{problems}

Write the final answer to the question. Fix each problem that is real, using only the manual. Keep everything in the draft that is right. Do not mention the draft or the checker."""


def find_problems(context: str, question: str) -> tuple[list[str], list]:
    # Check 1: compare each claim with the manual. Finds invented facts
    report("Checker: comparing every claim with the manual")
    check = ask(context + CLAIMS_TASK, system=CHECKER_PROMPT, num_ctx=CONTEXT,
                schema=ClaimCheck.model_json_schema())
    problems = [f"{c.claim} ({c.verdict}). The manual: {c.manual_says}"
                for c in ClaimCheck.model_validate_json(check.text).claims
                if c.verdict != "supported"]
    calls = [check]

    # Check 2: solve it again with thinking on. Slow, so only when there is math
    if len(re.findall(r"\d[\d,.]*", question)) >= 2:
        report("Checker: solving the calculation again, step by step")
        check = ask(context + MATH_TASK, system=CHECKER_PROMPT, num_ctx=CONTEXT,
                    think=True, schema=MathCheck.model_json_schema())
        problems += MathCheck.model_validate_json(check.text).problems
        calls.append(check)
    return list(dict.fromkeys(problems)), calls


def run(question: str) -> StrategyResult:
    start = time.perf_counter()
    draft = agent.run(question)
    if REFUSAL in draft.answer.lower():
        return draft  # Nothing was claimed, so there is nothing to check

    # The checker starts fresh: it sees the answer, not how the agent got there
    manual = "\n\n".join(f"[Page {p}]\n{load_pages()[p]}" for p in draft.pages_used)
    context = PAGES_AND_ANSWER.format(manual=manual, question=question, answer=draft.answer)
    problems, calls = find_problems(context, question)
    steps = draft.steps + [{"tool": "check", "args": {"problems": len(problems)}}]
    answer = draft.answer

    if problems:
        report(f"Problems found: {len(problems)}. Rewriting the answer")
        text = "\n".join(f"- {p}" for p in problems)
        fixed = ask(context + FIX_TASK.format(problems=text),
                    system=SYSTEM_PROMPT, num_ctx=CONTEXT)
        calls.append(fixed)
        answer = fixed.text
    else:
        report("No problems found, the answer stays")

    # Time and tokens of all the calls together
    llm = replace(draft.llm, text=answer,
                  input_tokens=draft.llm.input_tokens + sum(c.input_tokens for c in calls),
                  output_tokens=draft.llm.output_tokens + sum(c.output_tokens for c in calls),
                  latency_s=round(time.perf_counter() - start, 2))
    return StrategyResult(answer=answer, llm=llm, steps=steps, pages_used=draft.pages_used)
