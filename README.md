# DocCite

DocCite is a small web app for asking questions about your own documents. You upload PDF or DOCX files and ask a question. The answer comes only from those files, and every answer shows its sources: the file, the page and the exact text that supports it. Click a citation to open the PDF at that page.

## Run with Docker (recommended)

You only need [Docker](https://docs.docker.com/get-docker/). LibreOffice and all Python packages are installed inside the container.

```bash
cp .env.example .env        # on Windows: copy .env.example .env
# open .env and set OPENAI_API_KEY
docker compose up --build
```

Open http://localhost:8000.

Uploaded documents are stored in `./data` on your machine, so they are still there after a restart.

## Run without Docker

Requirements:

- Python 3.12 or newer
- LibreOffice. It is optional but recommended, because DOCX files get real page numbers only when LibreOffice is installed. Without it, a DOCX file is treated as one page and the UI shows that page numbers are not available.

```bash
python -m venv .venv
source .venv/bin/activate          # on Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env               # then set OPENAI_API_KEY
uvicorn app.main:app --reload
```

Open http://localhost:8000.

If LibreOffice is installed but `soffice` is not on your PATH (common on Windows), set the full path in `.env`:

```
SOFFICE_PATH=C:\Program Files\LibreOffice\program\soffice.exe
```

## Configuration

All settings are read from `.env`:

| Variable | Default | Description |
|---|---|---|
| `OPENAI_API_KEY` | (none) | Required for uploading and asking |
| `CHAT_MODEL` | `gpt-4o-mini` | Model that writes the answer |
| `EMBEDDING_MODEL` | `text-embedding-3-small` | Model used for search |
| `SOFFICE_PATH` | `soffice` on PATH | Path to LibreOffice |

The app starts without an API key. Upload and questions then return a clear error.

## Tests

```bash
python -m pytest
```

The tests do not call the OpenAI API. They use small fixture files and a fake embedder and LLM.

## How it works

1. **Parsing by page.** PDFs are read page by page with PyMuPDF. DOCX files are first converted to PDF with LibreOffice, because a DOCX file has no fixed pages. This way page numbers match what the user sees in Word. Broken words at line ends and ligatures are cleaned up. Scanned PDFs without text are rejected.
2. **Chunking inside pages.** Each page is split on sentence boundaries into chunks of about 800 characters, with a small overlap. A chunk never crosses a page boundary, so every chunk has one exact page number.
3. **Hybrid search.** Every chunk is embedded with the OpenAI Embeddings API. For a question, the app takes the top 20 chunks by embedding similarity and the top 20 by BM25 keyword search, and merges both lists with Reciprocal Rank Fusion. BM25 finds exact names and numbers that embeddings often miss. The best 8 chunks are used.
4. **Answer in JSON.** The chunks are sent to the Chat Completions API as labelled sources (`[S1]`, `[S2]`, ...) with strict rules: answer only from the sources, and quote word for word. The model returns JSON with the answer, an `answerable` flag and citations. If the sources do not contain the answer, the app says so and shows no citations.
5. **Citation check.** Every quote is checked against the full text of its page:
   - an exact match is kept,
   - a near match (fuzzy score of 90 or more) is replaced with the real text from the page,
   - anything else is dropped.

   If the model gave citations and all of them were dropped, the app asks once more with a stricter instruction. If that also fails, it answers that no reliable answer was found. **Every quote shown in the UI exists on the cited page.**

The OpenAI API is used only for embeddings and chat completions. Parsing, chunking, search, prompting and citation checking are implemented in this project, without RAG frameworks or hosted file search.

## API

| Method | Path | Description |
|---|---|---|
| `POST` | `/api/documents` | Upload one or more files (form field `files`) |
| `GET` | `/api/documents` | List documents |
| `DELETE` | `/api/documents/{doc_id}` | Delete a document and its files |
| `GET` | `/api/documents/{doc_id}/file` | PDF version of a document |
| `POST` | `/api/ask` | Ask a question: `{"question": "..."}` |

Interactive API docs are available at http://localhost:8000/docs.

## Trade-offs and next steps

- **No OCR.** Scanned PDFs are rejected. Adding OCR (for example Tesseract) would make them searchable.
- **DOCX without LibreOffice** has no page numbers and loses tables. Docker always includes LibreOffice.
- **Simple storage.** Documents, chunks and embeddings live in memory and in JSON and `.npy` files. This is fine for a local app with a few documents. Many documents would need a vector database.
- **Simple chunking.** Chunk size is measured in characters, not tokens, and sentences are split with a regular expression. A proper sentence splitter and token-based sizes would be more precise.
- **Next steps:** highlight the quote inside the PDF viewer, add a reranker after the hybrid search, and build a small evaluation set of questions with known answers to measure answer and citation accuracy.
