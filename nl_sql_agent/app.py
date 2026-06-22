"""Streamlit front-end: type a question in English, see the generated SQL,
the results table, and a plain-English summary.

Run with: streamlit run app.py
"""

import os
from dotenv import load_dotenv

load_dotenv()

import streamlit as st

from llm import get_llm
from db import get_schema_description
from db_guard import run_query, UnsafeQueryError
from nl_to_sql import question_to_sql, explain_results

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "job_hiring.db")

st.set_page_config(page_title="Ask Your Database", page_icon="🗄️", layout="centered")
st.title("🗄️ Ask Your Database")
st.caption(
    "Type a question in plain English — it's converted to SQL, run against a "
    "read-only SQLite database of synthetic hiring data, and explained back to you."
)

if not os.path.exists(DB_PATH):
    with st.spinner("First run — setting up the sample database..."):
        from seed_data import seed
        seed()

with st.expander("What's in this database?"):
    st.code(get_schema_description(DB_PATH), language=None)
    st.caption("Synthetic data — companies, job postings, candidates, and applications.")

EXAMPLES = [
    "How many candidates applied for Python Developer roles?",
    "What's the average salary range for AI/ML Engineer postings?",
    "Which company has posted the most job openings?",
    "How many candidates were hired in the last 90 days?",
    "What are the top 5 highest paying job postings?",
]
st.caption("Try: " + " · ".join(f"_{e}_" for e in EXAMPLES[:3]))

question = st.text_input("Ask a question about the hiring data", placeholder=EXAMPLES[0])
run_clicked = st.button("Run", type="primary")

if run_clicked and not question.strip():
    st.warning("Type a question first.")

if run_clicked and question.strip():
    try:
        llm = get_llm()
    except Exception as e:
        st.error(f"Could not initialize the LLM: {e}")
        st.stop()

    schema = get_schema_description(DB_PATH)

    with st.spinner("Converting your question to SQL..."):
        sql = question_to_sql(question, schema, llm)

    if sql.strip().upper() == "CANNOT_ANSWER":
        st.warning(
            "This question can't be answered with the available data "
            "(companies, job postings, candidates, applications)."
        )
        st.stop()

    st.markdown("**Generated SQL:**")
    st.code(sql, language="sql")

    try:
        columns, rows = run_query(DB_PATH, sql)
    except UnsafeQueryError as e:
        st.error(f"Blocked unsafe query: {e}")
        st.stop()
    except Exception as e:
        st.error(f"Query failed: {e}")
        st.stop()

    st.markdown("**Results:**")
    if rows:
        st.dataframe([dict(zip(columns, row)) for row in rows], use_container_width=True)
    else:
        st.info("No rows returned.")

    with st.spinner("Summarizing..."):
        summary = explain_results(question, columns, rows, llm)
    st.markdown("**In plain English:**")
    st.write(summary)
