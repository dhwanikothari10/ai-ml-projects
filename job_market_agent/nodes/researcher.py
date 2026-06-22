"""Researcher agent.

Runs an actual web search (via Tavily) for every sub-question the planner
produced, and collects the raw results with sources. This node makes no LLM
calls itself — it's pure tool execution, which keeps it fast and cheap.
"""


def research_node(state, search_tool):
    notes = []

    for question in state["plan"]:
        try:
            response = search_tool.invoke({"query": question})
            results = response.get("results", []) if isinstance(response, dict) else []
        except Exception as exc:  # network hiccups shouldn't kill the whole run
            results = []
            print(f"[researcher] search failed for '{question}': {exc}")

        notes.append({
            "question": question,
            "results": [
                {
                    "title": r.get("title", ""),
                    "url": r.get("url", ""),
                    "content": r.get("content", "")[:800],  # trim to keep prompts lean
                }
                for r in results
            ],
        })

    total_sources = sum(len(n["results"]) for n in notes)
    return {
        "research_notes": notes,
        "status": f"Gathered {total_sources} sources across {len(notes)} questions",
    }
