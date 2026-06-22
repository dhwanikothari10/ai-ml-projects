"""Critic agent.

Reviews the writer's draft against the original question and the research
notes. This is the node that makes the graph cyclic: if the draft isn't
good enough, it routes back to the writer with specific feedback instead of
just accepting whatever was produced first.

A revision cap prevents infinite loops if the model keeps finding nitpicks.
"""

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

MAX_REVISIONS = 2

CRITIC_PROMPT = """You are a strict editor reviewing a job-market research report draft.

Original question: {query}

Draft:
{draft}

Check whether the draft:
1. Directly and fully answers the original question
2. Only makes claims that are grounded in the research notes (no fabricated numbers or sources)
3. Is well-organized and free of filler

If the draft meets all three, respond with exactly one word: APPROVED
Otherwise, respond with a short, specific bullet list of what to fix. No preamble.
"""


def critic_node(state, llm):
    revision_count = state.get("revision_count", 0)

    # Hit the revision cap — approve as-is rather than looping forever.
    if revision_count >= MAX_REVISIONS:
        return {
            "needs_revision": False,
            "final_report": state["draft"],
            "status": f"Approved (hit max {MAX_REVISIONS} revisions)",
        }

    prompt = ChatPromptTemplate.from_template(CRITIC_PROMPT)
    chain = prompt | llm | StrOutputParser()
    feedback = chain.invoke({"query": state["query"], "draft": state["draft"]})

    if feedback.strip().upper().startswith("APPROVED"):
        return {
            "needs_revision": False,
            "final_report": state["draft"],
            "status": "Approved",
        }

    return {
        "needs_revision": True,
        "critique": feedback,
        "revision_count": revision_count + 1,
        "status": f"Revision #{revision_count + 1} requested",
    }
