from app.services.document_processor import DocumentProcessor


def test_chunk_text_with_overlap():
    processor = DocumentProcessor()
    text = "word " * 500  # long text
    chunks = processor.chunk_text(text, chunk_size=100, chunk_overlap=20)

    assert len(chunks) > 1
    assert all(c.content for c in chunks)
    assert chunks[0].chunk_index == 0


def test_extract_txt():
    processor = DocumentProcessor()
    text = processor.extract_text("notes.txt", b"Hello RAG world")
    assert text == "Hello RAG world"


def test_reject_bad_extension():
    processor = DocumentProcessor()
    try:
        processor.validate_extension("malware.exe")
        assert False, "Should have raised"
    except Exception as exc:
        assert "Unsupported" in str(exc)
