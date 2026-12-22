"""Split the manual's pages into small overlapping chunks for retrieval."""
import json
from pathlib import Path

PAGES_FILE = Path("data/processed/pages.jsonl")
CHUNKS_FILE = Path("data/processed/chunks.jsonl")
CHUNK_SIZE = 1000  # Characters, roughly 250 tokens
OVERLAP = 200      # Repeated text, so a sentence cut at the edge survives


def split_text(text: str) -> list[str]:
    chunks = []
    start = 0
    while start < len(text):
        end = start + CHUNK_SIZE
        if end < len(text):
            # Prefer to cut at a line break, not in the middle of a line
            line_break = text.rfind("\n", start + CHUNK_SIZE // 2, end)
            if line_break != -1:
                end = line_break
        chunks.append(text[start:end].strip())
        if end >= len(text):
            break
        start = end - OVERLAP
    return chunks


def main():
    chunks = []
    with PAGES_FILE.open(encoding="utf-8") as f:
        for line in f:
            page = json.loads(line)
            # Split each page separately, so every chunk has one page number
            for i, text in enumerate(split_text(page["text"])):
                chunks.append({"id": f"p{page['page']}-{i}", "page": page["page"], "text": text})

    with CHUNKS_FILE.open("w", encoding="utf-8") as f:
        for chunk in chunks:
            f.write(json.dumps(chunk, ensure_ascii=False) + "\n")

    sizes = [len(c["text"]) for c in chunks]
    print(f"Chunks: {len(chunks)}")
    print(f"Average size: {sum(sizes) // len(sizes)} characters")


if __name__ == "__main__":
    main()