"""Combine search by meaning with search by exact words."""
import numpy as np

from keyword_search import keyword_scores
from progress import report
from retrieve import embed, load_index

RRF_K = 60  # Standard value: softens the gap between top ranks


def to_ranks(scores: np.ndarray) -> np.ndarray:
    order = np.argsort(-scores, kind="stable")
    ranks = np.empty(len(scores))
    ranks[order] = np.arange(1, len(scores) + 1)  # Best chunk gets rank 1
    return ranks


def hybrid_search(question: str, k: int = 5) -> list[dict]:
    chunks, vectors = load_index()
    report(f"Searching {len(chunks):,} text chunks by meaning and by exact words")
    meaning = vectors @ embed([f"search_query: {question}"])[0]
    words = keyword_scores(question)

    # The two scores use different scales, so combine ranks, not scores
    combined = 1 / (RRF_K + to_ranks(meaning)) + 1 / (RRF_K + to_ranks(words))
    best = np.argsort(-combined, kind="stable")[:k]
    return [{**chunks[i], "score": round(float(combined[i]), 4)} for i in best]