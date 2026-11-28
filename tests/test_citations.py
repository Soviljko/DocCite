from app.citations import verify_citations

PAGES = [
    "Welcome to the test document. This page is an introduction.",
    "Customers can request a refund within 30 days of purchase.",
]
DOCUMENTS = {"doc1": {"doc_id": "doc1", "filename": "test.pdf", "pages": PAGES}}
SOURCES = [
    {"doc_id": "doc1", "filename": "test.pdf", "page": 1, "text": PAGES[0]},
    {"doc_id": "doc1", "filename": "test.pdf", "page": 2, "text": PAGES[1]},
]


def test_exact_quote_is_kept():
    citations = [{"source": "S2", "quote": "request a refund within 30 days"}]

    verified = verify_citations(citations, SOURCES, DOCUMENTS)

    assert verified == [
        {
            "doc_id": "doc1",
            "filename": "test.pdf",
            "page": 2,
            "quote": "request a refund within 30 days",
        }
    ]


def test_quote_with_small_differences_is_replaced_by_page_text():
    quote = "Customers can request refunds within 30 days"
    citations = [{"source": "S2", "quote": quote}]

    verified = verify_citations(citations, SOURCES, DOCUMENTS)

    assert verified[0]["quote"] == "Customers can request a refund within 30 days"


def test_invented_quote_is_dropped():
    quote = "Customers may ask for money back after 60 days"
    citations = [{"source": "S2", "quote": quote}]

    verified = verify_citations(citations, SOURCES, DOCUMENTS)

    assert verified == []


def test_quote_from_wrong_page_is_dropped():
    citations = [{"source": "S1", "quote": "request a refund within 30 days"}]

    verified = verify_citations(citations, SOURCES, DOCUMENTS)

    assert verified == []
