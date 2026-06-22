"""LLM provider setup.

Supports Anthropic, OpenAI, Google Gemini, or Groq, chosen via the
LLM_PROVIDER env var, so you don't have to rewrite code if you switch
providers.

Gemini and Groq are included because they're the two with a genuinely free,
no-credit-card tier — useful if you want to run this project without paying
anything, or as a fallback for each other when one provider's daily quota
runs out.
"""

import os


def get_llm(temperature: float = 0.2):
    provider = os.environ.get("LLM_PROVIDER", "google").lower()

    if provider == "google":
        from langchain_google_genai import ChatGoogleGenerativeAI

        model = os.environ.get("GOOGLE_MODEL", "gemini-2.5-flash-lite")
        return ChatGoogleGenerativeAI(model=model, temperature=temperature)

    if provider == "groq":
        from langchain_groq import ChatGroq

        model = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")
        return ChatGroq(model=model, temperature=temperature)

    raise ValueError(
        f"Unknown LLM_PROVIDER '{provider}'. Use 'google' or 'groq' in your .env file."
    )
