
from core.claim_extractor import extract_claims

from core.evidence_retriever import (
    retrieve_evidence_for_claims
)

from core.claim_verifier import verify_claims

from core.missing_fact_detector import detect_missing_facts


# ==========================================
# MAIN VERIFICATION SERVICE
# ==========================================

def verify_answer(
    answer: str,
    document_id: str,
    required_facts: list[str] | None = None,
    k: int = 4
) -> dict:

    if not answer or not answer.strip():
        raise ValueError("Answer cannot be empty.")

    if not document_id or not document_id.strip():
        raise ValueError("Document ID cannot be empty.")

    required_facts = required_facts or []

    # --------------------------------------
    # STEP 1: EXTRACT CLAIMS
    # --------------------------------------

    claims = extract_claims(answer)

    # --------------------------------------
    # STEP 2: RETRIEVE EVIDENCE
    # --------------------------------------

    if claims:

        claim_evidence = retrieve_evidence_for_claims(
            claims=claims,
            document_id=document_id,
            k=k
        )

        # ----------------------------------
        # STEP 3: VERIFY CLAIMS
        # ----------------------------------

        claim_results = verify_claims(claim_evidence)

    else:

        claim_results = []

    # --------------------------------------
    # STEP 4: DETECT MISSING FACTS
    # --------------------------------------

    missing_fact_results = detect_missing_facts(
        answer=answer,
        required_facts=required_facts
    )

    # --------------------------------------
    # STEP 5: CALCULATE SUMMARY
    # --------------------------------------

    verdicts = [
        "SUPPORTED",
        "PARTIALLY_SUPPORTED",
        "UNSUPPORTED",
        "CONTRADICTED"
    ]

    verdict_summary = {

        verdict: sum(
            1 for result in claim_results
            if result["verdict"] == verdict
        )

        for verdict in verdicts

    }

    fact_summary = {

        "PRESENT": 0,
        "PARTIALLY_PRESENT": 0,
        "MISSING": 0

    }

    for result in missing_fact_results:

        fact_summary[result["status"]] += 1

    # --------------------------------------
    # STEP 6: FINAL RESULT
    # --------------------------------------

    return {

        "claim_results": claim_results,

        "missing_fact_results": missing_fact_results,

        "summary": {

            "total_claims": len(claims),

            "verdicts": verdict_summary,

            "total_required_facts": len(required_facts),

            "required_fact_status": fact_summary

        }

    }
