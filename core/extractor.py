
from langchain_community.document_loaders import PyPDFLoader
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
import os


# --------------------------------
# CONFIGURATION
# --------------------------------

UPLOAD_DIR = "uploads"

CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200

os.makedirs(UPLOAD_DIR, exist_ok=True)


# --------------------------------
# CUSTOM EXCEPTION
# --------------------------------

class DocumentProcessingError(Exception):
    """Raised when a PDF cannot be processed successfully."""
    pass


# --------------------------------
# LOAD PDF
# --------------------------------

def load_pdf(pdf_path: str) -> list[Document]:

    # STEP 1: CHECK FILE EXISTENCE

    if not os.path.isfile(pdf_path):
        raise DocumentProcessingError(
            f"PDF file not found: {pdf_path}"
        )

    # STEP 2: EXTRACT PDF CONTENT

    try:
        loader = PyPDFLoader(pdf_path)
        docs = loader.load()

    except Exception as exc:
        raise DocumentProcessingError(
            "Unable to read the PDF. The file may be corrupted or invalid."
        ) from exc

    # STEP 3: CHECK EXTRACTED PAGES

    if not docs:
        raise DocumentProcessingError(
            "No pages could be extracted from the PDF."
        )

    # STEP 4: CHECK EXTRACTABLE TEXT

    has_text = any(
        isinstance(doc.page_content, str)
        and doc.page_content.strip()
        for doc in docs
    )

    if not has_text:
        raise DocumentProcessingError(
            "No extractable text found. The PDF may contain scanned images "
            "and require OCR processing."
        )

    return docs


# --------------------------------
# SPLIT DOCUMENT INTO CHUNKS
# --------------------------------

def split_document(
    docs: list[Document],
    document_id: str,
    original_filename: str
) -> list[Document]:

    # STEP 1: VALIDATE INPUT

    if not docs:
        raise DocumentProcessingError(
            "No document pages were provided for chunking."
        )

    if not document_id or not document_id.strip():
        raise DocumentProcessingError(
            "Document ID cannot be empty."
        )

    if not original_filename or not original_filename.strip():
        raise DocumentProcessingError(
            "Original filename cannot be empty."
        )

    # STEP 2: INITIALIZE TEXT SPLITTER

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP
    )

    # STEP 3: GENERATE CHUNKS

    chunks = splitter.split_documents(docs)

    # STEP 4: CHECK CHUNKS

    if not chunks:
        raise DocumentProcessingError(
            "No text chunks could be generated from the PDF."
        )

    # STEP 5: ADD METADATA

    for i, chunk in enumerate(chunks):

        page_index = chunk.metadata.get("page", 0)

        chunk.metadata.update({

            "document_id": document_id,

            "source": original_filename,

            "page": page_index + 1,

            "chunk_id": f"{document_id}_{i + 1}",

            "chunk_index": i

        })

    return chunks


# --------------------------------
# COMPLETE PDF PROCESSING
# --------------------------------

def process_pdf(
    pdf_path: str,
    document_id: str,
    original_filename: str
) -> tuple[list[Document], list[Document]]:

    # STEP 1: LOAD PDF

    docs = load_pdf(pdf_path)

    # STEP 2: SPLIT PDF INTO CHUNKS

    chunks = split_document(
        docs=docs,
        document_id=document_id,
        original_filename=original_filename
    )

    # STEP 3: RETURN RESULTS

    return docs, chunks
