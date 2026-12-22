"""Strategy E: the model decides which tools to use, step by step."""
import re
import time

import ollama

from llm import DEFAULT_MODEL, LLMResult
from progress import report
from strategies.base import SYSTEM_PROMPT, StrategyResult
from tools import TOOLS

NAME = "E_agent"
MAX_STEPS = 6  # Stop an agent that keeps going in circles
AGENT_PROMPT = SYSTEM_PROMPT + (
    " You have tools. Always search the manual before answering. "
    "If the results do not contain the answer, search again with different words. "
    "If the question has several parts, search for each part. "
    "Use calculate for any math."
)
SEARCH_FIRST = "You have not searched the manual yet. Call search_manual first."


def call_tool(name: str, args: dict) -> str:
    try:
        return TOOLS[name](**args)
    except Exception as e:
        return f"Error: {e}"  # Tell the model, so it can try something else


def run(question: str) -> StrategyResult:
    messages = [{"role": "system", "content": AGENT_PROMPT},
                {"role": "user", "content": question}]
    tokens_in = tokens_out = 0
    pages, steps = [], []
    start = time.perf_counter()

    for step in range(MAX_STEPS):
        last_step = step == MAX_STEPS - 1
        report("The model reads what it found, then answers or uses another tool" if steps
               else "The model decides what to do first")
        response = ollama.chat(
            model=DEFAULT_MODEL,
            messages=messages,
            # No tools on the last step, so the model must answer
            tools=None if last_step else list(TOOLS.values()),
            think=False,
            options={"num_ctx": 32768, "temperature": 0},
        )
        # Every step sends the whole conversation again, so tokens add up
        tokens_in += response.prompt_eval_count or 0
        tokens_out += response.eval_count or 0
        messages.append(response.message)

        if not response.message.tool_calls:
            searched = any(s["tool"] == "search_manual" for s in steps)
            if searched or last_step:
                report("The model finished and wrote the answer")
                break
            report("Blocked: the model tried to answer before searching")
            # Guardrail: no answer is accepted before searching the manual
            messages.append({"role": "user", "content": SEARCH_FIRST})
            continue

        for call in response.message.tool_calls:
            name, args = call.function.name, dict(call.function.arguments)
            report(f"The model chose the tool {name}: {', '.join(map(str, args.values()))}")
            result = call_tool(name, args)
            if name == "calculate":
                report(f"Result: {result}")
            steps.append({"tool": name, "args": args})
            pages += [int(p) for p in re.findall(r"\[Page (\d+)\]", result)]
            messages.append({"role": "tool", "tool_name": name, "content": result})

    answer = response.message.content
    llm = LLMResult(
        text=answer,
        model=DEFAULT_MODEL,
        input_tokens=tokens_in,
        output_tokens=tokens_out,
        latency_s=round(time.perf_counter() - start, 2),
        load_s=0.0,
        cost_usd=0.0,
    )
    return StrategyResult(answer=answer, llm=llm, steps=steps,
                          pages_used=list(dict.fromkeys(pages)))