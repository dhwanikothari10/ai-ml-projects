"""LLM provider setup.

Supports Anthropic, OpenAI, Google Gemini, or Groq, chosen via the
LLM_PROVIDER env var, so you don't have to rewrite node code if you switch
providers.

Gemini and Groq are included because they're the two with a genuinely free,
no-credit-card tier — useful if you want to run this project without paying
anything, or as a fallback for each other when one provider's daily quota
runs out.
"""

import os


def get_llm(temperature: float = 0.3):
    provider = os.environ.get("LLM_PROVIDER", "google").lower()

    if provider == "google":
        from langchain_google_genai import ChatGoogleGenerativeAI

        # Flash-Lite has the highest free-tier daily request limit; switch to
        # gemini-2.5-flash for slightly better writing quality if you have
        # headroom left in your daily quota.
        model = os.environ.get("GOOGLE_MODEL", "gemini-2.5-flash-lite")
        return ChatGoogleGenerativeAI(model=model, temperature=temperature)

    if provider == "openai":
        from langchain_openai import ChatOpenAI

        model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
        return ChatOpenAI(model=model, temperature=temperature)

    if provider == "anthropic":
        from langchain_anthropic import ChatAnthropic

        # Use a smaller/cheaper model while you're iterating, then upgrade
        # for your final demo recording if you want stronger writing quality.
        model = os.environ.get("ANTHROPIC_MODEL", "claude-haiku-4-5-20251001")
        return ChatAnthropic(model=model, temperature=temperature)

    if provider == "groq":
        from langchain_groq import ChatGroq

        # Groq's free tier is generous and fast (LPU-hosted Llama models).
        # Good fallback when Gemini's daily quota runs out.
        model = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")
        return ChatGroq(model=model, temperature=temperature)

    raise ValueError(
        f"Unknown LLM_PROVIDER '{provider}'. Use 'google', 'anthropic', 'openai', or 'groq' in your .env file."
    )
