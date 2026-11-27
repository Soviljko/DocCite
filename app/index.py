import json
from pathlib import Path


class DocumentIndex:
    def __init__(self, data_dir: Path):
        self.files_dir = data_dir / "files"
        self.store_path = data_dir / "store.json"
        self.documents: dict[str, dict] = {}
        self.chunks: list[dict] = []

        self.files_dir.mkdir(parents=True, exist_ok=True)
        if self.store_path.exists():
            data = json.loads(self.store_path.read_text(encoding="utf-8"))
            self.documents = data["documents"]
            self.chunks = data["chunks"]

    def save(self) -> None:
        data = {"documents": self.documents, "chunks": self.chunks}
        self.store_path.write_text(json.dumps(data), encoding="utf-8")

    def save_file(self, doc_id: str, extension: str, content: bytes) -> Path:
        path = self.files_dir / f"{doc_id}{extension}"
        path.write_bytes(content)

        return path

    def delete_files(self, doc_id: str) -> None:
        for path in self.files_dir.glob(f"{doc_id}.*"):
            path.unlink()

    def add_document(self, document: dict, chunks: list[dict]) -> None:
        self.documents[document["doc_id"]] = document
        self.chunks.extend(chunks)
        self.save()

    def remove_document(self, doc_id: str) -> None:
        del self.documents[doc_id]
        self.chunks = [chunk for chunk in self.chunks if chunk["doc_id"] != doc_id]
        self.delete_files(doc_id)
        self.save()
