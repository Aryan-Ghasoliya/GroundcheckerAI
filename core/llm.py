
import os
from functools import lru_cache

from dotenv import load_dotenv
from langchain_groq import ChatGroq


# ==========================================
# 1. LOAD ENVIRONMENT VARIABLES
# ==========================================

BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

ENV_PATH = os.path.join(BASE_DIR, ".env")

load_dotenv(ENV_PATH)


# ==========================================
# 2. MODEL CONFIGURATION
# ==========================================

GROQ_MODEL = "openai/gpt-oss-20b"

TEMPERATURE = 0.0


# ==========================================
# 3. INITIALIZE GROQ LLM
# ==========================================

@lru_cache(maxsize=1)
def get_llm():

    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        raise ValueError(
            "GROQ_API_KEY was not found in the .env file."
        )

    llm = ChatGroq(
        model=GROQ_MODEL,
        temperature=TEMPERATURE,
        api_key=api_key,
        max_retries=2,
        timeout=60
    )

    return llm
