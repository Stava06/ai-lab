"""Run one question through one strategy, and grade answers, for the live page."""
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Literal

from pydantic import BaseModel

from export_frontend import verdict
from golden_set import load_golden_set
from judge import judge_answer
from llm import ask
from llm_claude import CLAUDE_MODEL, PRICES, ask_claude
from page_search import find_pages, load_pages
from progress import listen
from retrieve import embed
from strategies import ALL

STRATEGIES = {s.NAME: s for s in ALL}
# The agents use a bigger context, and changing it makes Ollama reload the model
CONTEXT_SIZE = {"E_agent": 32768, "F_agent_checker": 32768, "G_cascade": 32768}


class AnswerGrade(BaseModel):
    reasoning: str  # First, so the judge explains before it decides
    quality: Literal["full", "partial", "none"]
    false_claim: bool


class LiveGrades(BaseModel):
    answer_1: AnswerGrade
    answer_2: AnswerGrade


LIVE_JUDGE_SYSTEM = (
    "You are a strict grader. You check two answers to a question about the "
    "Tesla Model X, using only pages from the owner's manual. "
    "Judge each answer on its own. Judge meaning, not wording."
)

LIVE_JUDGE_TEMPLATE = """Manual pages:
<manual>
{pages}
</manual>

Question: {question}

<answer_1>
{first}
</answer_1>

<answer_2>
{second}
</answer_2>

For each answer:
- quality: "full" if it answers the whole question correctly, "partial" if it
  answers only part of it, "none" if it gives nothing useful.
  If the pages do not contain the answer, saying so is "full".
  If they do contain it, saying "I don't know" is "none".
- false_claim: true if it states anything that conflicts with the pages, or a
  specific fact about the car that the pages do not support.
Keep the reasoning to two or three sentences."""


def prepare(name: str) -> dict:
    # Load the models before the clock starts, so loading is not measured
    embed(["warm up"])
    ask("Hello", num_ctx=CONTEXT_SIZE.get(name, 8192))
    return {"ready": True}


def run_strategy(name: str, question: str, on_step) -> dict:
    # Same clock for every strategy: search time is included
    start = time.perf_counter()
    # Send every step to the page, with the time it started
    with listen(lambda text: on_step(text, round(time.perf_counter() - start, 2))):
        result = STRATEGIES[name].run(question)
    seconds = time.perf_counter() - start
    if result.llm is None:
        raise RuntimeError(result.skipped_reason)

    # What the same tokens would cost on a paid model (an estimate)
    price_in, price_out = PRICES[CLAUDE_MODEL]
    tokens_in, tokens_out = result.llm.input_tokens, result.llm.output_tokens
    return {
        "answer": result.answer,
        "seconds": round(seconds, 2),
        "tokens_in": tokens_in,
        "tokens_out": tokens_out,
        "cloud_cost_usd": (tokens_in * price_in + tokens_out * price_out) / 1_000_000,
        "pages": sorted(set(result.pages_used)),
    }


def grade_known(item: dict, answers: list[str]) -> dict:
    # A golden-set question: same judge and same key facts as the experiment
    with ThreadPoolExecutor() as pool:
        grades = list(pool.map(lambda a: judge_answer(item, a, use_claude=True), answers))
    return {
        "known": True,
        "expected": item["expected_answer"],
        "grades": [{"verdict": verdict(g), "score": g["score"],
                    "reason": g.get("judgment", {}).get("reasoning", "")} for g in grades],
        "judge_cost_usd": sum(g.get("judge_cost_usd", 0) for g in grades),
    }


def grade_new(question: str, answers: list[str], pages: list[int]) -> dict:
    # A new question has no known answer, so check against the manual pages
    manual = load_pages()
    wanted = sorted({p for p in pages if p in manual} | set(find_pages(question)[0]))
    prompt = LIVE_JUDGE_TEMPLATE.format(
        pages="\n\n".join(f"[Page {p}]\n{manual[p]}" for p in wanted),
        question=question, first=answers[0], second=answers[1],
    )
    result = ask_claude(prompt, schema=LiveGrades, system=LIVE_JUDGE_SYSTEM)
    parsed = LiveGrades.model_validate_json(result.text)
    scores = {"full": 1.0, "partial": 0.5, "none": 0.0}
    grades = []
    for g in (parsed.answer_1, parsed.answer_2):
        grade = {"score": scores[g.quality], "hallucination": g.false_claim}
        grades.append({"verdict": verdict(grade), "score": None, "reason": g.reasoning})
    return {"known": False, "grades": grades, "judge_cost_usd": result.cost_usd}


def grade(question: str, answers: list[str], pages: list[int]) -> dict:
    item = next((q for q in load_golden_set() if q["question"] == question), None)
    return grade_known(item, answers) if item else grade_new(question, answers, pages)
