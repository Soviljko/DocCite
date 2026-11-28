from rapidfuzz import fuzz

MIN_SCORE = 90
CHARACTER_MAP = str.maketrans(
    {"\n": " ", "‘": "'", "’": "'", "“": '"', "”": '"'}
)


def expand_to_words(text: str, start: int, end: int) -> str:
    while start > 0 and text[start - 1].isalnum():
        start -= 1
    while end < len(text) and text[end].isalnum():
        end += 1
    return text[start:end].strip()


def find_quote(quote: str, page_text: str) -> str | None:
    page = page_text.translate(CHARACTER_MAP)
    target = " ".join(quote.translate(CHARACTER_MAP).split())
    if not target:
        return None

    start = page.find(target)
    if start != -1:
        return expand_to_words(page_text, start, start + len(target))

    match = fuzz.partial_ratio_alignment(target, page, score_cutoff=MIN_SCORE)
    if match is None:
        return None
    return expand_to_words(page_text, match.dest_start, match.dest_end)


def verify_citations(
    citations: list[dict], sources: list[dict], documents: dict[str, dict]
) -> list[dict]:
    labels = {f"S{number}": chunk for number, chunk in enumerate(sources, start=1)}
    verified = []

    for citation in citations:
        if not isinstance(citation, dict):
            continue
        chunk = labels.get(citation.get("source"))
        if chunk is None:
            continue
        page_text = documents[chunk["doc_id"]]["pages"][chunk["page"] - 1]
        quote = find_quote(str(citation.get("quote", "")), page_text)
        if quote is None:
            continue

        result = {
            "doc_id": chunk["doc_id"],
            "filename": chunk["filename"],
            "page": chunk["page"],
            "quote": quote,
        }
        if result not in verified:
            verified.append(result)

    return verified
