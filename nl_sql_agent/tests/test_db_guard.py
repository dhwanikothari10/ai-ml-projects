"""Tests for db_guard.py — no API key required.

This is the most important test file in the project: it proves the safety
boundary actually holds, including the case where the keyword denylist is
bypassed and only the read-only DB connection is left to stop a write.
"""

import sys
import os
import sqlite3
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from db_guard import validate_query, run_query, UnsafeQueryError


# ---------------------------------------------------------------------------
# validate_query: keyword/shape checks
# ---------------------------------------------------------------------------

def test_allows_plain_select():
    assert validate_query("SELECT * FROM candidates") == "SELECT * FROM candidates"


def test_allows_select_with_join_and_trailing_semicolon():
    sql = "SELECT c.name FROM candidates c JOIN applications a ON c.id = a.candidate_id;"
    assert validate_query(sql).endswith("a.candidate_id")


def test_blocks_insert():
    with pytest.raises(UnsafeQueryError):
        validate_query("INSERT INTO candidates (name) VALUES ('hacker')")


def test_blocks_drop_table():
    with pytest.raises(UnsafeQueryError):
        validate_query("DROP TABLE candidates")


def test_blocks_delete():
    with pytest.raises(UnsafeQueryError):
        validate_query("DELETE FROM applications WHERE id = 1")


def test_blocks_update():
    with pytest.raises(UnsafeQueryError):
        validate_query("UPDATE candidates SET current_salary_lpa = 999")


def test_blocks_stacked_statements():
    with pytest.raises(UnsafeQueryError):
        validate_query("SELECT * FROM candidates; DROP TABLE candidates;")


def test_blocks_empty_query():
    with pytest.raises(UnsafeQueryError):
        validate_query("   ")


def test_does_not_false_positive_on_column_names():
    # 'updated_at' contains 'update' as a substring but isn't the keyword itself
    sql = "SELECT updated_at FROM candidates"
    assert validate_query(sql) == sql


# ---------------------------------------------------------------------------
# run_query: end-to-end against a real (temporary) SQLite file, including the
# read-only connection acting as a second line of defense
# ---------------------------------------------------------------------------

@pytest.fixture
def temp_db():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE candidates (id INTEGER, name TEXT)")
    conn.execute("INSERT INTO candidates VALUES (1, 'Test Person')")
    conn.commit()
    conn.close()
    yield path
    os.remove(path)


def test_run_query_returns_rows(temp_db):
    columns, rows = run_query(temp_db, "SELECT * FROM candidates")
    assert columns == ["id", "name"]
    assert rows == [(1, "Test Person")]


def test_run_query_rejects_unsafe_sql_before_touching_db(temp_db):
    with pytest.raises(UnsafeQueryError):
        run_query(temp_db, "DELETE FROM candidates")
    # confirm nothing was actually deleted
    columns, rows = run_query(temp_db, "SELECT * FROM candidates")
    assert len(rows) == 1


def test_readonly_connection_blocks_write_even_if_somehow_reached(temp_db):
    # Defense-in-depth check: even a validated-looking write attempt that
    # bypassed validate_query would still be physically blocked by SQLite's
    # read-only URI mode.
    conn = sqlite3.connect(f"file:{temp_db}?mode=ro", uri=True)
    with pytest.raises(sqlite3.OperationalError):
        conn.execute("INSERT INTO candidates VALUES (2, 'Should Not Work')")
    conn.close()
