"""End-to-end test: fake LLM -> real SQL generation flow -> real seeded
database -> real result explanation. Confirms all the pieces actually fit
together, not just each module in isolation.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from langchain_core.language_models.fake_chat_models import FakeListChatModel

from db import get_schema_description
from db_guard import run_query
from nl_to_sql import question_to_sql, explain_results

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "job_hiring.db")


def test_full_pipeline_against_real_seeded_db():
    if not os.path.exists(DB_PATH):
        from seed_data import seed
        seed()

    schema = get_schema_description(DB_PATH)
    assert "candidates" in schema
    assert "job_postings" in schema

    fake_llm = FakeListChatModel(responses=[
        "SELECT COUNT(*) AS total FROM candidates",
        "There are several candidates in the database.",
    ])

    sql = question_to_sql("How many candidates are there?", schema, fake_llm)
    assert sql.strip().upper().startswith("SELECT")

    columns, rows = run_query(DB_PATH, sql)
    assert columns == ["total"]
    assert rows[0][0] > 0  # we seeded 70 candidates

    summary = explain_results("How many candidates are there?", columns, rows, fake_llm)
    assert isinstance(summary, str) and len(summary) > 0


if __name__ == "__main__":
    test_full_pipeline_against_real_seeded_db()
    print("PASS: full pipeline runs end-to-end against the real seeded database")
