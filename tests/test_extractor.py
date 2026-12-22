
import pytest

from langchain_core.documents import Document

from core.extractor import (
    load_pdf,
    split_document,
    DocumentProcessingError
)


# ==========================================
# TEST 1: PDF DOES NOT EXIST
# ==========================================

def test_pdf_file_not_found():

    with pytest.raises(DocumentProcessingError):

        load_pdf("uploads/non_existing.pdf")


# ==========================================
# TEST 2: PDF LOADER ERROR
# ==========================================

def test_pdf_loader_error(tmp_path, monkeypatch):

    pdf_path = tmp_path / "corrupted.pdf"
    pdf_path.write_bytes(b"invalid pdf")

    class MockLoader:

        def __init__(self, path):
            pass

        def load(self):
            raise Exception("PDF loading failed")

    monkeypatch.setattr(
        "core.extractor.PyPDFLoader",
        MockLoader
    )

    with pytest.raises(DocumentProcessingError):

        load_pdf(str(pdf_path))


# ==========================================
# TEST 3: PDF CONTAINS NO PAGES
# ==========================================

def test_pdf_contains_no_pages(tmp_path, monkeypatch):

    pdf_path = tmp_path / "empty.pdf"
    pdf_path.write_bytes(b"%PDF-1.4")

    class MockLoader:

        def __init__(self, path):
            pass

        def load(self):
            return []

    monkeypatch.setattr(
        "core.extractor.PyPDFLoader",
        MockLoader
    )

    with pytest.raises(DocumentProcessingError):

        load_pdf(str(pdf_path))


# ==========================================
# TEST 4: PDF CONTAINS NO EXTRACTABLE TEXT
# ==========================================

def test_pdf_contains_no_text(tmp_path, monkeypatch):

    pdf_path = tmp_path / "scanned.pdf"
    pdf_path.write_bytes(b"%PDF-1.4")

    class MockLoader:

        def __init__(self, path):
            pass

        def load(self):
            return [
                Document(
                    page_content="   ",
                    metadata={"page": 0}
                )
            ]

    monkeypatch.setattr(
        "core.extractor.PyPDFLoader",
        MockLoader
    )

    with pytest.raises(DocumentProcessingError):

        load_pdf(str(pdf_path))


# ==========================================
# TEST 5: VALID DOCUMENT CHUNKING
# ==========================================

def test_valid_document_chunking():

    docs = [
        Document(
            page_content=(
                "Eligible full-time employees receive "
                "18 days of paid annual leave."
            ),
            metadata={"page": 0}
        )
    ]

    chunks = split_document(
        docs=docs,
        document_id="test_document_001",
        original_filename="sample_policy.pdf"
    )

    assert len(chunks) > 0

    assert chunks[0].metadata["document_id"] == (
        "test_document_001"
    )

    assert chunks[0].metadata["source"] == (
        "sample_policy.pdf"
    )

    assert chunks[0].metadata["page"] == 1

    assert chunks[0].metadata["chunk_id"] == (
        "test_document_001_1"
    )

    assert chunks[0].metadata["chunk_index"] == 0
