"""One place to call the model and measure every call."""
import time
from dataclasses import dataclass

import ollama

from progress import report

DEFAULT_MODEL = "qwen3:8b"


@dataclass
class LLMResult:
    text: str
    model: str
    input_tokens: int
    output_tokens: int
    latency_s: float  # Total wall-clock time, what the user feels
    load_s: float     # Part of it spent loading the model into memory
    cost_usd: float   # Always 0 for local models


def ask(prompt: str, system: str | None = None, model: str = DEFAULT_MODEL,
        think: bool = False, num_ctx: int = 8192, schema: dict | None = None) -> LLMResult:
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    report(f"The model reads {len(prompt.split()):,} words and writes the answer")
    start = time.perf_counter()
    response = ollama.chat(
        model=model,
        messages=messages,
        think=think,  # Turn the model's "thinking" on or off
        format=schema,  # Optional JSON schema: forces structured output
        options={
            "num_ctx": num_ctx,  # Context window size, set explicitly
            "temperature": 0,    # Same input -> (almost) same output
        },
    )
    latency = time.perf_counter() - start

    return LLMResult(
        text=response.message.content,
        model=model,
        input_tokens=response.prompt_eval_count or 0,
        output_tokens=response.eval_count or 0,
        latency_s=round(latency, 2),
        load_s=round((response.load_duration or 0) / 1e9, 2),  # Nanoseconds -> seconds
        cost_usd=0.0,
    )


if __name__ == "__main__":
    question = "What is the recommended tire pressure for a Tesla Model X 2023?"

    # Same question, thinking off vs. on: our first comparison
    for think in (False, True):
        result = ask(question, think=think)
        print(f"=== think={think}")
        print(result.text)
        print(f"Tokens in/out: {result.input_tokens}/{result.output_tokens}")
        print(f"Latency: {result.latency_s}s (model load: {result.load_s}s)\n")