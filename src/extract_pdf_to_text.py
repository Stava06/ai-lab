"""Extract text from the owner's manual PDF, one record per page."""
import json
from pathlib import Path

from pypdf import PdfReader

# Input PDF and output file paths
RAW_PDF = Path("data/raw/Tesla_Manual.pdf")
OUT_FILE = Path("data/processed/pages.jsonl")


def extract_pages(pdf_path: Path) -> list[dict]:
    reader = PdfReader(pdf_path)
    pages = []
    # Page numbers start at 1 to match the PDF viewer
    for i, page in enumerate(reader.pages, start=1):
        # Image-only pages may return None
        text = page.extract_text() or ""
        pages.append({"page": i, "text": text.strip()})
    return pages


def main():
    pages = extract_pages(RAW_PDF)

    # Save as JSONL: one JSON object per line
    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with OUT_FILE.open("w", encoding="utf-8") as f:
        for p in pages:
            f.write(json.dumps(p, ensure_ascii=False) + "\n")

    # Quick stats to check extraction quality
    total_chars = sum(len(p["text"]) for p in pages)
    empty = [p["page"] for p in pages if len(p["text"]) < 50]

    print(f"Pages: {len(pages)}")
    print(f"Characters: {total_chars:,}")
    # Rough estimate: ~4 characters per token in English
    print(f"Estimated tokens: ~{total_chars // 4:,}")
    # Likely image-only pages, which the model won't see
    print(f"Near-empty pages: {len(empty)} -> {empty[:20]}")


if __name__ == "__main__":
    main()