import uuid
from pathlib import Path

from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from openai import OpenAIError
from pydantic import BaseModel, Field

from app.answer import answer_question
from app.chunking import chunk_pages
from app.config import DATA_DIR, STATIC_DIR
from app.index import DocumentIndex
from app.parsing import parse_document

ALLOWED_EXTENSIONS = {".pdf", ".docx"}
MAX_FILE_SIZE = 20 * 1024 * 1024
OPENAI_ERROR = "The OpenAI API is not available. Check the API key and try again."

app = FastAPI(title="DocCite")
index = DocumentIndex(DATA_DIR)


class AskRequest(BaseModel):
    question: str = Field(max_length=2000)


def summarize(document: dict) -> dict:
    return {
        "doc_id": document["doc_id"],
        "filename": document["filename"],
        "page_count": len(document["pages"]),
        "chunk_count": document["chunk_count"],
        "has_page_numbers": document["has_page_numbers"],
    }


def read_pages(path: Path, doc_id: str, filename: str) -> tuple[list[str], bool]:
    try:
        return parse_document(path)
    except ValueError as error:
        index.delete_files(doc_id)
        raise HTTPException(400, f"{filename}: {error}") from error
    except Exception as error:
        index.delete_files(doc_id)
        raise HTTPException(400, f"{filename}: the file is damaged.") from error


def process_file(file: UploadFile) -> dict:
    extension = Path(file.filename).suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(400, f"{file.filename}: only PDF and DOCX are supported.")
    content = file.file.read(MAX_FILE_SIZE + 1)
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(400, f"{file.filename}: the file is larger than 20 MB.")

    doc_id = uuid.uuid4().hex
    path = index.save_file(doc_id, extension, content)
    pages, has_page_numbers = read_pages(path, doc_id, file.filename)
    chunks = chunk_pages(pages, doc_id, file.filename)

    document = {
        "doc_id": doc_id,
        "filename": file.filename,
        "pages": pages,
        "has_page_numbers": has_page_numbers,
        "chunk_count": len(chunks),
    }
    try:
        index.add_document(document, chunks)
    except OpenAIError as error:
        index.delete_files(doc_id)
        raise HTTPException(502, f"{file.filename}: {OPENAI_ERROR}") from error

    return summarize(document)


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/documents", status_code=201)
def upload_documents(files: list[UploadFile]):
    return [process_file(file) for file in files]


@app.get("/api/documents")
def list_documents():
    return [summarize(document) for document in index.documents.values()]


@app.delete("/api/documents/{doc_id}", status_code=204)
def delete_document(doc_id: str):
    if doc_id not in index.documents:
        raise HTTPException(404, "Document not found.")
    index.remove_document(doc_id)


@app.get("/api/documents/{doc_id}/file")
def get_document_file(doc_id: str):
    if doc_id not in index.documents:
        raise HTTPException(404, "Document not found.")
    pdf_path = index.files_dir / f"{doc_id}.pdf"
    if not pdf_path.exists():
        raise HTTPException(404, "This document has no PDF version.")

    return FileResponse(pdf_path, media_type="application/pdf")


@app.post("/api/ask")
def ask(request: AskRequest):
    question = request.question.strip()
    if not question:
        raise HTTPException(400, "Please enter a question.")
    if not index.chunks:
        raise HTTPException(400, "Upload a document before asking a question.")

    try:
        return answer_question(question, index)
    except OpenAIError as error:
        raise HTTPException(502, OPENAI_ERROR) from error


app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
