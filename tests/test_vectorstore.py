
import pytest
from unittest.mock import MagicMock

from langchain_core.documents import Document

from core.vectorstore import (
    build_vector_store,
    delete_document_from_vector_store,
    get_retriever
)


# ==========================================
# TEST 1: EMPTY CHUNKS
# ==========================================

def test_empty_chunks():

    with pytest.raises(ValueError):

        build_vector_store([])


# ==========================================
# TEST 2: INVALID DOCUMENT ID
# ==========================================

def test_invalid_document_id():

    chunks = [
        Document(
            page_content="Sample policy text.",
            metadata={
                "chunk_id": "chunk_001"
            }
        )
    ]

    with pytest.raises(ValueError):

        build_vector_store(chunks)


# ==========================================
# TEST 3: DUPLICATE CHUNK IDS
# ==========================================

def test_duplicate_chunk_ids():

    chunks = [
        Document(
            page_content="First chunk.",
            metadata={
                "document_id": "doc_001",
                "chunk_id": "chunk_001"
            }
        ),
        Document(
            page_content="Second chunk.",
            metadata={
                "document_id": "doc_001",
                "chunk_id": "chunk_001"
            }
        )
    ]

    with pytest.raises(ValueError):

        build_vector_store(chunks)


# ==========================================
# TEST 4: DOCUMENT DELETION
# ==========================================

def test_document_deletion(monkeypatch):

    mock_store = MagicMock()

    monkeypatch.setattr(
        "core.vectorstore.load_vector_store",
        lambda: mock_store
    )

    delete_document_from_vector_store(
        "test_document_001"
    )

    mock_store.delete.assert_called_once_with(
        where={
            "document_id": "test_document_001"
        }
    )


# ==========================================
# TEST 5: INVALID DOCUMENT ID FOR DELETION
# ==========================================

def test_delete_empty_document_id():

    with pytest.raises(ValueError):

        delete_document_from_vector_store("")


# ==========================================
# TEST 6: RETRIEVER FILTER
# ==========================================

def test_retriever_document_filter():

    mock_store = MagicMock()

    get_retriever(
        vector_store=mock_store,
        document_id="test_document_001",
        k=4
    )

    mock_store.as_retriever.assert_called_once_with(
        search_type="similarity",
        search_kwargs={
            "k": 4,
            "filter": {
                "document_id": "test_document_001"
            }
        }
    )


# ==========================================
# TEST 7: INVALID RETRIEVER DOCUMENT ID
# ==========================================

def test_retriever_empty_document_id():

    with pytest.raises(ValueError):

        get_retriever(
            vector_store=MagicMock(),
            document_id="",
            k=4
        )


# ==========================================
# TEST 8: INVALID RETRIEVAL COUNT
# ==========================================

@pytest.mark.parametrize("k", [0, -1, 11, 100])

def test_invalid_retrieval_count(k):

    with pytest.raises(ValueError):

        get_retriever(
            vector_store=MagicMock(),
            document_id="test_document_001",
            k=k
        )
