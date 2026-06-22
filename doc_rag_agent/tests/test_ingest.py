"""Tests for ingest.py's chunking behavior, using a small generated PDF so
no real document or API key is needed to run these."""

import os
import tempfile

import pytest
from reportlab.pdfgen import canvas

from ingest import load_and_chunk, CHUNK_SIZE


def _make_test_pdf(path, text):
    """Write a minimal one-page PDF containing the given text."""
    c = canvas.Canvas(path)
    y = 750
    for i in range(0, len(text), 90):
        c.drawString(50, y, text[i : i + 90])
        y -= 14
        if y < 50:
            c.showPage()
            y = 750
    c.save()


@pytest.fixture
def sample_pdf():
    text = "This is a test document used to verify chunking behavior. " * 50
    with tempfile.TemporaryDirectory() as tmpdir:
        path = os.path.join(tmpdir, "sample.pdf")
        _make_test_pdf(path, text)
        yield path


def test_chunks_have_source_and_page_metadata(sample_pdf):
    chunks = load_and_chunk([sample_pdf])
    assert len(chunks) > 0
    for chunk in chunks:
        assert chunk.metadata["source_file"] == "sample.pdf"
        assert chunk.metadata["page_number"] >= 1
        assert "file_fingerprint" in chunk.metadata


def test_chunks_respect_approximate_size_limit(sample_pdf):
    chunks = load_and_chunk([sample_pdf])
    for chunk in chunks:
        assert len(chunk.page_content) <= CHUNK_SIZE + 200


def test_same_file_gets_same_fingerprint(sample_pdf):
    chunks_a = load_and_chunk([sample_pdf])
    chunks_b = load_and_chunk([sample_pdf])
    assert chunks_a[0].metadata["file_fingerprint"] == chunks_b[0].metadata["file_fingerprint"]


def test_chunks_have_ocr_used_flag(sample_pdf):
    # This PDF has a real text layer, so OCR should never have been used.
    chunks = load_and_chunk([sample_pdf])
    for chunk in chunks:
        assert chunk.metadata["ocr_used"] is False


def test_table_to_markdown_preserves_row_column_structure():
    from ingest import _table_to_markdown

    table = [
        ["Name", "Score"],
        ["Alice", "90"],
        ["Bob", "85"],
    ]
    md = _table_to_markdown(table)
    lines = md.splitlines()
    assert lines[0] == "| Name | Score |"
    assert lines[1] == "| --- | --- |"
    assert "| Alice | 90 |" in md
    assert "| Bob | 85 |" in md


def test_table_to_markdown_handles_none_cells():
    from ingest import _table_to_markdown

    table = [["Name", "Score"], ["Alice", None]]
    md = _table_to_markdown(table)
    assert "| Alice |  |" in md
