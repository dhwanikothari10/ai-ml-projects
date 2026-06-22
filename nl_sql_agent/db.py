"""Reads the actual schema from the SQLite file at runtime, rather than
hardcoding it in the prompt. This means if you change schema.sql and
re-seed, the LLM's view of the database stays correct automatically.
"""

import sqlite3


def get_schema_description(db_path: str) -> str:
    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        tables = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        ).fetchall()

        lines = []
        for (table_name,) in tables:
            cols = conn.execute(f"PRAGMA table_info({table_name})").fetchall()
            col_descriptions = [f"{col[1]} ({col[2]})" for col in cols]
            lines.append(f"{table_name}({', '.join(col_descriptions)})")

        return "\n".join(lines)
    finally:
        conn.close()
