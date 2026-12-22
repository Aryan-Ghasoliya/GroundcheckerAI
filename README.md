# GroundCheck AI

### Evidence-Based AI Answer Verification & Hallucination Detection

GroundCheck AI is a document-grounded verification system that checks
whether statements in an AI-generated or manually submitted answer are
supported by a reference PDF. It combines Retrieval-Augmented Generation
(RAG), Groq LLMs, semantic retrieval, quotation validation, and
source-linked evidence.

## Features

-   PDF upload, text extraction, and chunking.
-   Local semantic embeddings using `all-MiniLM-L6-v2`.
-   Persistent vector storage and document-specific retrieval with
    ChromaDB.
-   RAG-based question answering using Groq.
-   Claim extraction and claim-level verification.
-   Evidence quotation validation and source/page/chunk linking.
-   Required-fact completeness checking.
-   FastAPI endpoints for upload, question answering, and verification.

## Verification outcomes

### Claim verdicts

  -----------------------------------------------------------------------
  Verdict                             Meaning
  ----------------------------------- -----------------------------------
  `SUPPORTED`                         Evidence directly supports the
                                      claim.

  `PARTIALLY_SUPPORTED`               Evidence supports only part of the
                                      claim or a qualification is
                                      omitted.

  `UNSUPPORTED`                       Retrieved evidence does not
                                      establish the claim.

  `CONTRADICTED`                      Evidence conflicts with the claim.
  -----------------------------------------------------------------------

### Required-fact statuses

  Status                Meaning
  --------------------- -------------------------------------------------
  `PRESENT`             Required information is present.
  `PARTIALLY_PRESENT`   Required information is incomplete.
  `MISSING`             Required information is absent or insufficient.

## Architecture

``` mermaid
flowchart TD
    A[Reference PDF] --> B[FastAPI Upload]
    B --> C[Text Extraction and Chunking]
    C --> D[Embedding Generation]
    D --> E[(ChromaDB)]
    U[User Question] --> F[RAG Retrieval]
    E --> F
    F --> G[Groq LLM]
    G --> H[Generated Answer]
    H --> I[Claim Extraction]
    I --> J[Evidence Retrieval]
    E --> J
    J --> K[Claim Verification]
    K --> L[Quotation Validation]
    L --> M[Linked Evidence]
    H --> N[Required Fact Detection]
    M --> O[Final Verification Response]
    N --> O
```

## Technology stack

  Technology                           Purpose
  ------------------------------------ --------------------------------------
  Python                               Application development
  FastAPI                              REST API
  LangChain                            Document and LLM workflows
  Groq API                             Answer generation and claim analysis
  Hugging Face Sentence Transformers   Local embeddings
  `all-MiniLM-L6-v2`                   Embedding model
  ChromaDB                             Vector storage and similarity search
  PyPDF / PyPDFLoader                  PDF processing
  Pydantic                             Data validation
  Uvicorn                              ASGI server
  Pytest                               Automated tests

## Workflow

1.  **PDF ingestion:** Validate the PDF, extract page text, split it
    into chunks, and attach document metadata.
2.  **Indexing:** Generate embeddings for chunks and store them in
    ChromaDB.
3.  **Answer generation:** Retrieve relevant chunks for a user question
    and provide the context to the Groq LLM.
4.  **Claim extraction:** Break the submitted or generated answer into
    independently verifiable claims.
5.  **Evidence retrieval:** Retrieve relevant chunks for each claim,
    filtered by document ID.
6.  **Claim verification:** Assess each claim against the retrieved
    evidence.
7.  **Evidence validation:** Check generated quotations against
    retrieved text and link validated quotes to source filename, page,
    and chunk ID.
8.  **Missing-fact detection:** Evaluate user-specified required facts
    as present, partially present, or missing.
9.  **Response:** Return claims, verdicts, evidence, source metadata,
    missing-fact results, and summary as JSON.

## Project structure

``` text
GroundcheckerAI/
├── app.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
├── core/
│   ├── __init__.py
│   ├── extractor.py
│   ├── vectorstore.py
│   ├── llm.py
│   ├── rag.py
│   ├── claim_extractor.py
│   ├── evidence_retriever.py
│   ├── claim_verifier.py
│   ├── missing_fact_detector.py
│   ├── verification_schemas.py
│   └── verification_service.py
└── tests/
    ├── __init__.py
    ├── test_extractor.py
    ├── test_vectorstore.py
    ├── test_claim_verifier.py
    ├── test_missing_facts.py
    └── test_api.py
```

This is the intended structure based on the project implementation
discussed; adjust it if your local filenames differ. Runtime data
folders such as `uploads/` and `vector_db/` should not be committed.

## Installation

Prerequisites: Python 3.12, Git, and a Groq API key.

``` bash
git clone https://github.com/Aryan-Ghasoliya/GroundcheckerAI.git
cd GroundcheckerAI
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Create a `.env` file in the project root:

``` env
GROQ_API_KEY=your_groq_api_key
```

Do not commit `.env` or expose your API key. Keep `.env.example` limited
to placeholder values.

## Run the application

`app.py` is the application entry point.

``` bash
uvicorn app:app --reload
```

Open the interactive API documentation at:

`http://127.0.0.1:8000/docs`

## API endpoints

  -----------------------------------------------------------------------
  Endpoint                Method                  Purpose
  ----------------------- ----------------------- -----------------------
  `/documents/upload`     POST                    Upload, process, and
                                                  index a PDF.

  `/documents/ask`        POST                    Ask a question using
                                                  document-grounded RAG.

  `/documents/verify`     POST                    Verify a manual answer
                                                  or an answer generated
                                                  through RAG.
  -----------------------------------------------------------------------

Example manual verification request (use the exact schema shown by your
running Swagger documentation):

``` json
{
  "document_id": "YOUR_DOCUMENT_ID",
  "answer": "Eligible full-time employees receive 18 days of paid annual leave for each completed calendar year.",
  "required_facts": []
}
```

The API returns extracted claims, verdicts, validated evidence, source
metadata, missing-fact results, and a summary.

## Testing

Run the test suite:

``` bash
python -m pytest tests/ -v
```

Tests cover PDF extraction, vector-store operations, claim verification,
evidence quote validation and linking, missing-fact detection, and API
behaviour.

The initial manual evaluation suite achieved 8/8 passing cases.
Additional API evaluation scenarios confirmed contradiction detection,
unsupported claim handling, and qualification-omission detection.

## Reliability and limitations

-   Retrieval is filtered by document ID to reduce evidence mixing.
-   Uploaded PDFs are validated before processing.
-   Failed ingestion includes cleanup of uploaded files and indexed
    records.
-   Evidence quotations are checked against retrieved document text
    before being linked.
-   A retrieved passage is not automatically proof of a claim.
-   Quote matching confirms that text exists in retrieved evidence; it
    does not independently prove the logical correctness of an LLM's
    reasoning.
-   The current ingestion pipeline focuses on text-based PDFs; scanned
    PDFs require OCR.
-   Verification quality depends on document quality, retrieval
    relevance, and LLM assessment.

## Future improvements

-   OCR for scanned PDFs.
-   Multi-document verification.
-   Hybrid retrieval and reranking.
-   Confidence calibration and larger evaluation datasets.
-   Additional document formats.
-   Interactive frontend and reports with clickable source references.
-   Better handling of numerical, temporal, and conditional claims.

------------------------------------------------------------------------

**Built with Python, FastAPI, LangChain, Groq, Hugging Face, and
ChromaDB.**
