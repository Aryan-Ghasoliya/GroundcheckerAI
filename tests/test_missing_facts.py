
import pytest
from unittest.mock import MagicMock

from core import missing_fact_detector
from core.missing_fact_detector import (
    detect_missing_facts,
    normalize_text,
    validate_answer_quote
)

from core.verification_schemas import RequiredFactAssessment


# ==========================================
# SAMPLE ANSWER
# ==========================================

SAMPLE_ANSWER = (
    "Eligible full-time employees receive "
    "18 days of paid annual leave."
)


# ==========================================
# MOCK GROQ RESPONSE
# ==========================================

class FakeChain:

    def __init__(self, assessments):
        self.assessments = assessments
        self.call_index = 0

    def invoke(self, inputs):

        result = self.assessments[self.call_index]

        self.call_index += 1

        return result


class FakeLLM:

    def with_structured_output(self, *args, **kwargs):
        return MagicMock()


def mock_groq(monkeypatch, assessments):

    fake_chain = FakeChain(assessments)

    monkeypatch.setattr(
        missing_fact_detector,
        "get_llm",
        lambda: FakeLLM()
    )

    monkeypatch.setattr(
        missing_fact_detector.ChatPromptTemplate,
        "__or__",
        lambda self, other: fake_chain
    )


# ==========================================
# TEST 1: TEXT NORMALIZATION
# ==========================================

def test_normalize_text():

    text = "Annual-Leave: 18 DAYS!"

    result = normalize_text(text)

    assert result == "annual leave 18 days"


# ==========================================
# TEST 2: VALID ANSWER QUOTE
# ==========================================

def test_validate_valid_answer_quote():

    quote = (
        "Eligible full-time employees receive "
        "18 days of paid annual leave."
    )

    result = validate_answer_quote(
        quote,
        SAMPLE_ANSWER
    )

    assert result is True


# ==========================================
# TEST 3: INVALID ANSWER QUOTE
# ==========================================

def test_validate_invalid_answer_quote():

    quote = "Employees receive 30 days of annual leave."

    result = validate_answer_quote(
        quote,
        SAMPLE_ANSWER
    )

    assert result is False


# ==========================================
# TEST 4: REQUIRED FACT PRESENT
# ==========================================

def test_required_fact_present(monkeypatch):

    assessment = RequiredFactAssessment(
        status="PRESENT",
        reasoning="The answer contains the complete required fact.",
        answer_quote=SAMPLE_ANSWER
    )

    mock_groq(monkeypatch, [assessment])

    results = detect_missing_facts(
        answer=SAMPLE_ANSWER,
        required_facts=[
            "Eligible full-time employees receive 18 days of paid annual leave."
        ]
    )

    assert len(results) == 1

    assert results[0]["status"] == "PRESENT"

    assert results[0]["answer_quote"] == SAMPLE_ANSWER


# ==========================================
# TEST 5: REQUIRED FACT PARTIALLY PRESENT
# ==========================================

def test_required_fact_partially_present(monkeypatch):

    assessment = RequiredFactAssessment(
        status="PARTIALLY_PRESENT",
        reasoning="The answer mentions 18 days but omits an important qualification.",
        answer_quote="Employees receive 18 days of paid annual leave."
    )

    mock_groq(monkeypatch, [assessment])

    results = detect_missing_facts(
        answer="Employees receive 18 days of paid annual leave.",
        required_facts=[
            "Eligible full-time employees receive 18 days of paid annual leave."
        ]
    )

    assert results[0]["status"] == "PARTIALLY_PRESENT"


# ==========================================
# TEST 6: REQUIRED FACT MISSING
# ==========================================

def test_required_fact_missing(monkeypatch):

    assessment = RequiredFactAssessment(
        status="MISSING",
        reasoning="The answer does not mention the required fact.",
        answer_quote=""
    )

    mock_groq(monkeypatch, [assessment])

    results = detect_missing_facts(
        answer="Employees can carry forward unused leave.",
        required_facts=[
            "Eligible full-time employees receive 18 days of paid annual leave."
        ]
    )

    assert results[0]["status"] == "MISSING"

    assert results[0]["answer_quote"] == ""


# ==========================================
# TEST 7: INVALID QUOTE DOWNGRADES STATUS
# ==========================================

def test_invalid_quote_downgrades_status(monkeypatch):

    assessment = RequiredFactAssessment(
        status="PRESENT",
        reasoning="The required fact is present.",
        answer_quote="Employees receive 30 days of paid annual leave."
    )

    mock_groq(monkeypatch, [assessment])

    results = detect_missing_facts(
        answer=SAMPLE_ANSWER,
        required_facts=[
            "Eligible full-time employees receive 18 days of paid annual leave."
        ]
    )

    assert results[0]["status"] == "MISSING"

    assert results[0]["answer_quote"] == ""


# ==========================================
# TEST 8: EMPTY ANSWER
# ==========================================

def test_empty_answer():

    with pytest.raises(ValueError):

        detect_missing_facts(
            answer="",
            required_facts=[
                "Employees receive 18 days of paid annual leave."
            ]
        )


# ==========================================
# TEST 9: EMPTY REQUIRED FACT
# ==========================================

def test_empty_required_fact():

    with pytest.raises(ValueError):

        detect_missing_facts(
            answer=SAMPLE_ANSWER,
            required_facts=[""]
        )


# ==========================================
# TEST 10: MULTIPLE REQUIRED FACTS
# ==========================================

def test_multiple_required_facts(monkeypatch):

    assessments = [

        RequiredFactAssessment(
            status="PRESENT",
            reasoning="The entitlement is completely mentioned.",
            answer_quote=SAMPLE_ANSWER
        ),

        RequiredFactAssessment(
            status="MISSING",
            reasoning="The answer does not mention maternity leave.",
            answer_quote=""
        )

    ]

    mock_groq(monkeypatch, assessments)

    results = detect_missing_facts(
        answer=SAMPLE_ANSWER,
        required_facts=[
            "Eligible full-time employees receive 18 days of paid annual leave.",
            "Employees receive 20 days of maternity leave."
        ]
    )

    assert len(results) == 2

    assert results[0]["status"] == "PRESENT"

    assert results[1]["status"] == "MISSING"


# ==========================================
# TEST 11: PARTIAL FACT WITH INVALID QUOTE
# ==========================================

def test_partial_fact_invalid_quote(monkeypatch):

    assessment = RequiredFactAssessment(
        status="PARTIALLY_PRESENT",
        reasoning="The answer partially mentions the required fact.",
        answer_quote="Employees receive 25 days of annual leave."
    )

    mock_groq(monkeypatch, [assessment])

    results = detect_missing_facts(
        answer=SAMPLE_ANSWER,
        required_facts=[
            "Eligible full-time employees receive 18 days of paid annual leave."
        ]
    )

    assert results[0]["status"] == "MISSING"


# ==========================================
# TEST 12: SEMANTIC STATUS PRESERVATION
# ==========================================

def test_present_status_preserved(monkeypatch):

    assessment = RequiredFactAssessment(
        status="PRESENT",
        reasoning="The answer contains the required fact.",
        answer_quote=SAMPLE_ANSWER
    )

    mock_groq(monkeypatch, [assessment])

    results = detect_missing_facts(
        answer=SAMPLE_ANSWER,
        required_facts=[
            "Eligible full-time employees receive 18 days of paid annual leave."
        ]
    )

    assert results[0]["status"] == "PRESENT"

    assert "reasoning" in results[0]
