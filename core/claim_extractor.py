
from langchain_core.prompts import ChatPromptTemplate

from core.llm import get_llm

from core.verification_schemas import ClaimExtraction


# ==========================================
# 1. CLAIM EXTRACTION PROMPT
# ==========================================

CLAIM_EXTRACTION_PROMPT = ChatPromptTemplate.from_messages([

    (
        "system",
        """
        You are a factual claim extraction system.

        Your task is to extract individual factual claims
        from the supplied AI-generated answer.

        Follow these rules:

        1. Extract only factual statements.
        2. Break compound sentences into individual claims.
        3. Each claim must express one independently
           verifiable factual assertion.
        4. Preserve numbers, dates, conditions and
           qualifications exactly as stated.
        5. Do not add information that is not in the answer.
        6. Do not decide whether a claim is true or false.
        7. Ignore headings, opinions and conversational text.
        8. Return an empty list if there are no factual claims.

        Return the result using the required schema.
        """
    ),

    (
        "human",
        """
        Extract factual claims from this answer:

        {answer}
        """
    )

])


# ==========================================
# 2. EXTRACT CLAIMS
# ==========================================

def extract_claims(answer: str) -> list[str]:

    if not answer or not answer.strip():

        raise ValueError(
            "Answer cannot be empty."
        )

    # Get Groq model with structured output

    structured_llm = get_llm().with_structured_output(
        ClaimExtraction,
        method="json_schema",
        strict=True
    )

    # Connect prompt and structured model

    claim_chain = (
        CLAIM_EXTRACTION_PROMPT
        | structured_llm
    )

    # Extract claims

    result = claim_chain.invoke({
        "answer": answer
    })

    return result.claims
