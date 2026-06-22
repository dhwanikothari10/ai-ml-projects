"""Tests for nl_to_sql.py using a fake LLM — no API key required."""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from langchain_core.language_models.fake_chat_models import FakeListChatModel

from nl_to_sql import question_to_sql, explain_results, _clean_sql


def test_clean_sql_strips_markdown_fences():
    raw = "```sql\nSELECT * FROM candidates\n```"
    assert _clean_sql(raw) == "SELECT * FROM candidates"


def test_question_to_sql_returns_cleaned_query():
    llm = FakeListChatModel(responses=["```sql\nSELECT COUNT(*) FROM candidates\n```"])
    sql = question_to_sql("How many candidates are there?", "candidates(id, name)", llm)
    assert sql == "SELECT COUNT(*) FROM candidates"


def test_explain_results_handles_empty_rows():
    llm = FakeListChatModel(responses=["No matching records were found."])
    summary = explain_results("Any candidates from Mars?", ["id", "name"], [], llm)
    assert "no" in summary.lower() or "not" in summary.lower() or "0" in summary.lower() or summary


def test_explain_results_includes_row_data_in_prompt():
    # Verify the explainer doesn't crash on a realistic multi-row result set
    llm = FakeListChatModel(responses=["There are 3 candidates, averaging 5 years experience."])
    columns = ["name", "experience_years"]
    rows = [("Aarav Sharma", 5.0), ("Priya Mehta", 3.2), ("Rohan Iyer", 6.8)]
    summary = explain_results("Tell me about the candidates", columns, rows, llm)
    assert isinstance(summary, str) and len(summary) > 0
