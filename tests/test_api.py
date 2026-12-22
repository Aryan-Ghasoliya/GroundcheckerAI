
import pytest
import app as app_module

from fastapi.testclient import TestClient
from langchain_core.documents import Document


# ==========================================
# INITIALIZE TEST CLIENT
# ==========================================

client = TestClient(app_module.app)


# ==========================================
# SAMPLE TEST DATA
# ==========================================

SAMPLE_DOCUMENT_ID = "test_document_001"

SAMPLE_ANSWER = (
    "Eligible full-time employees receive "
    "18 days of paid annual leave."
)


SAMPLE_VERIFICATION_RESULT = {

    "claim_results": [
        {
            "claim": SAMPLE_ANSWER,
            "verdict": "SUPPORTED",
            "reasoning": "The evidence supports the claim.",
            "evidence_quotes": [SAMPLE_ANSWER],
            "sources": [
                {
                    "source": "sample_policy.pdf",
                    "page": 1,
                    "chunk_id": "chunk_001"
                }
            ],
            "retrieved_chunks": 1
        }
    ],

    "missing_fact_results": [
        {
            "required_fact": SAMPLE_ANSWER,
            "status": "PRESENT",
            "reasoning": "The required fact is present.",
            "answer_quote": SAMPLE_ANSWER
        }
    ],

    "summary": {
        "total_claims": 1,
        "verdicts": {
            "SUPPORTED": 1,
            "PARTIALLY_SUPPORTED": 0,
            "UNSUPPORTED": 0,
            "CONTRADICTED": 0
        },
        "total_required_facts": 1,
        "required_fact_status": {
            "PRESENT": 1,
            "PARTIALLY_PRESENT": 0,
            "MISSING": 0
        }
    }
}


# ==========================================
# TEST 1: HEALTH CHECK
# ==========================================

def test_health_check():

    response = client.get("/")

    assert response.status_code == 200

    assert response.json()["status"] == "healthy"

    assert response.json()["application"] == "GroundCheck AI"


# ==========================================
# TEST 2: INVALID PDF EXTENSION
# ==========================================

def test_upload_invalid_file():

    response = client.post(
        "/documents/upload",
        files={
            "file": (
                "sample.txt",
                b"This is a text file.",
                "text/plain"
            )
        }
    )

    assert response.status_code == 400

    assert response.json()["detail"] == (
        "Only PDF files are allowed."
    )


# ==========================================
# TEST 3: VALID PDF UPLOAD
# ==========================================

def test_upload_valid_pdf(monkeypatch):

    sample_pages = [
        Document(
            page_content="Sample policy page.",
            metadata={"page": 0}
        )
    ]

    sample_chunks = [
        Document(
            page_content="Sample policy chunk.",
            metadata={
                "document_id": "test_document",
                "chunk_id": "test_chunk_001"
            }
        )
    ]

    monkeypatch.setattr(
        app_module,
        "process_pdf",
        lambda **kwargs: (sample_pages, sample_chunks)
    )

    monkeypatch.setattr(
        app_module,
        "build_vector_store",
        lambda chunks: None
    )

    response = client.post(
        "/documents/upload",
        files={
            "file": (
                "sample.pdf",
                b"%PDF-1.4 fake test PDF content",
                "application/pdf"
            )
        }
    )

    assert response.status_code == 201

    data = response.json()

    assert data["filename"] == "sample.pdf"

    assert data["status"] == "indexed"

    assert data["pages_processed"] == 1

    assert data["chunks_created"] == 1

    assert data["chunks_stored"] == 1


# ==========================================
# TEST 4: ROLLBACK WHEN INDEXING FAILS
# ==========================================

def test_upload_rollback_on_indexing_failure(monkeypatch):

    sample_pages = [
        Document(
            page_content="Sample policy page.",
            metadata={"page": 0}
        )
    ]

    sample_chunks = [
        Document(
            page_content="Sample policy chunk.",
            metadata={
                "document_id": "test_document",
                "chunk_id": "test_chunk_001"
            }
        )
    ]

    deleted_documents = []

    monkeypatch.setattr(
        app_module,
        "process_pdf",
        lambda **kwargs: (sample_pages, sample_chunks)
    )

    def mock_build_vector_store(chunks):
        raise RuntimeError("Simulated ChromaDB failure")

    def mock_delete_document(document_id):

        deleted_documents.append(document_id)

    monkeypatch.setattr(
        app_module,
        "build_vector_store",
        mock_build_vector_store
    )

    monkeypatch.setattr(
        app_module,
        "delete_document_from_vector_store",
        mock_delete_document
    )

    response = client.post(
        "/documents/upload",
        files={
            "file": (
                "sample.pdf",
                b"%PDF-1.4 fake test PDF content",
                "application/pdf"
            )
        }
    )

    assert response.status_code == 500

    assert len(deleted_documents) == 1

    assert len(deleted_documents[0]) > 0


# ==========================================
# TEST 5: INVALID QUESTION
# ==========================================

def test_empty_question():

    response = client.post(
        "/documents/ask",
        json={
            "document_id": SAMPLE_DOCUMENT_ID,
            "question": "   ",
            "k": 4
        }
    )

    assert response.status_code == 400

    assert response.json()["detail"] == (
        "Question cannot be empty."
    )


# ==========================================
# TEST 6: RAG QUESTION ANSWERING
# ==========================================

def test_rag_question_answering(monkeypatch):

    monkeypatch.setattr(
        app_module,
        "generate_answer",
        lambda **kwargs: {
            "answer": SAMPLE_ANSWER,
            "sources": [
                {
                    "source": "sample_policy.pdf",
                    "page": 1,
                    "chunk_id": "chunk_001"
                }
            ],
            "retrieved_chunks": 1
        }
    )

    response = client.post(
        "/documents/ask",
        json={
            "document_id": SAMPLE_DOCUMENT_ID,
            "question": "Explain annual leave.",
            "k": 4
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["answer"] == SAMPLE_ANSWER

    assert data["status"] == "completed"

    assert data["retrieved_chunks"] == 1


# ==========================================
# TEST 7: MANUAL ANSWER VERIFICATION
# ==========================================

def test_manual_answer_verification(monkeypatch):

    monkeypatch.setattr(
        app_module,
        "verify_answer",
        lambda **kwargs: SAMPLE_VERIFICATION_RESULT
    )

    response = client.post(
        "/documents/verify",
        json={
            "document_id": SAMPLE_DOCUMENT_ID,
            "answer": SAMPLE_ANSWER,
            "required_facts": [SAMPLE_ANSWER],
            "k": 4
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["mode"] == "manual"

    assert data["answer"] == SAMPLE_ANSWER

    assert data["claim_results"][0]["verdict"] == "SUPPORTED"

    assert data["missing_fact_results"][0]["status"] == "PRESENT"

    assert data["status"] == "completed"


# ==========================================
# TEST 8: RAG ANSWER VERIFICATION
# ==========================================

def test_rag_answer_verification(monkeypatch):

    monkeypatch.setattr(
        app_module,
        "generate_answer",
        lambda **kwargs: {
            "answer": SAMPLE_ANSWER,
            "sources": [],
            "retrieved_chunks": 1
        }
    )

    monkeypatch.setattr(
        app_module,
        "verify_answer",
        lambda **kwargs: SAMPLE_VERIFICATION_RESULT
    )

    response = client.post(
        "/documents/verify",
        json={
            "document_id": SAMPLE_DOCUMENT_ID,
            "question": "Explain annual leave.",
            "required_facts": [SAMPLE_ANSWER],
            "k": 4
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["mode"] == "rag"

    assert data["question"] == "Explain annual leave."

    assert data["answer"] == SAMPLE_ANSWER

    assert data["status"] == "completed"


# ==========================================
# TEST 9: BOTH ANSWER AND QUESTION
# ==========================================

def test_both_answer_and_question():

    response = client.post(
        "/documents/verify",
        json={
            "document_id": SAMPLE_DOCUMENT_ID,
            "answer": SAMPLE_ANSWER,
            "question": "Explain annual leave.",
            "k": 4
        }
    )

    assert response.status_code == 400

    assert "either an answer or a question" in (
        response.json()["detail"]
    )


# ==========================================
# TEST 10: EMPTY REQUIRED FACT
# ==========================================

def test_empty_required_fact():

    response = client.post(
        "/documents/verify",
        json={
            "document_id": SAMPLE_DOCUMENT_ID,
            "answer": SAMPLE_ANSWER,
            "required_facts": [""],
            "k": 4
        }
    )

    assert response.status_code == 400

    assert response.json()["detail"] == (
        "Required facts cannot contain empty values."
    )


# ==========================================
# TEST 11: INVALID RETRIEVAL COUNT
# ==========================================

def test_invalid_retrieval_count():

    response = client.post(
        "/documents/ask",
        json={
            "document_id": SAMPLE_DOCUMENT_ID,
            "question": "Explain annual leave.",
            "k": 15
        }
    )

    assert response.status_code == 422


# ==========================================
# TEST 12: EMPTY DOCUMENT ID
# ==========================================

def test_empty_document_id():

    response = client.post(
        "/documents/verify",
        json={
            "document_id": "",
            "answer": SAMPLE_ANSWER,
            "required_facts": [],
            "k": 4
        }
    )

    assert response.status_code == 400

    assert response.json()["detail"] == (
        "Document ID cannot be empty."
    )
