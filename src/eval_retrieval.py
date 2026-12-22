"""Check whether search finds the right pages, before involving the LLM."""
from golden_set import load_golden_set
from retrieve import search

K_VALUES = (1, 3, 5, 10)


def main():
    # Unanswerable questions have no right page, so leave them out
    questions = [q for q in load_golden_set() if q["source_pages"]]
    recalls = {k: [] for k in K_VALUES}

    for q in questions:
        pages = [hit["page"] for hit in search(q["question"], k=max(K_VALUES))]
        expected = set(q["source_pages"])
        for k in K_VALUES:
            recalls[k].append(len(expected & set(pages[:k])) / len(expected))
        print(f"{q['id']} {q['type']:<13} expected={q['source_pages']} top5={pages[:5]}")

    print()
    for k in K_VALUES:
        print(f"Recall@{k}: {sum(recalls[k]) / len(questions):.0%}")


if __name__ == "__main__":
    main()