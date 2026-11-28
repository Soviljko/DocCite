import numpy as np
import pytest

from app import index as index_module
from app.index import DocumentIndex

VOCABULARY = ["refund", "delivery", "contract", "price", "support"]


def fake_embed(texts: list[str]) -> np.ndarray:
    vectors = [[text.lower().count(word) for word in VOCABULARY] for text in texts]
    return np.array(vectors, dtype=np.float32)


@pytest.fixture
def index(tmp_path, monkeypatch):
    monkeypatch.setattr(index_module, "embed", fake_embed)
    document_index = DocumentIndex(tmp_path)
    add(document_index, "doc1", ["The refund is paid within 30 days.", "Call support."])
    add(document_index, "doc2", ["The delivery takes 14 days.", "Order 2024-117."])
    return document_index


def add(document_index: DocumentIndex, doc_id: str, pages: list[str]) -> None:
    chunks = [
        {"doc_id": doc_id, "filename": f"{doc_id}.pdf", "page": number, "text": text}
        for number, text in enumerate(pages, start=1)
    ]
    document = {"doc_id": doc_id, "filename": f"{doc_id}.pdf", "pages": pages}
    document_index.add_document(document, chunks)


def test_search_finds_chunk_by_meaning(index):
    question = "How long does the delivery take?"

    results = index.search(question)

    assert results[0]["doc_id"] == "doc2"
    assert results[0]["page"] == 1


def test_search_finds_exact_number_by_keyword(index):
    question = "2024-117"

    results = index.search(question)

    assert results[0]["text"] == "Order 2024-117."


def test_removed_document_is_never_returned(index):
    index.remove_document("doc2")

    results = index.search("How long does the delivery take?")

    assert all(chunk["doc_id"] == "doc1" for chunk in results)
    assert len(index.embeddings) == len(index.chunks)


def test_index_is_loaded_again_after_restart(index, tmp_path):
    reloaded = DocumentIndex(tmp_path)

    results = reloaded.search("refund")

    assert len(reloaded.chunks) == 4
    assert reloaded.embeddings.shape == (4, len(VOCABULARY))
    assert results[0]["text"] == "The refund is paid within 30 days."
