"""Planner agent.

Takes the user's broad job-market question and breaks it into 3-5 specific,
search-friendly sub-questions. This is what lets the researcher agent run
targeted searches instead of one vague query.
"""

import json
import re

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

PLANNER_PROMPT = """You are a research planner for a job-market research assistant.

Given a user's job-market question, break it down into 3 to 5 specific,
search-engine-friendly sub-questions that together would let someone write a
thorough, well-rounded report answering the original question.

Consider angles such as: salary ranges, hiring demand and trends, required
skills, top hiring companies or locations, and future outlook — but only
include the angles that are actually relevant to the user's question.

User question: {query}

Respond with ONLY a JSON array of strings. No preamble, no markdown fences.
Example: ["question 1", "question 2", "question 3"]
"""


def _parse_plan(raw: str) -> list[str]:
    """Best-effort parsing: models occasionally wrap JSON in markdown fences
    or add stray text, so we strip and fall back to line-splitting."""
    cleaned = re.sub(r"```(?:json)?|```", "", raw).strip()
    try:
        plan = json.loads(cleaned)
        if isinstance(plan, list) and all(isinstance(q, str) for q in plan):
            return plan
    except json.JSONDecodeError:
        pass
    # fallback: treat each non-empty line as a question
    return [line.strip("-•* ").strip() for line in cleaned.splitlines() if line.strip()]


def plan_node(state, llm):
    prompt = ChatPromptTemplate.from_template(PLANNER_PROMPT)
    chain = prompt | llm | StrOutputParser()
    raw = chain.invoke({"query": state["query"]})
    plan = _parse_plan(raw)

    return {
        "plan": plan,
        "status": f"Research plan ready — {len(plan)} sub-questions",
    }
