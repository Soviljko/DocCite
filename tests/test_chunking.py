from app.chunking import CHUNK_SIZE, chunk_pages, split_text

SENTENCES = [f"This is sentence number {i} in the test." for i in range(60)]
LONG_PAGE = " ".join(SENTENCES)


def test_chunks_never_cross_page_boundaries():
    pages = [LONG_PAGE, "Second page text."]

    chunks = chunk_pages(pages, "doc1", "test.pdf")

    for chunk in chunks:
        assert chunk["text"] in pages[chunk["page"] - 1]
    assert chunks[-1]["page"] == 2


def test_long_page_is_split_into_chunks_of_limited_size():
    text = LONG_PAGE

    chunks = split_text(text)

    assert len(chunks) > 1
    assert all(len(chunk) <= CHUNK_SIZE for chunk in chunks)


def test_neighbouring_chunks_overlap():
    text = LONG_PAGE

    chunks = split_text(text)

    for previous, current in zip(chunks, chunks[1:]):
        first_sentence = current.split(". ")[0] + "."
        assert first_sentence in previous


def test_empty_pages_give_no_chunks_and_keep_page_numbers():
    pages = ["", "   ", "\n\n", "One sentence."]

    chunks = chunk_pages(pages, "doc1", "test.pdf")

    assert [chunk["page"] for chunk in chunks] == [4]
    assert all(chunk["text"].strip() for chunk in chunks)
