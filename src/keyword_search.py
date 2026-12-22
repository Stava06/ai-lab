"""BM25: rank chunks by the exact words they share with the question."""
import math
import re
from collections import Counter
from functools import lru_cache

import numpy as np

from retrieve import load_index

K1 = 1.5  # How fast repeating a word stops adding score
B = 0.75  # How much long chunks are penalized


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


@lru_cache(maxsize=1)
def load_stats():
    chunks, _ = load_index()
    counts = [Counter(tokenize(c["text"])) for c in chunks]
    lengths = np.array([sum(c.values()) for c in counts])
    # In how many chunks does each word appear?
    doc_freq = Counter(word for c in counts for word in c)
    return counts, lengths, doc_freq


def keyword_scores(question: str) -> np.ndarray:
    counts, lengths, doc_freq = load_stats()
    scores = np.zeros(len(counts))
    for word in set(tokenize(question)):
        n = doc_freq[word]
        # Rare words are worth more than common ones
        idf = math.log(1 + (len(counts) - n + 0.5) / (n + 0.5))
        tf = np.array([c[word] for c in counts])
        scores += idf * tf * (K1 + 1) / (tf + K1 * (1 - B + B * lengths / lengths.mean()))
    return scores