"""Grade saved answers against the golden set, one key fact at a time."""
import json
import sys
from pathlib import Path
from typing import Literal

from pydantic import BaseModel

from golden_set import HOLDOUT_SET, load_golden_set
from llm import ask
from llm_claude import CLAUDE_MODEL, ask_claude

LOCAL_MODEL = "qwen3:8b"  # Same model that answered (see the bias note)
REFUSAL = "i don't know based on the available information"
NOT_AVAILABLE_FACT = "says the information is not available"


# The exact shape we force the judge's answer into
class FactVerdict(BaseModel):
    fact: str
    verdict: Literal["supported", "missing", "contradicted"]


class Judgment(BaseModel):
    reasoning: str  # First, so the judge explains before it decides
    facts: list[FactVerdict]
    contradicts_reference: bool


JUDGE_SYSTEM = (
    "You are a strict grader. You compare a candidate answer to a reference "
    "answer taken from a car owner's manual. Judge meaning, not wording: "
    "equivalent numbers and units count as the same."
)

JUDGE_TEMPLATE = """Question: {question}

Reference answer: {reference}

Key facts to check:
{facts}

Candidate answer: {candidate}

For each key fact, give one verdict:
- supported: the candidate states it (same meaning)
- missing: the candidate does not state it
- contradicted: the candidate states something incompatible with it

Set contradicts_reference to true if the candidate states anything that
conflicts with the reference answer, even outside the key facts."""


def judge_answer(item: dict, answer: str, use_claude: bool) -> dict:
    # Unanswerable questions have one implicit fact: admitting it
    facts = item["key_facts"] or [NOT_AVAILABLE_FACT]

    # Cheap check first: a refusal needs no LLM to grade
    if REFUSAL in answer.lower():
        if item["type"] == "unanswerable":
            return {"status": "correct_refusal", "score": 1.0, "hallucination": False}
        return {"status": "refused", "score": 0.0, "hallucination": False}

    prompt = JUDGE_TEMPLATE.format(
        question=item["question"],
        reference=item["expected_answer"],
        facts="\n".join(f"- {f}" for f in facts),
        candidate=answer,
    )
    if use_claude:
        result = ask_claude(prompt, schema=Judgment, system=JUDGE_SYSTEM)
    else:
        result = ask(prompt, system=JUDGE_SYSTEM, model=LOCAL_MODEL,
                     schema=Judgment.model_json_schema())
    judgment = Judgment.model_validate_json(result.text)

    supported = sum(f.verdict == "supported" for f in judgment.facts)
    contradicted = any(f.verdict == "contradicted" for f in judgment.facts)
    return {
        "status": "answered",
        "score": round(min(supported, len(facts)) / len(facts), 2),
        "hallucination": contradicted or judgment.contradicts_reference,
        "judgment": judgment.model_dump(),
        "judge_cost_usd": result.cost_usd,
    }


def main():
    run_file = Path(sys.argv[1])
    use_claude = "--claude" in sys.argv
    judge_model = CLAUDE_MODEL if use_claude else LOCAL_MODEL
    # Separate file per judge, so the two can be compared
    prefix = "judged_claude_" if use_claude else "judged_"
    total_cost = 0.0
    golden = {item["id"]: item for item in load_golden_set() + load_golden_set(HOLDOUT_SET)}
    out_file = run_file.with_name(run_file.name.replace("run_", prefix, 1))

    with run_file.open(encoding="utf-8") as src, out_file.open("w", encoding="utf-8") as out:
        for line in src:
            record = json.loads(line)
            item = golden[record["question_id"]]

            if record["skipped_reason"]:
                grade = {"status": "skipped", "score": None, "hallucination": None}
            elif record["error"]:
                grade = {"status": "error", "score": None, "hallucination": None}
            else:
                try:
                    grade = judge_answer(item, record["answer"], use_claude)
                except Exception as e:
                    # A broken judgment should not stop the run
                    grade = {"status": "judge_error", "score": None,
                             "hallucination": None, "error": repr(e)}

            record["grade"] = {**grade, "judge_model": judge_model}
            total_cost += grade.get("judge_cost_usd", 0)
            print(f"{record['strategy']} {record['question_id']}: {grade['status']}, "
                  f"score={grade['score']}, hallucination={grade['hallucination']}")
            out.write(json.dumps(record, ensure_ascii=False) + "\n")

    print(f"\nSaved grades to {out_file}")
    print(f"Judge cost: ${total_cost:.4f}")


if __name__ == "__main__":
    main()