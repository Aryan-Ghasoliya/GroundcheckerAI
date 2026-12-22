
import os
from functools import lru_cache

from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.documents import Document


# ==========================================
# CONFIGURATION
# ==========================================

BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

CHROMA_DIR = os.path.join(BASE_DIR, "vector_db")

COLLECTION_NAME = "groundcheck_documents"

EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"


# ==========================================
# 1. LOAD EMBEDDING MODEL
# ==========================================

@lru_cache(maxsize=1)
def get_embedding():

    return HuggingFaceEmbeddings(
        model_name=EMBEDDING_MODEL,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True}
    )


# ==========================================
# 2. LOAD EXISTING VECTOR STORE
# ==========================================

def load_vector_store() -> Chroma:

    embeddings = get_embedding()

    vector_store = Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=embeddings,
        persist_directory=CHROMA_DIR
    )

    return vector_store


# ==========================================
# 3. BUILD VECTOR STORE
# ==========================================

def build_vector_store(chunks: list[Document]) -> Chroma:

    print("Building vector store...")

    if not chunks:
        raise ValueError("No chunks available to store.")

    # Validate document IDs

    document_ids = {
        chunk.metadata.get("document_id")
        for chunk in chunks
    }

    if None in document_ids or len(document_ids) != 1:
        raise ValueError(
            "All chunks must belong to one document."
        )

    document_id = next(iter(document_ids))

    # Validate chunk IDs

    chunk_ids = [
        chunk.metadata.get("chunk_id")
        for chunk in chunks
    ]

    if (
        None in chunk_ids
        or len(chunk_ids) != len(set(chunk_ids))
    ):
        raise ValueError("Invalid or duplicate chunk IDs.")

    vector_store = load_vector_store()

    try:

        # Remove previous records with matching IDs

        vector_store.delete(ids=chunk_ids)

        # Add document chunks

        vector_store.add_documents(
            documents=chunks,
            ids=chunk_ids
        )

        print("Vector store built successfully.")

        return vector_store

    except Exception as exc:

        # Remove any partially indexed chunks
        # belonging to this document

        try:
            delete_document_from_vector_store(document_id)

        except Exception as cleanup_error:
            raise RuntimeError(
                "Vector indexing failed and cleanup also failed."
            ) from cleanup_error

        raise RuntimeError(
            "Unable to store document chunks in ChromaDB."
        ) from exc


# ==========================================
# 4. DELETE DOCUMENT FROM VECTOR STORE
# ==========================================

def delete_document_from_vector_store(document_id: str):

    if not document_id or not document_id.strip():
        raise ValueError("Document ID cannot be empty.")

    vector_store = load_vector_store()

    vector_store.delete(
        where={"document_id": document_id}
    )

    print(f"Deleted document from ChromaDB: {document_id}")


# ==========================================
# 5. CREATE RETRIEVER
# ==========================================

def get_retriever(
    vector_store: Chroma,
    document_id: str,
    k: int = 4
):

    if not document_id or not document_id.strip():
        raise ValueError("Document ID cannot be empty.")

    if not 1 <= k <= 10:
        raise ValueError("k must be between 1 and 10.")

    return vector_store.as_retriever(
        search_type="similarity",
        search_kwargs={
            "k": k,
            "filter": {
                "document_id": document_id
            }
        }
    )
