"""Safety layer between the LLM-generated SQL and the actual database.

Two independent layers of defense, since you can never fully trust an
LLM not to generate something destructive (whether from a bad prompt,
a hallucination, or someone typing an adversarial question):

1. A keyword denylist that rejects obviously unsafe statements up front,
   so the user gets an immediate, clear error instead of a stack trace.
2. The actual DB connection is opened in SQLite's read-only URI mode, so
   even if something slipped past the denylist, the database engine
   itself physically refuses to write.
"""

import re
import sqlite3

BLOCKED_KEYWORDS = [
    "insert", "update", "delete", "drop", "alter", "create", "replace",
    "attach", "detach", "pragma", "vacuum", "reindex", "truncate",
]

MAX_ROWS = 200


class UnsafeQueryError(Exception):
    pass


def validate_query(sql: str) -> str:
    """Raises UnsafeQueryError if the query isn't a plain, single SELECT."""
    cleaned = sql.strip().rstrip(";").strip()

    if not cleaned:
        raise UnsafeQueryError("Generated an empty query.")

    if not re.match(r"^\s*select\b", cleaned, re.IGNORECASE):
        raise UnsafeQueryError("Only SELECT queries are allowed.")

    if ";" in cleaned:
        raise UnsafeQueryError("Multiple statements are not allowed.")

    lowered = cleaned.lower()
    for keyword in BLOCKED_KEYWORDS:
        # word-boundary match so e.g. "updated_at" as a column name isn't blocked
        if re.search(rf"\b{keyword}\b", lowered):
            raise UnsafeQueryError(f"Query contains a blocked keyword: '{keyword}'.")

    return cleaned


def run_query(db_path: str, sql: str):
    """Validates, then executes against a read-only connection.

    Returns (columns, rows). Rows are capped at MAX_ROWS to keep the UI
    and the LLM's summarization step from choking on huge result sets.
    """
    cleaned = validate_query(sql)

    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        cursor = conn.execute(cleaned)
        columns = [d[0] for d in cursor.description] if cursor.description else []
        rows = cursor.fetchmany(MAX_ROWS)
        return columns, rows
    finally:
        conn.close()
