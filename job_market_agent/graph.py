"""Wires the four agents into a LangGraph state graph.

Flow:
    planner -> researcher -> writer -> critic --(needs revision)--> writer
                                          \\
                                           --(approved)--> END

The critic <-> writer cycle is the part that distinguishes this from a
simple linear chain — the graph can loop back and improve its own output.
"""

from langgraph.graph import StateGraph, END

from state import ResearchState
from llm import get_llm
from tools import get_search_tool
from nodes.planner import plan_node
from nodes.researcher import research_node
from nodes.writer import writer_node
from nodes.critic import critic_node


def build_graph(llm=None, search_tool=None):
    llm = llm or get_llm()
    search_tool = search_tool or get_search_tool()

    graph = StateGraph(ResearchState)

    graph.add_node("planner", lambda state: plan_node(state, llm))
    graph.add_node("researcher", lambda state: research_node(state, search_tool))
    graph.add_node("writer", lambda state: writer_node(state, llm))
    graph.add_node("critic", lambda state: critic_node(state, llm))

    graph.set_entry_point("planner")
    graph.add_edge("planner", "researcher")
    graph.add_edge("researcher", "writer")
    graph.add_edge("writer", "critic")

    graph.add_conditional_edges(
        "critic",
        lambda state: "revise" if state.get("needs_revision") else "done",
        {"revise": "writer", "done": END},
    )

    return graph.compile()


def initial_state(query: str) -> ResearchState:
    return {
        "query": query,
        "plan": [],
        "research_notes": [],
        "draft": "",
        "critique": None,
        "needs_revision": False,
        "revision_count": 0,
        "final_report": "",
        "status": "Starting...",
    }
