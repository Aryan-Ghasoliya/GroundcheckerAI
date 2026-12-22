
from core.vectorstore import (
    load_vector_store,
    get_retriever
)


# ==========================================
# 1. RETRIEVE EVIDENCE FOR EACH CLAIM
# ==========================================

def retrieve_evidence_for_claims(
    claims: list[str],
    document_id: str,
    k: int = 4
) -> list[dict]:

    if not claims:
        raise ValueError("No claims provided.")

    if not document_id.strip():
        raise ValueError("Document ID cannot be empty.")

    if k < 1:
        raise ValueError("k must be at least 1.")

    # Load existing ChromaDB

    vector_store = load_vector_store()

    # Create retriever restricted to this document

    retriever = get_retriever(
        vector_store=vector_store,
        document_id=document_id,
        k=k
    )

    claim_evidence = []

    # Search separately for every claim

    for claim_index, claim in enumerate(claims, start=1):

        if not claim.strip():
            raise ValueError(
                f"Claim {claim_index} cannot be empty."
            )

        # Retrieve relevant PDF chunks

        retrieved_documents = retriever.invoke(claim)

        evidence = []

        for document in retrieved_documents:

            evidence.append({

                "content": document.page_content,

                "source": document.metadata.get(
                    "source", "Unknown"
                ),

                "page": document.metadata.get(
                    "page", "Unknown"
                ),

                "chunk_id": document.metadata.get(
                    "chunk_id", "Unknown"
                )

            })

        claim_evidence.append({

            "claim": claim,

            "evidence": evidence,

            "retrieved_chunks": len(evidence)

        })

    return claim_evidence
