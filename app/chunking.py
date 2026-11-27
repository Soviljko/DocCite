import re

CHUNK_SIZE = 800
CHUNK_OVERLAP = 150


def split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+|\n", text)

    return [part.strip() for part in parts if part.strip()]


def overlap_tail(sentences: list[str]) -> list[str]:
    tail = []
    for sentence in reversed(sentences[1:]):
        if len(" ".join([sentence] + tail)) > CHUNK_OVERLAP:
            break
        tail.insert(0, sentence)

    return tail


def split_text(text: str) -> list[str]:
    chunks = []
    current = []

    for sentence in split_sentences(text):
        if current and len(" ".join(current + [sentence])) > CHUNK_SIZE:
            chunks.append(" ".join(current))
            current = overlap_tail(current)
        current.append(sentence)

    if current:
        chunks.append(" ".join(current))

    return chunks


def chunk_pages(pages: list[str], doc_id: str, filename: str) -> list[dict]:
    chunks = []

    for page_number, text in enumerate(pages, start=1):
        for chunk_text in split_text(text):
            chunks.append(
                {
                    "doc_id": doc_id,
                    "filename": filename,
                    "page": page_number,
                    "text": chunk_text,
                }
            )

    return chunks
