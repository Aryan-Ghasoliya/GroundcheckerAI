
from typing import Literal

from pydantic import BaseModel, Field


# ==========================================
# 1. CLAIM EXTRACTION SCHEMA
# ==========================================

class ClaimExtraction(BaseModel):

    claims: list[str] = Field(
        description=(
            "A list of individual, factual claims "
            "extracted from the supplied AI answer."
        )
    )


# ==========================================
# 2. CLAIM VERIFICATION SCHEMA
# ==========================================

class ClaimAssessment(BaseModel):

    verdict: Literal[
        "SUPPORTED",
        "PARTIALLY_SUPPORTED",
        "UNSUPPORTED",
        "CONTRADICTED"
    ] = Field(
        description="The evidence-based verdict for the claim."
    )

    reasoning: str = Field(
        description=(
            "Explain why the retrieved evidence "
            "supports or does not support the claim."
        )
    )

    evidence_quotes: list[str] = Field(
        description=(
            "Exact relevant quotations from the "
            "provided reference context. Empty if "
            "no supporting or contradictory quotation exists."
        )
    )


# ==========================================
# 3. MISSING FACT SCHEMA
# ==========================================

class MissingFactResult(BaseModel):

    required_fact: str

    verdict: Literal["MISSING"] = "MISSING"

    explanation: str



# ==========================================
# 4. REQUIRED FACT ASSESSMENT
# ==========================================

class RequiredFactAssessment(BaseModel):

    status: Literal[
        "PRESENT",
        "PARTIALLY_PRESENT",
        "MISSING"
    ] = Field(
        description=(
            "Whether the required fact is fully present, "
            "partially present or missing from the answer."
        )
    )

    reasoning: str = Field(
        description=(
            "Explain whether the answer includes "
            "the required information."
        )
    )

    answer_quote: str = Field(
        description=(
            "An exact quotation from the AI answer "
            "showing the required fact. Return an empty "
            "string if no relevant quotation exists."
        )
    )
