import json

from app.citations import verify_citations
from app.config import CHAT_MODEL, get_openai_client
from app.index import DocumentIndex

NOT_FOUND = "I couldn't find the answer in the uploaded documents."
NO_RELIABLE_ANSWER = "I couldn't find a reliable answer in the uploaded documents."

SYSTEM_PROMPT = """You answer questions using only the numbered sources you are given.

Rules:
- Use only information from the sources. Do not use outside knowledge.
- If the sources contain nothing that answers the question, set "answerable" to \
false and return an empty list of citations.
- If the sources answer only part of the question, set "answerable" to true, \
answer that part with citations, and end the answer with one sentence that names \
every part of the question the documents do not cover.
- Support every claim in the answer with at least one citation.
- A citation has "source" (the source label, for example "S2") and "quote".
- The quote must be copied word for word from that one source: one or two \
sentences, with no changes and no "...".
- Do not mention source labels like [S1] in the answer text.
- Write the answer in the language of the question. Quotes always stay in the \
original language of the source.

Return only JSON in this format:
{"answer": "...", "answerable": true, "citations": [{"source": "S1", "quote": "..."}]}
"""

STRICT_REMINDER = (
    "Your previous quotes could not be found in the sources. "
    "Copy every quote exactly, character by character, from a single source."
)


def format_sources(sources: list[dict]) -> str:
    parts = []
    for number, chunk in enumerate(sources, start=1):
        header = f"[S{number}] {chunk['filename']}, page {chunk['page']}"
        parts.append(f"{header}\n{chunk['text']}")
    return "\n\n".join(parts)


def ask_llm(question: str, sources: list[dict], strict: bool) -> dict:
    user_message = f"Sources:\n\n{format_sources(sources)}\n\nQuestion: {question}"
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_message},
    ]
    if strict:
        messages.append({"role": "user", "content": STRICT_REMINDER})

    response = get_openai_client().chat.completions.create(
        model=CHAT_MODEL,
        messages=messages,
        temperature=0,
        response_format={"type": "json_object"},
    )
    try:
        return json.loads(response.choices[0].message.content)
    except (json.JSONDecodeError, TypeError):
        return {}


def answer_question(question: str, index: DocumentIndex) -> dict:
    sources = index.search(question)

    for strict in (False, True):
        result = ask_llm(question, sources, strict)
        if result.get("answerable") is False:
            return {"answer": NOT_FOUND, "citations": []}

        citations = verify_citations(
            result.get("citations") or [], sources, index.documents
        )
        if citations:
            return {"answer": result.get("answer", ""), "citations": citations}

    return {"answer": NO_RELIABLE_ANSWER, "citations": []}
