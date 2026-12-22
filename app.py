
import os
from uuid import uuid4

from fastapi import FastAPI, UploadFile, File, HTTPException
from pydantic import BaseModel, Field
from fastapi.middleware.cors import CORSMiddleware

from core.rag import generate_answer
from core.verification_service import verify_answer

from core.vectorstore import (
    build_vector_store,
    delete_document_from_vector_store
)

from core.extractor import (
    process_pdf,
    UPLOAD_DIR,
    DocumentProcessingError
)


# ==========================================
# CONFIGURATION
# ==========================================

MAX_PDF_SIZE = 20 * 1024 * 1024  # 20 MB


# ==========================================
# INITIALIZE FASTAPI
# ==========================================

app = FastAPI(
    title="GroundCheck AI",
    description="AI-powered answer grounding and verification system",
    version="1.0.0"
)

# ==========================================
# CORS CONFIGURATION
# ==========================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5500",
        "http://localhost:5500"
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"]
)

# ==========================================
# RESPONSE MODELS
# ==========================================

class DocumentUploadResponse(BaseModel):

    document_id: str
    filename: str
    status: str
    pages_processed: int
    chunks_created: int
    chunks_stored: int
    message: str



class EvidenceReference(BaseModel):

    quote: str
    source: str
    page: int | str
    chunk_id: str


class ClaimVerificationResponse(BaseModel):

    claim: str
    verdict: str
    reasoning: str

    # New linked evidence structure
    evidence: list[EvidenceReference]

    # Keep old fields temporarily for compatibility
    evidence_quotes: list[str]
    sources: list[dict]

    retrieved_chunks: int



class MissingFactResponse(BaseModel):

    required_fact: str
    status: str
    reasoning: str
    answer_quote: str


class VerificationResponse(BaseModel):

    document_id: str
    mode: str
    question: str | None
    answer: str
    claim_results: list[ClaimVerificationResponse]
    missing_fact_results: list[MissingFactResponse]
    summary: dict
    status: str


# ==========================================
# REQUEST MODELS
# ==========================================

class VerifyAnswerRequest(BaseModel):

    document_id: str

    answer: str | None = None

    question: str | None = None

    required_facts: list[str] = Field(
        default_factory=list
    )

    k: int = Field(
        default=4,
        ge=1,
        le=10
    )


class AskQuestionRequest(BaseModel):

    document_id: str

    question: str

    k: int = Field(
        default=4,
        ge=1,
        le=10
    )


# ==========================================
# SOURCE RESPONSE MODEL
# ==========================================

class SourceReference(BaseModel):

    source: str
    page: int | str
    chunk_id: str


# ==========================================
# RAG ANSWER RESPONSE MODEL
# ==========================================

class RAGAnswerResponse(BaseModel):

    document_id: str
    question: str
    answer: str
    sources: list[SourceReference]
    retrieved_chunks: int
    status: str


# ==========================================
# CLEANUP HELPER
# ==========================================

def cleanup_failed_upload(
    pdf_path: str,
    document_id: str,
    indexing_started: bool
):
    """
    Removes uploaded PDF and any partially indexed
    chunks when document processing fails.
    """

    # Remove partially indexed ChromaDB records

    if indexing_started:

        try:

            delete_document_from_vector_store(
                document_id
            )

        except Exception as cleanup_error:

            print(
                "WARNING: ChromaDB cleanup failed:",
                str(cleanup_error)
            )

    # Remove uploaded PDF

    if os.path.exists(pdf_path):

        try:

            os.remove(pdf_path)

        except OSError as cleanup_error:

            print(
                "WARNING: PDF cleanup failed:",
                str(cleanup_error)
            )


# ==========================================
# HEALTH CHECK
# ==========================================

@app.get("/")
def check():

    return {
        "status": "healthy",
        "application": "GroundCheck AI"
    }


# ==========================================
# PDF UPLOAD ENDPOINT
# ==========================================

@app.post(
    "/documents/upload",
    response_model=DocumentUploadResponse,
    status_code=201
)
async def upload_pdf(file: UploadFile = File(...)):

    original_filename = os.path.basename(
        (file.filename or "").replace("\\", "/")
    )

    if not original_filename:

        await file.close()

        raise HTTPException(
            status_code=400,
            detail="Filename is required."
        )

    if not original_filename.lower().endswith(".pdf"):

        await file.close()

        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed."
        )

    # Generate unique document ID

    document_id = str(uuid4())

    pdf_path = os.path.join(
        UPLOAD_DIR,
        f"{document_id}.pdf"
    )

    indexing_started = False

    try:

        # STEP 1: CHECK PDF HEADER

        header = await file.read(1024)

        if not header.startswith(b"%PDF-"):

            raise HTTPException(
                status_code=400,
                detail="The uploaded file is not a valid PDF file."
            )

        await file.seek(0)

        # STEP 2: SAVE PDF

        total_size = 0

        with open(pdf_path, "wb") as saved_file:

            while True:

                content = await file.read(1024 * 1024)

                if not content:
                    break

                total_size += len(content)

                if total_size > MAX_PDF_SIZE:

                    raise HTTPException(
                        status_code=413,
                        detail="PDF size cannot exceed 20 MB."
                    )

                saved_file.write(content)

        if total_size == 0:

            raise HTTPException(
                status_code=400,
                detail="Uploaded PDF is empty."
            )

        # STEP 3: EXTRACT AND SPLIT PDF

        pages, chunks = process_pdf(
            pdf_path=pdf_path,
            document_id=document_id,
            original_filename=original_filename
        )

        # STEP 4: STORE CHUNKS IN CHROMADB

        indexing_started = True

        build_vector_store(chunks)

        # STEP 5: RETURN SUCCESS RESPONSE

        return DocumentUploadResponse(
            document_id=document_id,
            filename=original_filename,
            status="indexed",
            pages_processed=len(pages),
            chunks_created=len(chunks),
            chunks_stored=len(chunks),
            message=(
                "PDF uploaded, processed and stored "
                "in ChromaDB successfully."
            )
        )

    except HTTPException:

        cleanup_failed_upload(
            pdf_path,
            document_id,
            indexing_started
        )

        raise

    except DocumentProcessingError as exc:

        cleanup_failed_upload(
            pdf_path,
            document_id,
            indexing_started
        )

        raise HTTPException(
            status_code=422,
            detail=str(exc)
        ) from exc

    except ValueError as exc:

        cleanup_failed_upload(
            pdf_path,
            document_id,
            indexing_started
        )

        raise HTTPException(
            status_code=400,
            detail=str(exc)
        ) from exc

    except Exception as exc:

        cleanup_failed_upload(
            pdf_path,
            document_id,
            indexing_started
        )

        raise HTTPException(
            status_code=500,
            detail=(
                "An unexpected error occurred "
                "while processing the PDF."
            )
        ) from exc

    finally:

        await file.close()


# ==========================================
# RAG QUESTION-ANSWERING ENDPOINT
# ==========================================

@app.post(
    "/documents/ask",
    response_model=RAGAnswerResponse
)
def ask_document(request: AskQuestionRequest):

    # STEP 1: VALIDATE INPUT

    if not request.document_id.strip():

        raise HTTPException(
            status_code=400,
            detail="Document ID cannot be empty."
        )

    if not request.question.strip():

        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty."
        )

    try:

        # STEP 2: GENERATE ANSWER

        result = generate_answer(
            question=request.question.strip(),
            document_id=request.document_id.strip(),
            k=request.k
        )

        # STEP 3: RETURN RESPONSE

        return RAGAnswerResponse(
            document_id=request.document_id.strip(),
            question=request.question.strip(),
            answer=result["answer"],
            sources=result["sources"],
            retrieved_chunks=result["retrieved_chunks"],
            status="completed"
        )

    except ValueError as exc:

        raise HTTPException(
            status_code=400,
            detail=str(exc)
        ) from exc

    except Exception as exc:

        raise HTTPException(
            status_code=500,
            detail="Unable to generate an answer."
        ) from exc


# ==========================================
# COMPLETE ANSWER VERIFICATION ENDPOINT
# ==========================================

@app.post(
    "/documents/verify",
    response_model=VerificationResponse
)
def verify_document(request: VerifyAnswerRequest):

    # STEP 1: VALIDATE DOCUMENT ID

    if not request.document_id.strip():

        raise HTTPException(
            status_code=400,
            detail="Document ID cannot be empty."
        )

    # STEP 2: VALIDATE REQUIRED FACTS

    if any(
        not fact.strip()
        for fact in request.required_facts
    ):

        raise HTTPException(
            status_code=400,
            detail="Required facts cannot contain empty values."
        )

    # STEP 3: VALIDATE INPUT MODE

    has_answer = bool(
        request.answer and request.answer.strip()
    )

    has_question = bool(
        request.question and request.question.strip()
    )

    if has_answer == has_question:

        raise HTTPException(
            status_code=400,
            detail=(
                "Provide either an answer or a question, "
                "but not both."
            )
        )

    mode = ""
    question = None

    # STEP 4: GET AI ANSWER

    if has_answer:

        answer = request.answer.strip()

        mode = "manual"

    else:

        question = request.question.strip()

        try:

            rag_result = generate_answer(
                question=question,
                document_id=request.document_id.strip(),
                k=request.k
            )

            answer = rag_result["answer"]

            if not answer or not answer.strip():

                raise HTTPException(
                    status_code=502,
                    detail="RAG generated an empty answer."
                )

            mode = "rag"

        except HTTPException:
            raise

        except ValueError as exc:

            raise HTTPException(
                status_code=400,
                detail=str(exc)
            ) from exc

        except Exception as exc:

            raise HTTPException(
                status_code=500,
                detail="Unable to generate the answer."
            ) from exc

    # STEP 5: VERIFY ANSWER

    try:

        result = verify_answer(
            answer=answer,
            document_id=request.document_id.strip(),
            required_facts=request.required_facts,
            k=request.k
        )

        # STEP 6: RETURN VERIFICATION REPORT

        return VerificationResponse(
            document_id=request.document_id.strip(),
            mode=mode,
            question=question,
            answer=answer,
            claim_results=result["claim_results"],
            missing_fact_results=result["missing_fact_results"],
            summary=result["summary"],
            status="completed"
        )

    except ValueError as exc:

        raise HTTPException(
            status_code=400,
            detail=str(exc)
        ) from exc

    except Exception as exc:

        raise HTTPException(
            status_code=500,
            detail="Unable to verify the answer."
        ) from exc
