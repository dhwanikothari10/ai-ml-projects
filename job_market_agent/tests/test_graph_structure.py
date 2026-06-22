"""Tests that don't require real API keys.

Run with: pytest tests/ -v

A FakeListChatModel feeds canned responses in place of a real LLM, and a
FakeSearchTool feeds canned search results in place of Tavily. This lets us
verify the planner -> researcher -> writer -> critic -> (loop) -> END wiring
actually behaves correctly, including the revision loop, before ever
spending a real API call.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from langchain_core.language_models.fake_chat_models import FakeListChatModel

from nodes.planner import _parse_plan
from nodes.critic import critic_node
from graph import build_graph, initial_state


# ---------------------------------------------------------------------------
# Fakes
# ---------------------------------------------------------------------------

class FakeSearchTool:
    """Stands in for TavilySearch — returns one canned result per query."""

    def invoke(self, args):
        query = args["query"]
        return {
            "results": [
                {
                    "title": f"Result for {query}",
                    "url": "https://example.com/article",
                    "content": f"Some findings about: {query}",
                }
            ]
        }


# ---------------------------------------------------------------------------
# Unit tests
# ---------------------------------------------------------------------------

def test_parse_plan_clean_json():
    raw = '["question one", "question two"]'
    assert _parse_plan(raw) == ["question one", "question two"]


def test_parse_plan_handles_markdown_fences():
    raw = '```json\n["q1", "q2", "q3"]\n```'
    assert _parse_plan(raw) == ["q1", "q2", "q3"]


def test_parse_plan_falls_back_to_lines_on_bad_json():
    raw = "- what is the average salary\n- what skills are required"
    result = _parse_plan(raw)
    assert result == ["what is the average salary", "what skills are required"]


def test_critic_approves_on_clean_signal():
    llm = FakeListChatModel(responses=["APPROVED"])
    state = {"query": "test", "draft": "a fine draft", "revision_count": 0}
    result = critic_node(state, llm)
    assert result["needs_revision"] is False
    assert result["final_report"] == "a fine draft"


def test_critic_requests_revision():
    llm = FakeListChatModel(responses=["- Add more salary data\n- Cite sources"])
    state = {"query": "test", "draft": "a thin draft", "revision_count": 0}
    result = critic_node(state, llm)
    assert result["needs_revision"] is True
    assert result["revision_count"] == 1
    assert "salary" in result["critique"].lower()


def test_critic_stops_at_max_revisions():
    llm = FakeListChatModel(responses=["this should never be read"])
    state = {"query": "test", "draft": "draft", "revision_count": 2}
    result = critic_node(state, llm)
    assert result["needs_revision"] is False
    assert "max" in result["status"].lower()


# ---------------------------------------------------------------------------
# End-to-end graph test, including one full revision loop
# ---------------------------------------------------------------------------

def test_full_graph_runs_and_loops_once():
    # Calls happen in order: planner, writer(v1), critic(needs revision),
    # writer(v2), critic(approved). One canned response per call.
    fake_llm = FakeListChatModel(responses=[
        '["What is the salary range?", "What skills are in demand?"]',
        "Draft v1: thin report.",
        "- Add more detail on required skills",
        "Draft v2: detailed report addressing skills.",
        "APPROVED",
    ])

    graph = build_graph(llm=fake_llm, search_tool=FakeSearchTool())
    final_state = graph.invoke(initial_state("What's the job market like for AI engineers?"))

    assert final_state["revision_count"] == 1
    assert final_state["needs_revision"] is False
    assert final_state["final_report"] == "Draft v2: detailed report addressing skills."
    assert len(final_state["research_notes"]) == 2


if __name__ == "__main__":
    # Allow running without pytest installed: `python tests/test_graph_structure.py`
    tests = [obj for name, obj in list(globals().items()) if name.startswith("test_")]
    failures = 0
    for test in tests:
        try:
            test()
            print(f"PASS: {test.__name__}")
        except AssertionError as e:
            failures += 1
            print(f"FAIL: {test.__name__} — {e}")
    print(f"\n{len(tests) - failures}/{len(tests)} passed")
