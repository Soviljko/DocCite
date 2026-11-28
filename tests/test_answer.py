from app import answer

PAGES = ["The delivery takes 14 days."]
CHUNK = {"doc_id": "doc1", "filename": "test.pdf", "page": 1, "text": PAGES[0]}


class FakeIndex:
    documents = {"doc1": {"doc_id": "doc1", "filename": "test.pdf", "pages": PAGES}}

    def search(self, question: str) -> list[dict]:
        return [CHUNK]


def fake_llm(*replies: dict):
    calls = []

    def ask_llm(question: str, sources: list[dict], strict: bool) -> dict:
        calls.append(strict)
        return replies[len(calls) - 1]

    return ask_llm, calls


def test_invented_quote_triggers_one_strict_retry(monkeypatch):
    bad = {
        "answer": "It takes 14 days.",
        "answerable": True,
        "citations": [{"source": "S1", "quote": "Delivery is free for everyone."}],
    }
    good = {
        "answer": "It takes 14 days.",
        "answerable": True,
        "citations": [{"source": "S1", "quote": "The delivery takes 14 days."}],
    }
    ask_llm, calls = fake_llm(bad, good)
    monkeypatch.setattr(answer, "ask_llm", ask_llm)

    result = answer.answer_question("How long is the delivery?", FakeIndex())

    assert calls == [False, True]
    assert result["citations"][0]["quote"] == "The delivery takes 14 days."


def test_question_outside_documents_returns_no_citations(monkeypatch):
    not_found = {"answer": "The documents do not say.", "answerable": False}
    ask_llm, calls = fake_llm(not_found)
    monkeypatch.setattr(answer, "ask_llm", ask_llm)

    result = answer.answer_question("Who won the World Cup?", FakeIndex())

    assert result == {"answer": "The documents do not say.", "citations": []}
    assert calls == [False]
