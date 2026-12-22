
import pytest

from core import claim_verifier
from core.claim_verifier import (
    format_evidence,
    normalize_text,
    validate_quotes,
    verify_claims
)

from core.verification_schemas import ClaimAssessment


# ==========================================
# SAMPLE EVIDENCE
# ==========================================

SAMPLE_EVIDENCE = [
    {
        "content": (
            "Eligible full-time employees receive "
            "18 days of paid annual leave."
        ),
        "source": "sample_policy.pdf",
        "page": 1,
        "chunk_id": "chunk_001"
    }
]


# ==========================================
# MOCK GROQ CHAIN
# ==========================================

class FakeChain:

    def __init__(self, assessment):
        self.assessment = assessment

    def invoke(self, inputs):
        return self.assessment


class FakePrompt:

    def __or__(self, structured_llm):
        return FakeChain(structured_llm)


class FakeLLM:

    def with_structured_output(self, *args, **kwargs):
        return self.assessment


def mock_groq(monkeypatch, assessment):

    monkeypatch.setattr(
        claim_verifier,
        "get_llm",
        lambda: FakeLLM()
    )

    monkeypatch.setattr(
        claim_verifier,
        "VERIFICATION_PROMPT",
        FakePrompt()
    )

    FakeLLM.assessment = assessment


# ==========================================
# TEST 1: FORMAT EVIDENCE
# ==========================================

def test_format_evidence():

    result = format_evidence(SAMPLE_EVIDENCE)

    assert "sample_policy.pdf" in result

    assert "Page: 1" in result

    assert "chunk_001" in result

    assert "18 days" in result


# ==========================================
# TEST 2: EMPTY EVIDENCE FORMATTING
# ==========================================

def test_format_empty_evidence():

    result = format_evidence([])

    assert result == "No reference evidence was retrieved."


# ==========================================
# TEST 3: TEXT NORMALIZATION
# ==========================================

def test_normalize_text():

    text = "Annual-Leave: 18 DAYS!"

    result = normalize_text(text)

    assert result == "annual leave 18 days"


# ==========================================
# TEST 4: VALID EVIDENCE QUOTE
# ==========================================

def test_validate_valid_quote():

    quotes = [
        "Eligible full-time employees receive 18 days of paid annual leave."
    ]

    result = validate_quotes(
        quotes,
        SAMPLE_EVIDENCE
    )

    assert len(result) == 1

    assert result[0] == quotes[0]


# ==========================================
# TEST 5: INVALID EVIDENCE QUOTE
# ==========================================

def test_validate_invalid_quote():

    quotes = [
        "Employees receive 30 days of paid annual leave."
    ]

    result = validate_quotes(
        quotes,
        SAMPLE_EVIDENCE
    )

    assert result == []


# ==========================================
# TEST 6: EMPTY EVIDENCE
# ==========================================

def test_verify_without_evidence():

    claim_evidence = [
        {
            "claim": "Employees receive 30 days of leave.",
            "evidence": []
        }
    ]

    results = verify_claims(claim_evidence)

    assert len(results) == 1

    assert results[0]["verdict"] == "UNSUPPORTED"

    assert results[0]["evidence_quotes"] == []

    assert results[0]["sources"] == []

    assert results[0]["retrieved_chunks"] == 0


# ==========================================
# TEST 7: SUPPORTED CLAIM
# ==========================================

def test_supported_claim(monkeypatch):

    quote = (
        "Eligible full-time employees receive "
        "18 days of paid annual leave."
    )

    assessment = ClaimAssessment(
        verdict="SUPPORTED",
        reasoning="The evidence directly supports the claim.",
        evidence_quotes=[quote]
    )

    mock_groq(monkeypatch, assessment)

    claim_evidence = [
        {
            "claim": "Eligible full-time employees receive 18 days.",
            "evidence": SAMPLE_EVIDENCE
        }
    ]

    results = verify_claims(claim_evidence)

    assert results[0]["verdict"] == "SUPPORTED"

    assert results[0]["evidence_quotes"] == [quote]

    assert results[0]["retrieved_chunks"] == 1


# ==========================================
# TEST 8: INVALID QUOTE DOWNGRADES VERDICT
# ==========================================

def test_invalid_quote_downgrades_verdict(monkeypatch):

    assessment = ClaimAssessment(
        verdict="SUPPORTED",
        reasoning="The evidence supports the claim.",
        evidence_quotes=[
            "Employees receive 30 days of annual leave."
        ]
    )

    mock_groq(monkeypatch, assessment)

    claim_evidence = [
        {
            "claim": "Employees receive 30 days of leave.",
            "evidence": SAMPLE_EVIDENCE
        }
    ]

    results = verify_claims(claim_evidence)

    assert results[0]["verdict"] == "UNSUPPORTED"

    assert results[0]["evidence_quotes"] == []

    assert "downgraded" in results[0]["reasoning"]


# ==========================================
# TEST 9: UNSUPPORTED CLAIM
# ==========================================

def test_unsupported_claim(monkeypatch):

    assessment = ClaimAssessment(
        verdict="UNSUPPORTED",
        reasoning="The evidence does not establish this claim.",
        evidence_quotes=[]
    )

    mock_groq(monkeypatch, assessment)

    claim_evidence = [
        {
            "claim": "Employees receive maternity leave.",
            "evidence": SAMPLE_EVIDENCE
        }
    ]

    results = verify_claims(claim_evidence)

    assert results[0]["verdict"] == "UNSUPPORTED"

    assert results[0]["evidence_quotes"] == []


# ==========================================
# TEST 10: NO CLAIMS AVAILABLE
# ==========================================

def test_no_claims_available():

    with pytest.raises(ValueError):

        verify_claims([])


# ==========================================
# TEST 11: PARTIALLY SUPPORTED CLAIM
# ==========================================

def test_partially_supported_claim(monkeypatch):

    quote = (
        "Eligible full-time employees receive "
        "18 days of paid annual leave."
    )

    assessment = ClaimAssessment(
        verdict="PARTIALLY_SUPPORTED",
        reasoning="The claim omits the eligibility condition.",
        evidence_quotes=[quote]
    )

    mock_groq(monkeypatch, assessment)

    claim_evidence = [
        {
            "claim": "All employees receive 18 days of leave.",
            "evidence": SAMPLE_EVIDENCE
        }
    ]

    results = verify_claims(claim_evidence)

    assert results[0]["verdict"] == "PARTIALLY_SUPPORTED"

    assert results[0]["evidence_quotes"] == [quote]


# ==========================================
# TEST 12: SOURCE METADATA
# ==========================================

def test_source_metadata(monkeypatch):

    quote = (
        "Eligible full-time employees receive "
        "18 days of paid annual leave."
    )

    assessment = ClaimAssessment(
        verdict="SUPPORTED",
        reasoning="Evidence confirms the claim.",
        evidence_quotes=[quote]
    )

    mock_groq(monkeypatch, assessment)

    claim_evidence = [
        {
            "claim": "Eligible employees receive 18 days.",
            "evidence": SAMPLE_EVIDENCE
        }
    ]

    results = verify_claims(claim_evidence)

    source = results[0]["sources"][0]

    assert source["source"] == "sample_policy.pdf"

    assert source["page"] == 1

    assert source["chunk_id"] == "chunk_001"
