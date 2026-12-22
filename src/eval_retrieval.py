"""Check whether search finds the right pages, before involving the LLM."""
from golden_set import load_golden_set
from hybrid_search import hybrid_search
from retrieve import search

K_VALUES = (1, 3, 5, 10)


def recall(search_fn, questions: list[dict], k: int) -> float:
    total = 0.0
    for q in questions:
        expected = set(q["source_pages"])
        found = {hit["page"] for hit in search_fn(q["question"], k=k)}
        total += len(expected & found) / len(expected)
    return total / len(questions)


def main():
    # Unanswerable questions have no right page, so leave them out
    questions = [q for q in load_golden_set() if q["source_pages"]]
    print("| Search | " + " | ".join(f"Recall@{k}" for k in K_VALUES) + " |")
    print("|---|" + "---|" * len(K_VALUES))
    for name, search_fn in (("meaning only", search), ("hybrid", hybrid_search)):
        cells = [f"{recall(search_fn, questions, k):.0%}" for k in K_VALUES]
        print(f"| {name} | " + " | ".join(cells) + " |")


if __name__ == "__main__":
    main()