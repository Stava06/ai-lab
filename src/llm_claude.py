"""Call Claude with the same result shape as llm.ask()."""
import time

import anthropic
from pydantic import BaseModel

from llm import LLMResult

CLAUDE_MODEL = "claude-opus-5-6"
# USD per one million tokens: (input, output)
PRICES = {"claude-opus-5-6": (4.00, 20.00)}


def ask_claude(prompt: str, schema: type[BaseModel], system: str,
               model: str = CLAUDE_MODEL) -> LLMResult:
    client = anthropic.Anthropic()  # Finds the credentials by itself
    start = time.perf_counter()
    response = client.messages.parse(
        model=model,
        max_tokens=16000,  # Includes the model's thinking
        system=system,
        messages=[{"role": "user", "content": prompt}],
        output_config={"effort": "medium"},
        output_format=schema,  # Forces the answer into this shape
    )
    latency = time.perf_counter() - start

    # Anything else means the answer is cut off, refused or invalid
    if response.stop_reason != "end_turn" or response.parsed_output is None:
        raise RuntimeError(f"No usable answer: {response.stop_reason}")

    usage = response.usage
    price_in, price_out = PRICES[model]
    cost = (usage.input_tokens * price_in + usage.output_tokens * price_out) / 1_000_000
    return LLMResult(
        text=response.parsed_output.model_dump_json(),
        model=response.model,
        input_tokens=usage.input_tokens,
        output_tokens=usage.output_tokens,
        latency_s=round(latency, 2),
        load_s=0.0,  # Nothing to load, the model runs in the cloud
        cost_usd=round(cost, 6),
    )


if __name__ == "__main__":
    class Check(BaseModel):
        capital: str

    # One tiny call, to check the connection
    print(ask_claude("What is the capital of France?", Check, "Answer briefly."))