# 1. DocCite

DocCite is an application for working with documents where you upload files, ask questions, and get answers with exact citations you can verify later.

## 2. Docker
- Requires only Docker (Docker Desktop)
- Key step: copy `.env.example` → `.env` and set `OPENAI_API_KEY=`
- Default chat model is `gpt-4o` (configurable via `CHAT_MODEL` in `.env`)
- Run `docker compose up --build`, then open `localhost:8000`

## 3. Without Docker
- Python 3.12+
- LibreOffice: DOCX files have no pages of their own, so LibreOffice lays them out like Word
- Without LibreOffice: a DOCX is treated as a single page, and the UI notes that page numbers are unavailable
- If `soffice` is not on `PATH`: set the full path via `SOFFICE_PATH` in `.env`
- Commands: create and activate a `venv`, run `pip install -r requirements.txt`, then start with `uvicorn app.main:app --reload`

## 4. Tests
- Do not call OpenAI (uses a mock embedder and mock LLM); run `python -m pytest`

## 5. How It Works
- OpenAI is used strictly for embeddings and chat completions—no managed retrieval or search service is used
- 1) PyMuPDF, page by page · DOCX → PDF via LibreOffice so page numbers are accurate
- 2) ~800 characters, sentence-aware, with slight overlap · each page is processed separately → every chunk belongs to a single page
- 3) Top 20 semantic embeddings + top 20 BM25 (keyword matching for numbers and names) → fused with RRF → top 8 results
- 4) Structured JSON: `answer`, `answerable`, and `citations` (source + verbatim quote) · no answer → fixed fallback message with no citations · partial answer → citations plus what is missing
- 5) Each quote is matched against the full page: exact match → kept · similarity ≥ 90% → replaced with the exact text from the page · anything else → dropped · all fail → one stricter retry

## 6. Trade-offs and Next Steps
- No OCR for scanned PDFs
- Highlighting citations inside the PDF
- Evaluation question set to measure accuracy / reranker
- (Optional) Simple storage without a database, sufficient for small document sets
