"""Find the manual chunks closest in meaning to a question."""
import json
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
import ollama

from progress import report

EMBED_MODEL = "nomic-embed-text"
CHUNKS_FILE = Path("data/processed/chunks.jsonl")
VECTORS_FILE = Path("data/processed/vectors.npy")
BATCH_SIZE = 64


def embed(texts: list[str]) -> np.ndarray:
    result = ollama.embed(model=EMBED_MODEL, input=texts)
    vectors = np.array(result.embeddings, dtype=np.float32)
    # Scale every vector to length 1, so a dot product equals cosine similarity
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)


@lru_cache(maxsize=1)  # Read the files once, not once per question
def load_index() -> tuple[list[dict], np.ndarray]:
    with CHUNKS_FILE.open(encoding="utf-8") as f:
        chunks = [json.loads(line) for line in f]
    vectors = np.load(VECTORS_FILE)
    if len(chunks) != len(vectors):
        raise ValueError("Chunks changed: run 'python src/retrieve.py' to rebuild the index")
    return chunks, vectors


def search(question: str, k: int = 5) -> list[dict]:
    chunks, vectors = load_index()
    report(f"Searching {len(chunks):,} text chunks by meaning")
    # This model expects a different prefix for questions and for documents
    query = embed([f"search_query: {question}"])[0]
    scores = vectors @ query  # Similarity of the question to every chunk
    best = np.argsort(scores)[::-1][:k]
    return [{**chunks[i], "score": round(float(scores[i]), 3)} for i in best]


def build_index():
    with CHUNKS_FILE.open(encoding="utf-8") as f:
        texts = [f"search_document: {json.loads(line)['text']}" for line in f]
    batches = [embed(texts[i:i + BATCH_SIZE]) for i in range(0, len(texts), BATCH_SIZE)]
    vectors = np.vstack(batches)
    np.save(VECTORS_FILE, vectors)
    print(f"Saved {vectors.shape[0]} vectors, {vectors.shape[1]} numbers each")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        # With a question: search. Without: build the index
        for hit in search(sys.argv[1]):
            print(f"{hit['score']}  p.{hit['page']}  {hit['text'][:80]!r}")
    else:
        build_index()