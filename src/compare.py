"""Run one golden-set question through every strategy and print the results."""
import sys

from golden_set import load_golden_set
from strategies import full_context, no_context

STRATEGIES = [no_context, full_context]


def main():
    question_id = sys.argv[1] if len(sys.argv) > 1 else "q001"
    item = next(i for i in load_golden_set() if i["id"] == question_id)

    print(f"Question: {item['question']}")
    print(f"Expected: {item['expected_answer']}\n")

    for strategy in STRATEGIES:
        result = strategy.run(item["question"])
        print(f"=== {strategy.NAME}")
        if result.skipped_reason:
            print(f"SKIPPED: {result.skipped_reason}\n")
            continue
        print(result.answer)
        print(
            f"Tokens in/out: {result.llm.input_tokens}/{result.llm.output_tokens}, "
            f"latency: {result.llm.latency_s}s\n"
        )


if __name__ == "__main__":
    main()