"""Natural-language-to-SQL conversion, plus a plain-English explanation of
the results — the two LLM calls that make this feel like "asking a
question" rather than "writing a query".
"""

import re

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

SQL_PROMPT = """You are a SQLite expert. Convert the user's question into a single
SQLite SELECT query, using only the tables and columns below.

Schema:
{schema}

Rules:
- Only generate SELECT statements. Never write, modify, or delete data.
- Use table joins where the question requires combining tables (e.g. via
  candidate_id, job_posting_id, or company_id).
- If a question can't be answered with this schema, return exactly:
  CANNOT_ANSWER
- Return ONLY the raw SQL query. No markdown fences, no explanation, no
  trailing semicolon commentary.

Question: {question}
"""

EXPLAIN_PROMPT = """A user asked: {question}

The database returned these results:
{results}

Write a short, plain-English answer (2-4 sentences) summarizing what the
results show. Mention specific numbers from the results. Do not invent
any data that isn't in the results above.
"""


def _clean_sql(raw: str) -> str:
    cleaned = re.sub(r"```(?:sql)?|```", "", raw).strip()
    return cleaned


def question_to_sql(question: str, schema: str, llm) -> str:
    prompt = ChatPromptTemplate.from_template(SQL_PROMPT)
    chain = prompt | llm | StrOutputParser()
    raw = chain.invoke({"question": question, "schema": schema})
    return _clean_sql(raw)


def explain_results(question: str, columns: list[str], rows: list[tuple], llm) -> str:
    if not rows:
        results_text = "(no rows returned)"
    else:
        preview_rows = rows[:20]  # keep the explainer prompt small
        results_text = ", ".join(columns) + "\n"
        results_text += "\n".join(str(r) for r in preview_rows)
        if len(rows) > 20:
            results_text += f"\n... and {len(rows) - 20} more rows"

    prompt = ChatPromptTemplate.from_template(EXPLAIN_PROMPT)
    chain = prompt | llm | StrOutputParser()
    return chain.invoke({"question": question, "results": results_text})
