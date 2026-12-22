
import re

from langchain_core.prompts import ChatPromptTemplate

from core.llm import get_llm

from core.verification_schemas import RequiredFactAssessment


# ==========================================
# 1. MISSING FACT PROMPT
# ==========================================


MISSING_FACT_PROMPT = ChatPromptTemplate.from_messages([

    (
        "system",
        """
        You are GroundCheck AI, a required-fact completeness
        evaluator.

        Your task is to determine whether a required fact
        is included in an AI-generated answer.

        Choose exactly one status:

        PRESENT:
        The answer communicates the complete required fact,
        including all important conditions, qualifications,
        numbers, exceptions and obligation levels.

        PARTIALLY_PRESENT:
        The answer communicates the main idea but omits,
        changes or weakens an important condition,
        qualification, number or obligation level.

        MISSING:
        The required information is completely absent
        from the answer.

        EXAMPLES:

        Example 1:

        Required:
        Eligible full-time employees receive 18 days
        of paid annual leave.

        Answer:
        Employees receive 18 days of paid annual leave.

        Status: PARTIALLY_PRESENT

        Reason:
        The eligibility condition is missing.

        Example 2:

        Required:
        Annual leave should normally be requested
        at least 5 working days in advance.

        Answer:
        Employees must give 5 working days' notice.

        Status: PARTIALLY_PRESENT

        Reason:
        The five-day period is included, but a normal
        recommendation has been changed into a mandatory
        requirement.

        Example 3:

        Required:
        Employees can carry forward up to 5 unused
        annual leave days.

        Answer:
        Employees may carry forward a maximum of
        5 unused annual leave days.

        Status: PRESENT

        Reason:
        The wording is different but the meaning
        is equivalent.

        RULES:

        1. Evaluate only the supplied required fact.

        2. Do not use outside knowledge.

        3. Accept semantically equivalent wording.

        4. Pay attention to numbers, dates, conditions
           and eligibility requirements.

        5. Preserve the distinction between:
           - Should
           - Normally
           - May
           - Must
           - Always

        6. Do not consider a recommendation equivalent
           to an absolute obligation.

        7. Do not consider information from the reference
           document unless it also appears in the answer.

        8. Do not treat mentioning a related topic as
           proof that the complete required fact is present.

        9. Provide an exact quotation from the AI answer
           when information is present.

        10. Never invent a quotation.

        11. If the required information is completely absent,
            return MISSING.

        12. Explain the assessment clearly.

        Return the result using the required schema.
        """
    ),

    (
        "human",
        """
        REQUIRED FACT:

        {required_fact}

        AI-GENERATED ANSWER:

        {answer}

        Evaluate whether the required fact is present
        in the AI-generated answer.
        """
    )

])



# ==========================================
# 2. NORMALIZE TEXT
# ==========================================

def normalize_text(text: str) -> str:

    text = text.casefold()

    text = re.sub(r"[-‐‒–—]", " ", text)

    text = re.sub(r"[^\w\s]", " ", text)

    text = re.sub(r"\s+", " ", text).strip()

    return text


# ==========================================
# 3. VALIDATE ANSWER QUOTE
# ==========================================

def validate_answer_quote(
    quote: str,
    answer: str
) -> bool:

    if not quote.strip():

        return False

    normalized_quote = normalize_text(quote)

    normalized_answer = normalize_text(answer)

    return normalized_quote in normalized_answer


# ==========================================
# 4. DETECT MISSING FACTS
# ==========================================

def detect_missing_facts(
    answer: str,
    required_facts: list[str]
) -> list[dict]:

    if not answer.strip():

        raise ValueError("Answer cannot be empty.")

    if not required_facts:

        return []

    if any(
        not fact.strip()
        for fact in required_facts
    ):

        raise ValueError(
            "Required facts cannot contain empty values."
        )

    # Initialize structured Groq output

    structured_llm = get_llm().with_structured_output(
        RequiredFactAssessment,
        method="json_schema",
        strict=True
    )

    # Connect prompt and LLM

    assessment_chain = (
        MISSING_FACT_PROMPT
        | structured_llm
    )

    results = []

    # Check each required fact individually

    for required_fact in required_facts:

        assessment = assessment_chain.invoke({

            "required_fact": required_fact,

            "answer": answer

        })

        status = assessment.status

        reasoning = assessment.reasoning

        answer_quote = assessment.answer_quote

        # Validate quotation against actual AI answer

        quote_valid = validate_answer_quote(
            answer_quote,
            answer
        )

        # Do not accept PRESENT or PARTIALLY_PRESENT
        # without a verifiable answer quotation.

        if status != "MISSING" and not quote_valid:

            status = "MISSING"

            reasoning = (
                reasoning
                + " The status was changed to MISSING "
                "because the returned quotation could "
                "not be verified in the original answer."
            )

            answer_quote = ""

        results.append({

            "required_fact": required_fact,

            "status": status,

            "reasoning": reasoning,

            "answer_quote": answer_quote

        })

    return results
