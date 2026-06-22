"""Shared state schema passed between every node in the graph.

LangGraph passes this dict-like object from node to node. Each node returns
only the keys it updates; LangGraph merges them into the running state.
"""

from typing import TypedDict, List, Dict, Optional


class ResearchState(TypedDict, total=False):
    # ---- input ----
    query: str  # the user's original job-market question

    # ---- planner output ----
    plan: List[str]  # specific sub-questions to research

    # ---- researcher output ----
    research_notes: List[Dict]  # [{"question": str, "results": [{"title", "url", "content"}]}]

    # ---- writer output ----
    draft: str  # current draft of the report (markdown)

    # ---- critic output ----
    critique: Optional[str]  # feedback from the critic, if revision is needed
    needs_revision: bool
    revision_count: int

    # ---- final ----
    final_report: str

    # ---- UI / observability ----
    status: str  # human-readable label for what just happened, shown live in the UI
