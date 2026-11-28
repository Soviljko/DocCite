import json
import re
import threading
from pathlib import Path

import numpy as np
from rank_bm25 import BM25Okapi

from app.config import EMBEDDING_MODEL, get_openai_client

EMBEDDING_BATCH_SIZE = 100
CANDIDATES = 20
RRF_K = 60


def embed(texts: list[str]) -> np.ndarray:
    client = get_openai_client()
    vectors = []
    for start in range(0, len(texts), EMBEDDING_BATCH_SIZE):
        batch = texts[start : start + EMBEDDING_BATCH_SIZE]
        response = client.embeddings.create(model=EMBEDDING_MODEL, input=batch)
        vectors.extend(item.embedding for item in response.data)
    return np.array(vectors, dtype=np.float32)


def tokenize(text: str) -> list[str]:
    return re.findall(r"\w+", text.lower())


class DocumentIndex:
    def __init__(self, data_dir: Path):
        self.files_dir = data_dir / "files"
        self.store_path = data_dir / "store.json"
        self.embeddings_path = data_dir / "embeddings.npy"
        self.documents: dict[str, dict] = {}
        self.chunks: list[dict] = []
        self.embeddings = np.empty((0, 0), dtype=np.float32)
        self.lock = threading.Lock()

        self.files_dir.mkdir(parents=True, exist_ok=True)
        if self.store_path.exists():
            data = json.loads(self.store_path.read_text(encoding="utf-8"))
            self.documents = data["documents"]
            self.chunks = data["chunks"]
        if self.embeddings_path.exists():
            self.embeddings = np.load(self.embeddings_path)
        self.build_keyword_index()

    def build_keyword_index(self) -> None:
        corpus = [tokenize(chunk["text"]) for chunk in self.chunks]
        self.bm25 = BM25Okapi(corpus) if corpus else None

    def save(self) -> None:
        data = {"documents": self.documents, "chunks": self.chunks}
        self.store_path.write_text(json.dumps(data), encoding="utf-8")
        np.save(self.embeddings_path, self.embeddings)

    def save_file(self, doc_id: str, extension: str, content: bytes) -> Path:
        path = self.files_dir / f"{doc_id}{extension}"
        path.write_bytes(content)

        return path

    def delete_files(self, doc_id: str) -> None:
        for path in self.files_dir.glob(f"{doc_id}.*"):
            path.unlink()

    def add_document(self, document: dict, chunks: list[dict]) -> None:
        vectors = embed([chunk["text"] for chunk in chunks])

        with self.lock:
            self.documents[document["doc_id"]] = document
            self.chunks.extend(chunks)
            if len(self.embeddings):
                self.embeddings = np.vstack([self.embeddings, vectors])
            else:
                self.embeddings = vectors
            self.build_keyword_index()
            self.save()

    def remove_document(self, doc_id: str) -> None:
        with self.lock:
            keep = [
                i for i, chunk in enumerate(self.chunks) if chunk["doc_id"] != doc_id
            ]
            del self.documents[doc_id]
            self.chunks = [self.chunks[i] for i in keep]
            self.embeddings = self.embeddings[keep]
            self.build_keyword_index()
            self.delete_files(doc_id)
            self.save()

    def search(self, question: str, limit: int = 8) -> list[dict]:
        if not self.chunks:
            return []

        question_vector = embed([question])[0]

        with self.lock:
            vector_scores = self.embeddings @ question_vector
            vector_ranking = np.argsort(-vector_scores)[:CANDIDATES]

            keyword_scores = self.bm25.get_scores(tokenize(question))
            keyword_ranking = [
                i
                for i in np.argsort(-keyword_scores)[:CANDIDATES]
                if keyword_scores[i] > 0
            ]

            fused_scores: dict[int, float] = {}
            for ranking in (vector_ranking, keyword_ranking):
                for rank, i in enumerate(ranking):
                    score = 1 / (RRF_K + rank + 1)
                    fused_scores[int(i)] = fused_scores.get(int(i), 0) + score

            best = sorted(fused_scores, key=fused_scores.get, reverse=True)[:limit]
            return [self.chunks[i] for i in best]
